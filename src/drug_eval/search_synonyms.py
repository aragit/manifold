"""Approved synonym/spelling expansion for doctor-facing search (demo).

This module is deliberately narrow: it supports bidirectional lookup for
approved ingredient synonyms and orthographic spelling variants. It does NOT
change clinical identity, does not merge concepts, and does not treat brand
names as generic ingredient synonyms.

Source of ingredient synonym candidates: drug_norm.synonyms.INGREDIENT_SYNONYMS.
Only explicitly approved groups are enabled for search expansion/aliasing.
"""

from __future__ import annotations

import re
import unicodedata

from drug_norm.synonyms import INGREDIENT_SYNONYMS, _norm_key

# ---------------------------------------------------------------------------
# Approved ingredient-synonym groups (bidirectional).
# Each frozenset is one equivalence class; every member may retrieve the others.
# Ambiguous / brand / trade-name entries are intentionally excluded.
# ---------------------------------------------------------------------------
APPROVED_SYNONYM_GROUPS: tuple[frozenset[str], ...] = (
    frozenset({"PARACETAMOL", "ACETAMINOPHEN", "APAP"}),  # TYLENOL excluded (brand)
    frozenset({"SALBUTAMOL", "ALBUTEROL"}),
    frozenset({"ADRENALINE", "EPINEPHRINE"}),
    frozenset({"NORADRENALINE", "NOREPINEPHRINE"}),
    frozenset({"LIGNOCAINE", "LIDOCAINE"}),
    frozenset({"FRUSEMIDE", "FUROSEMIDE"}),
    frozenset({"ACETYLSALICYLIC ACID", "ASPIRIN", "ASA"}),
    # 5-HTP is a common abbreviation for 5-HYDROXYTRYPTOPHAN (ingredient identity);
    # evidence: C4_000053 ingredient/preferred name is 5-HYDROXYTRYPTOPHAN.
    frozenset({"5-HYDROXYTRYPTOPHAN", "5-HTP"}),
    # Common vitamin name variants (ingredient-name synonyms, not brands)
    frozenset({"ASCORBIC ACID", "VITAMIN C", "VIT C", "ASCORBATE"}),
    frozenset({"RETINOL", "VITAMIN A"}),
    frozenset({"CHOLECALCIFEROL", "VITAMIN D3", "VITAMIN D"}),
    frozenset({"ERGOCALCIFEROL", "VITAMIN D2"}),
    frozenset({"TOCOPHEROL", "VITAMIN E"}),
    frozenset({"PHYTONADIONE", "VITAMIN K"}),
    frozenset({"THIAMINE", "VITAMIN B1"}),
    frozenset({"RIBOFLAVIN", "VITAMIN B2"}),
    frozenset({"NIACIN", "VITAMIN B3", "NIACINAMIDE", "NICOTINAMIDE"}),
    frozenset({"PANTOTHENIC ACID", "VITAMIN B5"}),
    frozenset({"PYRIDOXINE", "VITAMIN B6"}),
    frozenset({"BIOTIN", "VITAMIN B7", "VITAMIN H"}),
    frozenset({"FOLIC ACID", "VITAMIN B9", "FOLATE"}),
    frozenset({"CYANOCOBALAMIN", "VITAMIN B12"}),
)

