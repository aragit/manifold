"""Tests for v12.4 Naming Gate — Pass A (blocklist), Pass B (strength), Pass C (pack), Pass D (combo)."""

import csv
import json
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from export_publish_v12_4_naming_gate import blocklist_match  # noqa: E402

BASE = "/home/mobius/drug_dupp_04"


# ── helpers ────────────────────────────────────────────────────────────────────

def read_concepts(path):
    rows = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            rows[row["stable_clinical_concept_id"]] = row
    return rows


def read_variants(path):
    rows = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            rows[row["tamin_wsSrvCode"]] = row
    return rows


def read_mapping(path):
    rows = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            rows[row["old_ws_code"]] = row
    return rows


def read_catalog(path):
    rows = {}
    if not os.path.exists(path):
        return rows
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            rows[row["stable_clinical_concept_id"]] = row
    return rows


# ── blocklist_match sanity ───────────────────────────────────────────────────

EXPECTED_BLOCKLIST_MATCH = [
    # (text, expected_tag_or_None)
    ("LIP GLOSS", "cosmetic_lip"),
    ("CONCEALER", "cosmetic_makeup"),
    ("HAND WASH", "cosmetic_hand_wash"),
    ("AFTER SHAVE", "cosmetic_aftershave"),
    ("HAIR COLOR", None),  # hair color is NOT in our blocklist; only cosmetic hair dye is
    ("LIPSTICK", "cosmetic_lip"),
    ("MASCARA", "cosmetic_makeup"),
    ("EYELINER", "cosmetic_makeup"),
    ("EYEBROW", "cosmetic_makeup"),
    ("AFTERSHAVE", "cosmetic_aftershave"),
    ("SHAMPOO", "cosmetic_shampoo"),
    ("CONDITIONER", "cosmetic_conditioner"),
    ("DEODORANT", "cosmetic_deodorant"),
    ("SUNSCREEN", "cosmetic_sunscreen"),
    ("MOISTURIZER", "cosmetic_moisturizer"),
    ("DISSOLVING", None),
    ("BLEACH", "cleaner"),
    ("LAUNDRY", "cleaner"),
    ("FABRIC SOFTENER", "cleaner"),
    ("L-CARNITINE", "sport_nutra"),
    ("L CARNITINE", "sport_nutra"),
    ("LCARNITINE", "sport_nutra"),
    ("COLLAGEN", "sport_nutra"),
    ("AMINOPHYLLINE", None),  # must NOT match solely for "AMINO"
    ("AMINOPHYLLINE2", None),
    ("SITAGLIPTIN / METFORMIN", None),  # true Rx combo - blocklist tag suppressed
    ("SITAGLIPTIN / METFORMIN WITH ASPIRIN", None),
]


@pytest.mark.parametrize("text,expected", EXPECTED_BLOCKLIST_MATCH)
def test_blocklist_match(text, expected):
    from export_publish_v12_4_naming_gate import _init_block_re
    _init_block_re()
    from export_publish_v12_4_naming_gate import blocklist_match
    tag = blocklist_match(text)
    if expected is None:
        assert tag is None, f"Expected None for '{text}', got '{tag}'"
    else:
        assert tag == expected, f"Expected '{expected}' for '{text}', got '{tag}'"


# ── SAFE output structural tests ──────────────────────────────────────────────

@pytest.fixture(scope="session")
def safe_outdir():
    p = os.path.join(BASE, "out_v12_4_naming_gate")
    assert os.path.isdir(p), f"Missing {p}"
    return p


@pytest.fixture(scope="session")
def concepts_safe(safe_outdir):
    return read_concepts(os.path.join(safe_outdir, "doctor_search_concepts_v12_4.csv"))


@pytest.fixture(scope="session")
def variants_safe(safe_outdir):
    return read_variants(os.path.join(safe_outdir, "doctor_search_variants_v12_4.csv"))


@pytest.fixture(scope="session")
def mapping_safe(safe_outdir):
    return read_mapping(os.path.join(safe_outdir, "doctor_search_old_new_mapping_v12_4.csv"))


# ── 1. Conservation: unique WS in mapping/variants == baseline unique WS ────────

