"""Índice único de reglas usado por todos los puntos de entrada."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterable, Mapping

from pii_anonymizer._internal.domain.models import AnonymizationRule


@dataclass(frozen=True, slots=True)
class RuleIndex:
    """Vista inmutable de las reglas activas.

    Centraliza la normalización de nombres de campo y la separación entre
    reglas de campo y reglas con detector. La última regla registrada para un
    mismo campo gana; el orden relativo de los detectores se conserva.

    Attributes:
        field_rules: Índice ``casefold`` de nombre de campo a regla.
        detector_rules: Reglas que aportan un detector, en orden de registro.
    """

    field_rules: Mapping[str, AnonymizationRule]
    detector_rules: tuple[AnonymizationRule, ...]

    @classmethod
    def from_rules(cls, rules: Iterable[AnonymizationRule]) -> "RuleIndex":
        """Construye el índice a partir de una colección de reglas."""
        field_rules: dict[str, AnonymizationRule] = {}
        detector_rules: list[AnonymizationRule] = []
        for rule in rules:
            for name in rule.normalized_field_names:
                field_rules[name.casefold()] = rule
            if rule.detector is not None:
                detector_rules.append(rule)
        return cls(
            field_rules=MappingProxyType(field_rules),
            detector_rules=tuple(detector_rules),
        )

    def find_field_rule(self, field_name: str) -> AnonymizationRule | None:
        """Retorna la regla del campo, sin distinguir mayúsculas ni espacios."""
        if not isinstance(field_name, str):
            return None
        return self.field_rules.get(field_name.strip().casefold())
