"""Procesamiento de texto: detección, solapamientos y reemplazo.

La detección y el reemplazo se separan deliberadamente:

* ``DetectorChain`` solo recolecta coincidencias.
* ``TextProcessingSession`` resuelve solapamientos y, cuando corresponde,
  invoca las estrategias.
* La auditoría usa ``inspect``/``inspect_for_rule``, que nunca llaman a
  ``MaskingStrategy.mask``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from pii_anonymizer._internal.application.services.detector_chain import (
    Detection,
    DetectorChain,
)
from pii_anonymizer._internal.domain.exceptions import InvalidTextMatchError
from pii_anonymizer._internal.domain.models import AnonymizationRule
from pii_anonymizer._internal.domain.ports import MaskingStrategy


@dataclass(frozen=True, slots=True)
class AppliedMask:
    """Metadatos de una región efectivamente cubierta por una máscara.

    No contiene el valor original ni el valor enmascarado; solo permite
    contabilizar hallazgos para el reporte de auditoría.

    Attributes:
        rule_id: Regla que aportó la estrategia de enmascaramiento.
        category: Categoría PII reportada por el detector.
        start: Índice inclusivo original del reemplazo.
        end: Índice exclusivo original del reemplazo.
    """

    rule_id: str
    category: str
    start: int
    end: int


@dataclass(frozen=True, slots=True)
class _Region:
    """Región resuelta que puede o no aplicarse al texto."""

    masks: tuple[AppliedMask, ...]
    start: int
    end: int
    strategy: MaskingStrategy


class _FullMaskStrategy(MaskingStrategy):
    """Estrategia conservadora para clústeres con reglas heterogéneas.

    Si dos detecciones de categorías o reglas distintas se solapan, aplicar la
    estrategia de una de ellas podría conservar fragmentos visibles de la otra
    (por ejemplo, el dominio de un correo podría contener los dígitos de una
    tarjeta). Esta estrategia reemplaza toda la región por ``*`` sin conservar
    ningún carácter del valor original.
    """

    def mask(self, raw_value: str) -> str:
        """Reemplaza todos los caracteres de ``raw_value`` por ``*``."""
        return "*" * len(raw_value)


_FULL_MASK = _FullMaskStrategy()


class TextProcessingSession:
    """Sesión de procesamiento para un conjunto concreto de reglas.

    Una sesión reutiliza la cadena de detectores durante todas las cadenas de
    un mismo recorrido. Es segura de usar secuencialmente y no guarda estado
    entre llamadas.
    """

    def __init__(self, rules: Iterable[AnonymizationRule]) -> None:
        """Construye la cadena de detectores a partir de ``rules``."""
        self._chain = DetectorChain(rules)

    def sanitize(
        self,
        text: str,
        *,
        rule_id: str | None = None,
    ) -> tuple[str, tuple[AppliedMask, ...]]:
        """Retorna ``text`` con las coincidencias enmascaradas y sus metadatos.

        Args:
            text: Texto plano a sanitizar.
            rule_id: Si se indica, solo se aplican coincidencias de esa regla.

        Returns:
            Tupla ``(texto_sanitizado, reemplazos_aplicados)``.
        """
        regions = self._resolve(text, rule_id=rule_id)
        sanitized = text
        applied_by_region: list[tuple[AppliedMask, ...]] = []
        for region in reversed(regions):
            strategy = region.strategy
            masked = strategy.mask(sanitized[region.start : region.end])
            sanitized = sanitized[: region.start] + masked + sanitized[region.end :]
            applied_by_region.append(region.masks)
        applied = [
            mask
            for masks in reversed(applied_by_region)
            for mask in masks
        ]
        return sanitized, tuple(applied)

    def inspect(
        self,
        text: str,
        *,
        rule_id: str | None = None,
    ) -> tuple[AppliedMask, ...]:
        """Retorna las regiones que se cubrirían, sin invocar estrategias."""
        applied: list[AppliedMask] = []
        for region in self._resolve(text, rule_id=rule_id):
            applied.extend(region.masks)
        return tuple(applied)

    def _resolve(
        self,
        text: str,
        *,
        rule_id: str | None,
    ) -> list[_Region]:
        """Resuelve solapamientos agrupando intervalos en una unión."""
        if not isinstance(text, str):
            raise TypeError("text debe ser una cadena.")
        if not text:
            return []

        candidates = [
            detection
            for detection in self._chain.detect(text)
            if rule_id is None or detection.rule_id == rule_id
        ]
        for candidate in candidates:
            match = candidate.match
            if not (0 <= match.start < match.end <= len(text)):
                raise InvalidTextMatchError(
                    f"El detector de la regla '{candidate.rule_id}' reportó "
                    "un rango fuera del texto."
                )
        valid = list(candidates)
        valid.sort(
            key=lambda candidate: (
                candidate.match.start,
                -candidate.match.end,
                candidate.rule_id,
            )
        )
        if not valid:
            return []

        regions: list[_Region] = []
        cluster: list[Detection] = [valid[0]]
        cluster_end = valid[0].match.end
        for candidate in valid[1:]:
            if candidate.match.start <= cluster_end:
                cluster.append(candidate)
                cluster_end = max(cluster_end, candidate.match.end)
                continue
            regions.append(self._region_from_cluster(cluster, cluster_end))
            cluster = [candidate]
            cluster_end = candidate.match.end
        regions.append(self._region_from_cluster(cluster, cluster_end))
        return regions

    @staticmethod
    def _region_from_cluster(
        cluster: list[Detection],
        cluster_end: int,
    ) -> _Region:
        """Convierte un clúster solapado en una única región cubierta.

        Si todas las detecciones pertenecen a la misma regla y categoría, la
        estrategia representativa puede aplicarse a toda la unión. Si el
        clúster mezcla reglas o categorías, se usa una máscara total para no
        conservar fragmentos que otra estrategia habría ocultado.
        """
        representative = cluster[0]
        signatures: dict[tuple[str, str], None] = {}
        for detection in cluster:
            signatures.setdefault((detection.rule_id, detection.category), None)
        masks = tuple(
            AppliedMask(
                rule_id=rule_id,
                category=category,
                start=representative.match.start,
                end=cluster_end,
            )
            for rule_id, category in signatures
        )
        strategy = (
            representative.strategy if len(signatures) == 1 else _FULL_MASK
        )
        return _Region(
            masks=masks,
            start=representative.match.start,
            end=cluster_end,
            strategy=strategy,
        )


class TextSanitizer:
    """Fachada de aplicación para procesar texto con reglas concretas."""

    def mask(self, text: str, rules: Iterable[AnonymizationRule]) -> str:
        """Retorna ``text`` con todas las coincidencias enmascaradas."""
        if not isinstance(text, str):
            raise TypeError("raw_text debe ser una cadena.")
        session = TextProcessingSession(rules)
        sanitized, _ = session.sanitize(text)
        return sanitized

    def session(
        self,
        detector_rules: Iterable[AnonymizationRule],
    ) -> TextProcessingSession:
        """Crea una sesión reutilizable para un recorrido de estructura."""
        return TextProcessingSession(detector_rules)
