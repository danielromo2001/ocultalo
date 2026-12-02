"""Adaptadores de recorrido para enmascaramiento y auditoría."""

from __future__ import annotations

from typing import Any

from pii_anonymizer._internal.application.ports import (
    ComplianceAuditor,
    StructureTraverser,
)
from pii_anonymizer._internal.application.services.rule_index import RuleIndex
from pii_anonymizer._internal.application.services.text_processing import (
    TextSanitizer,
)
from pii_anonymizer._internal.domain.models import (
    AnonymizationRule,
    ComplianceReport,
)
from pii_anonymizer._internal.infrastructure.traversal.context import (
    AuditingTraversalContext,
    MaskingTraversalContext,
)
from pii_anonymizer._internal.infrastructure.traversal.nodes import (
    NodeRegistry,
    default_node_registry,
)


class CompositeStructureTraverser(StructureTraverser):
    """Adaptador que recorre estructuras y produce una copia sanitizada.

    El recorrido se apoya en un Composite de nodos y en un contexto que aplica
    las reglas. Los contenedores soportados son ``dict``, ``list``, ``tuple``
    y ``set``; los escalares sensibles se convierten a texto antes de
    enmascararse. Los tipos no soportados en un campo sensible fallan cerrado.
    """

    def __init__(
        self,
        text_sanitizer: TextSanitizer | None = None,
        node_registry: NodeRegistry | None = None,
        *,
        max_depth: int = 100,
    ) -> None:
        """Inyecta el procesador de texto y el registro de nodos."""
        self._text_sanitizer = text_sanitizer or TextSanitizer()
        self._node_registry = node_registry or default_node_registry()
        self._max_depth = max_depth

    def traverse(
        self,
        data: dict[str, Any],
        rules: list[AnonymizationRule],
    ) -> tuple[dict[str, Any], ComplianceReport]:
        """Recorre ``data`` y retorna la copia sanitizada con su reporte.

        Args:
            data: Diccionario de entrada; no se muta.
            rules: Reglas activas.

        Returns:
            Tupla ``(copia_sanitizada, reporte)``.

        Raises:
            TypeError: Si ``data`` no es un diccionario.
            RecursiveStructureError: Si hay ciclos o demasiada profundidad.
            UnsupportedValueError: Si un campo sensible tiene un tipo no
                soportado.
        """
        if not isinstance(data, dict):
            raise TypeError("data debe ser un diccionario.")

        rule_index = RuleIndex.from_rules(rules)
        session = self._text_sanitizer.session(rule_index.detector_rules)
        context = MaskingTraversalContext(
            rule_index,
            session,
            self._node_registry,
            max_depth=self._max_depth,
        )
        sanitized = context.create_node(data).process(context)
        return sanitized, context.build_report()


class CompositeComplianceAuditor(ComplianceAuditor):
    """Adaptador que cuenta hallazgos sin ejecutar estrategias de máscara."""

    def __init__(
        self,
        text_sanitizer: TextSanitizer | None = None,
        node_registry: NodeRegistry | None = None,
        *,
        max_depth: int = 100,
    ) -> None:
        """Inyecta el procesador de texto y el registro de nodos."""
        self._text_sanitizer = text_sanitizer or TextSanitizer()
        self._node_registry = node_registry or default_node_registry()
        self._max_depth = max_depth

    def audit(
        self,
        data: dict[str, Any],
        rules: list[AnonymizationRule],
    ) -> ComplianceReport:
        """Analiza ``data`` sin mutarlo ni invocar ``MaskingStrategy.mask``."""
        if not isinstance(data, dict):
            raise TypeError("data debe ser un diccionario.")

        rule_index = RuleIndex.from_rules(rules)
        session = self._text_sanitizer.session(rule_index.detector_rules)
        context = AuditingTraversalContext(
            rule_index,
            session,
            self._node_registry,
            max_depth=self._max_depth,
        )
        context.create_node(data).process(context)
        return context.build_report()
