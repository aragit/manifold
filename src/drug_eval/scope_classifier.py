"""Deterministic keyword-based clinical category classifier.

NO ML, NO sklearn, NO external imports except `re` from stdlib.

Public API:
    def classify(name: str) -> str
    def classify_batch(names: list[str]) -> list[str]
"""

from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# Layer 1 — VACCINE (first match wins)
# ---------------------------------------------------------------------------

_VACCINE_KEYWORDS = frozenset({
    "VACCINE", "TOXOID", "ANTITOXIN", "IMMUNOGLOBULIN", "ANTISERUM", "BCG",
})


def _is_vaccine(name: str) -> bool:
    """Layer 1: check vaccine priority."""
    upper = name.upper()
    if any(kw in upper for kw in _VACCINE_KEYWORDS):
        return True
    return False


# ---------------------------------------------------------------------------
# Layer 2 — RADIOPHARM
# ---------------------------------------------------------------------------

_RADIO_ISOTOPE_RE = re.compile(
    r"\b(18F|99M?TC|68GA|177LU|90Y|131I|153SM|223RA|225AC|111IN|123I|201TL)\b",
    re.IGNORECASE,
)

_RADIO_MISC = frozenset({"DOTATATE", "PSMA", "EDTMP", "HYNIC"})


def _is_radiopharm(name: str) -> bool:
    """Layer 2: check radiopharm priority."""
    upper = name.upper()
    if _RADIO_ISOTOPE_RE.search(upper):
        return True
    if any(kw in upper for kw in _RADIO_MISC):
        return True
    if "MCI" in upper:
        return True
    return False


# ---------------------------------------------------------------------------
# Layer 3 — CLEANING
# ---------------------------------------------------------------------------

_CLEANING_KEYWORDS = frozenset({
    "DISHWASH", "DETERGENT", "BLEACH", "FABRIC SOFTENER", "OVEN CLEANER",
    "GLASS CLEANER", "SURFACE CLEANER", "CARPET SHAMPOO", "LAUNDRY",
    "MULTI PURPOSE CLEANER", "MULTIPLE PURPOSE CLEANER", "RINSE AID",
    "STAIN REMOVER", "WASHING MACHINE POWDER", "HAND DISHWASHING",
    "HAND WASHING POWDER", "ENZYME WASHING", "DISHWASHER", "WASHING",
})


def _is_cleaning(name: str) -> bool:
    """Layer 3: check cleaning priority."""
    upper = name.upper()
    return any(kw in upper for kw in _CLEANING_KEYWORDS)


# ---------------------------------------------------------------------------
# Layer 4 — FOOD
# ---------------------------------------------------------------------------

_FOOD_KEYWORDS = frozenset({
    "PKU EXPRESS", "COMPOSITE-8", "COMPOSITE 8", "SIMILAC", "INFANT FORMULA",
    "TOTAL COMFORT", "KINDER HAPPY", "KINDER",
})


def _is_food(name: str) -> bool:
    """Layer 4: check food priority."""
    upper = name.upper()
    return any(kw in upper for kw in _FOOD_KEYWORDS)


# ---------------------------------------------------------------------------
# Layer 5 — COSMETIC (with drug fallback)
# ---------------------------------------------------------------------------

_COSMETIC_STRONG = frozenset({
    "LIP GLOSS", "LIP BALM", "LIP TINT", "CONCEALER", "MAKEUP", "PRIMER",
    "EYE CONTOUR", "EYE SERUM", "HAIR SERUM", "HAIR MASK", "HAIR CONDITIONER",
    "SHAMPOO", "TOOTHPASTE", "TOOTH PASTE", "AFTERSHAVE", "AFTER SHAVE",
    "EYEBROW", "FOUNDATION", "COMPACT POWDER", "HAIR COLOR", "BLEACHING",
    "HANDWASH", "HAND WASH", "BODY LOTION", "BODY LOTHION", "ANTI ACNE",
    "ANTI FRECKLE", "ANTI CRACK",
})

_DRUG_INGREDIENT_WHITELIST = frozenset({
    "ADAPALENE", "TRETINOIN", "HYDROQUINONE", "KETOCONAZOLE", "CLINDAMYCIN",
    "ERYTHROMYCIN", "BENZOYL PEROXIDE", "SALICYLIC ACID", "UREA", "CLOBETASOL",
    "MOMETASONE", "BETAMETHASONE", "HYDROCORTISONE", "TRIAMCINOLONE",
    "TACROLIMUS", "PIMECROLIMUS", "CALCIPOTRIOL", "METRONIDAZOLE", "AZELAIC ACID",
    "FLUOCINOLONE", "FLUTICASONE", "DAPSONE", "FINASTERIDE", "DUTASTERIDE",
    "ISOTRETINOIN",
})

_STRENGTH_RE = re.compile(
    r"\d+(?:\.\d+)?\s*(mg|g|mcg|µg|ug|IU|%)",
    re.IGNORECASE,
)


