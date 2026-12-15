"""Phase 6 — pack-size in concept names and dosage in brand names (regression)."""

from __future__ import annotations

from drug_norm.parser import parse_name
from drug_norm.brands import strip_brand_dosage


# ── Pack size removed from display name, preserved in pack_key ────────────────

PACK_CASES = [
    # (raw name, expected name_no_pack, expected pack_key, expected strength)
    (
        "AMOXICILLIN 125 mg/5mL 100 mL POWDER, FOR SUSPENSION ORAL",
        "AMOXICILLIN 125 mg/5mL POWDER, FOR SUSPENSION ORAL",
        "100mL",
        "125mg/5mL",
    ),
    (
        "AMOXICILLIN 125 mg/5mL 30 mL POWDER, FOR SUSPENSION ORAL",
        "AMOXICILLIN 125 mg/5mL POWDER, FOR SUSPENSION ORAL",
        "30mL",
        "125mg/5mL",
    ),
    (
        "AMOXICILLIN 200 mg/5 mL 70 mL POWDER, FOR SUSPENSION ORAL",
        "AMOXICILLIN 200 mg/5 mL POWDER, FOR SUSPENSION ORAL",
        "70mL",
        "200mg/5mL",
    ),
    # Gram-unit strength must NOT be treated/removed as pack.
    ("L-ARGININE TABLET ORAL 1 g", "L-ARGININE TABLET ORAL 1 g", "", "1g"),
    ("L-ARGININE TABLET ORAL 5 g", "L-ARGININE TABLET ORAL 5 g", "", "5g"),
    # Plain strength, no pack.
    ("ACETAMINOPHEN 500 mg TABLET ORAL", "ACETAMINOPHEN 500 mg TABLET ORAL", "", "500mg"),
    # Combo strength, no pack.
    (
        "BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/12.5 mg TABLET ORAL",
        "BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/12.5 mg TABLET ORAL",
        "",
        "5mg/12.5mg",
    ),
]


def test_pack_removed_from_name():
    for raw, expected_name, expected_pack, expected_strength in PACK_CASES:
        parsed = parse_name(raw)
        assert parsed["name_no_pack"] == expected_name, (
            f"name_no_pack({raw!r}) = {parsed['name_no_pack']!r}, expected {expected_name!r}"
        )
        assert parsed["pack_key"] == expected_pack, (
            f"pack_key({raw!r}) = {parsed['pack_key']!r}, expected {expected_pack!r}"
        )
        assert parsed["strength_key"] == expected_strength, (
            f"strength_key({raw!r}) = {parsed['strength_key']!r}, expected {expected_strength!r}"
        )


def test_pack_does_not_leak_into_name():
    # Explicit acceptance check from the task.
    parsed = parse_name("AMOXICILLIN 125 mg/5mL 100 mL POWDER, FOR SUSPENSION ORAL")
    assert "100 mL" not in parsed["name_no_pack"]
    assert parsed["pack_key"] == "100mL"


# ── Dosage stripped from brand ────────────────────────────────────────────────

BRAND_CASES = [
    ("AMORAX 125MG/5ML", "AMORAX"),
    ("AMORAX 250MG SHELF LIFE 3 YEARS", "AMORAX"),
    ("AMORAX® 400MG/5ML POWDER FOR SUSP", "AMORAX®"),
    ("AMORAX", "AMORAX"),
    ("MAX AVENUE", "MAX AVENUE"),
    ("ADVAY+", "ADVAY+"),
    ("", ""),
]


def test_strip_brand_dosage():
    for raw, expected in BRAND_CASES:
        assert strip_brand_dosage(raw) == expected, (
            f"strip_brand_dosage({raw!r}) = {strip_brand_dosage(raw)!r}, expected {expected!r}"
        )


def test_brand_acceptance_check():
    # Explicit acceptance check from the task.
    assert strip_brand_dosage("AMORAX 125MG/5ML") == "AMORAX"