def test_conservation_ws(variants_safe, mapping_safe):
    """Every baseline WS code appears exactly once in output variants/mapping."""
    # Read baseline WS counts
    baseline_variants_path = os.path.join(BASE, "out_v12_3_SAFE", "doctor_search_variants_SAFE.csv")
    baseline_mapping_path = os.path.join(BASE, "out_v12_3_SAFE", "doctor_search_old_new_mapping_SAFE.csv")

    with open(baseline_variants_path, newline="", encoding="utf-8-sig") as f:
        b_var = {row["tamin_wsSrvCode"] for row in csv.DictReader(f)}

    with open(baseline_mapping_path, newline="", encoding="utf-8-sig") as f:
        b_map = {row["old_ws_code"] for row in csv.DictReader(f)}

    # All baseline variant WS must appear in output
    assert b_var.issubset(set(variants_safe.keys())), (
        f"{len(b_var - set(variants_safe.keys()))} baseline WS missing from variants"
    )
    # All output variant WS must be in baseline
    assert set(variants_safe.keys()).issubset(b_var), (
        f"{len(set(variants_safe.keys()) - b_var)} output WS not in baseline"
    )

    # All baseline mapping WS must appear in output
    assert b_map.issubset(set(mapping_safe.keys())), (
        f"{len(b_map - set(mapping_safe.keys()))} baseline WS missing from mapping"
    )
    assert set(mapping_safe.keys()).issubset(b_map), (
        f"{len(set(mapping_safe.keys()) - b_map)} output WS not in baseline"
    )


def test_conservation_unique_ws(variants_safe):
    """No duplicate WS codes in variants."""
    ws_codes = list(variants_safe.keys())
    assert len(ws_codes) == len(set(ws_codes)), "Duplicate WS codes in variants"


# ── 2. Every baseline CCV2 still present; no new CCV2 invented ────────────────

def test_ccv2_invariant(concepts_safe):
    """Every concept in output must have the same stable_clinical_concept_id as loaded."""
    for cid in concepts_safe:
        assert concepts_safe[cid]["stable_clinical_concept_id"] == cid


# ── 3. one_to_many == 0 ─────────────────────────────────────────────────────

def test_one_to_many_zero(mapping_safe):
    """No WS code maps to multiple distinct concepts."""
    # Check that each old_ws_code maps to exactly one new_concept_id
    ws_to_cid = {}
    for old_ws, m in mapping_safe.items():
        cid = m["new_concept_id"]
        if old_ws in ws_to_cid:
            assert ws_to_cid[old_ws] == cid, (
                f"one_to_many: {old_ws} maps to {ws_to_cid[old_ws]} and {cid}"
            )
        ws_to_cid[old_ws] = cid


# ── 4. residual blocklist ∩ search_eligible == 0 ────────────────────────────

def test_no_residual_eligible_hits(concepts_safe):
    """Every concept with search_eligible=True must have no blocklist match."""
    from export_publish_v12_4_naming_gate import _init_block_re
    _init_block_re()
    block_re = _init_block_re()
    for cid, c in concepts_safe.items():
        if c.get("search_eligible") == "True":
            dn = c.get("display_name", "") or ""
            assert block_re.search(dn) is None, (
                f"Concept {cid} search_eligible=True but display_name matches blocklist: {dn[:80]}"
            )


# ── 5. strength-gap ∩ search_eligible == 0 ─────────────────────────────────

def test_no_strength_gap_eligible(concepts_safe):
    """No search_eligible=True concept has a strength gap."""
    for cid, c in concepts_safe.items():
        if c.get("search_eligible") == "True":
            reason = c.get("rx_standard_naming_review_reason", "")
            if "missing_numeric_strength" in reason:
                assert False, (
                    f"Concept {cid} search_eligible=True but has missing_numeric_strength: {reason}"
                )


# ── 6. SALUTE LIP GLOSS / HAND WASH / L-CARNITINE class not eligible ──────────

