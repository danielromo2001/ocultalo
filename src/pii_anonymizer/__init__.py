"""OCULTALO: detección, enmascaramiento y auditoría de PII.

La distribución se llama ``ocultalo``; el paquete de importación se mantiene
como ``pii_anonymizer`` para preservar la API pública de la serie 1.x. La
totalidad del contrato se reexporta desde :mod:`pii_anonymizer.api`. La
implementación interna vive en ``pii_anonymizer._internal`` y no forma parte
del contrato de compatibilidad.
"""

from __future__ import annotations

from pii_anonymizer.api import (
    AnonymizationRule,
    AnonymizerBuilder,
    AnonymizerError,
    ComplianceReport,
    InvalidRuleError,
    InvalidTextMatchError,
    KeyCollisionError,
    MaskingStrategy,
    PiiAnonymizer,
    RecursiveStructureError,
    SaltProvider,
    SensitivePatternDetector,
    TextMatch,
    UnsupportedValueError,
)

__version__ = "1.2.0"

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
