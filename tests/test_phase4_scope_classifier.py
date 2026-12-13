"""Phase 4 scope classifier — table-driven unit tests for classify() and classify_batch()."""

from __future__ import annotations

from drug_eval.scope_classifier import classify, classify_batch


# ── Vaccine (2) ──────────────────────────────────────────────────────────────

def test_vaccine_dt():
    """Diphtheria/tetanus adsorbed vaccine."""
    assert classify(
        "DIPHTHERIA TOXOID / TETANUS TOXOID ADSORBED VACCINE (DT)"
    ) == "vaccine"


def test_abhayrab_vaccine():
    """Abhayrab vaccine injection."""
    assert classify(
        "ABHAYRAB VACCINE INJECTION, POWDER, FOR SUSPENSION PARENTERAL"
    ) == "vaccine"


# ── Radiopharm (2) ───────────────────────────────────────────────────────────

def test_sodium_iodide_radiopharm():
    """Sodium iodide I-131 capsule oral."""
    assert classify(
        "SODIUM IODIDE (SUP131/SUPI) 25 mCi CAPSULE ORAL"
    ) == "radiopharm"


def test_technetium_hynic_psma():
    """Technetium-99m HYNIC-PSMA injection."""
    assert classify(
        "TECHNETIUM (99MTC) HYNIC-PSMA 11 20 ug INJECTION"
    ) == "radiopharm"


# ── Cleaning (2) ────────────────────────────────────────────────────────────

def test_eco_dishwasher_gel():
    """Eco dishwasher gel topical."""
    assert classify("4 ECO DISHWASHER GEL TOPICAL 1 L") == "cleaning"


def test_abc_washing_liquid():
    """ABC++ washing liquid topical."""
    assert classify("ABC++ WASHING LIQUID ... TOPICAL 1 L") == "cleaning"


# ── Food (2) ────────────────────────────────────────────────────────────────

def test_pku_express():
    """PKU Express food."""
    assert classify("MILK PKU EXPRESS 15 SACHET 25 G") == "food"


def test_similac_total_comfort():
    """Abbott Similac Total Comfort food."""
    assert classify(
        "ABBOTT SIMILAC TOTAL COMFORT 1 POWDER ORAL 360 g"
    ) == "food"


# ── Cosmetic (3) ────────────────────────────────────────────────────────────

def test_genobiotic_caffeine_eye_serum():
    """Genobiotic caffeine eye serum cosmetic."""
    assert classify(
        "GENOBIOTIC CAFFEINE EYE SERUM 5% SOLUTION TOPICAL"
    ) == "cosmetic"


def test_salute_lip_gloss():
    """Salute lip gloss cosmetic."""
    assert classify("SALUTE LIP GLOSS SOLUTION TOPICAL 4 mL") == "cosmetic"


def test_mansoo_hand_washing():
    """Mansoo hand washing cosmetic."""
    assert classify(
        "MANSHOO HAND WASHING LIQUID SOLUTION TOPICAL 500 mL"
    ) == "cosmetic"


# ── Cosmetic-to-drug override (1) ────────────────────────────────────────────

def test_adapaleen_0_1_percent_cream():
    """Adapalene 0.1% cream — drug override (active ingredient + strength)."""
    assert classify("ADAPALENE 0.1% 30 g CREAM TOPICAL") == "drug"


# ── Supplement (3) ──────────────────────────────────────────────────────────

def test_5_htp_supplement():
    """5-HTP supplement."""
    assert classify("MAX AVENUE 5-HTP 100mg CAPSULE ORAL") == "supplement"


def test_l_arginine_supplement():
    """L-arginine supplement."""
    assert classify("L-ARGININE TABLET ORAL 1 g") == "supplement"


def test_vital_vitamin_b3():
    """Vital Vitamin B3 supplement."""
    assert classify("EURHO VITAL VITAMIN B3 250mg TABLET ORAL") == "supplement"


# ── Device (2) ──────────────────────────────────────────────────────────────

def test_prefilled_syringe():
    """Prefilled syringe device."""
    assert classify("PREFILLED SYRINGE 2% 3 mL") == "device"


def test_glucometer_strip():
    """Glucometer test strip device."""
    assert classify("GLUCOMETER TEST STRIP") == "device"


# ── Drug (5) ────────────────────────────────────────────────────────────────

def test_acetaminophen_drug():
    """Acetaminophen drug."""
    assert classify("ACETAMINOPHEN 500 mg TABLET ORAL") == "drug"


def test_abiraterone_drug():
    """Abiraterone acetate drug."""
    assert classify("ABIRATERONE ACETATE 250 mg TABLET ORAL") == "drug"


def test_rivastigmine_drug():
    """Rivastigmine drug."""
    assert classify(
        "RIVASTIGMINE (AS HYDROGEN TARTRATE) 3 mg CAPSULE ORAL"
    ) == "drug"


def test_pirfenidone_drug():
    """Pirfenidone drug."""
    assert classify("PIRFENIDONE 200 mg TABLET ORAL") == "drug"


def test_teriparatide_drug():
    """Teriparatide drug."""
    assert classify(
        "TERIPARATIDE 250 mcg/1mL INJECTION PARENTERAL"
    ) == "drug"


# ── Unknown (2) ─────────────────────────────────────────────────────────────

def test_some_random_item():
    """Some random item with no form — unknown."""
    assert classify("SOME RANDOM ITEM WITH NO FORM") == "unknown"


# ── classify_batch ───────────────────────────────────────────────────────────

def test_classify_batch():
    """classify_batch matches classify row-by-row."""
    names = [
        "ACETAMINOPHEN 500 mg TABLET ORAL",
        "SALUTE LIP GLOSS SOLUTION TOPICAL 4 mL",
        "TECHNETIUM (99MTC) HYNIC-PSMA 11 20 ug INJECTION",
    ]
    expected = ["drug", "cosmetic", "radiopharm"]
    result = classify_batch(names)
    assert result == expected


def test_classify_batch_empty():
    """classify_batch with empty list returns empty list."""
    assert classify_batch([]) == []
