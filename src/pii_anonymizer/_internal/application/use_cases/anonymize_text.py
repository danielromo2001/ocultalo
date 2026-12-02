"""Caso de uso: anonimizar texto plano."""

from __future__ import annotations

from pii_anonymizer._internal.application.ports import RuleRepository
from pii_anonymizer._internal.application.services.text_processing import (
    TextSanitizer,
)


class AnonymizeTextUseCase:
    """Obtiene las reglas y delega la sanitización en un servicio inyectado."""

    def __init__(
        self,
        rule_repository: RuleRepository,
        text_sanitizer: TextSanitizer,
    ) -> None:
        """Inyecta el repositorio y el procesador de texto.

        Args:
            rule_repository: Fuente de las reglas activas.
            text_sanitizer: Servicio que detecta y aplica las estrategias.
        """
        self._rule_repository = rule_repository
        self._text_sanitizer = text_sanitizer

    def execute(self, raw_text: str) -> str:
        """Enmascara las coincidencias PII presentes en ``raw_text``.

        Args:
            raw_text: Texto plano, típicamente una traza de *log*.

        Returns:
            Texto con las coincidencias reemplazadas por su versión
            enmascarada.

        Raises:
            TypeError: Si ``raw_text`` no es una cadena.
        """
        if not isinstance(raw_text, str):
            raise TypeError("raw_text debe ser una cadena.")
        rules = self._rule_repository.get_all()
        return self._text_sanitizer.mask(raw_text, rules)