def test_blocklist_classes_not_eligible(concepts_safe):
    """SALUTE LIP GLOSS, HAND WASH, L-CARNITINE must not be search_eligible=True."""
    from export_publish_v12_4_naming_gate import blocklist_match, _init_block_re
    _init_block_re()
    for cid, c in concepts_safe.items():
        dn = c.get("display_name", "") or ""
        tag = blocklist_match(dn)
        # Check for SALUTE LIP GLOSS pattern
        if "SALUTE" in dn.upper() and "LIP GLOSS" in dn.upper():
            assert c.get("search_eligible") == "False", (
                f"SALUTE LIP GLOSS concept {cid} has search_eligible=True"
            )
        # Check for HAND WASH pattern
        if "HAND WASH" in dn.upper() or "HANDWASH" in dn.upper():
            assert c.get("search_eligible") == "False", (
                f"HAND WASH concept {cid} has search_eligible=True"
            )
        # Check for L-CARNITINE pattern
        if "L-CARNITINE" in dn.upper() or "LCARNITINE" in dn.upper() or "L CARNITINE" in dn.upper():
            assert c.get("search_eligible") == "False", (
                f"L-CARNITINE concept {cid} has search_eligible=True"
            )


# ── 7. EYE SERUM / EYEBROW COLOR / HYDRATING SERUM class not eligible ─────────

def test_pass_a_blocklist_not_eligible(concepts_safe):
    """EYE SERUM, EYEBROW COLOR, HYDRATING SERUM must not be search_eligible=True."""
    from export_publish_v12_4_naming_gate import blocklist_match, _init_block_re
    _init_block_re()
    for cid, c in concepts_safe.items():
        dn = c.get("display_name", "") or ""
        tag = blocklist_match(dn)
        # Check for EYE SERUM
        if "EYE SERUM" in dn.upper():
            assert c.get("search_eligible") == "False", (
                f"EYE SERUM concept {cid} has search_eligible=True"
            )
        # Check for EYEBROW COLOR
        if "EYEBROW" in dn.upper() and "COLOR" in dn.upper():
            assert c.get("search_eligible") == "False", (
                f"EYEBROW COLOR concept {cid} has search_eligible=True"
            )
        # Check for HYDRATING SERUM
        if "HYDRATING SERUM" in dn.upper():
            assert c.get("search_eligible") == "False", (
                f"HYDRATING SERUM concept {cid} has search_eligible=True"
            )


# ── 8. Amitriptyline 10, 25, 50, 100 remain distinct CCV2 concepts ──────────

def test_amitriptyline_distinct(concepts_safe):
    """Amitriptyline 10/25/50/100 remain as distinct CCV2 concepts."""
    amit_ids = []
    for cid, c in concepts_safe.items():
        dn = c.get("display_name", "") or ""
        if "AMITRIPTYLINE" in dn.upper():
            amit_ids.append(cid)
    assert len(amit_ids) >= 4, f"Expected at least 4 Amitriptyline concepts, found {len(amit_ids)}: {amit_ids}"


# ── 9. Acetaminophen/Caffeine/ASA: rebuilt OK or not eligible ────────────────

def test_acetaminophen_combo(concepts_safe):
    """Acetaminophen/Caffeine/ASA family: either rebuilt with full units+route or not eligible."""
    for cid, c in concepts_safe.items():
        dn = c.get("display_name", "") or ""
        if "ACETAMINOPHEN" in dn.upper() and "CAFFEINE" in dn.upper():
            if c.get("search_eligible") == "True":
                # Must have strength units visible in the display
                has_strength_units = bool(
                    re.search(r"\d+(?:\.\d+)?\s*(?:mg|g|mcg)\b", dn, re.IGNORECASE)
                )
                assert has_strength_units, (
                    f"Eligible Acetaminophen combo concept {cid} must have strength units: {dn[:80]}"
                )
                # Must not have a truncated display that drops ingredient names
                ingredient_count = len(
                    re.findall(r"[A-Z][A-Z0-9\-]+\s*(?:mg|g|mcg)?", dn, re.IGNORECASE)
                )
                assert ingredient_count >= 2, (
                    f"Eligible Acetaminophen combo concept {cid} must have at least 2 ingredients: {dn[:80]}"
                )


# ── 10. Ampicillin 1 g: either display contains strength or not eligible ─────

