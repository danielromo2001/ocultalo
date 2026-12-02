"""Pruebas del reporte de cumplimiento y su ausencia de datos sensibles."""

from __future__ import annotations

import copy
import dataclasses
import json

import pytest

from pii_anonymizer.api import (
    AnonymizationRule,
    AnonymizerBuilder,
    ComplianceReport,
    InvalidTextMatchError,
    TextMatch,
)
from tests.doubles import FixedSaltProviderStub, SpyMaskingStrategy


def _build_anonymizer():
    return (
        AnonymizerBuilder()
        .with_default_rules()
        .with_salt_provider(FixedSaltProviderStub())
        .build()
    )


def test_report_counts_fields_categories_and_rules() -> None:
    anonymizer = _build_anonymizer()
    payload = {
        "email": "ana@example.com",
        "password": "super-secreto",
        "nested": {
            "card_number": "4111 1111 1111 1111",
            "note": "contactar a luis@test.co",
        },
        "age": 30,
        "missing": None,
        "tags": ["uno", "dos"],
    }

    report = anonymizer.audit_compliance(payload)

    assert report.total_fields_scanned == 8
    assert report.anonymized_fields_count == 4
    assert report.detected_categories == {
        "EMAIL": 2,
        "password": 1,
        "CREDIT_CARD": 1,
    }
    assert report.applied_rule_ids == ("email", "password", "credit_card")


def test_report_never_contains_original_pii_values() -> None:
    anonymizer = _build_anonymizer()
    sensitive_values = [
        "ana@example.com",
        "luis@test.co",
        "super-secreto",
        "4111 1111 1111 1111",
    ]
    payload = {
        "email": sensitive_values[0],
        "password": sensitive_values[2],
        "nested": {
            "card_number": sensitive_values[3],
            "note": f"escribir a {sensitive_values[1]}",
        },
    }

    report = anonymizer.audit_compliance(payload)
    serialized = repr(report) + json.dumps(
        dataclasses.asdict(report),
        ensure_ascii=False,
        default=str,
    )

    for value in sensitive_values:
        assert value not in serialized


def test_report_counts_each_detection_but_one_field() -> None:
    anonymizer = _build_anonymizer()
    payload = {"log": "a@x.com b@y.com"}

    report = anonymizer.audit_compliance(payload)

    assert report.total_fields_scanned == 1
    assert report.anonymized_fields_count == 1
    assert report.detected_categories == {"EMAIL": 2}
    assert report.applied_rule_ids == ("email",)


def test_empty_payload_produces_zeroed_report() -> None:
    anonymizer = _build_anonymizer()

    report = anonymizer.audit_compliance({})

    assert report.total_fields_scanned == 0
    assert report.anonymized_fields_count == 0
    assert report.detected_categories == {}
    assert report.applied_rule_ids == ()


def test_audit_does_not_mutate_payload() -> None:
    anonymizer = _build_anonymizer()
    payload = {"email": "ana@example.com", "nested": {"token": "abc"}}

    anonymizer.audit_compliance(payload)

    assert payload == {"email": "ana@example.com", "nested": {"token": "abc"}}


def test_document_id_numeric_is_anonymized() -> None:
    anonymizer = _build_anonymizer()

    report = anonymizer.audit_compliance({"document_id": 1029384756})

    assert report.total_fields_scanned == 1
    assert report.anonymized_fields_count == 1
    assert report.applied_rule_ids == ("document_id",)
    assert report.detected_categories == {"document_id": 1}


def test_report_categories_are_immutable() -> None:
    anonymizer = _build_anonymizer()
    report = anonymizer.audit_compliance({"password": "secreto"})

    with pytest.raises(TypeError):
        report.detected_categories["HACK"] = 99


