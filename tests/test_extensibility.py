"""Prueba de extensibilidad usando exclusivamente ``pii_anonymizer.api``.

Simula a un equipo auditor que agrega una estrategia y un detector propios
sin conocer ni modificar la implementación interna.
"""

from __future__ import annotations

import re

import pytest

from pii_anonymizer.api import (
    AnonymizationRule,
    AnonymizerBuilder,
    InvalidTextMatchError,
    MaskingStrategy,
    SaltProvider,
    SensitivePatternDetector,
    TextMatch,
)


class RedactionTagStrategy(MaskingStrategy):
    """Estrategia de extensión que reemplaza todo por una etiqueta fija."""

    def __init__(self, tag: str = "[REDACTED]") -> None:
        self._tag = tag

    def mask(self, raw_value: str) -> str:
        """Ignora el valor original y retorna la etiqueta."""
        return self._tag


class ColombianCedulaDetector(SensitivePatternDetector):
    """Detector de cédulas colombianas de 6 a 10 dígitos."""

    _PATTERN = re.compile(r"(?<!\d)\d{6,10}(?!\d)")

    @property
    def category(self) -> str:
        """Categoría propia de la extensión."""
        return "CO_CEDULA"

    def detect(self, text: str) -> list[TextMatch]:
        """Retorna las cédulas encontradas."""
        return [
            TextMatch(
                category=self.category,
                start=match.start(),
                end=match.end(),
                matched_text=match.group(0),
            )
            for match in self._PATTERN.finditer(text)
        ]


class ConstantSaltProvider(SaltProvider):
    """Proveedor de *salt* de extensión con valor constante."""

    def get_salt(self) -> str:
        """Retorna un valor fijo."""
        return "auditor-salt"


class FixedWindowDetector(SensitivePatternDetector):
    """Detector de prueba que reporta una ventana fija."""

    def __init__(self, category: str, start: int, end: int) -> None:
        self._category = category
        self._start = start
        self._end = end

    @property
    def category(self) -> str:
        """Categoría configurada."""
        return self._category

    def detect(self, text: str) -> list[TextMatch]:
        """Retorna la ventana si el texto es suficientemente largo."""
        if len(text) < self._end:
            return []
        return [
            TextMatch(
                category=self._category,
                start=self._start,
                end=self._end,
                matched_text=text[self._start : self._end],
            )
        ]


class BrokenBoundsDetector(SensitivePatternDetector):
    """Detector defensivo que reporta índices fuera del texto."""

    @property
    def category(self) -> str:
        """Categoría de la extensión defectuosa."""
        return "BROKEN"

    def detect(self, text: str) -> list[TextMatch]:
        """Retorna una coincidencia fuera del texto a propósito."""
        return [TextMatch("BROKEN", 0, 100, "yy")]


class MultiWindowDetector(SensitivePatternDetector):
    """Detector de prueba que reporta varias ventanas fijas."""

    def __init__(self, category: str, windows: tuple[tuple[int, int], ...]) -> None:
        self._category = category
        self._windows = windows

    @property
    def category(self) -> str:
        """Categoría configurada."""
        return self._category

    def detect(self, text: str) -> list[TextMatch]:
        """Retorna las ventanas que caben en el texto."""
        return [
            TextMatch(
                self._category,
                start,
                end,
                text[start:end],
            )
            for start, end in self._windows
            if end <= len(text)
        ]


class NonMatchDetector(SensitivePatternDetector):
    """Detector que viola el contrato y no devuelve ``TextMatch``."""

    @property
    def category(self) -> str:
        """Categoría de la extensión defectuosa."""
        return "INVALID"

    def detect(self, text: str) -> list[TextMatch]:
        """Retorna un objeto que no cumple el contrato."""
        return [object()]  # type: ignore[list-item]


def test_custom_strategy_and_detector_are_registered_through_public_api() -> None:
    anonymizer = (
        AnonymizerBuilder()
        .with_default_rules()
        .add_rule(
            AnonymizationRule(
                rule_id="co_cedula",
                strategy=RedactionTagStrategy(),
                field_names=("cedula", "documento"),
                detector=ColombianCedulaDetector(),
            )
        )
        .build()
    )

    text_result = anonymizer.anonymize_text("cliente con cédula 1029384756")
    map_result = anonymizer.anonymize_map(
        {"cedula": "1029384756", "nota": "documento 1029384756"}
    )

    assert "1029384756" not in text_result
    assert "[REDACTED]" in text_result
    assert map_result["cedula"] == "[REDACTED]"
    assert "1029384756" not in map_result["nota"]
    assert "[REDACTED]" in map_result["nota"]


def test_custom_strategy_can_replace_builtin_email_detection() -> None:
    anonymizer = (
        AnonymizerBuilder()
        .add_rule(
            AnonymizationRule(
                rule_id="email_redacted",
                strategy=RedactionTagStrategy("[EMAIL_REDACTED]"),
                detector=AnonymizerBuilder.email_detector(),
            )
        )
        .build()
    )

    assert anonymizer.anonymize_text("ana@example.com") == "[EMAIL_REDACTED]"


