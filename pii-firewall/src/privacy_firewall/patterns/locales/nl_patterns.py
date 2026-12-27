"""Dutch locale patterns."""

import re
from ..catalog import EntityPattern
from ... import entity_types as ET


NL_BSN = EntityPattern(
    entity_type=ET.NATIONAL_ID,
    locale="NL",
    pattern=re.compile(r"\b\d{9}\b|\b\d{4}[.\s]\d{2}[.\s]\d{3}\b"),
    confidence=0.8,
    context_words=("bsn", "burgerservicenummer", "sofinummer"),
    description="Dutch BSN (Burgerservicenummer - 9 digits, optionally grouped 4-2-3)",
)

NL_PHONE = EntityPattern(
    entity_type=ET.PHONE_NUMBER,
    locale="NL",
    pattern=re.compile(
        r"(?<![\w+])(?:(?:\+|00)31[\s-]?(?:\(0\)[\s-]?)?|0)[1-9](?:[\s-]?\d){8}(?!\d)"
    ),
    confidence=0.9,
    context_words=("telefoon", "mobiel", "bel"),
    description="Dutch phone numbers (national or +31)",
)

NL_POSTAL_CODE = EntityPattern(
    entity_type=ET.POSTAL_CODE,
    locale="NL",
    # SA, SD and SS are never issued.
    pattern=re.compile(r"\b[1-9]\d{3}\s?(?!SA|SD|SS)[A-Z]{2}\b"),
    confidence=0.8,
    context_words=("postcode", "adres"),
    description="Dutch postal code (1234 AB)",
)

NL_IBAN = EntityPattern(
    entity_type=ET.IBAN,
    locale="NL",
    pattern=re.compile(r"\bNL\d{2}\s?[A-Z]{4}(?:\s?\d){10}\b"),
    confidence=0.95,
    context_words=("iban", "rekening", "bank"),
    description="Dutch IBAN (NL + 16 characters)",
)


NL_PATTERNS = [
    NL_BSN,
    NL_PHONE,
    NL_POSTAL_CODE,
    NL_IBAN,
]
