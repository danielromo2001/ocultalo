"""Caso de uso: auditar el cumplimiento de anonimización de una estructura."""

from __future__ import annotations

from typing import Any

from pii_anonymizer._internal.application.ports import (
    ComplianceAuditor,
    RuleRepository,
)
from pii_anonymizer._internal.domain.models import ComplianceReport


class AuditComplianceUseCase:
    """Recorre la estructura y retorna únicamente el reporte agregado.

    La auditoría usa un puerto específico que no aplica estrategias; por eso
    nunca entrega valores crudos a ``MaskingStrategy.mask``.
    """

    def __init__(
        self,
        rule_repository: RuleRepository,
        auditor: ComplianceAuditor,
    ) -> None:
        """Inyecta el repositorio de reglas y el auditor de estructuras.

        Args:
            rule_repository: Fuente de las reglas activas.
            auditor: Adaptador que recorre y contabiliza los datos.
        """
        self._rule_repository = rule_repository
        self._auditor = auditor

    def execute(self, data: dict[str, Any]) -> ComplianceReport:
        """Analiza ``data`` sin mutarlo y retorna el reporte de cumplimiento.

        Args:
            data: Diccionario de entrada a auditar.

        Returns:
            Reporte con conteos y reglas aplicadas, sin valores PII.
        """
        rules = self._rule_repository.get_all()
        return self._auditor.audit(data, rules)
