"""Pruebas de anonimización de estructuras anidadas."""

from __future__ import annotations

import copy
from decimal import Decimal
from uuid import UUID

import pytest

from pii_anonymizer.api import (
    AnonymizerBuilder,
    KeyCollisionError,
    RecursiveStructureError,
    UnsupportedValueError,
)
from tests.doubles import FixedSaltProviderStub


def _build_anonymizer():
    return (
        AnonymizerBuilder()
        .with_default_rules()
        .with_salt_provider(FixedSaltProviderStub())
        .build()
    )


def test_anonymizes_simple_dictionary_without_mutating_input() -> None:
    anonymizer = _build_anonymizer()
    payload = {
        "email": "ana@example.com",
        "password": "super-secreto",
        "age": 30,
    }
    original = copy.deepcopy(payload)

    result = anonymizer.anonymize_map(payload)

    assert payload == original
    assert result is not payload
    assert result["email"] != payload["email"]
    assert "@example.com" in result["email"]
    assert result["password"].startswith("hash:")
    assert result["age"] == 30


def test_anonymizes_three_levels_and_list_of_dictionaries() -> None:
    anonymizer = _build_anonymizer()
    payload = {
        "customer": {
            "profile": {
                "email": "deep@example.com",
                "password": "clave-123",
                "document_id": "1098765432",
            },
            "cards": [
                {"card_number": "4111 1111 1111 1111", "alias": "principal"},
                {"card_number": "5500-0000-0000-0004", "alias": "respaldo"},
            ],
        },
        "status": "ACTIVE",
    }
    snapshot = copy.deepcopy(payload)

    result = anonymizer.anonymize_map(payload)

    assert payload == snapshot
    assert result["customer"] is not payload["customer"]
    profile = result["customer"]["profile"]
    assert profile["email"] != "deep@example.com"
    assert profile["password"].startswith("hash:")
    assert profile["document_id"].startswith("hash:")
    assert [item["card_number"] for item in result["customer"]["cards"]] != [
        "4111 1111 1111 1111",
        "5500-0000-0000-0004",
    ]
    assert [item["alias"] for item in result["customer"]["cards"]] == [
        "principal",
        "respaldo",
    ]
    assert result["status"] == "ACTIVE"


def test_field_name_matching_is_case_insensitive() -> None:
    anonymizer = _build_anonymizer()
    payload = {
        "EMAIL": "UPPER@example.com",
        "Password": "ClaveSegura",
        "Access_Token": "token-value",
    }

    result = anonymizer.anonymize_map(payload)

    assert result["EMAIL"] != payload["EMAIL"]
    assert result["Password"].startswith("hash:")
    assert result["Access_Token"].startswith("hash:")


def test_preserves_none_and_primitive_types() -> None:
    anonymizer = _build_anonymizer()
    payload = {
        "none_value": None,
        "integer": 42,
        "float": 3.5,
        "boolean": True,
        "scalars": [1, 2, None, False, "texto sin pii"],
    }

    result = anonymizer.anonymize_map(payload)

    assert result == payload
    assert result is not payload
    assert result["scalars"] is not payload["scalars"]


def test_detects_pii_inside_free_text_values() -> None:
    anonymizer = _build_anonymizer()
    payload = {
        "notes": "Escribir a soporte@example.com o llamar; tarjeta 4111 1111 1111 1111",
    }

    result = anonymizer.anonymize_map(payload)

    assert "soporte@example.com" not in result["notes"]
    assert "4111 1111 1111 1111" not in result["notes"]
    assert "@example.com" in result["notes"]


def test_empty_dictionary_returns_new_empty_dictionary() -> None:
    anonymizer = _build_anonymizer()
    payload: dict[str, object] = {}

    result = anonymizer.anonymize_map(payload)

    assert result == {}
    assert result is not payload


def test_rejects_non_dictionary_input() -> None:
    anonymizer = _build_anonymizer()

    with pytest.raises(TypeError):
        anonymizer.anonymize_map(["no", "es", "dict"])  # type: ignore[arg-type]


