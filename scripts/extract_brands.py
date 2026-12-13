#!/usr/bin/env python3
"""Extract brand candidates v3 — stricter than v2.
Rules:
  - reject prefix containing digit token (KETOTIFEN 1, VENLAFAXINE 75 MG)
  - reject if any first_remainder token is numeric or salt (TRIAMCINOLONE)
  - reject single-word generics (VITAMIN, PHARMA, VITA...)
  - reject prefix redundancy (JALINOUS VITAMIN if JALINOUS already accepted)
"""
import csv, json, re, sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from drug_norm.synonyms import INGREDIENT_SYNONYMS

VARIANTS = "out_v12_4_1_force_gate/doctor_search_variants_v12_4_1.csv"
OUT = "/tmp/brand_candidates_v3.json"

SALT_WORDS = {
    "HCL", "HYDROCHLORIDE", "SULFATE", "FUMARATE", "BESILATE", "MESILATE",
    "TOSYLATE", "PHOSPHATE", "SODIUM", "POTASSIUM", "CALCIUM", "MAGNESIUM",
    "CITRATE", "ACETATE", "TARTRATE", "MALEATE", "SUCCINATE", "BROMIDE",
    "CHLORIDE", "IODIDE", "NITRATE", "OXALATE", "LACTATE", "GLUCONATE",
    "ESILATE", "DIHYDRATE", "MONOHYDRATE", "ANHYDROUS", "ACETONIDE",
    "PROPIONATE", "VALERATE", "FUROATE", "HEMIFUMARATE", "BITARTRATE",
    "EDISYLATE", "SODIUM", "PICOSULFATE", "SESQUIHYDRATE",
}

FORM_WORDS = {
    "TABLET", "CAPSULE", "SOFTGEL", "SOLUTION", "SUSPENSION", "SYRUP",
    "INJECTION", "POWDER", "GRANULE", "SUPPOSITORY", "SPRAY", "DROPS",
    "CREAM", "OINTMENT", "GEL", "LOTION", "EMULSION", "INHALER",
    "AEROSOL", "PATCH", "PESSARY", "ELIXIR", "EFFERVESCENT",
}

EXCLUDE = {
    *SALT_WORDS, *FORM_WORDS,
    # Routes
    "ORAL", "TOPICAL", "PARENTERAL", "RECTAL", "NASAL", "OPHTHALMIC",
    "RESPIRATORY", "INTRAVENOUS", "SUBCUTANEOUS", "ENDOTRACHEAL",
    # Categories
    "ADULT", "ADULT COLD", "ADULT COLD PREPARATIONS", "CHILDREN", "KIDS",
    "IMMUNE", "IMMUNE GLOBULIN", "AMINO", "AMINO ACID", "AMINOACID",
    "ARTIFICIAL", "ARTIFICIAL TEARS", "COAGULATION", "COAGULATION FACTOR",
    "FACTOR", "HEALTH", "NORMAL", "NORM", "STANDARD", "GENERIC",
    "HUMAN", "NORMAL HUMAN", "ALBUMIN", "HUMAN ALBUMIN",
    "LIPID", "GLUCOSE", "DEXTROSE", "SALINE", "WATER", "STERILE",
    "CONTRACEPTIVE", "PNEUMOCOCCAL VACCINE", "SHARBAT",
    # Single-word generics observed in v2
    "VITAMIN", "VITA", "PHARMA", "ROYAL", "NUTRI", "ACTIVE", "NOVA",
    "NATURAL", "GOLDEN", "FERRIC", "INSULIN", "INTERFERON",
    "TECHNETIUM", "TRIAMCINOLONE", "IRINOTECAN", "METHADONE",
    "THEOPHYLLINE", "LORATADINE", "KETOTIFEN", "VENLAFAXINE",
    # Misc
    "FOR", "WITH", "AND", "OF", "THE", "IN", "AS", "IP", "BP", "USP",
    "MG", "ML", "G", "KG", "MCG", "IU", "MCI", "MEQ", "MMOL",
}

INGREDIENT_TOKENS = {k.upper() for k in INGREDIENT_SYNONYMS.keys()}
INGREDIENT_TOKENS.update({
    "L-ARGININE", "L.ARGININE", "L.ARGENIN", "5-HTP", "5-HYDROXYTRYPTOPHAN",
    "ACETAMINOPHEN", "IBUPROFEN", "ASPIRIN", "ASA", "AMOXICILLIN",
    "BISOPROLOL", "VALSARTAN", "HYDROCHLOROTHIAZIDE", "HCTZ",
    "OMEPRAZOLE", "ESOMEPRAZOLE", "NAPROXEN", "CEFTRIAXONE", "CYTARABINE",
    "PIRFENIDONE", "DAPAGLIFLOZIN", "RIVASTIGMINE", "ABIRATERONE",
    "ABEMACICLIB", "ABACAVIR", "ABATACEPT", "APIXABAN", "ATORVASTATIN",
    "LEVOTHYROXINE", "METFORMIN", "SITAGLIPTIN", "TENOFOVIR", "NELFINAVIR",
    "DOXYCYCLINE", "MONTELUKAST", "PREDNISOLONE", "AZITHROMYCIN",
    "CLINDAMYCIN", "WARFARIN", "FUROSEMIDE", "SPIRONOLACTONE",
    "EMPAGLIFLOZIN", "METHOTREXATE", "LEVODOPA", "LEVETIRACETAM",
    "VALPROATE", "PANTOPRAZOLE", "PREGABALIN", "RIVAROXABAN", "FEXOFENADINE",
    "BUDESONIDE", "ENOXAPARIN", "TEMOZOLOMIDE", "ONDANSETRON", "QUETIAPINE",
    "NITROGLYCERIN", "LEVOFLOXACIN", "CEFIXIME", "CIPROFLOXACIN", "IOHEXOL",
    "MESALAZINE", "TACROLIMUS", "LENVATINIB", "NINTEDANIB", "DEFERASIROX",
    "BIMATOPROST", "DABRAFENIB", "RAMIPRIL", "BILASTINE", "DONEPEZIL",
    "FINERENONE", "SODIUM PICOSULFATE",
})

