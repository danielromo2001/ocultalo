"""Cadena de detección de PII.

Implementa el patrón de comportamiento **Chain of Responsibility** para
encadenar detectores. La cadena solo detecta: no resuelve solapamientos ni
aplica estrategias. Esas responsabilidades viven en ``TextProcessingSession``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from pii_anonymizer._internal.domain.exceptions import InvalidTextMatchError
from pii_anonymizer._internal.domain.models import AnonymizationRule, TextMatch
from pii_anonymizer._internal.domain.ports import (
    MaskingStrategy,
    SensitivePatternDetector,
)


@dataclass(frozen=True, slots=True)
class Detection:
    """Coincidencia detectada junto con la regla que la resolverá.

    Attributes:
        match: Rango y texto reportados por el detector.
        strategy: Estrategia de la regla que aportó el detector.
        rule_id: Identificador de la regla que aportó el detector.
        category: Categoría reportada por el detector.
    """

    match: TextMatch
    strategy: MaskingStrategy
    rule_id: str
    category: str


class _DetectorHandler:
    """Eslabón concreto de la cadena de responsabilidad."""

    def __init__(
        self,
        rule: AnonymizationRule,
        detector: SensitivePatternDetector,
    ) -> None:
        self._rule = rule
        self._detector = detector
        self._next: _DetectorHandler | None = None

    def set_next(self, next_handler: "_DetectorHandler") -> "_DetectorHandler":
        """Enlaza el siguiente eslabón y lo retorna para facilitar el encadenado."""
        self._next = next_handler
        return next_handler

    @property
    def next(self) -> "_DetectorHandler | None":
        """Siguiente eslabón de la cadena, si existe."""
        return self._next

    def detect(self, text: str) -> tuple[Detection, ...]:
        """Detecta coincidencias y las asocia a la regla de este eslabón.

        Raises:
            InvalidTextMatchError: Si el detector devuelve un objeto que no es
                un :class:`TextMatch`; el contrato se valida para no ignorar
                silenciosamente una detección defectuosa.
        """
        detections: list[Detection] = []
        for match in self._detector.detect(text):
            if not isinstance(match, TextMatch):
                raise InvalidTextMatchError(
                    f"El detector de la regla '{self._rule.rule_id}' "
                    "no devolvió una instancia de TextMatch."
                )
            detections.append(
                Detection(
                    match=match,
                    strategy=self._rule.strategy,
                    rule_id=self._rule.rule_id,
                    category=self._detector.category,
                )
            )
        return tuple(detections)


class DetectorChain:
    """Encadena los detectores activos y devuelve sus coincidencias.

    La cadena es iterativa: un número elevado de reglas no consume pila de
    recursión. Los detectores se evalúan en el orden de registro.
    """

    def __init__(self, rules: Iterable[AnonymizationRule]) -> None:
        """Encadena las reglas que declaran un detector, en su orden de llegada.

        Args:
            rules: Reglas activas; las que no tienen detector se omiten.
        """
        self._head: _DetectorHandler | None = None
        tail: _DetectorHandler | None = None
        for rule in rules:
            detector = rule.detector
            if detector is None:
                continue
            handler = _DetectorHandler(rule, detector)
            if self._head is None:
                self._head = handler
            elif tail is not None:
                tail.set_next(handler)
            tail = handler

    def detect(self, text: str) -> tuple[Detection, ...]:
        """Retorna todas las coincidencias detectadas en ``text``.

        Args:
            text: Texto plano a analizar.

        Returns:
            Coincidencias en el orden de los eslabones y de sus detectores.
        """
        if not text or self._head is None:
            return ()

        collected: list[Detection] = []
        handler: _DetectorHandler | None = self._head
        while handler is not None:
            collected.extend(handler.detect(text))
            handler = handler.next
        return tuple(collected)
