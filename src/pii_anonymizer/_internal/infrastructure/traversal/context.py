"""Contextos de recorrido para enmascaramiento y auditoría."""

from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import contextmanager
from decimal import Decimal
from typing import Any, Iterator
from uuid import UUID

from pii_anonymizer._internal.application.services.rule_index import RuleIndex
from pii_anonymizer._internal.application.services.text_processing import (
    AppliedMask,
    TextProcessingSession,
)
from pii_anonymizer._internal.domain.exceptions import (
    RecursiveStructureError,
    UnsupportedValueError,
)
from pii_anonymizer._internal.domain.models import (
    AnonymizationRule,
    ComplianceReport,
)
from pii_anonymizer._internal.infrastructure.traversal.nodes import (
    DataNode,
    NodeRegistry,
)


class TraversalContext(ABC):
    """Estado efímero y comportamiento común de un recorrido.

    Los nodos delegan en el contexto la decisión de transformar o solo
    inspeccionar. Así, el mismo Composite se reutiliza para enmascarar y para
    auditar sin que la auditoría invoque estrategias.
    """

    def __init__(
        self,
        rule_index: RuleIndex,
        text_session: TextProcessingSession,
        registry: NodeRegistry,
        *,
        max_depth: int = 100,
    ) -> None:
        self.rule_index = rule_index
        self._text_session = text_session
        self._registry = registry
        self._max_depth = max_depth
        self._active_containers: set[int] = set()
        self._depth = 0
        self.total_fields_scanned = 0
        self.anonymized_fields_count = 0
        self.detected_categories: dict[str, int] = {}
        self.applied_rule_ids: dict[str, None] = {}

    def find_field_rule(self, field_name: Any) -> AnonymizationRule | None:
        """Busca la regla de un nombre de campo, si ``field_name`` es texto."""
        if not isinstance(field_name, str):
            return None
        return self.rule_index.find_field_rule(field_name)

    def create_node(
        self,
        value: Any,
        field_rule: AnonymizationRule | None = None,
    ) -> DataNode:
        """Crea el nodo adecuado mediante el registro de tipos."""
        return self._registry.create(value, field_rule)

    def transform_key(self, key: Any) -> Any:
        """Transforma una clave de diccionario, si corresponde."""
        return key

    @contextmanager
    def container(self, value: Any) -> Iterator[None]:
        """Marca un contenedor activo y detecta ciclos o profundidad excesiva."""
        identifier = id(value)
        if identifier in self._active_containers:
            raise RecursiveStructureError(
                "La estructura contiene un ciclo de contenedores."
            )
        if self._depth >= self._max_depth:
            raise RecursiveStructureError(
                f"La estructura supera la profundidad máxima de {self._max_depth}."
            )
        self._active_containers.add(identifier)
        self._depth += 1
        try:
            yield
        finally:
            self._depth -= 1
            self._active_containers.remove(identifier)

    @abstractmethod
    def process_scalar(
        self,
        value: Any,
        field_rule: AnonymizationRule | None,
    ) -> Any:
        """Procesa una hoja según el modo de la sesión."""

    def record_applied(
        self,
        applied: tuple[AppliedMask, ...],
    ) -> None:
        """Contabiliza una hoja transformada y sus hallazgos."""
        if not applied:
            return
        self.anonymized_fields_count += 1
        for item in applied:
            self.detected_categories[item.category] = (
                self.detected_categories.get(item.category, 0) + 1
            )
            self.applied_rule_ids[item.rule_id] = None

    def record_field_rule(
        self,
        rule: AnonymizationRule,
        length: int,
    ) -> None:
        """Contabiliza una hoja cubierta por una regla de campo."""
        category = (
            rule.detector.category if rule.detector is not None else rule.rule_id
        )
        self.record_applied(
            (
                AppliedMask(
                    rule_id=rule.rule_id,
                    category=category,
                    start=0,
                    end=max(length, 1),
                ),
            )
        )

    def build_report(self) -> ComplianceReport:
        """Construye un reporte inmutable con los conteos acumulados."""
        return ComplianceReport(
            total_fields_scanned=self.total_fields_scanned,
            anonymized_fields_count=self.anonymized_fields_count,
            detected_categories=dict(self.detected_categories),
            applied_rule_ids=tuple(self.applied_rule_ids),
        )


class MaskingTraversalContext(TraversalContext):
    """Contexto que aplica estrategias y produce una copia sanitizada."""

    def transform_key(self, key: Any) -> Any:
        """Sanitiza claves textuales con los detectores activos."""
        if not isinstance(key, str) or not key:
            return key
        sanitized, _ = self._text_session.sanitize(key)
        return sanitized

    def process_scalar(
        self,
        value: Any,
        field_rule: AnonymizationRule | None,
    ) -> Any:
        """Enmascara el valor o lo preserva según su tipo y regla."""
        self.total_fields_scanned += 1
        if field_rule is None:
            if isinstance(value, str):
                sanitized, applied = self._text_session.sanitize(value)
                self.record_applied(applied)
                return sanitized
            return value

        if value is None or isinstance(value, bool):
            return value

        if isinstance(value, str):
            raw_value = value
        elif isinstance(value, (int, float, Decimal, UUID)):
            raw_value = str(value)
        else:
            raise UnsupportedValueError(
                f"El campo sensible contiene un tipo no soportado: "
                f"{type(value).__name__}."
            )

        if isinstance(value, str) and field_rule.detector is not None:
            sanitized, applied = self._text_session.sanitize(
                value,
                rule_id=field_rule.rule_id,
            )
            if applied:
                self.record_applied(applied)
                return sanitized

        masked = field_rule.strategy.mask(raw_value)
        self.record_field_rule(field_rule, len(raw_value))
        return masked


class AuditingTraversalContext(TraversalContext):
    """Contexto que cuenta hallazgos sin invocar estrategias."""

    def process_scalar(
        self,
        value: Any,
        field_rule: AnonymizationRule | None,
    ) -> Any:
        """Inspecciona el valor y retorna una copia no transformada.

        El resultado del recorrido se descarta; este contexto solo construye
        el reporte. Ninguna estrategia se ejecuta durante la auditoría.
        """
        self.total_fields_scanned += 1
        if field_rule is None:
            if isinstance(value, str):
                applied = self._text_session.inspect(value)
                self.record_applied(applied)
            return value

        if value is None or isinstance(value, bool):
            return value

        if isinstance(value, str):
            raw_value = value
        elif isinstance(value, (int, float, Decimal, UUID)):
            raw_value = str(value)
        else:
            raise UnsupportedValueError(
                f"El campo sensible contiene un tipo no soportado: "
                f"{type(value).__name__}."
            )

        if isinstance(value, str) and field_rule.detector is not None:
            applied = self._text_session.inspect(value, rule_id=field_rule.rule_id)
            if applied:
                self.record_applied(applied)
                return value

        self.record_field_rule(field_rule, len(raw_value))
        return value