# ---------------------------------------------------------------------------
# Explicitly EXCLUDED as generic-ingredient search synonyms (brand/trade names
# or ambiguous combo/product names). Kept here for auditability.
# ---------------------------------------------------------------------------
EXCLUDED_BRAND_OR_AMBIGUOUS: frozenset[str] = frozenset({
    "TYLENOL",      # brand (acetaminophen)
    "ADVIL",        # brand (ibuprofen)
    "BRUFEN",       # brand (ibuprofen)
    "VOLTAREN",     # brand (diclofenac)
    "LASIX",        # brand (furosemide)
    "ZANTAC",       # brand (ranitidine)
    "COUMADIN",     # brand (warfarin)
    "PLAVIX",       # brand (clopidogrel)
    "LIPITOR",      # brand (atorvastatin)
    "CRESTOR",      # brand (rosuvastatin)
    "NORVASC",      # brand (amlodipine)
    "CONCOR",       # brand (bisoprolol)
    "TENORMIN",     # brand (atenolol)
    "ZESTRIL",      # brand (lisinopril)
    "COZAAR",       # brand (losartan)
    "EUTHYROX",     # brand (levothyroxine)
    "SYNTHROID",    # brand (levothyroxine)
    "LANTUS",       # brand (insulin glargine)
    "NOVORAPID",    # brand (insulin aspart)
    "GLUCOPHAGE",   # brand (metformin)
    "AUGMENTIN",    # brand combo product
    "CO-AMOXICLAV", # combo name, maps to combo string (ambiguous as ingredient token)
    "CO-CODAMOL",   # combo name
    "CO-DYDRAMOL",  # combo name
})

# Orthographic spelling variants (bidirectional). Applied as token/substring
# normalization for search and alias generation. Only unambiguous pairs.
ORTHOGRAPHIC_PAIRS: tuple[tuple[str, str], ...] = (
    ("ALUMINIUM", "ALUMINUM"),
    ("SULPHATE", "SULFATE"),
)

# Build lookup: normalized term -> set of equivalent normalized terms.
_SYNONYM_LOOKUP: dict[str, set[str]] = {}
for _group in APPROVED_SYNONYM_GROUPS:
    _normed = {_norm_key(x) for x in _group if _norm_key(x)}
    for _term in _normed:
        _SYNONYM_LOOKUP.setdefault(_term, set()).update(_normed)

# Orthographic lookup (single-token/word replacements)
_ORTHO_MAP: dict[str, str] = {}
for _a, _b in ORTHOGRAPHIC_PAIRS:
    _ORTHO_MAP[_norm_key(_a)] = _norm_key(_b)
    _ORTHO_MAP[_norm_key(_b)] = _norm_key(_a)


