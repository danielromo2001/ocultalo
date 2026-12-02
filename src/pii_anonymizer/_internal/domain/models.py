"""Objetos de valor inmutables del dominio."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, cast

from pii_anonymizer._internal.domain.exceptions import (
    InvalidRuleError,
    InvalidTextMatchError,
)
from pii_anonymizer._internal.domain.ports import (
    MaskingStrategy,
    SensitivePatternDetector,
)


class FrozenDict(dict[str, int]):
    """Diccionario de solo lectura usado en los reportes de auditoría.

    Es un ``dict`` para conservar la compatibilidad de serialización, pero
    bloquea todas las operaciones de mutación. La copia defensiva se realiza
    en :meth:`ComplianceReport.__post_init__`.
    """

    def _immutable(self, *_args: Any, **_kwargs: Any) -> None:
        raise TypeError("ComplianceReport.detected_categories es inmutable.")

    __setitem__ = _immutable  # type: ignore[assignment]
    __delitem__ = _immutable  # type: ignore[assignment]
    __ior__ = _immutable  # type: ignore[assignment]
    clear = _immutable  # type: ignore[assignment]
    pop = _immutable  # type: ignore[assignment]
    popitem = _immutable  # type: ignore[assignment]
    setdefault = _immutable  # type: ignore[assignment]
    update = _immutable  # type: ignore[assignment]

    def copy(self) -> "FrozenDict":
        """Retorna la misma instancia porque el contenido es inmutable."""
        return self

    def __copy__(self) -> "FrozenDict":
        return self

    def __deepcopy__(self, _memo: dict[int, Any]) -> "FrozenDict":
        return self


@dataclass(frozen=True, slots=True)
class TextMatch:
    """Coincidencia de un patrón PII dentro de un texto.

    Attributes:
        category: Categoría detectada, por ejemplo ``"EMAIL"`` o
            ``"CREDIT_CARD"``.
        start: Índice inclusivo donde inicia la coincidencia.
        end: Índice exclusivo donde termina la coincidencia.
        matched_text: Fragmento original que hizo *match*. Nunca se incluye
            en reportes de auditoría.

    Raises:
        InvalidTextMatchError: Si la categoría está vacía, los índices no son
            enteros o el rango no cumple ``0 <= start < end``.
    """

    category: str
    start: int
    end: int
    matched_text: str

    def __post_init__(self) -> None:
        if not isinstance(self.category, str) or not self.category.strip():
            raise InvalidTextMatchError("category no puede estar vacía.")
        if isinstance(self.start, bool) or not isinstance(self.start, int):
            raise InvalidTextMatchError("start debe ser un entero.")
        if isinstance(self.end, bool) or not isinstance(self.end, int):
            raise InvalidTextMatchError("end debe ser un entero.")
        if self.start < 0 or self.end <= self.start:
            raise InvalidTextMatchError(
                "El rango debe cumplir 0 <= start < end."
            )
        if not isinstance(self.matched_text, str) or not self.matched_text:
            raise InvalidTextMatchError("matched_text no puede estar vacío.")
        object.__setattr__(self, "category", self.category.strip())


@dataclass(frozen=True, slots=True)
class AnonymizationRule:
    """Regla de anonimización aplicable por nombre de campo y/o detector.

    Una regla debe declarar al menos un criterio de aplicación: nombres de
    campo (comparados sin distinguir mayúsculas) o un detector de patrones.

    Attributes:
        rule_id: Identificador estable y único de la regla.
        strategy: Estrategia concreta que transforma el valor sensible.
        field_names: Claves de diccionario a enmascarar. Acepta una tupla de
            nombres, un nombre suelto o ``None``; siempre se normaliza a una
            tupla. La comparación se realiza de forma *case-insensitive*.
        detector: Detector opcional para localizar PII dentro de cadenas.

    Raises:
        InvalidRuleError: Si ``rule_id`` está vacío, ``strategy`` no implementa
            ``mask``, algún nombre de campo es inválido o no se define ni
            ``field_names`` ni ``detector``.
    """

    rule_id: str
    strategy: MaskingStrategy
    field_names: tuple[str, ...] | str | None = ()
    detector: SensitivePatternDetector | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.rule_id, str) or not self.rule_id.strip():
            raise InvalidRuleError("rule_id no puede estar vacío.")
        if self.strategy is None or not callable(getattr(self.strategy, "mask", None)):
            raise InvalidRuleError(
                f"La regla '{self.rule_id}' requiere una estrategia de enmascaramiento."
            )

        raw_names = self.field_names
        if raw_names is None:
            raw_names = ()
        elif isinstance(raw_names, str):
            raw_names = (raw_names,)
        elif not isinstance(raw_names, tuple):
            try:
                raw_names = tuple(raw_names)
            except TypeError as exc:
                raise InvalidRuleError(
                    f"La regla '{self.rule_id}' contiene field_names inválidos."
                ) from exc

        normalized_names: list[str] = []
        for name in raw_names:
            if not isinstance(name, str):
                raise InvalidRuleError(
                    f"La regla '{self.rule_id}' contiene nombres de campo no textuales."
                )
            normalized = name.strip()
            if not normalized:
                raise InvalidRuleError(
                    f"La regla '{self.rule_id}' contiene nombres de campo vacíos."
                )
            normalized_names.append(normalized)

        normalized_tuple = tuple(normalized_names)
        if not normalized_tuple and self.detector is None:
            raise InvalidRuleError(
                f"La regla '{self.rule_id}' debe definir field_names o detector."
            )

        object.__setattr__(self, "rule_id", self.rule_id.strip())
        object.__setattr__(self, "field_names", normalized_tuple)

    @property
    def normalized_field_names(self) -> tuple[str, ...]:
        """Retorna siempre los nombres normalizados como una tupla."""
        return cast(tuple[str, ...], self.field_names)


@dataclass(frozen=True, slots=True)
class ComplianceReport:
    """Resultado agregado de una auditoría de cumplimiento.

    El reporte contiene exclusivamente metadatos y conteos; por diseño nunca
    almacena valores PII en claro ni fragmentos de los mismos.

    Attributes:
        total_fields_scanned: Cantidad de valores escalares recorridos.
        anonymized_fields_count: Cantidad de valores escalares transformados
            al menos una vez.
        detected_categories: Conteo de hallazgos por categoría o regla.
        applied_rule_ids: Identificadores únicos de las reglas aplicadas, en
            el orden en que se aplicaron.

    Raises:
        ValueError: Si algún conteo es negativo o si los metadatos no tienen
            la forma esperada.
    """

    total_fields_scanned: int
    anonymized_fields_count: int
    detected_categories: dict[str, int] = field(default_factory=dict)
    applied_rule_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        for name, value in (
            ("total_fields_scanned", self.total_fields_scanned),
            ("anonymized_fields_count", self.anonymized_fields_count),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                raise ValueError(f"{name} debe ser un entero no negativo.")
        if self.anonymized_fields_count > self.total_fields_scanned:
            raise ValueError(
                "anonymized_fields_count no puede superar total_fields_scanned."
            )
        if not isinstance(self.detected_categories, dict):
            raise ValueError("detected_categories debe ser un diccionario.")
        normalized_categories: dict[str, int] = {}
        for category, count in self.detected_categories.items():
            if not isinstance(category, str) or not category.strip():
                raise ValueError("Las categorías deben ser cadenas no vacías.")
            if isinstance(count, bool) or not isinstance(count, int) or count < 0:
                raise ValueError("Los conteos por categoría deben ser enteros no negativos.")
            normalized_categories[category] = count
        object.__setattr__(
            self,
            "detected_categories",
            FrozenDict(normalized_categories),
        )
        object.__setattr__(self, "applied_rule_ids", tuple(self.applied_rule_ids))
