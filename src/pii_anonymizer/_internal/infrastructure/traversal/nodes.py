"""Nodos del patrón Composite y registro de tipos de valor."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Callable

from pii_anonymizer._internal.domain.exceptions import KeyCollisionError
from pii_anonymizer._internal.domain.models import AnonymizationRule

if TYPE_CHECKING:
    from pii_anonymizer._internal.infrastructure.traversal.context import (
        TraversalContext,
    )


NodeFactory = Callable[[Any, AnonymizationRule | None], "DataNode"]


class NodeRegistry:
    """Registro extensible de fábricas de nodos por tipo de valor.

    Los tipos registrados se evalúan en orden inverso de registro, por lo que
    una extensión puede reemplazar el comportamiento por defecto. Si ningún
    tipo coincide, se usa :class:`ScalarNode`.
    """

    def __init__(self) -> None:
        self._factories: list[tuple[type[Any], NodeFactory]] = []

    def register(self, value_type: type[Any], factory: NodeFactory) -> "NodeRegistry":
        """Registra una fábrica para ``value_type`` y retorna el registro."""
        self._factories.append((value_type, factory))
        return self

    def create(
        self,
        value: Any,
        field_rule: AnonymizationRule | None = None,
    ) -> "DataNode":
        """Crea el nodo adecuado para ``value``."""
        for value_type, factory in reversed(self._factories):
            if isinstance(value, value_type):
                return factory(value, field_rule)
        return ScalarNode(value, field_rule)


def default_node_registry() -> NodeRegistry:
    """Crea el registro con los contenedores soportados por defecto."""
    return (
        NodeRegistry()
        .register(dict, DictNode)
        .register(list, ListNode)
        .register(tuple, TupleNode)
        .register(set, SetNode)
    )


class DataNode(ABC):
    """Componente del patrón Composite que representa un valor de datos."""

    @abstractmethod
    def process(self, context: "TraversalContext") -> Any:
        """Retorna una versión procesada (posiblemente nueva) del nodo."""


class DictNode(DataNode):
    """Nodo compuesto que recorre un diccionario y produce uno nuevo."""

    def __init__(
        self,
        data: dict[Any, Any],
        field_rule: AnonymizationRule | None = None,
    ) -> None:
        self._data = data
        self._field_rule = field_rule

    def process(self, context: "TraversalContext") -> dict[Any, Any]:
        """Construye un diccionario sanitizado sin mutar ``data``."""
        sanitized: dict[Any, Any] = {}
        with context.container(self._data):
            for key, value in self._data.items():
                field_rule = context.find_field_rule(key) or self._field_rule
                sanitized_key = context.transform_key(key)
                if sanitized_key in sanitized:
                    raise KeyCollisionError(
                        "Dos claves del diccionario colisionan después de sanitizarse."
                    )
                sanitized[sanitized_key] = context.create_node(
                    value,
                    field_rule,
                ).process(context)
        return sanitized


class ListNode(DataNode):
    """Nodo compuesto que recorre una lista y produce una nueva."""

    def __init__(
        self,
        data: list[Any],
        field_rule: AnonymizationRule | None = None,
    ) -> None:
        self._data = data
        self._field_rule = field_rule

    def process(self, context: "TraversalContext") -> list[Any]:
        """Construye una lista sanitizada sin mutar ``data``."""
        with context.container(self._data):
            return [
                context.create_node(item, self._field_rule).process(context)
                for item in self._data
            ]


class TupleNode(DataNode):
    """Nodo compuesto que recorre una tupla y produce una nueva."""

    def __init__(
        self,
        data: tuple[Any, ...],
        field_rule: AnonymizationRule | None = None,
    ) -> None:
        self._data = data
        self._field_rule = field_rule

    def process(self, context: "TraversalContext") -> tuple[Any, ...]:
        """Construye una tupla sanitizada sin mutar ``data``."""
        with context.container(self._data):
            return tuple(
                context.create_node(item, self._field_rule).process(context)
                for item in self._data
            )


class SetNode(DataNode):
    """Nodo compuesto que recorre un conjunto y produce uno nuevo."""

    def __init__(
        self,
        data: set[Any],
        field_rule: AnonymizationRule | None = None,
    ) -> None:
        self._data = data
        self._field_rule = field_rule

    def process(self, context: "TraversalContext") -> set[Any]:
        """Construye un conjunto sanitizado sin mutar ``data``."""
        with context.container(self._data):
            return {
                context.create_node(item, self._field_rule).process(context)
                for item in self._data
            }


class ScalarNode(DataNode):
    """Nodo hoja que delega la transformación en el contexto."""

    def __init__(
        self,
        value: Any,
        field_rule: AnonymizationRule | None = None,
    ) -> None:
        self._value = value
        self._field_rule = field_rule

    def process(self, context: "TraversalContext") -> Any:
        """Procesa el escalar según la regla de campo o los detectores."""
        return context.process_scalar(self._value, self._field_rule)