def test_custom_hash_strategy_uses_injected_salt_provider() -> None:
    strategy = AnonymizerBuilder.hash_mask_strategy(ConstantSaltProvider(), 10)
    anonymizer = AnonymizerBuilder().add_rule(
        AnonymizationRule(
            rule_id="secret",
            strategy=strategy,
            field_names=("secret",),
        )
    ).build()

    first = anonymizer.anonymize_map({"secret": "valor"})["secret"]
    second = anonymizer.anonymize_map({"secret": "valor"})["secret"]

    assert first == second
    assert first.startswith("hash:")
    assert len(first) == len("hash:") + 10


def test_registering_extension_after_build_affects_both_entry_points() -> None:
    anonymizer = AnonymizerBuilder().with_default_rules().build()
    anonymizer.register_rule(
        AnonymizationRule(
            rule_id="co_cedula",
            strategy=RedactionTagStrategy(),
            field_names=("cedula",),
            detector=ColombianCedulaDetector(),
        )
    )

    assert anonymizer.anonymize_map({"cedula": "1029384756"}) == {
        "cedula": "[REDACTED]"
    }
    assert (
        anonymizer.anonymize_text("cc 1029384756") == "cc [REDACTED]"
    )


def test_same_rule_overlap_uses_the_representative_strategy() -> None:
    anonymizer = (
        AnonymizerBuilder()
        .add_rule(
            AnonymizationRule(
                "multi",
                RedactionTagStrategy("[A]"),
                detector=MultiWindowDetector("MULTI", ((0, 2), (1, 4))),
            )
        )
        .build()
    )

    assert anonymizer.anonymize_text("abcd") == "[A]"


def test_touching_matches_are_merged_into_a_covering_region() -> None:
    anonymizer = (
        AnonymizerBuilder()
        .add_rule(
            AnonymizationRule(
                "multi",
                RedactionTagStrategy("[A]"),
                detector=MultiWindowDetector("MULTI", ((0, 2), (2, 4))),
            )
        )
        .build()
    )

    assert anonymizer.anonymize_text("abcd") == "[A]"


def test_overlapping_matches_from_different_rules_are_fully_masked() -> None:
    anonymizer = (
        AnonymizerBuilder()
        .add_rule(
            AnonymizationRule(
                "first",
                RedactionTagStrategy("[A]"),
                detector=FixedWindowDetector("FIRST", 0, 2),
            )
        )
        .add_rule(
            AnonymizationRule(
                "second",
                RedactionTagStrategy("[B]"),
                detector=FixedWindowDetector("SECOND", 1, 3),
            )
        )
        .build()
    )

    result = anonymizer.anonymize_text("abc")

    assert result == "***"
    assert "[A]" not in result
    assert "[B]" not in result


def test_partial_overlap_does_not_leave_the_second_match_visible() -> None:
    anonymizer = (
        AnonymizerBuilder()
        .add_rule(
            AnonymizationRule(
                "first",
                RedactionTagStrategy("[A]"),
                detector=FixedWindowDetector("FIRST", 0, 2),
            )
        )
        .add_rule(
            AnonymizationRule(
                "second",
                RedactionTagStrategy("[B]"),
                detector=FixedWindowDetector("SECOND", 1, 4),
            )
        )
        .build()
    )

    result = anonymizer.anonymize_text("abcd")

    assert result == "****"
    assert "cd" not in result


def test_cross_category_overlap_masks_every_category() -> None:
    anonymizer = AnonymizerBuilder().with_default_rules().build()
    text = "a@4111111111111111.com"

    result = anonymizer.anonymize_text(text)

    assert result == "*" * len(text)
    assert "4111111111111111" not in result
    report = anonymizer.audit_compliance({"note": text})
    assert report.detected_categories == {"EMAIL": 1, "CREDIT_CARD": 1}
    assert report.applied_rule_ids == ("email", "credit_card")


def test_out_of_bounds_matches_from_third_party_detector_fail_closed() -> None:
    anonymizer = (
        AnonymizerBuilder()
        .add_rule(
            AnonymizationRule(
                "broken",
                RedactionTagStrategy(),
                detector=BrokenBoundsDetector(),
            )
        )
        .build()
    )

    with pytest.raises(InvalidTextMatchError):
        anonymizer.anonymize_text("abc")


def test_non_text_match_detector_output_fails_closed() -> None:
    anonymizer = (
        AnonymizerBuilder()
        .add_rule(
            AnonymizationRule(
                "invalid",
                RedactionTagStrategy(),
                detector=NonMatchDetector(),
            )
        )
        .build()
    )

    with pytest.raises(InvalidTextMatchError):
        anonymizer.anonymize_text("abc")


def test_many_detectors_do_not_exhaust_recursion() -> None:
    builder = AnonymizerBuilder()
    for index in range(1200):
        builder.add_rule(
            AnonymizationRule(
                f"rule-{index}",
                RedactionTagStrategy(),
                detector=FixedWindowDetector(f"CATEGORY-{index}", 0, 3),
            )
        )

    anonymizer = builder.build()

    assert anonymizer.anonymize_text("abc") == "***"