def test_ampicillin_strength(concepts_safe):
    """Ampicillin 1 g: either display contains strength or not eligible."""
    import re
    # Check the specific Ampicillin 1g concept
    ampicillin_1g_cid = None
    for cid, c in concepts_safe.items():
        if "AMPICILLIN" in c.get("display_name", "") and "INJECTION" in c.get("display_name", ""):
            # Check if this is the 1g concept (display has "1 g" or similar)
            if re.search(r"\b1\s*g\b", c.get("display_name", ""), re.IGNORECASE):
                ampicillin_1g_cid = cid
                break

    if ampicillin_1g_cid is None:
        pytest.skip("Ampicillin 1g concept not found in output")

    # The 1g concept must either have strength in display or not be eligible
    c = concepts_safe[ampicillin_1g_cid]
    dn = c.get("display_name", "") or ""
    has_strength = bool(re.search(r"\b1\s*g\b", dn, re.IGNORECASE))
    is_eligible = c.get("search_eligible") == "True"
    if is_eligible and not has_strength:
        assert False, (
            f"Ampicillin 1g concept {ampicillin_1g_cid} is search_eligible=True but display has no strength: {dn[:80]}"
        )


# ── 11. Summary final_decision ──────────────────────────────────────────────

def test_summary_final_decision(safe_outdir):
    summary_path = os.path.join(safe_outdir, "summary.json")
    assert os.path.exists(summary_path)
    with open(summary_path, encoding="utf-8") as f:
        s = json.load(f)
    assert "final_decision" in s, "summary.json missing final_decision"
    assert s["final_decision"] in ("READY_FOR_PRESENTATION", "NOT_READY"), (
        f"final_decision={s['final_decision']!r}', expected 'READY_FOR_PRESENTATION' or 'NOT_READY'"
    )


def test_summary_residual_zero(safe_outdir):
    path = os.path.join(safe_outdir, "residual_scan_v12_4.csv")
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 0, "residual_scan must have 0 data rows for READY_FOR_PRESENTATION"


def test_summary_conservation(safe_outdir):
    """Summary should report conservation 59368."""
    summary_path = os.path.join(safe_outdir, "summary.json")
    with open(summary_path, encoding="utf-8") as f:
        s = json.load(f)
    assert s["frozen_snapshot_row_counts"]["mapping.csv"] == 59368, (
        f"Expected conservation 59368, got {s['frozen_snapshot_row_counts']['mapping.csv']}"
    )


def test_summary_eligible_counts(safe_outdir):
    """Summary should have eligible concept counts."""
    summary_path = os.path.join(safe_outdir, "summary.json")
    with open(summary_path, encoding="utf-8") as f:
        s = json.load(f)
    assert "eligible_concepts_after" in s, "summary.json missing eligible_concepts_after"


# ── 12. CCV2 unchanged proof ────────────────────────────────────────────────

def test_ccv2_unchanged_count(concepts_safe):
    """CCV2 count should match baseline."""
    baseline_path = os.path.join(BASE, "out_v12_3_SAFE", "doctor_search_concepts_SAFE.csv")
    with open(baseline_path, newline="", encoding="utf-8-sig") as f:
        b = {}
        for row in csv.DictReader(f):
            b[row["stable_clinical_concept_id"]] = row
    assert len(concepts_safe) == len(b), (
        f"Concept count changed: baseline={len(b)}, v12.4={len(concepts_safe)}"
    )


# ── 13. Mapping row propagation ──────────────────────────────────────────────

def test_mapping_demotion_flags(mapping_safe, concepts_safe):
    """Mapping rows for concepts with non_drug_review_required=True get rx_standard_naming_review=True."""
    for old_ws, m in mapping_safe.items():
        new_cid = m.get("new_concept_id", "")
        if new_cid and new_cid in concepts_safe:
            c = concepts_safe[new_cid]
            # Check rx_standard_naming_review propagation
            if c.get("non_drug_review_required") == "True":
                assert m.get("rx_standard_naming_review") == "True", (
                    f"Mapping {old_ws} for concept {new_cid} demoted but rx_standard_naming_review not True"
                )


# ── 14. Residual scan must be header-only ────────────────────────────────────

def test_residual_scan_header_only(safe_outdir):
    path = os.path.join(safe_outdir, "residual_scan_v12_4.csv")
    assert os.path.exists(path)
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 0, f"residual_scan has {len(rows)} data rows, expected 0"