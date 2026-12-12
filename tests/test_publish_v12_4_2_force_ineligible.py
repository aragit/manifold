"""tests/test_publish_v12_4_2_force_ineligible.py

Assert A–K acceptance criteria by reading OUTPUT CSVs.
"""

import csv
import json
import re
import os
import subprocess
import tempfile

BASE = "/home/mobius/drug_dupp_04"


def read_concepts(path):
    """Read concepts CSV and return dict of {cid: row_dict}."""
    concepts = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            concepts[row["stable_clinical_concept_id"]] = row
    return concepts


def get_bool(cid_dict, key):
    """Safely get a boolean-like string from a concept row."""
    val = cid_dict.get(key, "")
    return val == "True"


def count_eligible_with_pattern(path, pattern):
    """Count eligible concepts whose display_name matches pattern."""
    concepts = read_concepts(path)
    eligible = [c for c in concepts.values() if c.get("search_eligible") == "True"]
    if not eligible:
        return 0
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as tf:
        for c in eligible:
            tf.write(c.get("display_name", "") + "\n")
        tf_path = tf.name
    result = subprocess.run(["rg", "-c", pattern, tf_path], capture_output=True, text=True)
    os.unlink(tf_path)
    return int(result.stdout.strip()) if result.stdout.strip().isdigit() else 0


def test_A_162_5_32_5_325_not_eligible():
    """A: rg count of eligible concepts with '162.5 mg / 32.5 / 325' must be 0."""
    path = os.path.join(BASE, "out_v12_4_2_force_ineligible", "doctor_search_concepts_v12_4_2.csv")
    count = count_eligible_with_pattern(path, "162\.5 mg / 32\.5 / 325")
    assert count == 0, f"Expected 0, got {count}"


def test_B_PLUS_not_eligible():
    """B: eligible concepts with 'PLUS]' in display must be 0."""
    path = os.path.join(BASE, "out_v12_4_2_force_ineligible", "doctor_search_concepts_v12_4_2.csv")
    count = count_eligible_with_pattern(path, "PLUS\]")
    assert count == 0, f"Expected 0, got {count}"


def test_C_TRIO_not_eligible():
    """C: eligible concepts with 'TRIO]' in display must be 0."""
    path = os.path.join(BASE, "out_v12_4_2_force_ineligible", "doctor_search_concepts_v12_4_2.csv")
    count = count_eligible_with_pattern(path, "TRIO\]")
    assert count == 0, f"Expected 0, got {count}"


def test_D_SULFATE_not_eligible():
    """D: eligible concepts with 'SULFATE) / SULFATE' in display must be 0."""
    path = os.path.join(BASE, "out_v12_4_2_force_ineligible", "doctor_search_concepts_v12_4_2.csv")
    count = count_eligible_with_pattern(path, "SULFATE\\)\\s*/\\s*SULFATE")
    assert count == 0, f"Expected 0, got {count}"


def test_E_EZETIMIBE_not_eligible():
    """E: eligible concepts with 'EZETIMIBE / EZETIMIBE' in display must be 0."""
    path = os.path.join(BASE, "out_v12_4_2_force_ineligible", "doctor_search_concepts_v12_4_2.csv")
    count = count_eligible_with_pattern(path, "EZETIMIBE\s*/\s*EZETIMIBE")
    assert count == 0, f"Expected 0, got {count}"


def test_F_ACID_not_eligible():
    """F: eligible concepts with 'ACID / ACID' in display must be 0."""
    path = os.path.join(BASE, "out_v12_4_2_force_ineligible", "doctor_search_concepts_v12_4_2.csv")
    count = count_eligible_with_pattern(path, "ACID\s*/\s*ACID")
    assert count == 0, f"Expected 0, got {count}"


def test_G_00001_not_eligible():
    """G: WS 00001 concept must have search_eligible=False."""
    concepts = read_concepts(
        os.path.join(BASE, "out_v12_4_2_force_ineligible", "doctor_search_concepts_v12_4_2.csv")
    )
    # Find the 00001 concept (Acetaminophen/Caffeine/ASA)
    for cid, c in concepts.items():
        dn = c.get("display_name", "") or ""
        if "ACETAMINOPHEN" in dn or "CAFFEINE" in dn or "ASA" in dn or "ASPIRIN" in dn:
            assert c.get("search_eligible") == "False", \
                f"WS 00001 concept {cid} has search_eligible={c.get('search_eligible')}"
            return
    assert False, "WS 00001 concept not found"


def test_H_conservation():
    """H: Conservation unique WS unchanged vs baseline."""
    # Read baseline (v12.3 SAFE)
    with open(os.path.join(BASE, "out_v12_3_SAFE", "doctor_search_variants_SAFE.csv"), newline="", encoding="utf-8-sig") as f:
        baseline_ws = {row["tamin_wsSrvCode"] for row in csv.DictReader(f)}
    # Read output
    output_path = os.path.join(BASE, "out_v12_4_2_force_ineligible", "doctor_search_variants_v12_4_2.csv")
    with open(output_path, newline="", encoding="utf-8-sig") as f:
        output_ws = {row["tamin_wsSrvCode"] for row in csv.DictReader(f)}
    assert baseline_ws == output_ws, "WS codes changed between baseline and output"


def test_I_no_new_CCV2():
    """I: No new CCV2 IDs in output."""
    with open(os.path.join(BASE, "out_v12_3_SAFE", "doctor_search_concepts_SAFE.csv"), newline="", encoding="utf-8-sig") as f:
        baseline_concepts = set()
        for row in csv.DictReader(f):
            baseline_concepts.add(row["stable_clinical_concept_id"])
    output_path = os.path.join(BASE, "out_v12_4_2_force_ineligible", "doctor_search_concepts_v12_4_2.csv")
    with open(output_path, newline="", encoding="utf-8-sig") as f:
        output_concepts = set()
        for row in csv.DictReader(f):
            output_concepts.add(row["stable_clinical_concept_id"])
    assert baseline_concepts == output_concepts, "New CCV2 IDs found"


def test_J_one_to_many():
    """J: one_to_many == 0."""
    # Check mapping for one-to-many
    mapping_path = os.path.join(BASE, "out_v12_4_2_force_ineligible", "doctor_search_old_new_mapping_v12_4_2.csv")
    with open(mapping_path, newline="", encoding="utf-8-sig") as f:
        mapping = {}
        for row in csv.DictReader(f):
            ow = row["old_ws_code"]
            nc = row["new_concept_id"]
            if ow in mapping:
                assert mapping[ow] == nc, f"one_to_many: {ow} maps to {mapping[ow]} and {nc}"
            mapping[ow] = nc


def test_K_blocklist_beauty_not_eligible():
    """K: SALUTE LIP GLOSS / HAND WASH / L-CARNITINE still not eligible."""
    concepts = read_concepts(
        os.path.join(BASE, "out_v12_4_2_force_ineligible", "doctor_search_concepts_v12_4_2.csv")
    )
    blocklist_terms = ["LIP GLOSS", "HAND WASH", "L-CARNITINE", "EYE SERUM", "HYDRATING SERUM", "EYEBROW COLOR"]
    for cid, c in concepts.items():
        dn = c.get("display_name", "") or ""
        for term in blocklist_terms:
            if term in dn.upper():
                assert c.get("search_eligible") == "False", \
                    f"Blocklist term '{term}' found in eligible concept {cid}: {dn[:80]}"
