#!/usr/bin/env python3
"""Patch reseed.py to strip brands before identity-key computation. One change."""
import re
import sys
from pathlib import Path

RESEED = Path("src/drug_norm/reseed.py")
src = RESEED.read_text(encoding="utf-8")

# Guard: already patched?
if "strip_brand_prefix" in src:
    print("ALREADY PATCHED — no changes needed. Exiting.")
    sys.exit(0)

# 1. Add import after parse_name import line
old_import = "from .parser import parse_name, route_class, split_ingredients, strip_salt"
new_import = old_import + "\nfrom .brands import strip_brand_prefix"
if old_import not in src:
    print("FAIL: could not find parse_name import line. ABORT.")
    print("Look for: " + old_import)
    sys.exit(1)
src = src.replace(old_import, new_import, 1)

# 2. Insert brand-stripping before _parsed(name)
anchor = '''        name = record["name"]
        parsed, ingredients = _parsed(name)'''
replacement = '''        name = record["name"]
        # Phase 5 (D3): strip brand from name for identity-key computation only.
        # Original 'name' is preserved for display, provenance, and variant rows.
        name_for_id, _brand_removed = strip_brand_prefix(name)
        parsed, ingredients = _parsed(name_for_id)'''
if anchor not in src:
    print("FAIL: could not find _parsed(name) anchor. ABORT.")
    print("Look for:")
    print(anchor)
    sys.exit(1)
src = src.replace(anchor, replacement, 1)

# 3. Fix identity_key to use name_for_id
old_idkey = 'identity_key = ("name", normalized_name(name), fq_key, parsed.get("form_base", ""), parsed.get("strength_key", ""))'
new_idkey = 'identity_key = ("name", normalized_name(name_for_id), fq_key, parsed.get("form_base", ""), parsed.get("strength_key", ""))'
if old_idkey in src:
    src = src.replace(old_idkey, new_idkey, 1)
    print("identity_key: patched (exact match)")
else:
    # Fallback: single-line regex for any spacing
    pattern = re.compile(r'identity_key\s*=\s*\("name",\s*normalized_name\(name\),[^\n]+')
    matches = pattern.findall(src)
    if len(matches) == 1:
        src = pattern.sub(lambda m: m.group(0).replace("normalized_name(name)", "normalized_name(name_for_id)"), src)
        print("identity_key: patched (regex)")
    else:
        print(f"FAIL: identity_key pattern match count={len(matches)}, expected 1. ABORT.")
        sys.exit(1)

RESEED.write_text(src, encoding="utf-8")
print("PATCH APPLIED SUCCESSFULLY")
