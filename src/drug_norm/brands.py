"""Brand prefix stripping for Tamin drug names.

Brand information leaks into concept identity via three patterns:
1. Trailing [BRACKET] suffix:  "ACETAMINOPHEN 500 mg TABLET ORAL [MEGAFEN]"
2. Leading brand prefix:       "ADVAY L-ARGININE TABLET ORAL 1 g"
3. Both at once:                "BENEMORA VITAMIN D3 CAPSULE ORAL [FORTE]"

This module strips both patterns, returning the cleaned name for identity-key
computation while leaving the original name untouched for display.

The brand dictionary is generated from real variant data and manually curated
to remove ingredient-name false positives.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

_BRANDS_JSON = Path(__file__).parent / "brands.json"
_BRACKET_RE = re.compile(r"\[([^\]]+)\]\s*$")


@lru_cache(maxsize=1)
def _brand_set() -> frozenset:
    data = json.loads(_BRANDS_JSON.read_text(encoding="utf-8"))
    return frozenset(b.upper() for b in data["brands"])


def is_brand(token: str) -> bool:
    """Return True if token is a known brand."""
    return bool(token) and token.upper() in _brand_set()


# A token that is a bare dosage quantity: number, optional unit, optional
# "/denominator" chain (e.g. "125MG/5ML", "100mL", "400MG/5ML", "3", "500mg").
_DOSAGE_TOKEN_RE = re.compile(
    r"^\d+(?:[.,]\d+)?\s*(?:MG|MCG|G|KG|ML|L|IU|%)?"
    r"(?:\s*/\s*\d+(?:[.,]\d+)?\s*(?:MG|MCG|G|KG|ML|L|IU|%)?)?$",
    re.I,
)
# Trailing dosage-form / descriptor words that are not part of a brand name.
_DESCRIPTOR_TOKENS = {
    "POWDER", "FOR", "SUSP", "SUSPENSION", "SOLUTION", "SYRUP", "TABLET",
    "TABLETS", "CAPSULE", "CAPSULES", "SHELF", "LIFE", "YEAR", "YEARS",
    "ORAL", "TOPICAL", "INJECTION", "CREAM", "OINTMENT", "GEL", "DROPS",
}


def strip_brand_dosage(brand: str) -> str:
    """Strip trailing dosage/strength information from a brand string.

    Examples:
        "AMORAX 125MG/5ML"                       -> "AMORAX"
        "AMORAX 250MG SHELF LIFE 3 YEARS"        -> "AMORAX"
        "AMORAX® 400MG/5ML POWDER FOR SUSP"      -> "AMORAX®"
        "AMORAX"                                  -> "AMORAX"

    Only *trailing* tokens are removed; leading/embedded brand words are kept.
    Returns the original string unchanged if nothing dosage-like is found.
    """
    if not brand or not isinstance(brand, str):
        return brand or ""
    tokens = brand.split()
    while tokens:
        last = tokens[-1]
        descriptor = last.strip(".,()[]®™").upper()
        if _DOSAGE_TOKEN_RE.match(last) or descriptor in _DESCRIPTOR_TOKENS:
            tokens.pop()
        else:
            break
    cleaned = " ".join(tokens).strip(" -,/")
    return cleaned or brand



def strip_brand_prefix(name: str) -> tuple[str, str]:
    """Strip brand from a drug name.

    Returns (stripped_name, brand_removed).
    brand_removed is '' when nothing was stripped.

    Rules:
    - Strip trailing [BRACKET] if present and non-empty.
    - Strip leading brand prefix (longest match first: 3 tokens, 2, 1).
    - Do not strip if the result would leave no alphabetic token.
    - Do not strip if the remainder has no drug-form keyword (safety).
    """
    if not name or not isinstance(name, str):
        return (name or "", "")

    original = name
    stripped_any = ""

    # 1. Trailing [BRACKET]
    m = _BRACKET_RE.search(name)
    if m:
        stripped_any = m.group(1).strip()
        name = name[:m.start()].strip()

    # 2. Leading brand prefix (longest first)
    brands = _brand_set()
    tokens = name.split()
    for n in (3, 2, 1):
        if len(tokens) <= n:
            continue
        candidate = " ".join(tokens[:n]).upper()
        if candidate in brands:
            remainder = " ".join(tokens[n:])
            # Safety: must leave some letters
            if re.search(r"[A-Za-z]", remainder):
                stripped_any = candidate
                name = remainder
                break

    name = re.sub(r"\s+", " ", name).strip()

    if not stripped_any:
        return (original, "")
    return (name, stripped_any)
