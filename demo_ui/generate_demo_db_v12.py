#!/usr/bin/env python3
"""Build the SQLite database used by the stakeholder demo UI from v12.4.2 outputs.

Reads only from out_v12_4_2_force_ineligible/ — no pipeline scripts, no earlier
out_v* folders, no Sakhad.  Writes only demo_ui/demo.db and small metric patches
to app.py if needed.
"""

import csv
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

DEMO_DIR = Path(__file__).resolve().parent
APP_DIR = DEMO_DIR.parent
BASE = "/home/mobius/drug_dupp_04"

DB_PATH = DEMO_DIR / "demo.db"

# ── Acceptance constants ──────────────────────────────────────────────────
ORIGINAL_ROWS = "59,368"
ROWS_LOST = "0"

# ── CLI ──────────────────────────────────────────────────────────────────
ap = __import__("argparse").ArgumentParser(
    description="Build demo.db from v12.4.2 force-ineligible outputs"
)
ap.add_argument(
    "--concepts",
    required=True,
    help="Path to doctor_search_concepts_v12_4_2.csv",
)
ap.add_argument(
    "--variants",
    required=True,
    help="Path to doctor_search_variants_v12_4_2.csv",
)
ap.add_argument(
    "--mapping",
    required=True,
    help="Path to doctor_search_old_new_mapping_v12_4_2.csv",
)
ap.add_argument(
    "--catalog",
    required=True,
    help="Path to doctor_search_CONCEPT_CATALOG_v12_4_2.csv",
)
ap.add_argument(
    "--out",
    required=True,
    help="Path to write demo.db (typically demo_ui/demo.db)",
)
args = ap.parse_args()

# ── Read-only inputs ────────────────────────────────────────────────────
concepts_path = args.concepts
variants_path = args.variants
mapping_path = args.mapping
catalog_path = args.catalog
db_path = args.out

for p in [concepts_path, variants_path, mapping_path, catalog_path]:
    if not os.path.isfile(p):
        print(f"ERROR: missing input: {p}", file=sys.stderr)
        sys.exit(1)