def norm_text(value: str) -> str:
    """Uppercase, normalize unicode/spacing for matching (no synonym mapping)."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value)).upper()
    text = re.sub(r"\s+", " ", text).strip()
    return text


def orthographic_variants(text: str) -> set[str]:
    """Return text plus approved orthographic spelling variants."""
    base = norm_text(text)
    if not base:
        return set()
    out = {base}
    # token-aware replacement for each orthographic pair
    for src, dst in list(_ORTHO_MAP.items()):
        pattern = re.compile(r"(?<![A-Z0-9])" + re.escape(src) + r"(?![A-Z0-9])")
        if pattern.search(base):
            out.add(pattern.sub(dst, base))
    # also generate the reverse pass from produced variants (handles multi-occurrence)
    changed = True
    seen = set(out)
    while changed:
        changed = False
        for cur in list(seen):
            for src, dst in _ORTHO_MAP.items():
                pattern = re.compile(r"(?<![A-Z0-9])" + re.escape(src) + r"(?![A-Z0-9])")
                if pattern.search(cur):
                    nxt = pattern.sub(dst, cur)
                    if nxt not in seen:
                        seen.add(nxt)
                        changed = True
    return seen


def synonym_equivalents(term: str) -> set[str]:
    """Return approved synonym equivalents for a normalized ingredient term."""
    key = _norm_key(term)
    if not key:
        return set()
    return set(_SYNONYM_LOOKUP.get(key, set()))


def expand_query_text(query: str) -> set[str]:
    """Expand a raw query string into normalized search forms.

    Includes the original normalized query, orthographic variants, and
    synonym-equivalent forms when the whole query (or a full token) matches an
    approved synonym group. No fuzzy matching.
    """
    base = norm_text(query)
    if not base:
        return set()
    out = set()
    for v in orthographic_variants(base):
        out.add(v)
        # whole-query synonym (e.g. "PARACETAMOL", "SALBUTAMOL")
        for eq in synonym_equivalents(v):
            for vv in orthographic_variants(eq):
                out.add(vv)
        # per-token synonym expansion (preserves multi-token queries)
        tokens = v.split()
        if len(tokens) > 1:
            # expand tokens that are themselves approved synonyms
            token_opts = []
            any_expanded = False
            for tok in tokens:
                eqs = synonym_equivalents(tok)
                if eqs:
                    any_expanded = True
                    opts = set()
                    for e in eqs:
                        opts.update(orthographic_variants(e))
                    token_opts.append(sorted(opts))
                else:
                    token_opts.append(sorted(orthographic_variants(tok)))
            if any_expanded:
                # bounded cartesian product (avoid explosion)
                combos = [""]
                for opts in token_opts:
                    new = []
                    for prefix in combos:
                        for opt in opts[:6]:
                            cand = (prefix + " " + opt).strip()
                            new.append(cand)
                            if len(new) > 24:
                                break
                        if len(new) > 24:
                            break
                    combos = new
                    if len(combos) > 24:
                        break
                for c in combos:
                    out.add(c)
    # cap defensively
    return {x for x in out if x}


def aliases_for_ingredient_text(ingredient_text: str) -> set[str]:
    """Return approved alias strings for an ingredient text (may be combo)."""
    out: set[str] = set()
    raw = norm_text(ingredient_text)
    if not raw:
        return out
    # split combo ingredients on / + ; and also consider whole string
    parts = [p.strip() for p in re.split(r"\s*/\s*|\s*\+\s*|;", raw) if p.strip()]
    candidates = set(parts) | {raw}
    for cand in candidates:
        for v in orthographic_variants(cand):
            out.add(v)
        for eq in synonym_equivalents(cand):
            for v in orthographic_variants(eq):
                out.add(v)
        # also try stripping trailing salt-like tokens? no - unsafe/identity-adjacent
    return {x for x in out if len(x) >= 3}


def aliases_for_name_text(name: str) -> set[str]:
    """Return approved synonym/orthographic aliases triggered by a name.

    Conservative: only emits aliases when a known approved synonym token/phrase
    or orthographic variant is present. Does not emit arbitrary name tokens.
    """
    out: set[str] = set()
    base = norm_text(name)
    if not base:
        return out
    # orthographic variants of the full name (only if it actually changes)
    for v in orthographic_variants(base):
        if v != base:
            out.add(v)
    # if any approved synonym term appears as a token/phrase, add equivalents
    for term, eqs in _SYNONYM_LOOKUP.items():
        pattern = re.compile(r"(?<![A-Z0-9])" + re.escape(term) + r"(?![A-Z0-9])")
        if pattern.search(base):
            for eq in eqs:
                for v in orthographic_variants(eq):
                    out.add(v)
    # orthographic token presence (aluminium/sulphate) - add swapped full name
    for src, dst in _ORTHO_MAP.items():
        pattern = re.compile(r"(?<![A-Z0-9])" + re.escape(src) + r"(?![A-Z0-9])")
        if pattern.search(base):
            for v in orthographic_variants(base):
                if v != base:
                    out.add(v)
    return {x for x in out if len(x) >= 3}


def build_query_predicate_tokens(query: str) -> list[list[str]]:
    """Return alternative token-lists for matching.

    Each inner list is an AND-of-tokens predicate. Outer list is OR alternatives.
    This keeps multi-token semantics (all tokens must match) while allowing
    synonym/orthographic expansion.
    """
    base = norm_text(query)
    if not base:
        return []
    alts = []
    seen = set()
    # original first
    for form in [base] + sorted(expand_query_text(base)):
        toks = [t for t in form.split() if t]
        if not toks:
            continue
        key = tuple(toks)
        if key in seen:
            continue
        seen.add(key)
        alts.append(toks)
        if len(alts) > 24:
            break
    return alts