def test_nested_dictionaries_and_lists_are_new_objects() -> None:
    anonymizer = _build_anonymizer()
    payload = {"a": {"b": [{"email": "n@example.com"}]}}

    result = anonymizer.anonymize_map(payload)

    assert result["a"] is not payload["a"]
    assert result["a"]["b"] is not payload["a"]["b"]
    assert result["a"]["b"][0] is not payload["a"]["b"][0]


def test_none_and_bool_in_sensitive_fields_are_preserved() -> None:
    anonymizer = _build_anonymizer()
    payload = {
        "password": None,
        "token": True,
    }

    result = anonymizer.anonymize_map(payload)

    assert result["password"] is None
    assert result["token"] is True


def test_sensitive_containers_are_sanitized_recursively() -> None:
    anonymizer = _build_anonymizer()
    payload = {
        "password": {"value": "super-secreto"},
        "token": ["abc", "def"],
        "email": ("a@b.com",),
        "credit_card": {"number": "4111 1111 1111 1111"},
    }

    result = anonymizer.anonymize_map(payload)

    assert result["password"]["value"].startswith("hash:")
    assert all(value.startswith("hash:") for value in result["token"])
    assert result["email"] != ("a@b.com",)
    assert "4111 1111 1111 1111" not in result["credit_card"]["number"]


def test_tuple_and_set_containers_are_recursed_and_preserve_type() -> None:
    anonymizer = _build_anonymizer()
    payload = {
        "tuple_values": ("ana@example.com", "sin pii"),
        "set_values": {"luis@example.com"},
        "numbers": {1, 2},
    }

    result = anonymizer.anonymize_map(payload)

    assert isinstance(result["tuple_values"], tuple)
    assert "ana@example.com" not in result["tuple_values"]
    assert isinstance(result["set_values"], set)
    assert "luis@example.com" not in result["set_values"]
    assert result["numbers"] == {1, 2}


def test_non_textual_dictionary_keys_are_preserved() -> None:
    anonymizer = _build_anonymizer()
    payload = {1: "valor", None: "otro"}

    result = anonymizer.anonymize_map(payload)

    assert result == payload
    assert result is not payload


def test_sensitive_decimal_and_uuid_are_masked() -> None:
    anonymizer = _build_anonymizer()
    payload = {
        "password": Decimal("123456"),
        "token": UUID("12345678-1234-5678-1234-567812345678"),
    }

    result = anonymizer.anonymize_map(payload)

    assert result["password"].startswith("hash:")
    assert result["token"].startswith("hash:")


def test_multiple_emails_in_one_field_are_all_masked() -> None:
    anonymizer = _build_anonymizer()
    payload = {"email": "a@x.com, b@y.com"}

    result = anonymizer.anonymize_map(payload)

    assert "a@x.com" not in result["email"]
    assert "b@y.com" not in result["email"]
    assert result["email"].count("@") == 2


def test_pii_in_dictionary_keys_is_sanitized() -> None:
    anonymizer = _build_anonymizer()
    payload = {"ana@example.com": "valor", "safe": "sin pii"}

    result = anonymizer.anonymize_map(payload)

    assert "ana@example.com" not in result
    assert any(key.endswith("@example.com") for key in result)
    assert result["safe"] == "sin pii"


def test_key_collision_after_sanitization_fails_closed() -> None:
    anonymizer = _build_anonymizer()
    payload = {"a@x.com": "uno", "*@x.com": "dos"}

    with pytest.raises(KeyCollisionError):
        anonymizer.anonymize_map(payload)


def test_unsupported_object_in_sensitive_field_fails_closed() -> None:
    anonymizer = _build_anonymizer()

    with pytest.raises(UnsupportedValueError):
        anonymizer.anonymize_map({"password": object()})


def test_cyclic_structure_is_rejected() -> None:
    anonymizer = _build_anonymizer()
    payload: dict[str, object] = {}
    payload["self"] = payload

    with pytest.raises(RecursiveStructureError):
        anonymizer.anonymize_map(payload)


def test_excessive_depth_is_rejected() -> None:
    anonymizer = _build_anonymizer()
    payload: dict[str, object] = {"value": "final"}
    for _ in range(105):
        payload = {"nested": payload}

    with pytest.raises(RecursiveStructureError):
        anonymizer.anonymize_map(payload)
