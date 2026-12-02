"""Frontera pública y Composition Root de OCULTALO.

El producto se distribuye como ``ocultalo`` y se importa como
``pii_anonymizer``. Este paquete reexporta únicamente contratos estables y es
el único punto de entrada permitido para aplicaciones, pruebas y extensiones
de terceros.
"""

from __future__ import annotations

from pii_anonymizer._internal.application.ports import PiiAnonymizer
from pii_anonymizer._internal.domain.exceptions import (
    AnonymizerError,
    InvalidRuleError,
    InvalidTextMatchError,
    KeyCollisionError,
    RecursiveStructureError,
    UnsupportedValueError,
)
from pii_anonymizer._internal.domain.models import (
    AnonymizationRule,
    ComplianceReport,
    TextMatch,
)
from pii_anonymizer._internal.domain.ports import (
    MaskingStrategy,
    SaltProvider,
    SensitivePatternDetector,
)
from pii_anonymizer.api.builder import AnonymizerBuilder

__all__ = [
    "AnonymizerBuilder",
    "AnonymizerError",
    "AnonymizationRule",
    "ComplianceReport",
    "InvalidRuleError",
    "InvalidTextMatchError",
    "KeyCollisionError",
    "MaskingStrategy",
    "PiiAnonymizer",
    "RecursiveStructureError",
    "SaltProvider",
    "SensitivePatternDetector",
    "TextMatch",
    "UnsupportedValueError",
]
