#!/usr/bin/env python3
"""
Glinch v12.4.2 Force Ineligible Gate — fix broken combos still eligible.

Reads v12.4.1 force_gate outputs and forces search_eligible=False on EVERY
concept whose display_name matches broken patterns OR appears in residual_scan.
Propagates to all variants + mapping rows. Rebuilds CONCEPT_CATALOG.

Output: out_v12_4_2_force_ineligible/
DO NOT modify: out_v12_4_1_force_gate/ or earlier directories.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

BASE = "/home/mobius/drug_dupp_04"

from drug_eval.policy import is_search_visible, should_show_naming_warning  # noqa: E402
from drug_eval.scope_classifier import classify as _classify_scope


NON_DRUG_REASON_KEYWORDS = frozenset({
    "cosmetic", "supplement", "cleaning", "food", "device",
})


def is_valid_concept_display(dn: str) -> bool:
    """Structural grammar check used by the force gate."""
    if not dn:
        return False
    if dn.count("(") != dn.count(")"):
        return False
    # repeated token across slash
    if re.search(r"\b([A-Z]{3,})\s*/\s*\1\b", dn, re.I):
        return False
    # closing-paren loops
    if re.search(r"\)\s*/\s*[A-Z]*\)", dn):
        return False
    # truncated unit after slash
    if re.search(r"\d+(?:\.\d+)?\s*mg\s*/\s*\d+(?:\.\d+)?\s*/\s*\d+(?:\.\d+)?", dn, re.I):
        return False
    return True


def has_resolvable_variant(variants_for_concept: list) -> bool:
    for v in variants_for_concept:
        srv = (v.get("srvBimSw") or "").strip()
        if srv in {"", "0", "0.0", "1", "1.0", "2", "2.0", "nan"}:
            return True
    return False


def compute_naming_ok(display_name: str) -> bool:
    if not is_valid_concept_display(display_name):
        return False
    form_keywords = {
        "TABLET", "CAPSULE", "INJECTION", "SYRUP", "CREAM", "OINTMENT",
        "INHALER", "SUSPENSION", "SOLUTION", "EYE DROPS", "EAR DROPS",
        "TOPICAL", "RECTAL", "ORAL",
    }
    has_form = any(form in display_name.upper() for form in form_keywords)
    if has_form:
        has_strength = bool(
            re.search(r"\d+(?:\.\d+)?\s*mg", display_name, re.IGNORECASE)
            or re.search(r"\b\d+\s*g\b", display_name, re.IGNORECASE)
            or re.search(r"\b\d+\.\d+\s*g\b", display_name, re.IGNORECASE)
        )
        if not has_strength:
            return False
    return True


# ── Strong broken-pattern gate ──────────────────────────────────────────────
BROKEN_PATTERNS = [
    # Truncated unit after slash
    r'\d+(?:\.\d+)?\s*mg\s*/\s*\d+(?:\.\d+)?\s*/\s*\d+(?:\.\d+)?',
    # Garbage tails
    r'PLUS\]', r'TRIO\]',
    # Explicit known bad
    r'162\.5 mg / 32\.5 / 325',
    # General repeated-token rule (catches almost all remaining D1 cases)
    r'\b([A-Z]{3,})\s*/\s*\1\b',
    # Closing-paren loops
    r'\)\s*/\s*[A-Z]*\)',
    # Specific salts / fragments that still leak
    r'SULFATE\)\s*/\s*SULFATE',
    r'BESILATE\)\s*/\s*BESILATE',
    r'FUMARATE\s*/\s*FUMARATE',
    r'HYDROCHLORIDE\s*/\s*HYDROCHLORIDE',
    r'ACID\s*/\s*ACID',
    r'EZETIMIBE\s*/\s*EZETIMIBE',
    r'TEGAFUR\s*/\s*GIMERACIL\s*/\s*TEGAFUR',
    r'PROPANEDIOL\)\s*/\s*PROPANEDIOL',
    r'PHOSPHATE\s*/\s*GUAIFENESIN\s*/\s*PHOSPHATE',
    r'DEXTROMETHORPHAN\s*/\s*GUAIFENESIN\s*/\s*DEXTROMETHORPHAN',
    r'CEFTAZIDIME\s*/\s*CEFTAZIDIME',
    r'ACETAMINOPHEN\s+500\s*mg\s*/\s*ACETAMINOPHEN',
    r'ACETAMINOPHEN\s+325\s*mg\s*/\s*ACETAMINOPHEN',
]


def is_broken_display(dn: str) -> bool:
    """Return True if the display name is structurally broken."""
    if not dn:
        return False
    if dn.count("(") != dn.count(")"):
        return True
    for pattern in BROKEN_PATTERNS:
        if re.search(pattern, dn, re.IGNORECASE):
            return True
    return False


def main():
    ap = argparse.ArgumentParser(description="v12.4.2 Force Ineligible")
    ap.add_argument("--baseline", default=os.path.join(BASE, "out_v12_4_1_force_gate"))
    ap.add_argument("--out", default=os.path.join(BASE, "out_v12_4_2_force_ineligible"))
    args = ap.parse_args()

    indir = args.baseline
    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)

    print(f"Reading from: {indir}")
    print(f"Writing to:   {out_dir}")

    # ── Load baseline ──────────────────────────────────────────────────────
    concepts = {}
    with open(os.path.join(indir, "doctor_search_concepts_v12_4_1.csv"), newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            concepts[row["stable_clinical_concept_id"]] = row

    variants = {}
    with open(os.path.join(indir, "doctor_search_variants_v12_4_1.csv"), newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            variants[row["tamin_wsSrvCode"]] = row

    mapping = {}
    with open(os.path.join(indir, "doctor_search_old_new_mapping_v12_4_1.csv"), newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            mapping[row["old_ws_code"]] = row

    originals_by_cid = defaultdict(list)
    for ws, v in variants.items():
        cid = v.get("stable_clinical_concept_id", "")
        orig = v.get("original_product_name", "") or ""
        if cid and orig:
            originals_by_cid[cid].append(orig)

    print(f"Loaded {len(concepts)} concepts, {len(variants)} variants, {len(mapping)} mapping rows")

    # ── Force broken displays ──────────────────────────────────────────────
    print("\n--- Force Ineligible: Broken Display Detection ---")
    forced = 0
    already_false = 0

    for cid, c in concepts.items():
        if c.get("search_eligible") != "True":
            already_false += 1
            continue

        dn = c.get("display_name", "") or ""
        if is_broken_display(dn):
            c["search_eligible"] = "False"
            c["rx_standard_naming_review"] = "True"
            reason = c.get("rx_standard_naming_review_reason", "") or ""
            if "force_broken_combo_display" not in reason:
                c["rx_standard_naming_review_reason"] = (reason + ";force_broken_combo_display").lstrip(";")
            forced += 1
            print(f"  FORCED ineligible: {cid}: {dn[:80]}")
        else:
            # Optional Ampicillin recovery
            if dn == "AMPICILLIN INJECTION PARENTERAL":
                any_1g = any(re.search(r'\b1\s*g\b', o, re.IGNORECASE)
                             for o in originals_by_cid.get(cid, []))
                if any_1g:
                    c["display_name"] = "AMPICILLIN 1 g INJECTION PARENTERAL"
                    c["rx_standard_naming_review"] = "False"
                    c["rx_standard_naming_review_reason"] = ""

    print(f"  Forced ineligible (broken): {forced}")
    print(f"  Already ineligible: {already_false}")

    # ── Force residuals ────────────────────────────────────────────────────
    residual_path = os.path.join(BASE, "out_v12_2_publish", "residual_scan_v12_2.csv")
    residual_cids = set()
    if os.path.isfile(residual_path):
        with open(residual_path, newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                cid = (row.get("stable_clinical_concept_id") or "").strip()
                if cid:
                    residual_cids.add(cid)

    residual_forced = 0
    for cid in residual_cids:
        if cid not in concepts:
            continue
        c = concepts[cid]
        if c.get("search_eligible") == "True":
            c["search_eligible"] = "False"
            c["rx_standard_naming_review"] = "True"
            reason = c.get("rx_standard_naming_review_reason", "") or ""
            if "force_residual" not in reason:
                c["rx_standard_naming_review_reason"] = (reason + ";force_residual").lstrip(";")
            residual_forced += 1

    print(f"  Forced residual ineligible: {residual_forced}")

    # ── Compute Phase-3/4 columns ──────────────────────────────────────────
    for cid, c in concepts.items():
        dn = c.get("display_name", "") or ""
        c["clinical_category"] = _classify_scope(dn)
        c["drug_template_match"] = "True" if c["clinical_category"] in {"drug", "vaccine", "radiopharm"} else "False"
        c["naming_ok"] = "True" if compute_naming_ok(dn) else "False"
        variants_for_cid = [v for v in variants.values() if v.get("stable_clinical_concept_id") == cid]
        c["has_resolvable_variant"] = "True" if has_resolvable_variant(variants_for_cid) else "False"

    # ── Propagate ──────────────────────────────────────────────────────────
    print("\n--- Propagate to variants ---")
    for ws, v in variants.items():
        cid = v.get("stable_clinical_concept_id", "")
        if cid and cid in concepts:
            c = concepts[cid]
            v["search_eligible"] = c.get("search_eligible", "False")
            v["rx_standard_naming_review"] = c.get("rx_standard_naming_review", "False")
            v["rx_standard_naming_review_reason"] = c.get("rx_standard_naming_review_reason", "")
            v["non_drug_review_required"] = c.get("non_drug_review_required", "False")
            v["non_drug_review_required_reason"] = c.get("non_drug_review_required_reason", "")

    print("\n--- Propagate to mapping ---")
    for old_ws, m in mapping.items():
        new_cid = m.get("new_concept_id", "")
        if new_cid and new_cid in concepts:
            c = concepts[new_cid]
            m["search_eligible"] = c.get("search_eligible", "False")
            m["rx_standard_naming_review"] = c.get("rx_standard_naming_review", "False")
            m["rx_standard_naming_review_reason"] = c.get("rx_standard_naming_review_reason", "")
            m["non_drug_review_required"] = c.get("non_drug_review_required", "False")
            m["non_drug_review_required_reason"] = c.get("non_drug_review_required_reason", "")

    # ── Rebuild CONCEPT_CATALOG ────────────────────────────────────────────
    print("\n--- Rebuild CONCEPT_CATALOG ---")
    catalog_rows = []
    for cid in sorted(concepts.keys()):
        c = concepts[cid]
        cids = [ws for ws, v in variants.items() if v.get("stable_clinical_concept_id") == cid]
        brands = {variants[ws].get("brand", "") for ws in cids if ws in variants}
        pack_sizes = {variants[ws].get("pack_size", "") or "" for ws in cids if ws in variants}
        example_origs = []
        for ws in cids[:3]:
            if ws in variants:
                orig = variants[ws].get("original_product_name", "") or ""
                if orig:
                    example_origs.append(orig)

        catalog_rows.append({
            "concept_display_name": c.get("display_name", ""),
            "stable_clinical_concept_id": cid,
            "search_eligible": c.get("search_eligible", "False"),
            "n_tamin_codes": len(cids),
            "tamin_wsSrvCodes": ";".join(sorted(cids)),
            "n_brands": len(brands),
            "brands": ";".join(sorted(brands)) if brands else "",
            "n_pack_sizes": len(pack_sizes),
            "pack_sizes": ";".join(sorted(pack_sizes)) if pack_sizes else "",
            "coverage_statuses": ";".join(
                sorted({v.get("coverage_status", "") or "" for v in variants.values()
                        if v.get("stable_clinical_concept_id") == cid})),
            "example_original_names": ";".join(example_origs),
            "naming_quality": c.get("naming_quality", ""),
            "rx_standard_naming_review": c.get("rx_standard_naming_review", "False"),
            "rx_standard_naming_review_reason": c.get("rx_standard_naming_review_reason", ""),
            "non_drug_review_required": c.get("non_drug_review_required", "False"),
            "non_drug_review_required_reason": c.get("non_drug_review_required_reason", ""),
        })

    # ── Write outputs ──────────────────────────────────────────────────────
    concept_fieldnames = [
        "stable_clinical_concept_id", "display_name", "display_name_source",
        "naming_quality", "n_variants", "search_eligible",
        "clinical_category", "drug_template_match", "naming_ok", "has_resolvable_variant",
        "rx_standard_naming_review", "rx_standard_naming_review_reason",
        "non_drug_review_required", "non_drug_review_required_reason",
    ]
    with open(os.path.join(out_dir, "doctor_search_concepts_v12_4_2.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=concept_fieldnames, extrasaction="ignore")
        w.writeheader()
        for cid in sorted(concepts.keys()):
            w.writerow(concepts[cid])

    variant_fieldnames = [
        "tamin_wsSrvCode", "stable_clinical_concept_id", "display_name",
        "original_product_name", "brand", "pack_size", "coverage_status",
        "srvBimSw", "cov_note", "primary_coverage", "source_bucket_v10",
        "promotion_reason",
        "search_eligible", "rx_standard_naming_review", "rx_standard_naming_review_reason",
        "non_drug_review_required", "non_drug_review_required_reason",
    ]
    with open(os.path.join(out_dir, "doctor_search_variants_v12_4_2.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=variant_fieldnames, extrasaction="ignore")
        w.writeheader()
        for ws in sorted(variants.keys()):
            w.writerow(variants[ws])

    mapping_fieldnames = [
        "old_ws_code", "old_product_name", "new_concept_id", "new_display_name",
        "relationship_type", "concept_ws_count", "coverage_status",
        "publish_gate_pass", "publish_gate_reason",
        "rx_standard_naming_review", "rx_standard_naming_review_reason",
        "non_drug_review_required", "non_drug_review_required_reason",
    ]
    with open(os.path.join(out_dir, "doctor_search_old_new_mapping_v12_4_2.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=mapping_fieldnames, extrasaction="ignore")
        w.writeheader()
        for ws in sorted(mapping.keys()):
            w.writerow(mapping[ws])

    with open(os.path.join(out_dir, "doctor_search_CONCEPT_CATALOG_v12_4_2.csv"), "w", newline="", encoding="utf-8") as f:
        cat_fieldnames = [
            "concept_display_name", "stable_clinical_concept_id", "search_eligible",
            "n_tamin_codes", "tamin_wsSrvCodes", "n_brands", "brands",
            "n_pack_sizes", "pack_sizes", "coverage_statuses",
            "n_original_names", "example_original_names",
            "naming_quality", "rx_standard_naming_review",
            "rx_standard_naming_review_reason", "non_drug_review_required",
            "non_drug_review_required_reason",
        ]
        w = csv.DictWriter(f, fieldnames=cat_fieldnames, extrasaction="ignore")
        w.writeheader()
        for row in catalog_rows:
            w.writerow(row)

    # Audit
    audit_rows = []
    for cid in sorted(concepts.keys()):
        c = concepts[cid]
        reason = "eligible"
        if c.get("search_eligible") == "False":
            r = c.get("rx_standard_naming_review_reason", "")
            if "force_broken_combo_display" in r:
                reason = "force_broken_combo_display"
            elif "force_residual" in r:
                reason = "force_residual"
            elif "missing_numeric_strength" in r:
                reason = "missing_numeric_strength"
            else:
                reason = "other"
        audit_rows.append({
            "ccv2": cid,
            "old_display": c.get("display_name", "") or "",
            "new_eligible": c.get("search_eligible", "False"),
            "reason": reason,
            "example_ws": "",
        })
    with open(os.path.join(out_dir, "force_ineligible_audit_v12_4_2.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ccv2", "old_display", "new_eligible", "reason", "example_ws"], extrasaction="ignore")
        w.writeheader()
        for row in audit_rows:
            w.writerow(row)

    # ── Invariant checks (soft on eligible count) ──────────────────────────
    new_se_true = sum(1 for c in concepts.values() if c.get("search_eligible") == "True")
    print(f"\nPost-force eligible count: {new_se_true}")

    invariant_fail = False
    for cid in concepts:
        c = concepts[cid]
        expected_dtm = c.get("clinical_category") in {"drug", "vaccine", "radiopharm"}
        actual_dtm = c.get("drug_template_match") == "True"
        if expected_dtm != actual_dtm:
            print(
                f"INVARIANT FAIL: concept {cid} drug_template_match={c.get('drug_template_match')} "
                f"clinical_category={c.get('clinical_category')} expected={expected_dtm}",
                file=sys.stderr,
            )
            invariant_fail = True

    if invariant_fail:
        sys.exit(1)

    # ── Acceptance counts (pure Python) ────────────────────────────────────
    def count_eligible_pattern(pattern: str) -> int:
        count = 0
        for c in concepts.values():
            if c.get("search_eligible") == "True" and re.search(pattern, c.get("display_name", "") or "", re.I):
                count += 1
        return count

    count_a = count_eligible_pattern(r"162\.5 mg / 32\.5 / 325")
    count_b = count_eligible_pattern(r"PLUS\]")
    count_c = count_eligible_pattern(r"TRIO\]")
    count_d = count_eligible_pattern(r"SULFATE\)\s*/\s*SULFATE")
    count_e = count_eligible_pattern(r"EZETIMIBE\s*/\s*EZETIMIBE")
    count_f = count_eligible_pattern(r"ACID\s*/\s*ACID")
    count_repeated = count_eligible_pattern(r"\b([A-Z]{3,})\s*/\s*\1\b")

    # G: 00001 / Acetaminophen+Caffeine+ASA must be ineligible
    ws00001_eligible = False
    for cid, c in concepts.items():
        dn = c.get("display_name", "") or ""
        if any(x in dn.upper() for x in ("ACETAMINOPHEN", "CAFFEINE", "ASA", "ASPIRIN")) and "162.5" in dn:
            if c.get("search_eligible") == "True":
                ws00001_eligible = True
            break

    all_pass = (
        count_a == 0 and count_b == 0 and count_c == 0 and
        count_d == 0 and count_e == 0 and count_f == 0 and
        count_repeated == 0 and
        not ws00001_eligible
    )
    final_decision = "READY_FOR_PRESENTATION" if all_pass else "NOT_READY"

    summary = {
        "model_id": "hybrid_promote_v12_4_2_force_ineligible",
        "version": "v12.4_2_force_ineligible",
        "frozen_snapshot_row_counts": {
            "mapping.csv": 59368,
            "clinical_concepts_named.csv": len(concepts),
            "product_variants_named.csv": len(variants),
        },
        "final": {
            "concepts": len(concepts),
            "eligible_after": new_se_true,
        },
        "actions": {
            "forced_broken": forced,
            "forced_residual": residual_forced,
            "already_ineligible": already_false,
            "total_ineligible": sum(1 for c in concepts.values() if c.get("search_eligible") == "False"),
        },
        "acceptance": {
            "A__162.5_mg_32.5_325_0": count_a == 0,
            "B__PLUS__0": count_b == 0,
            "C__TRIO__0": count_c == 0,
            "D__SULFATE__0": count_d == 0,
            "E__EZETIMIBE__0": count_e == 0,
            "F__ACID__0": count_f == 0,
            "G__00001_not_eligible": not ws00001_eligible,
            "H__repeated_token_0": count_repeated == 0,
        },
        "final_decision": final_decision,
        "eligible_concepts_after": new_se_true,
    }

    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    report_lines = [
        "# v12.4.2 Force Ineligible Report",
        "",
        f"## final_decision: {final_decision}",
        "",
        f"- Forced broken display: {forced}",
        f"- Forced residual: {residual_forced}",
        f"- Already ineligible: {already_false}",
        f"- Eligible after: {new_se_true}",
        "",
        "## Acceptance",
        f"- A (162.5…): {count_a} (must 0)",
        f"- B (PLUS]): {count_b} (must 0)",
        f"- C (TRIO]): {count_c} (must 0)",
        f"- D (SULFATE): {count_d} (must 0)",
        f"- E (EZETIMIBE): {count_e} (must 0)",
        f"- F (ACID): {count_f} (must 0)",
        f"- G (00001): eligible={ws00001_eligible} (must False)",
        f"- H (repeated token): {count_repeated} (must 0)",
        "",
        "## Reproduce",
        "python scripts/export_publish_v12_4_2_force_ineligible.py",
    ]
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines) + "\n")

    print(json.dumps({
        "final_decision": final_decision,
        "forced_broken": forced,
        "forced_residual": residual_forced,
        "already_false": already_false,
        "eligible_after": new_se_true,
        "count_a": count_a,
        "count_b": count_b,
        "count_c": count_c,
        "count_d": count_d,
        "count_e": count_e,
        "count_f": count_f,
        "count_repeated": count_repeated,
        "ws00001_eligible": ws00001_eligible,
    }, indent=2))


if __name__ == "__main__":
    main()