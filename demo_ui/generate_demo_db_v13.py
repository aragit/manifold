#!/usr/bin/env python3
"""Build demo DB from reseed output (out_v4/). No v12 chain needed.

Sources:
  out_v4/master.csv        -> concepts
  out_v4/variant.csv       -> variants (with brand, pack)
  out_v4/mapping.csv       -> coverage per wsSrvCode
  tamin.csv.gz             -> fallback for coverage if mapping missing

Applies Phase 3/4 metadata:
  - has_resolvable_variant: True if srvBimSw in {"", "0", "0.0", "1", "1.0", "2", "2.0"}
  - clinical_category: classified via drug_eval.scope_classifier
  - search_visible: has_resolvable_variant AND clinical_category != "unknown"
"""
import csv
import json
import os
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from drug_eval.scope_classifier import classify as classify_category

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = Path(os.environ.get("DEMO_V13_OUT", str(ROOT / "demo_ui" / "demo_v13.db")))

print(f"Building: {DB_PATH}")
if DB_PATH.exists():
    DB_PATH.unlink()
conn = sqlite3.connect(str(DB_PATH))
cur = conn.cursor()

cur.executescript("""
CREATE TABLE concepts (
    concept_id TEXT PRIMARY KEY,
    preferred_name TEXT NOT NULL,
    ingredients TEXT,
    strength TEXT,
    form TEXT,
    route TEXT,
    clinical_category TEXT NOT NULL,
    is_searchable INTEGER NOT NULL,
    has_resolvable_variant INTEGER NOT NULL,
    search_visible INTEGER NOT NULL,
    n_variants INTEGER NOT NULL,
    n_brands INTEGER NOT NULL,
    n_covered INTEGER NOT NULL,
    clinical_concept_id TEXT
);
CREATE TABLE variants (
    ws_code TEXT PRIMARY KEY,
    concept_id TEXT NOT NULL REFERENCES concepts(concept_id),
    brand TEXT,
    strength TEXT,
    pack_size TEXT,
    srv_bim_sw TEXT,
    coverage_text TEXT,
    original_product_name TEXT
);
CREATE TABLE aliases (
    alias TEXT NOT NULL,
    concept_id TEXT NOT NULL
);
CREATE INDEX idx_variants_concept ON variants(concept_id);
CREATE INDEX idx_concepts_searchable ON concepts(search_visible);
CREATE INDEX idx_aliases_alias ON aliases(alias);
""")