def test_invalid_text_match_is_rejected_at_construction() -> None:
    with pytest.raises(InvalidTextMatchError):
        TextMatch("EMAIL", -1, 2, "x")
    with pytest.raises(InvalidTextMatchError):
        TextMatch("EMAIL", 2, 2, "x")
    with pytest.raises(InvalidTextMatchError):
        TextMatch("", 0, 1, "x")
    with pytest.raises(InvalidTextMatchError):
        TextMatch("EMAIL", True, 2, "x")
    with pytest.raises(InvalidTextMatchError):
        TextMatch("EMAIL", 0, True, "x")
    with pytest.raises(InvalidTextMatchError):
        TextMatch("EMAIL", 0, 1, "")


def test_report_validates_counts_and_category_metadata() -> None:
    with pytest.raises(ValueError):
        ComplianceReport(-1, 0)
    with pytest.raises(ValueError):
        ComplianceReport(1, 2)
    with pytest.raises(ValueError):
        ComplianceReport(True, 0)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        ComplianceReport(1, 1, detected_categories=[])  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        ComplianceReport(1, 1, detected_categories={"": 1})
    with pytest.raises(ValueError):
        ComplianceReport(1, 1, detected_categories={"EMAIL": -1})
    with pytest.raises(ValueError):
        ComplianceReport(1, 1, detected_categories={"EMAIL": True})  # type: ignore[dict-item]


def test_report_copy_and_deepcopy_return_same_immutable_mapping() -> None:
    report = ComplianceReport(1, 1, detected_categories={"EMAIL": 1})

    assert report.detected_categories.copy() is report.detected_categories
    assert copy.copy(report.detected_categories) is report.detected_categories
    assert copy.deepcopy(report.detected_categories) is report.detected_categories


def test_report_categories_block_augmented_assignment() -> None:
    report = ComplianceReport(1, 1, detected_categories={"EMAIL": 1})
    categories = report.detected_categories

    with pytest.raises(TypeError):
        categories |= {"HACK": 99}

    assert report.detected_categories == {"EMAIL": 1}


def test_audit_does_not_invoke_masking_strategies() -> None:
    spy = SpyMaskingStrategy()
    anonymizer = (
        AnonymizerBuilder()
        .add_rule(
            AnonymizationRule(
                "password",
                spy,
                field_names=("password",),
            )
        )
        .build()
    )

    report = anonymizer.audit_compliance({"password": "dato-sensible"})

    assert spy.calls == []
    assert report.total_fields_scanned == 1
    assert report.anonymized_fields_count == 1
    assert report.detected_categories == {"password": 1}


def test_audit_handles_nested_sensitive_containers_without_masking() -> None:
    spy = SpyMaskingStrategy()
    anonymizer = (
        AnonymizerBuilder()
        .add_rule(
            AnonymizationRule(
                "token",
                spy,
                field_names=("token",),
            )
        )
        .build()
    )

    report = anonymizer.audit_compliance({"token": ["uno", "dos"]})

    assert spy.calls == []
    assert report.total_fields_scanned == 2
    assert report.anonymized_fields_count == 2
    assert report.detected_categories == {"token": 2}


def test_audit_preserves_none_and_bool_in_sensitive_fields() -> None:
    anonymizer = _build_anonymizer()

    report = anonymizer.audit_compliance({"password": None, "token": True})

    assert report.total_fields_scanned == 2
    assert report.anonymized_fields_count == 0
    assert report.detected_categories == {}


def test_audit_rejects_unsupported_sensitive_values() -> None:
    anonymizer = _build_anonymizer()

    with pytest.raises(TypeError):
        anonymizer.audit_compliance({"password": object()})


def test_audit_uses_detector_for_sensitive_text_field() -> None:
    anonymizer = _build_anonymizer()

    report = anonymizer.audit_compliance({"email": "ana@example.com"})

    assert report.total_fields_scanned == 1
    assert report.anonymized_fields_count == 1
    assert report.detected_categories == {"EMAIL": 1}
    assert report.applied_rule_ids == ("email",)
