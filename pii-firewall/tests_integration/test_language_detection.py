"""Automatic language detection: it used to report English for every text."""
from __future__ import annotations

import pytest

from privacy_firewall import create_firewall

pytest.importorskip("langdetect")

CTX = {"tenant_id": "t", "case_id": "c", "thread_id": "th", "actor_id": "a"}


@pytest.mark.parametrize(
    "text, language",
    [
        ("Hola, me llamo Ana y vivo en Madrid con mi familia", "es"),
        ("Bonjour, je voudrais modifier mon adresse de facturation", "fr"),
        ("Guten Tag, ich möchte meine Adresse bitte ändern", "de"),
        ("Goedemiddag, ik wil graag mijn adres laten wijzigen", "nl"),
        ("Good morning, I would like to change my billing address", "en"),
    ],
)
def test_language_is_detected(text, language):
    result = create_firewall().anonymize(text=text, context=CTX)
    assert result.trace.language == language


def test_detected_language_selects_its_patterns():
    result = create_firewall().anonymize(
        text="Goedemiddag, mijn burgerservicenummer is 123456782 en ik woon op 1012 AB",
        context=CTX,
    )
    assert "[NATIONAL_ID_001]" in result.sanitized_text
    assert "1012 AB" not in result.sanitized_text


@pytest.mark.parametrize("text", ["Tel (212) 555-0147", "SSN 123-45-6789", "MRN 12345678"])
def test_wrong_guess_on_a_short_text_keeps_default_patterns(text):
    value = text.split(" ", 1)[1]
    assert value not in create_firewall().anonymize(text=text, context=CTX).sanitized_text


def test_missing_model_of_a_detected_language_falls_back(monkeypatch):
    pytest.importorskip("presidio_analyzer")
    from privacy_firewall.language import LanguageRouter

    original = LanguageRouter.is_model_installed
    monkeypatch.setattr(
        LanguageRouter, "is_model_installed", lambda self, lang: lang == "en" and original(self, lang)
    )
    firewall = create_firewall(detector_backend="presidio", transformer_model_ids=[])
    with pytest.warns(UserWarning, match="es_core_news_sm"):
        result = firewall.anonymize(
            text="Hola, soy paciente de la clínica y mi correo es ana@example.com", context=CTX
        )
    assert result.trace.language == "es"
    assert "ana@example.com" not in result.sanitized_text
