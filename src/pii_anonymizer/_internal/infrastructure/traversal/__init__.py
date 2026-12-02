"""Recorrido de estructuras con el patrón Composite."""

from __future__ import annotations

from pii_anonymizer._internal.infrastructure.traversal.composite import (
    CompositeComplianceAuditor,
    CompositeStructureTraverser,
)
from pii_anonymizer._internal.infrastructure.traversal.context import (
    AuditingTraversalContext,
    MaskingTraversalContext,
    TraversalContext,
)
from pii_anonymizer._internal.infrastructure.traversal.nodes import (
    DataNode,
    DictNode,
    ListNode,
    NodeRegistry,
    ScalarNode,
    SetNode,
    TupleNode,
    default_node_registry,
)

__all__ = [
    "AuditingTraversalContext",
    "CompositeComplianceAuditor",
    "CompositeStructureTraverser",
    "DataNode",
    "DictNode",
    "ListNode",
    "MaskingTraversalContext",
    "NodeRegistry",
    "ScalarNode",
    "SetNode",
    "TraversalContext",
    "TupleNode",
    "default_node_registry",
]