def normalize(s: str) -> str:
    s = s.upper()
    s = re.sub(r"\[[^\]]*\]", " ", s)
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def has_form(s: str) -> bool:
    return any(f in s for f in FORM_WORDS)

def has_digit(s: str) -> bool:
    return bool(re.search(r"\d", s))

def is_salt_or_num(s: str) -> bool:
    return s in SALT_WORDS or bool(re.fullmatch(r"\d+(?:[.,]\d+)?", s))

def main():
    stats = defaultdict(lambda: {"count": 0, "first_tokens": set()})

    with open(VARIANTS, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            name = normalize(row.get("original_product_name", ""))
            if not name:
                continue
            tokens = name.split()
            for n in (1, 2, 3):
                if len(tokens) <= n:
                    continue
                prefix = " ".join(tokens[:n])
                remainder = " ".join(tokens[n:])
                first_rem = remainder.split()[0] if remainder.split() else ""

                # Rule 1: minimum length
                if len(prefix) < 4:
                    continue
                if not re.search(r"[A-Z]", prefix):
                    continue
                # Rule 2: reject prefix containing digit
                if has_digit(prefix):
                    continue
                # Rule 3: reject slash fragments
                if "/" in prefix:
                    continue
                # Rule 4: exclude list / ingredient list
                if prefix in EXCLUDE or prefix in INGREDIENT_TOKENS:
                    continue
                if any(tok in INGREDIENT_TOKENS for tok in prefix.split()):
                    continue
                # Rule 5: remainder must have a form
                if not has_form(remainder):
                    continue
                # Rule 6: first remainder token must not be salt or number
                if is_salt_or_num(first_rem):
                    continue
                # Rule 7: prefix must have at least one letter
                if not re.search(r"[A-Z]{3,}", prefix):
                    continue

                stats[prefix]["count"] += 1
                stats[prefix]["first_tokens"].add(first_rem)

    # Filter 1: count >= 10 AND >= 3 distinct first_remainder tokens
    stage1 = []
    for prefix, s in stats.items():
        if s["count"] >= 10 and len(s["first_tokens"]) >= 3:
            stage1.append((prefix, s["count"], len(s["first_tokens"])))

    # Filter 2: reject if ANY first_token is a salt/number (catches ingredient formulations)
    stage2 = []
    for prefix, count, ndist in stage1:
        tokens = stats[prefix]["first_tokens"]
        if any(is_salt_or_num(t) for t in tokens):
            continue
        stage2.append((prefix, count, ndist))

    # Filter 3: prefix redundancy — drop longer prefixes whose shorter version is accepted
    accepted_set = {p for p, _, _ in stage2}
    stage3 = []
    for prefix, count, ndist in stage2:
        tokens = prefix.split()
        # Check if any strict-prefix (drop last word) is in accepted_set
        redundant = False
        for k in range(1, len(tokens)):
            shorter = " ".join(tokens[:k])
            if shorter in accepted_set:
                redundant = True
                break
        if not redundant:
            stage3.append((prefix, count, ndist))

    stage3.sort(key=lambda x: -x[1])

    print(f"v1 candidates (initial):  {len(stats)}")
    print(f"v2 after freq/distinct:   {len(stage1)}")
    print(f"v3 after salt/num reject: {len(stage2)}")
    print(f"v4 after dedup:           {len(stage3)}\n")
    print("=" * 70)
    print("FINAL BRAND LIST:")
    print("=" * 70)
    for b, c, d in stage3:
        print(f"  {b:35} freq={c:4}  distinct_next={d}")

    # Sanity check
    BAD = []
    for b, _, _ in stage3:
        upper = b.upper()
        if upper in INGREDIENT_TOKENS or upper in EXCLUDE:
            BAD.append(b)
    if BAD:
        print(f"\n⚠ WARNING: still contains likely-not-brands: {BAD}")
    else:
        print(f"\n✓ No ingredients/categories in final list")

    Path(OUT).write_text(
        json.dumps({
            "version": 3,
            "source": VARIANTS,
            "min_occurrences": 10,
            "min_distinct_follow_tokens": 3,
            "brand_count": len(stage3),
            "brands": [b for b, _, _ in stage3],
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nwritten: {OUT}")

if __name__ == "__main__":
    main()