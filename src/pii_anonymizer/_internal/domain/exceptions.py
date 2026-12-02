"""Excepciones propias del núcleo de dominio.

Este módulo no depende de ninguna otra capa ni de librerías externas.
"""

from __future__ import annotations


class AnonymizerError(Exception):
    """Excepción base para todos los errores controlados del componente.

    Permite a los clientes de la API pública capturar cualquier fallo
    originado por el dominio sin acoplarse a excepciones de implementación.
    """


class InvalidRuleError(AnonymizerError):
    """Se lanza cuando una :class:`AnonymizationRule` viola sus invariantes.

    Los motivos habituales son un identificador vacío, una estrategia de
    enmascaramiento nula o la ausencia simultánea de ``field_names`` y
    ``detector``.
    """


class InvalidTextMatchError(AnonymizerError, ValueError):
    """Se lanza cuando un :class:`TextMatch` tiene rangos o categoría inválidos."""


class UnsupportedValueError(AnonymizerError, TypeError):
    """Se lanza cuando un campo sensible contiene un tipo no soportado.

    La librería falla cerrada: es preferible rechazar la operación a devolver
    un valor potencialmente sensible sin transformar.
    """


class RecursiveStructureError(AnonymizerError, ValueError):
    """Se lanza ante ciclos o una profundidad de anidamiento excesiva."""


class KeyCollisionError(AnonymizerError, ValueError):
    """Se lanza cuando dos claves distintas colisionan tras sanitizarse."""