# ── 1. Load mapping for coverage per ws ──
print("Loading mapping.csv (coverage per ws)...")
coverage_by_ws = {}
with open(ROOT / "out_v4" / "mapping.csv", newline="", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        ws = row.get("tamin_wsSrvCode", "").strip()
        if not ws:
            continue
        coverage_by_ws[ws] = {
            "srv_bim_sw": row.get("srvBimSw", "").strip(),
            "cov_status": row.get("covStatus", "").strip(),
        }
print(f"  {len(coverage_by_ws)} ws rows with coverage")

# ── 2. Load variants ──
print("Loading variant.csv...")
variants = []
with open(ROOT / "out_v4" / "variant.csv", newline="", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        ws = row.get("tamin_wsSrvCode", "").strip()
        if not ws:
            continue
        cov = coverage_by_ws.get(ws, {"srv_bim_sw": "", "cov_status": ""})
        variants.append({
            "ws_code": ws,
            "canonical_id": row.get("canonical_id", ""),
            "brand": row.get("brand", "").strip(),
            "strength": row.get("strength", "").strip(),
            "pack_size": row.get("pack_size", "").strip(),
            "srv_bim_sw": cov["srv_bim_sw"],
            "coverage_text": cov["cov_status"],
            "original_name": "",  # filled later from mapping raw_tamin_name if available
        })
print(f"  {len(variants)} variants")

# Add original_product_name from mapping.raw_tamin_name
with open(ROOT / "out_v4" / "mapping.csv", newline="", encoding="utf-8-sig") as f:
    raw_name_by_ws = {
        row["tamin_wsSrvCode"]: row.get("raw_tamin_name", "")
        for row in csv.DictReader(f) if row.get("tamin_wsSrvCode")
    }
for v in variants:
    v["original_name"] = raw_name_by_ws.get(v["ws_code"], "")

# ── 3. Aggregate per concept ──
print("Aggregating per concept...")
by_concept = {}
for v in variants:
    cid = v["canonical_id"]
    if not cid:
        continue
    by_concept.setdefault(cid, []).append(v)

# ── 4. Load master concepts ──
print("Loading master.csv...")
concepts_to_insert = []
for row in csv.DictReader(open(ROOT / "out_v4" / "master.csv", encoding="utf-8-sig")):
    cid = row.get("canonical_id", "")
    if not cid or cid not in by_concept:
        continue
    vs = by_concept[cid]
    preferred = row.get("preferred_name", "")
    category = classify_category(preferred)  # Phase 4 logic, applied here

    n_variants = len(vs)
    brands = set(v["brand"] for v in vs if v["brand"])
    valid_coverage = {"", "0", "0.0", "1", "1.0", "2", "2.0"}
    n_covered = sum(1 for v in vs if v["srv_bim_sw"] in valid_coverage and v["srv_bim_sw"] not in {"", "0", "0.0"})
    has_resolvable = any(v["srv_bim_sw"] in valid_coverage for v in vs)

    # Only keep if category is known AND has valid variant data
    # (unknown = classifier couldn't decide — exclude from demo to keep it clean)
    if category == "unknown":
        continue
    if not has_resolvable:
        continue

    search_visible = 1 if (category != "unknown" and has_resolvable) else 0

    concepts_to_insert.append({
        "concept_id": cid,
        "preferred_name": preferred,
        "ingredients": row.get("ingredients", ""),
        "strength": row.get("strength", ""),
        "form": row.get("form", ""),
        "route": row.get("route", ""),
        "clinical_category": category,
        "is_searchable": 1 if row.get("is_searchable") == "TRUE" else 0,
        "has_resolvable_variant": 1 if has_resolvable else 0,
        "search_visible": search_visible,
        "n_variants": n_variants,
        "n_brands": len(brands),
        "n_covered": n_covered,
        "clinical_concept_id": (row.get("clinical_concept_id") or "").strip(),
    })

print(f"  {len(concepts_to_insert)} concepts (after category+coverage filter)")

# ── 5. Insert ──
cur.executemany(
    "INSERT INTO concepts VALUES (:concept_id,:preferred_name,:ingredients,:strength,:form,:route,"
    ":clinical_category,:is_searchable,:has_resolvable_variant,:search_visible,"
    ":n_variants,:n_brands,:n_covered,:clinical_concept_id)",
    concepts_to_insert,
)
concept_ids = {c["concept_id"] for c in concepts_to_insert}

cur.executemany(
    "INSERT INTO variants VALUES (?,?,?,?,?,?,?,?)",
    [(v["ws_code"], v["canonical_id"], v["brand"], v["strength"], v["pack_size"],
      v["srv_bim_sw"], v["coverage_text"], v["original_name"])
     for v in variants if v["canonical_id"] in concept_ids],
)

# ── 6. Aliases ──
print("Building aliases...")
from drug_eval.search_synonyms import (
    aliases_for_ingredient_text,
    aliases_for_name_text,
    norm_text,
)

aliases = set()  # (alias_norm, concept_id)

# Explicit local-language search alias (Persian) for acetaminophen/paracetamol.
# Restored only for verified concepts whose ingredient/preferred name indicates
# acetaminophen/paracetamol; not a brand synonym and not a clinical identity change.
PERSIAN_ACETAMINOPHEN_ALIAS = "استامینوفن"

# Individually verified short brand aliases (old DB evidence: brand_exact).
# Do NOT globally lower the min-length rule; IU remains excluded as ambiguous.
ALLOW_SHORT_BRAND_ALIASES = {
    ("T3", "C4_021909"),   # LIOTHYRONINE brand T3 (verified)
    ("Z1", "C4_003734"),   # AZITHROMYCIN brand Z1 (verified)
}
# Explicitly excluded ambiguous short tokens (not restored): IU.

def add_alias(value, cid, *, allow_short=False):
    a = norm_text(value)
    if not a:
        return
    if len(a) < 3 and not allow_short:
        return
    aliases.add((a, cid))

for c in concepts_to_insert:
    cid = c["concept_id"]
    preferred = c.get("preferred_name") or ""
    ingredients = c.get("ingredients") or ""

    # Preferred name (exact/normalized) for direct search.
    add_alias(preferred, cid)

    # Ingredient tokens (split on /) as before, normalized.
    for tok in ingredients.split("/"):
        add_alias(tok, cid)

    # Brand tokens (as before).
    for v in by_concept.get(cid, []):
        if v.get("brand"):
            add_alias(v["brand"], cid)
            # Restore individually verified short brand aliases only.
            bnorm = norm_text(v.get("brand"))
            if (bnorm, cid) in ALLOW_SHORT_BRAND_ALIASES:
                add_alias(bnorm, cid, allow_short=True)

    # Approved synonym/orthographic aliases derived from ingredient + name.
    # Bidirectional, but only for approved groups/orthographic pairs.
    for a in aliases_for_ingredient_text(ingredients):
        add_alias(a, cid)
    for a in aliases_for_name_text(preferred):
        add_alias(a, cid)
    # Also cover names that include ingredient synonyms in combo text.
    for a in aliases_for_name_text(ingredients):
        add_alias(a, cid)

    # Verified Persian local-language alias for acetaminophen/paracetamol concepts.
    identity_text = f" {norm_text(ingredients)} {norm_text(preferred)} "
    if (" ACETAMINOPHEN " in identity_text) or (" PARACETAMOL " in identity_text):
        aliases.add((PERSIAN_ACETAMINOPHEN_ALIAS, cid))

# Bidirectional coverage within same source-provided clinical_concept_id:
# add approved synonym/orthographic aliases derived from any member's
# ingredient/name to all members of that clinical group. No inference; no
# brand propagation; no merging.
by_clinical = {}
for c in concepts_to_insert:
    ccid = (c.get("clinical_concept_id") or "").strip()
    if ccid:
        by_clinical.setdefault(ccid, []).append(c)

for ccid, members in by_clinical.items():
    group_aliases = set()
    for c in members:
        ingredients = c.get("ingredients") or ""
        preferred = c.get("preferred_name") or ""
        group_aliases.update(aliases_for_ingredient_text(ingredients))
        group_aliases.update(aliases_for_name_text(preferred))
        group_aliases.update(aliases_for_name_text(ingredients))
        # also add plain ingredient tokens from members (normalized) so a
        # PARACETAMOL-named concept gets ACETAMINOPHEN ingredient token alias
        # when a same-clinical-concept member carries ACETAMINOPHEN.
        for tok in ingredients.split("/"):
            t = norm_text(tok)
            if len(t) >= 3:
                group_aliases.add(t)
    for c in members:
        for a in group_aliases:
            add_alias(a, c["concept_id"])

cur.executemany(
    "INSERT OR IGNORE INTO aliases VALUES (?,?)",
    [(a, cid) for a, cid in sorted(aliases)],
)
print(f"  {len(aliases)} aliases")

conn.commit()

# ── 7. Stats ──
print("\n=== Final DB stats ===")
for t in ("concepts", "variants", "aliases"):
    cur.execute(f"SELECT COUNT(*) FROM {t}")
    print(f"  {t}: {cur.fetchone()[0]}")
cur.execute("SELECT COUNT(DISTINCT clinical_concept_id) FROM concepts WHERE clinical_concept_id IS NOT NULL AND clinical_concept_id!=''")
print(f"  distinct clinical_concept_id: {cur.fetchone()[0]}")

cur.execute("SELECT clinical_category, COUNT(*) FROM concepts GROUP BY 1 ORDER BY 2 DESC")
print("\n  Category distribution:")
for cat, n in cur.fetchall():
    print(f"    {cat:12} {n:6}")

cur.execute("SELECT COUNT(*) FROM concepts WHERE search_visible=1")
print(f"\n  search_visible concepts: {cur.fetchone()[0]}")

# Demo spot checks
print("\n=== Demo spot checks ===")
for name in ("ACETAMINOPHEN 500", "BISOPROLOL FUMARATE 5", "L-ARGININE 1 G"):
    cur.execute("SELECT COUNT(*) FROM concepts WHERE preferred_name LIKE ?", (f"%{name}%",))
    print(f"  {name:30} -> {cur.fetchone()[0]} concepts")

conn.close()
print(f"\n✅ DB built: {DB_PATH}")