def _is_cosmetic_with_fallback(name: str) -> bool:
    """Layer 5: check cosmetic priority with drug override."""
    upper = name.upper()

    # Check for strong cosmetic keyword
    has_cosmetic_kw = any(kw in upper for kw in _COSMETIC_STRONG)

    if not has_cosmetic_kw:
        return False

    # Check for strength pattern
    has_strength = _STRENGTH_RE.search(upper) is not None

    # Check for drug ingredient whitelist override
    has_drug_ingredient = any(
        ing in upper for ing in _DRUG_INGREDIENT_WHITELIST
    )

    # If has strength AND drug ingredient, fall through to drug (Layer 8)
    if has_strength and has_drug_ingredient:
        return False

    return True


# ---------------------------------------------------------------------------
# Layer 6 — DEVICE
# ---------------------------------------------------------------------------

_DEVICE_KEYWORDS = frozenset({
    "SYRINGE", "PREFILLED SYRINGE", "PEN INJECTOR", "CATHETER", "TEST STRIP",
    "GLUCOMETER", "NEEDLE", "STOMA", "OSTOMY", "STOMA BAG", "URINE BAG",
})


def _is_device(name: str) -> bool:
    """Layer 6: check device priority."""
    upper = name.upper()
    return any(kw in upper for kw in _DEVICE_KEYWORDS)


# ---------------------------------------------------------------------------
# Layer 7 — SUPPLEMENT
# ---------------------------------------------------------------------------

_SUPPLEMENT_KEYWORDS = frozenset({
    "WHEY", "COLLAGEN", "L-CARNITINE", "L-ARGININE", "L-ARGENIN",
    "5-HTP", "5-HYDROXYTRYPTOPHAN", "CARNOSINE", "CO-ENZYME Q10",
    "COENZYME Q10", "LUTEIN", "INOSITOL", "MELATONIN", "BIOTIN",
    "MULTIVITAMIN", "MULTI-VITAMIN", "PRENATAL", "OMEGA", "GLUCOMANNAN",
    "KERATINPLUS", "LIPOIRON", "NUTRITION", "FERRO-SHEL", "BENFOTIAMINE",
    "CREATINE", "MAGNESIUM GLYCINATE", "MEGNESIUM GLYCINATE",
    "VITAMIN A", "VITAMIN B1", "VITAMIN B2", "VITAMIN B3", "VITAMIN B6",
    "VITAMIN B12", "VITAMIN C", "VITAMIN D", "VITAMIN D3", "VITAMIN E",
    "VITAMIN K", "CALCIUM", "ZINC", "IRON", "SELENIUM", "MAGNESIUM",
    "CALCIFORTE", "FELIP", "OSTICAP", "BIOTIN", "D3FORTE", "BONFEROL",
})


def _is_supplement(name: str) -> bool:
    """Layer 7: check supplement priority."""
    upper = name.upper()
    return any(kw in upper for kw in _SUPPLEMENT_KEYWORDS)


# ---------------------------------------------------------------------------
# Layer 8 — DRUG (fall-through with recognized form)
# ---------------------------------------------------------------------------

_DRUG_FORMS = frozenset({
    "TABLET", "CAPSULE", "SOFTGEL", "SOLUTION", "SUSPENSION", "SYRUP",
    "INJECTION", "POWDER", "GRANULE", "SUPPOSITORY", "SPRAY", "DROPS",
    "ELIXIR", "PATCH", "INHALER", "AEROSOL", "EMULSION", "GEL", "CREAM",
    "OINTMENT", "LOTION", "PESSARY", "EFFERVESCENT",
})


def _is_drug(name: str) -> bool:
    """Layer 8: check drug form priority (fall-through)."""
    upper = name.upper()
    return any(form in upper for form in _DRUG_FORMS)


# ---------------------------------------------------------------------------
# Layer 9 — UNKNOWN (fallback)
# ---------------------------------------------------------------------------

def _is_unknown(name: str) -> bool:
    """Layer 9: fallback to unknown (only if nothing else matched)."""
    return True


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def classify(name: str) -> str:
    """Return the clinical category for a concept display name.

    Returns one of: "drug", "vaccine", "radiopharm", "supplement",
    "cosmetic", "cleaning", "food", "device", "unknown"

    Priority order (first match wins):
      1. vaccine       (Layer 1)
      2. radiopharm    (Layer 2)
      3. food          (Layer 4)
      4. cosmetic      (Layer 5, with drug fallback)
      5. cleaning      (Layer 3)
      6. device        (Layer 6)
      7. supplement    (Layer 7)
      8. drug          (Layer 8, fall-through with recognized form)
      9. unknown       (Layer 9, fallback)
    """
    if _is_vaccine(name):
        return "vaccine"
    if _is_radiopharm(name):
        return "radiopharm"
    if _is_cosmetic_with_fallback(name):
        return "cosmetic"
    if _is_food(name):
        return "food"
    if _is_cleaning(name):
        return "cleaning"
    if _is_device(name):
        return "device"
    if _is_supplement(name):
        return "supplement"
    if _is_drug(name):
        return "drug"
    return "unknown"


def classify_batch(names: list[str]) -> list[str]:
    """Return categories for a list of concept display names."""
    return [classify(name) for name in names]