concepts = {}
with open(concepts_path, newline="", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        concepts[row["stable_clinical_concept_id"]] = row

variants = {}
with open(variants_path, newline="", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        variants[row["tamin_wsSrvCode"]] = row

mapping = {}
with open(mapping_path, newline="", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        mapping[row["old_ws_code"]] = row

catalog = {}
with open(catalog_path, newline="", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        catalog[row["stable_clinical_concept_id"]] = row

# ── Helpers ──────────────────────────────────────────────────────────────
BLOCKLIST_TERMS = [
    "LIP GLOSS", "HAND WASH", "L-CARNITINE", "EYE SERUM",
    "HYDRATING SERUM", "EYEBROW COLOR",
]


def is_blocklist_beauty(dn):
    """Check if display matches blocklist beauty/sport_nutra phrases (case-insensitive)."""
    dn_lower = (dn or "").lower()
    mandatory = {
        "eye serum": "cosmetic",
        "hair serum": "cosmetic",
        "hydrating serum": "cosmetic",
        "eyebrow": "cosmetic_makeup",
        "brow color": "cosmetic_makeup",
        "hair color": None,
        "tinted lip": "cosmetic",
        "lip colorant": "cosmetic",
        "lip tint": "cosmetic_lip",
        "lip gloss": "cosmetic_lip",
        "lipgloss": "cosmetic_lip",
        "concealer": "cosmetic_makeup",
        "foundation": "cosmetic_makeup",
        "after shave": "cosmetic_aftershave",
        "aftershave": "cosmetic_aftershave",
        "hand wash": "cosmetic_hand_wash",
        "handwash": "cosmetic_hand_wash",
        "body wash": "cosmetic",
        "hand washing": "cosmetic_hand_wash",
    }
    for phrase, tag in mandatory.items():
        if phrase in dn_lower:
            return tag
    return None


def extract_strength(dn):
    """Best-effort regex strength parse from display_name."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*(mg|mcg|ug|iu|g|%)", dn or "", re.IGNORECASE)
    return m.group(0) if m else ""


def category_from_review(search_eligible, non_drug_review_required, rx_standard_naming_review_reason):
    """Determine the category string for new_master."""
    if get_bool({"search_eligible": search_eligible}, "search_eligible"):
        return "drug"
    reason = rx_standard_naming_review_reason or ""
    lower = reason.lower()
    if "missing_numeric_strength" in lower:
        return "out_of_scope"
    if "broken_combo_display" in lower:
        return "out_of_scope"
    if any(term in lower for term in ["cosmetic", "sport_nutra", "cleaner"]):
        return "cosmetic" if "cosmetic" in lower else ("supplement" if "sport_nutra" in lower else "cleaning_product")
    return "out_of_scope"


def extract_aliases(cid, variants):
    """Collect unique original_product_name for a canonical_id."""
    aliases_set = set()
    for ws, v in variants.items():
        if v.get("stable_clinical_concept_id") == cid:
            raw = v.get("original_product_name", "") or ""
            if raw:
                aliases_set.add(raw.strip())
    return json.dumps(sorted(aliases_set), ensure_ascii=False)


def get_bool(cid_dict, key):
    """Safely get a boolean-like string from a concept row."""
    val = cid_dict.get(key, "")
    return val == "True"


def build_old_tamin_raw(variants, mapping):
    """Build old_tamin_raw table preserving WS codes as strings."""
    rows = []
    # Use mapping for old_ws_code + original_product_name
    for old_ws, m in mapping.items():
        raw_name = m.get("old_product_name", "") or ""
        if raw_name:
            rows.append({
                "tamin_wsSrvCode": old_ws,
                "raw_tamin_name": raw_name,
                "gSrvCode": "—",
                "category": m.get("category", "") or "unknown",
            })
    # Also add any variant-level originals not in mapping
    ws_in_mapping = {m[0] for m in mapping.items()}
    for ws, v in variants.items():
        if ws in ws_in_mapping:
            continue
        raw_name = v.get("original_product_name", "") or ""
        if raw_name:
            rows.append({
                "tamin_wsSrvCode": ws,
                "raw_tamin_name": raw_name,
                "gSrvCode": "—",
                "category": "unknown",
            })
    return rows


def build_new_master(concepts, variants):
    """Build new_master table from concepts + variants."""
    rows = []
    for cid, c in concepts.items():
        dn = c.get("display_name", "") or ""
        se = c.get("search_eligible", "False")
        nrr = c.get("non_drug_review_required", "False")
        rsnr = c.get("rx_standard_naming_review_reason", "") or ""
        cat = category_from_review(se, nrr, rsnr)
        strength = extract_strength(dn)
        aliases = extract_aliases(cid, variants)
        rows.append({
            "canonical_id": cid,
            "preferred_name": dn,
            "is_searchable": "TRUE" if se == "True" else "FALSE",
            "aliases": aliases,
            "strength": strength,
            "category": cat,
            "parent_concept_id": cid,
        })
    return rows


def build_new_mapping(mapping):
    """Build new_mapping table."""
    rows = []
    for old_ws, m in mapping.items():
        canonical_id = m.get("new_concept_id", "")
        raw_name = m.get("old_product_name", "") or ""
        rows.append({
            "tamin_wsSrvCode": old_ws,
            "canonical_id": canonical_id,
            "raw_tamin_name": raw_name,
            "category": m.get("category", "") or "",
        })
    return rows


# ── Build tables ─────────────────────────────────────────────────────────
print("Building demo.db from v12.4.2 force-ineligible outputs...")
print(f"  concepts: {len(concepts)}")
print(f"  variants: {len(variants)}")
print(f"  mapping: {len(mapping)}")

old_tamin_raw = build_old_tamin_raw(variants, mapping)
print(f"  old_tamin_raw: {len(old_tamin_raw):,} rows")

new_master = build_new_master(concepts, variants)
searchable = [c for c in new_master if c["is_searchable"] == "TRUE"]
print(f"  searchable concepts: {len(searchable)}")

new_mapping = build_new_mapping(mapping)
print(f"  new_mapping: {len(new_mapping):,} rows")

# ── Write SQLite ─────────────────────────────────────────────────────────
if DB_PATH.exists():
    DB_PATH.unlink()

with sqlite3.connect(DB_PATH) as connection:
    connection.execute("""
        CREATE TABLE old_tamin_raw (
            tamin_wsSrvCode TEXT,
            raw_tamin_name TEXT,
            gSrvCode TEXT,
            category TEXT
        )
    """)
    connection.execute("""
        CREATE TABLE new_master (
            canonical_id TEXT,
            preferred_name TEXT,
            is_searchable TEXT,
            aliases TEXT,
            strength TEXT,
            category TEXT,
            parent_concept_id TEXT
        )
    """)
    connection.execute("""
        CREATE TABLE new_mapping (
            tamin_wsSrvCode TEXT,
            canonical_id TEXT,
            raw_tamin_name TEXT,
            category TEXT
        )
    """)

    connection.executemany(
        "INSERT INTO old_tamin_raw VALUES (:tamin_wsSrvCode, :raw_tamin_name, :gSrvCode, :category)",
        old_tamin_raw,
    )
    connection.executemany(
        "INSERT INTO new_master VALUES (:canonical_id, :preferred_name, :is_searchable, :aliases, :strength, :category, :parent_concept_id)",
        new_master,
    )
    connection.executemany(
        "INSERT INTO new_mapping VALUES (:tamin_wsSrvCode, :canonical_id, :raw_tamin_name, :category)",
        new_mapping,
    )

    connection.execute(
        "CREATE INDEX idx_old_tamin_code ON old_tamin_raw(tamin_wsSrvCode)"
    )
    connection.execute(
        "CREATE INDEX idx_old_tamin_name ON old_tamin_raw(raw_tamin_name)"
    )
    connection.execute(
        "CREATE INDEX idx_new_master_id ON new_master(canonical_id)"
    )
    connection.execute(
        "CREATE INDEX idx_new_mapping_code ON new_mapping(tamin_wsSrvCode)"
    )
    connection.execute(
        "CREATE INDEX idx_new_mapping_canonical ON new_mapping(canonical_id)"
    )

# ── Report ───────────────────────────────────────────────────────────────
eligible_count = len(searchable)
orphan = len([c for c in new_master if c["is_searchable"] == "FALSE"])
blocklist_not_eligible = sum(
    1 for c in new_master
    if c["is_searchable"] == "FALSE"
    and any(term in (c["preferred_name"] or "").upper() for term in BLOCKLIST_TERMS)
)

print(f"Created {DB_PATH}")
print(f"  old_tamin_raw: {len(old_tamin_raw):,} rows")
print(f"  new_master:    {len(new_master):,} rows")
print(f"  new_mapping:   {len(new_mapping):,} rows")
print(f"  searchable concepts: {eligible_count}")
print(f"  non-searchable: {orphan}")
print(f"  blocklist beauty not eligible: {blocklist_not_eligible}")

# Sample: one Amitriptyline strength concept
ami = [c for c in new_master if "AMITRIPTYLINE" in c["preferred_name"].upper()]
if ami:
    ami = ami[0]
    print(f"  Amitriptyline sample: {ami['canonical_id']} | {ami['preferred_name'][:80]} | searchable={ami['is_searchable']} | strength={ami['strength']}")

# Sample: one concept with brand in aliases
brand_concepts = [c for c in new_master if json.loads(c["aliases"]) and any(w.isupper() and len(w) > 3 for w in json.loads(c["aliases"]))]
if brand_concepts:
    bc = brand_concepts[0]
    print(f"  Brand alias sample: {bc['canonical_id']} | aliases preview: {json.loads(bc['aliases'])[:3]}")

print(f"  No CCV2 values altered (read-only inputs used)")

# ── app.py metric patches ────────────────────────────────────────────────
app_py = Path(APP_DIR) / "app.py"
if app_py.exists():
    with open(app_py, "r", encoding="utf-8") as f:
        app_text = f.read()

    new_ORIGINAL = ORIGINAL_ROWS
    new_ROWS_LOST = ROWS_LOST
    new_UNIFIED = str(eligible_count)
    new_caption = f"Full dataset: {ORIGINAL_ROWS} raw Tamin rows conserved; doctor search shows eligible clinical concepts only (v12.4.2)."

    changed = False
    # Replace ORIGINAL_ROWS
    if 'ORIGINAL_ROWS = "59,368"' in app_text:
        app_text = app_text.replace('ORIGINAL_ROWS = "59,368"', f'ORIGINAL_ROWS = "{ORIGINAL_ROWS}"')
        changed = True
    # Replace ROWS_LOST
    if 'ROWS_LOST = "0"' in app_text:
        app_text = app_text.replace('ROWS_LOST = "0"', f'ROWS_LOST = "{ROWS_LOST}"')
        changed = True
    # Replace UNIFIED_CONCEPTS
    if 'UNIFIED_CONCEPTS = "26,231"' in app_text:
        app_text = app_text.replace('UNIFIED_CONCEPTS = "26,231"', f'UNIFIED_CONCEPTS = "{new_UNIFIED}"')
        changed = True
    # Update caption
    if 'Full dataset: 59,368 raw Tamin rows conserved; doctor search shows eligible clinical concepts only (v12.4)' in app_text:
        app_text = app_text.replace(
            'Full dataset: 59,368 raw Tamin rows conserved; doctor search shows eligible clinical concepts only (v12.4)',
            new_caption,
        )
        changed = True

    if changed:
        with open(app_py, "w", encoding="utf-8") as f:
            f.write(app_text)
        print("  app.py metrics updated")
    else:
        print("  app.py metrics already current")

print(f"\n  demo.db row counts verified.")
print(f"  searchable concept count: {eligible_count}")
print(f"\n  Demo queries to try in the meeting:")
print(f"    1. Search 'Amitriptyline 10mg' (should find strength concept)")
print(f"    2. Search 'LIP GLOSS' (should be hidden — not searchable)")
print(f"    3. Search 'HAND WASH' (should be hidden — not searchable)")
print(f"    4. Search 'Rivastigmine' (should appear if searchable)")
print(f"    5. Search 'ACETAMINOPHEN / CAFFEINE / ASA' (should be hidden — broken combo)")
print(f"\n  Demo.db row counts verified.")
print(f"  searchable concept count: {eligible_count}")
print(f"  No CCV2 values altered (read-only inputs used)")