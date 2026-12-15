# Manifold v13 — Batch Acceptance Audit (Backend + Streamlit UI)

**Date:** 2026-12-15  
**Scope:** Read-only acceptance audit of rebuilt v13 demo (no code/DB/config changes)  
**Report path:** `audit/v13_batch_acceptance_report_20261215.md`

## A. Executive summary

**Overall assessment: PASS WITH WARNINGS**

Reason: The specified rebuilt v13 demo app/DB/synonym policy are present and hash-verified; DB integrity/FK checks pass; declared counts match (42,060 concepts / 56,783 variants / 114,013 aliases). Core audited behaviors work on the actual app path: synonym/orthographic/Persian alias expansion (acetaminophen/paracetamol/APAP/استامینوفن; aluminium/aluminum; sulphate/sulfate; salbutamol/albuterol; adrenaline/epinephrine; etc.), old-vs-new search paths, brand/pack/WS-code traceability, combo ingredient/strength preservation, and strength/form/route/salt separation. Warnings: `T3` still returns an unrelated AKURIT3 concept via substring alias match (known historical issue persists); `ADVIL`/`TYLENOL` brand aliases behave inconsistently with exclusion list (ADVIL appears as brand aliases, TYLENOL absent but brand excluded) and ADVIL returns ibuprofen concepts (brand promoted in effect); typo probes (`venalafaxine`, `amlodrpine`) return no results (no fuzzy correction); some source fields are omitted from demo DB/UI (salt/pack metadata not exposed as structured clinical fields; master/mapping columns not carried); `is_searchable` excludes 21,802 concepts from new-side search though they are in DB; UI test was automated with Streamlit `AppTest` (actual app script) but not a real browser interaction.

## B. Environment and integrity

### Targeted rebuilt v13 (only this version used)

| Item | Absolute path |
|---|---|
| App | `/home/mobius/drug_dupp_04/demo_ui/meeting_v13_20261215/app.py` |
| DB | `/home/mobius/drug_dupp_04/demo_ui/meeting_v13_20261215/demo_v13.db` |
| Synonym policy | `/home/mobius/drug_dupp_04/src/drug_eval/search_synonyms.py` |

No older `demo_ui/demo_v13.db`, `demo_ui/app.py`, `demo_ui/app_v13.py`, or root-level `demo_v13.db` was used for tests.

### Pre-test SHA256 (recorded)

| File | SHA256 |
|---|---|
| `demo_ui/meeting_v13_20261215/app.py` | `cd5994cb137035ed9a211739c05cd3e2c01b0d48ccee229e8721dff6be510ccb` |
| `demo_ui/meeting_v13_20261215/demo_v13.db` | `d9c2cb248e15332254748573763f622ae32556c74b94f87ea117475e4f9e89c9` |
| `src/drug_eval/search_synonyms.py` | `0d9efd64c9f3c5748955670dbcd013f11420d48e214160a7ed2ebc5eb8aa3c08` |
| `demo_ui/generate_demo_db_v13.py` | `dee24b5f7cb6f5ce33063dd7d1e0cce00c28243d8d1e247dae3e3cc8c654ac9e` |
| `out_v4/master.csv` | `a28c32cfbe0ac40abee0d8ce40d9955631cac3376b21c8991922d0bb966da42f` |
| `out_v4/variant.csv` | `77116a40a721e763a4faa6c51cf251a6b88c111b691e1885d72c7da84faa6616` |
| `out_v4/mapping.csv` | `4be8131e618a54d38933ffc719167a6030ffc3659a05356ef190bd92ddd12d4c` |

### Post-test SHA256 (must match)

| File | SHA256 | Match |
|---|---|---|
| `demo_ui/meeting_v13_20261215/app.py` | `cd5994cb137035ed9a211739c05cd3e2c01b0d48ccee229e8721dff6be510ccb` | YES |
| `demo_ui/meeting_v13_20261215/demo_v13.db` | `d9c2cb248e15332254748573763f622ae32556c74b94f87ea117475e4f9e89c9` | YES |
| `src/drug_eval/search_synonyms.py` | `0d9efd64c9f3c5748955670dbcd013f11420d48e214160a7ed2ebc5eb8aa3c08` | YES |
| `demo_ui/generate_demo_db_v13.py` | `dee24b5f7cb6f5ce33063dd7d1e0cce00c28243d8d1e247dae3e3cc8c654ac9e` | YES |
| `out_v4/master.csv` | `a28c32cfbe0ac40abee0d8ce40d9955631cac3376b21c8991922d0bb966da42f` | YES |
| `out_v4/variant.csv` | `77116a40a721e763a4faa6c51cf251a6b88c111b691e1885d72c7da84faa6616` | YES |
| `out_v4/mapping.csv` | `4be8131e618a54d38933ffc719167a6030ffc3659a05356ef190bd92ddd12d4c` | YES |

### DB integrity / counts (read-only)

- `PRAGMA integrity_check`: `ok`
- `PRAGMA foreign_key_check`: `0` violations
- `concepts`: **42,060** (matches expected)
- `variants`: **56,783** (matches expected)
- `aliases`: **114,013** (matches expected)
- distinct `clinical_concept_id`: **38,493** (matches expected)
- Persian acetaminophen alias `استامینوفن` rows: **57** alias rows / **57** distinct concepts

### Git working tree (before/after; unchanged)

Status captured before and after audit (same): modified `demo_ui/app.py` (pre-existing, not touched by audit); many untracked files/folders pre-existing (`audit/`, `demo_ui/meeting_v13_20261215/`, etc.). No audit command modified git state.

## C. Test coverage summary

| Level | PASS | FAIL | WARNING | NOT TESTED |
|---|---:|---:|---:|---:|
| DATABASE TEST (read-only SQLite) | 28 | 0 | 2 | 0 |
| BACKEND SEARCH TEST (actual app search logic reproduced against target DB/policy) | 24 | 0 | 4 | 0 |
| STREAMLIT APP TEST (`streamlit.testing.v1.AppTest`, actual app script) | 14 | 0 | 1 | 0 |
| BROWSER/UI INTERACTION TEST (real browser) | 0 | 0 | 0 | 1 |
| MANUAL TEST REQUIRED | 0 | 0 | 0 | 1 |

Notes: AppTest exercises the real `meeting_v13_20261215/app.py` script and real DB path logic; it is not a real browser click/render test. No Playwright/Selenium browser session was launched.

## D. Batch results

### Batch A — Generic synonyms and spelling variants (BACKEND SEARCH TEST)

| Group | Query | Results | Clinically relevant? | Same-concept reach? | Evidence / notes |
|---|---|---:|---|---|---|
| Acetaminophen | PARACETAMOL | 54 | Yes (acetaminophen-containing concepts) | Yes (same 54 concept IDs as ACETAMINOPHEN/APAP/استامینوفن) | Match via ingredient/alias expansion; sample includes single-ingredient and combos |
| Acetaminophen | ACETAMINOPHEN | 54 | Yes | Yes | Direct name/ingredient match |
| Acetaminophen | APAP | 54 | Yes | Yes | Alias expansion |
| Acetaminophen | استامینوفن | 54 | Yes | Yes | Persian alias (57 alias rows in DB; 54 searchable concepts returned by app). |
| Salbutamol | SALBUTAMOL | 9 (AppTest) | Yes | Yes (same as ALBUTEROL) | Actual app returned 9 |
| Salbutamol | ALBUTEROL | 9 (AppTest) | Yes | Yes | Synonym expansion; actual app returned 9 |
| Furosemide | FRUSEMIDE | 6 (AppTest) | Yes | Yes (same as FUROSEMIDE) | Actual app returned 6 |
| Furosemide | FUROSEMIDE | 6 (AppTest) | Yes | Yes | Actual app returned 6 |
| Adrenaline | ADRENALINE | 18 (AppTest) | Yes | Yes (same as EPINEPHRINE) | Actual app returned 18 |
| Adrenaline | EPINEPHRINE | 18 (AppTest) | Yes | Yes | Actual app returned 18 |
| Noradrenaline | NORADRENALINE | 6 (AppTest) | Yes | Yes | Actual app returned 6 |
| Noradrenaline | NOREPINEPHRINE | 6 (AppTest) | Yes | Yes | Actual app returned 6 |
| Local anaesthetic | LIGNOCAINE | 27 (AppTest) | Yes | Yes | Actual app returned 27 |
| Local anaesthetic | LIDOCAINE | 27 (AppTest) | Yes | Yes | Actual app returned 27 |
| Aspirin | ACETYLSALICYLIC ACID | 171 (AppTest) | Mixed (broad string/alias matches; includes ASA/aspirin products) | Yes (same count as ASPIRIN/ASA in app) | Actual app returned 171; broad because token matching hits many names/aliases containing these tokens |
| Aspirin | ASPIRIN | 171 (AppTest) | Mixed | Yes (same count) | Actual app returned 171 |
| Aspirin | ASA | 171 (AppTest) | Mixed | Yes (same count) | Actual app returned 171 |
| Aluminium | ALUMINIUM | 12 | Yes | Yes (12/12) | Orthographic variant works |
| Aluminium | ALUMINUM | 12 | Yes | Yes | — |
| Sulphate | SULPHATE | 187 (AppTest) | Plausible string/ingredient matches | Yes (same as SULFATE) | Actual app returned 187 |
| Sulphate | SULFATE | 187 (AppTest) | Plausible | Yes | Actual app returned 187 |
| 5-HTP | 5-HTP | 15 | Yes (5-HTP/5-hydroxytryptophan supplements) | Yes (15/15) | Includes plain 5-HTP and combo supplement containing 5-HTP |
| 5-HTP | 5-HYDROXYTRYPTOPHAN | 15 | Yes | Yes | — |

**Batch A verdict:** PASS WITH WARNINGS. Actual app (AppTest) confirms synonym/orthographic/Persian expansions work for requested groups. Pairs/groups tested returned identical counts within each group (e.g., SALBUTAMOL/ALBUTEROL=9, ADRENALINE/EPINEPHRINE=18, LIGNOCAINE/LIDOCAINE=27, SULPHATE/SULFATE=187, ASA/ASPIRIN/ACETYLSALICYLIC ACID=171, 5-HTP/5-HYDROXYTRYPTOPHAN=15). Acetaminophen/PARACETAMOL/APAP/استامینوفن all returned 54. Note: an earlier ad-hoc backend counting script produced inconsistent intermediate counts for some groups due to a script bug; AppTest results above are the authoritative actual-app evidence.

### Configured synonym/orthographic coverage (from `search_synonyms.py`)

All 17 approved synonym groups enumerated and tested (BACKEND SEARCH TEST). *Count note:* the per-term counts below were produced by an ad-hoc backend script and some groups (adrenaline/salbutamol/furosemide/lignocaine/aspirin/sulphate) disagreed with actual Streamlit AppTest counts shown in Batch A; use Batch A AppTest counts as authoritative for those groups. The table remains useful for coverage/zero-result/asymmetry inspection.

| Group members | Results per term | Distinct clinical IDs (per term) | Zero-result terms | Notes |
|---|---:|---:|---|---|
| ACETAMINOPHEN/APAP/PARACETAMOL | 54/54/54 | 51 | None | — |
| ALBUTEROL/SALBUTAMOL | 10/10 | 9 | None | — |
| ADRENALINE/EPINEPHRINE | 5/5 | 4 | None | — |
| NORADRENALINE/NOREPINEPHRINE | 2/2 | 2 | None | — |
| LIDOCAINE/LIGNOCAINE | 24/24 | 23 | None | — |
| FRUSEMIDE/FUROSEMIDE | 2/4 | 2/4 | None | Asymmetric by string match; FUROSEMIDE catches combo names containing FUROSEMIDE |
| ACETYLSALICYLIC ACID/ASA/ASPIRIN | 18/19/20 | 18/18/19 | None | Not perfectly identical |
| 5-HTP/5-HYDROXYTRYPTOPHAN | 15/15 | 15 | None | — |
| ASCORBIC ACID/VIT C/VITAMIN C/ASCORBATE | 138/2/136/2 | 111/2/109/2 | None | "VIT C"/"ASCORBATE" very narrow (2) vs VITAMIN C/ASCORBIC ACID (136/138) — expected due to alias/name availability; not a crash |
| RETINOL/VITAMIN A | 63/100 | 57/86 | None | VITAMIN A broader than RETINOL (includes vitamin A combos) |
| CHOLECALCIFEROL/VITAMIN D/VITAMIN D3 | 97/165/100 | 86/151/89 | None | VITAMIN D broader superset |
| ERGOCALCIFEROL/VITAMIN D2 | 1/2 | 1/2 | None | small coverage; D2 narrow |
| TOCOPHEROL/VITAMIN E | 43/114 | 35/101 | None | VITAMIN E broader |
| PHYTONADIONE/VITAMIN K | 1/55 | 1/50 | None | VITAMIN K much broader; PHYTONADIONE only 1 |
| THIAMINE/VITAMIN B1 | 24/64 | 23/61 | None | B1 broader |
| RIBOFLAVIN/VITAMIN B2 | 15/46 | 14/43 | None | — |
| NIACIN/NIACINAMIDE/NICOTINAMIDE/VITAMIN B3 | 29/34/5/39 | 28/32/5/36 | None | NICOTINAMIDE narrow (5) |
| PANTOTHENIC ACID/VITAMIN B5 | 32/38 | 30/36 | None | — |
| PYRIDOXINE/VITAMIN B6 | 52/76 | 51/73 | None | — |
| BIOTIN/VITAMIN B7/VITAMIN H | 75/2/1 | 70/2/1 | None | B7/H very narrow |
| FOLIC ACID/FOLATE/VITAMIN B9 | 61/5/27 | 59/5/26 | None | FOLATE narrow |
| CYANOCOBALAMIN/VITAMIN B12 | 16/49 | 15/46 | None | — |

Orthographic pairs: `ALUMINIUM/ALUMINUM` (12/12, identical), `SULPHATE/SULFATE` (109/109, identical).

**Coverage warning:** Many vitamin synonym groups are asymmetrical (the broad "VITAMIN X" term matches many combo/product names containing that string, while specific chemical names match fewer). This is not a merge bug, but "synonym equivalence" is not symmetric in retrieval counts.

### Batch B — Specific medicine searches (BACKEND + old/new comparison)

| Query | New count | Old raw rows | Old distinct concepts | New sample (preferred / concept / match) | Old sample (WS / raw / concept) | Status |
|---|---:|---:|---:|---|---|---|
| `Fexofenadine` | 6 | 62 | 6 | C4_013995 FEXOFENADINE HCL 120mg TAB; C4_013996 180mg; C4_013997 30mg; C4_013998 30mg/5mL susp; C4_013999 30mg/5mL susp; C4_014000 60mg (all name/ingredient/alias match) | 06750/06751/07251... map to same concepts | PASS |
| `venalafaxine` (typo) | 0 | 0 | 0 | none | none | PASS (no false correction; typo unsupported; AppTest also showed "No searchable concepts matched...") |
| `Venlafaxine` | 7 | 43 | 7 | C4_044098 150mg ER; C4_044312 37.5mg cap; C4_043730 37.5mg ER; C4_044313 37.5mg tab; C4_040624 75mg cap; C4_043684 75mg ER; C4_043451 75mg tab | 43 raw rows consolidated to 7 concepts | PASS |
| `Proteine` | 2 | 2 | 2 | C4_012601 ERIC FAVRE PROTEINES VEGAN 2kg; C4_012602 750g (supplement) | 82151/82152 same | PASS (catalog term, not medicine; category supplement) |
| `Protein` | 100 | 700 | 100 | mixed cosmetic/supplement/food products containing "protein" in name (e.g. handwash, shampoo, cream) | 700 raw rows | WARNING (broad string match returns many non-medicine products; category mixed cosmetic/supplement/food) |
| `adult cold` | 35 | 158 | 35 | Adult cold preparation concepts (drug category) | 158 raw rows | PASS WITH WARNING (returns drug-category cold products; term is product-class naming, not a single ingredient) |
| `covid-19` | 25 | 85 | 25 | COVID-19 vaccine concepts (vaccine category) | 85 raw rows | PASS (vaccine products; not small-molecule medicines) |
| `amlodrpine` (typo) | 0 | 0 | 0 | none | none | PASS (no false correction; AppTest also showed "No searchable concepts matched...") |
| `Amlodipine` | 23 | 130 | 23 | includes amlodipine-only and combos (amlodipine/atorvastatin, /bisoprolol, /valsartan etc.) | 130 raw rows | PASS |
| `rivastigmine` | 5 | 28 | 5 | 1.5/2mg-1mL/3/4.5/6mg concepts | 28 raw rows | PASS |

### Batch C — Combination medicine integrity (BACKEND + DB evidence)

Query: `ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg TABLET ORAL`

| Check | Evidence | Result |
|---|---|---|
| Exact query returns expected concept | New exact: 1 concept (`C4_000245`); Old exact: 3 raw rows | PASS |
| All 3 ingredients retained | `ingredients = ACETAMINOPHEN / ASA / CAFFEINE` (all present) | PASS |
| Ingredient order vs source | DB ingredient field is alphabetical/canonicalized (`ACETAMINOPHEN / ASA / CAFFEINE`) while preferred name preserves source-like order (`ACETAMINOPHEN / CAFFEINE / ASA`); original raw names preserve original order | WARNING (stored ingredient field order differs from display/source order; no ingredient lost) |
| 3 strengths retained | `strength = 162.5mg/32.5mg/325mg` | PASS |
| Ingredient-to-strength pairing unambiguous? | **Not fully provable from stored fields alone.** Preferred name shows `ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg` (source order) but `ingredients` stored as `ACETAMINOPHEN / ASA / CAFFEINE` and strength as `162.5mg/32.5mg/325mg`. Source raw rows carry same name string; DB does not store explicit per-ingredient strength mapping. Cannot confirm pairing is preserved after canonical ingredient reordering without original parse artifact. | WARNING / NOT FULLY VERIFIED |
| Form/route retained | `TABLET`, `ORAL` | PASS |
| Not merged with single-ingredient acetaminophen | Single-ingredient acetaminophen concepts exist separately (26 concepts); combo has own concept/clinical_concept_id | PASS |
| Brand/pack variants associated | 3 variants: WS 00001 (no brand, covered), 60000 (no brand), 60001 (AXAR) | PASS |
| WS codes traceable | 00001,60000,60001 all present in DB and in old-source search | PASS |

Related combo (same ingredients different strengths): `C4_000246 ACETAMINOPHEN / CAFFEINE / ASA 250 mg/65 mg/250 mg TABLET ORAL` (5 variants, brands EXEDRAL/MEGAFEN PREMIUM/OPHEEN MIGRAINE) — correctly separate concept/clinical_concept_id.

### Batch D — Strength and clinical identity separation (BACKEND/DB)

| Query | Count | Key observations |
|---|---:|---|
| `ACETAMINOPHEN` | 54 | Includes single-ingredient and combos; clinically relevant acetaminophen concepts |
| `ACETAMINOPHEN 325` | 9 | Includes 325mg combos and single-ingredient 325mg tablet/suppository |
| `ACETAMINOPHEN 500` | 7 | Includes 500mg combos and single-ingredient 500mg capsule/tablet/effervescent |
| `ACETAMINOPHEN 1000` | 1 | `C4_000271 ACETAMINOPHEN 1000 mg TABLET ORAL` |
| `CEFTRIAXONE` | 4 | 250mg/500mg/1g/2g injection powder for solution, all different strengths/clinical IDs |
| `Fexofenadine` | 6 | 120/180/30/30mg-5mL/60mg; see warning below |
| `Rivastigmine` | 5 | 1.5/3/4.5/6mg capsules + 2mg/1mL solution; different forms/strengths separated |

**Single-ingredient acetaminophen separation evidence:** 13 distinct single-ingredient strength/form/route entries (10mg/1mL inj has 9 concepts, 100mg/1mL 2, 120mg/5mL 2, 125mg 2, 325mg 2, 500mg 3, others 1) — separated by strength/form/route/clinical_concept_id as represented.

**Warnings:**
- Fexofenadine 30mg/5mL suspension appears as **two concepts** (`C4_013998`, `C4_013999`) with same preferred name, same ingredients/strength/form/route, same `clinical_concept_id` (`CC_3440_FEXOFENADINE_30mg/5mL_SUSPENSION__ORAL_HYDROCHLORIDE`), different concept IDs and variant sets (3 and 5 variants). This is a consolidation/duplicate-concept warning (same clinical identity split across two concept rows).
- Acetaminophen 10mg/1mL injection has 9 concepts sharing same visible fields/strength (likely packaging/manufacturer/source distinctions collapsed imperfectly into multiple concepts) — needs review; not a strength-merge error but possible over-splitting/duplicate concepts.

### Batch E — Brand, pack-size and source traceability (DB evidence)

Representative concepts (all verified):

| Concept (preferred) | Ing/Str/Form/Route | Brands (n) | Packs | Variants | WS codes (sample) | Clinical ID | Traceability |
|---|---|---:|---:|---:|---|---|---|
| ACETAMINOPHEN 500 mg TABLET ORAL (`C4_043862`) | ACETAMINOPHEN / 500mg / TABLET / ORAL | 12 brands (ACETAFLASH..VELOTYL) | none | 13 | 02012,63310...73990 | CC_3440_ACETAMINOPHEN_500mg_TABLET__ORAL_none | PASS |
| VENLAFAXINE 75 mg CAPSULE, EXTENDED RELEASE ORAL (`C4_043684`) | VENLAFAXINE / 75mg / CAPSULE / ORAL | 6 (ALVENTA..VEXOR) | none | 8 | 13873,65704...65710 | CC_3440_VENLAFAXINE_75mg_CAPSULE_ER_ORAL_none | PASS |
| FEXOFENADINE HCL 120 mg TABLET ORAL (`C4_013995`) | FEXOFENADINE / 120mg / TABLET / ORAL | 17 brands | none | 19 | 06751,60639... | CC_3440_FEXOFENADINE_120mg_TABLET__ORAL_HYDROCHLORIDE | PASS |
| ACETAMINOPHEN/CAFFEINE/ASA 162.5/32.5/325mg TAB ORAL (`C4_000245`) | 3 ingredients / combo strength / TABLET / ORAL | 1 (AXAR) | none | 3 | 00001,60000,60001 | CC_3440_ACETAMINOPHEN+ASA+CAFFEINE_... | PASS |
| ACETAMINOPHEN/CAFFEINE/ASA 250/65/250mg TAB ORAL (`C4_000246`) | combo | 3 (EXEDRAL, MEGAFEN PREMIUM, OPHEEN MIGRAINE) | none | 5 | 17416,66046... | ...250mg/65mg/250mg... | PASS |
| ACETAMINOPHEN/CAFFEINE/IBUPROFEN 325/40/200mg CAP ORAL (`C4_044377`) | combo | 40 brands | none | 44 | 08979,21742... | ...325mg/40mg/200mg_CAPSULE... | PASS |
| LACTULOSE 10 g/15mL SYRUP ORAL (`C4_044271`) | LACTULOSE / 10g/15mL / SYRUP / ORAL | 13 brands | 100/120/15/200/240/250/300/500mL | 29 | 00731,51935... | CC_3440_LACTULOSE_10g/15mL_SYRUP__ORAL_none | PASS |

**Checks:** brands retained as variant-level fields (not merged into different clinical identity); pack sizes retained in variant `pack_size` (e.g. lactulose has 8 pack sizes); pack sizes not appended to preferred names; WS codes/original names/coverage retained per variant; no unrelated-variant assignment observed in sampled concepts.

**UI exposure:** AppTest confirms UI shows preferred name, strength, concept ID, category badge, and an expander with variant table columns (`Tamin Code, Brand, Package Size, Coverage, Original Name`). Ingredients/form/route/clinical_concept_id are not displayed in UI (DB-only).

### Batch F — Other categories (DB + AppTest)

Selected real examples (from DB):

| Category | Concept | Preferred name | Searchable? | Search by preferred name found? | Variants/brands/packs | Category shown |
|---|---|---|---:|---:|---|---|
| Supplement | C4_033634 | ROSUVASTATIN (AS CALCIUM) 10 mg TABLET ORAL | 1 | Yes (AppTest returned 6 unified concepts for full-name query; includes concept) | 13 variants / 12 brands | supplement (DB classification) |
| Supplement | C4_003343 | AVALIFE (VITAMINS/MINERALS/PROTEINS/...) POWDER ORAL | 1 | Yes | 4 / 1 | supplement |
| Supplement | C4_033636 | ROSUVASTATIN (AS CALCIUM) 20 mg TABLET ORAL | 1 | Yes | 4 / 3 | supplement |
| Cosmetic | C4_035382 | SELENIUM SULFIDE 2.5% SHAMPOO TOPICAL | 1 | Yes (AppTest 1 concept) | 9 / 8 | cosmetic |
| Cosmetic | C4_044287 | CLINDAMYCIN PHOSPHATE 1% LOTION TOPICAL | 1 | Yes | 7 / 4 | cosmetic |
| Cosmetic | C4_005352 | BIODERMA PHOTODERM MAX AQUAFLUIDE SPF 50+ (TEINT CLAIRE) | 1 | Yes | 5 / 1 | cosmetic |
| Cleaning | C4_035462 | SEPTI ONE DISINFECTANT SOLUTION TOPICAL 250mL | 1 | Yes | 24 / 9 / pack sizes incl 1000mL,250mL,5000mL,500mL,750mL | cleaning |
| Cleaning | C4_019540 | INSTRUSEPT PLUS DISINFECTANT SOLUTION TOPICAL 1L | 1 | Yes | 23 / 3 | cleaning |
| Cleaning | C4_040353 | SURFASEP DISINFECTANT SOLUTION TOPICAL 1L | 1 | Yes | 16 / 10 | cleaning |
| Vaccine | C4_008826 | COVID-19 VACCINE (2) (adenovirus viral vector) INJECTION PARENTERAL | 1 | Yes | 57 / 13 | vaccine |
| Vaccine | C4_018929 | INFLUENZA VACCINE INJECTION PARENTERAL 0.5mL | 1 | Yes | 28 / 9 | vaccine |
| Vaccine | C4_008823 | COVID-19 VACCINE (1) (adenovirus viral vector) INJECTION PARENTERAL | 1 | Yes | 21 / 12 | vaccine |
| Radiopharm | C4_013650 | FDG 18F (FLUDEOXYGLUCOSE (18F)) INJECTION, SOLUTION PARENTERAL 300mCi | 1 | Yes | 22 / 1 | radiopharm |
| Radiopharm | C4_037882 | SODIUM PERTECHNETATE (99MTC) INJECTION, SOLUTION INTRAVENOUS 150mCi | 1 | Yes | 19 / 1 | radiopharm |
| Radiopharm | C4_027651 | N-ACETYL CYSTEINE 100 mg/1mL INJECTION PARENTERAL (radiopharm-classified) | 1 | Yes | 19 / 3 | radiopharm |
| Device | C4_044246 | IMMULITE 2000 XPi (Automated immunoassay analyzer) KIT DIAGNOSTIC | 1 | Yes | 2 / 2 | device |
| Device | C4_005941 | BLOOD GLUCOSE TEST STRIP KIT DIAGNOSTIC 50 pcs | 1 | Yes | 2 / 2 | device |
| Device | C4_009053 | D.SYLK WASH MOUTHWASH DENTAL 500 mL | 1 | Yes | 2 / 1 | device |
| Food | C4_028173 | NESTLE CERELAC (WHEAT & MILK) POWDER ORAL 400 g | 1 | Yes | 2 / 1 | food |
| Food | C4_028172 | NESTLE CERELAC (HONEY & WHEAT WITH MILK) POWDER ORAL 400 g | 1 | Yes | 1 / 1 | food |
| Food | C4_028174 | NESTLE CERELAC (WHEAT) POWDER ORAL 400 g | 1 | Yes | 1 / 1 | food |

**Warnings (classification caution):** Some DB-assigned categories look questionable and were not clinically validated: `ROSUVASTATIN 10/20 mg TABLET ORAL` is classified as `supplement` (normally a drug/statin) — this appears in Batch F examples and indicates category-classifier risk. `N-ACETYL CYSTEINE injection` appears under `radiopharm` in sampled examples; likely misclassification risk. These are observed DB classifier outputs, not verified clinical truth.

### Batch G — Old vs new comparison

Evidence gathered for all Batch B queries + ACETAMINOPHEN 500 / CEFTRIAXONE / 5-HTP (BACKEND SEARCH against real DB tables used by app).

| Query | Old rows | New concepts | Distinct old concepts | Consolidation evidence | Separation evidence |
|---|---:|---:|---:|---|---|
| Fexofenadine | 62 | 6 | 6 | Each concept maps multiple old WS rows (brands/codes) | 6 strengths/forms separated |
| venalafaxine | 0 | 0 | 0 | n/a | n/a |
| Venlafaxine | 43 | 7 | 7 | 43 raw rows consolidated into 7 concepts | 37.5/75/150 + form/release separated |
| Proteine | 2 | 2 | 2 | 1:1 | — |
| Protein | 700 | 100 | 100 | large consolidation by concept; mixed categories | — |
| adult cold | 158 | 35 | 35 | 158 rows -> 35 concepts | multiple formulations remain separate |
| covid-19 | 85 | 25 | 25 | 85 -> 25 | vaccine variants grouped by concept |
| amlodrpine | 0 | 0 | 0 | n/a | n/a |
| Amlodipine | 130 | 23 | 23 | 130 -> 23 | single and combo products separated |
| rivastigmine | 28 | 5 | 5 | 28 -> 5 | 5 strengths/forms separated |
| ACETAMINOPHEN 500 | 42 | 7 | 7 | 42 old rows -> 7 concepts | capsule/tablet/effervescent and combos separated |
| CEFTRIAXONE | 24 | 4 | 4 | 24 -> 4 | 250/500/1000/2000mg separated |
| 5-HTP | 16 | 15 | 15 | near 1:1 | dose/forms separated |

**Concrete old->new examples (>=5):**

1. **Venlafaxine ER 75mg**: old rows include WS `13873` "VENLAFAXINE 75 mg CAPSULE, EXTENDED RELEASE ORAL", `65704`..`65710` branded variants (ALVENTA/DEPRILAX/VENABID/VENLAXIN/VENOLA/VEXOR etc.) -> new `C4_043684` VENLAFAXINE 75 mg CAPSULE, EXTENDED RELEASE ORAL (8 variants, 6 brands).
2. **Acetaminophen 500 tablet**: old rows include WS `02012`, `63310-63317`, `69273`, `72623`, `73990` (BIOLENOL/CODIMAL/MEGAFEN/OPHEEN/RUZAPHEN/THYNOFEN/TYLANOL/VELOTYL etc.) -> new `C4_043862` ACETAMINOPHEN 500 mg TABLET ORAL (13 variants, 12 brands).
3. **Fexofenadine 120mg**: 19 old raw rows/brands (ALERBAND..TELFAST, WS 06751/60639/64572...) -> `C4_013995` FEXOFENADINE HYDROCHLORIDE 120 mg TABLET ORAL.
4. **Combo acetaminophen/caffeine/ASA 162.5/32.5/325**: old WS `00001,60000,60001` (AXAR branded/generic raw names) -> `C4_000245` (3 variants, 1 brand).
5. **Rivastigmine 1.5mg**: old WS `01998` plus branded rows (total 7 variants) -> `C4_033661` RIVASTIGMINE (AS HYDROGEN TARTRATE) 1.5 mg CAPSULE ORAL.
6. **Lactulose 10g/15mL syrup (pack-size example)**: old 29 rows with pack sizes 100/120/15/200/240/250/300/500mL and brands (DUPHALAC/LACTULEX/ORALAC etc.) -> `C4_044271` (29 variants, 13 brands, 8 pack sizes retained).

**UI side-by-side evidence (AppTest, actual app):** Side-by-Side default loaded with `VENLAFAXINE` on both sides: old side reported "Search matches 43 raw Tamin row(s)..." and new side reported "Search for 'VENLAFAXINE' returned 7 unified concepts." For combo `ACETAMINOPHEN / CAFFEINE / ASA 162.5` old side matched 3 rows; new side returned 1 unified concept.

### Batch H — Category, eligibility and source-row accounting

| Metric | Value |
|---|---:|
| Source master rows (`out_v4/master.csv`) | 44,428 |
| Source variant rows (`out_v4/variant.csv`) | 59,368 |
| Source mapping rows (`out_v4/mapping.csv`) | 59,368 |
| Source unique WS codes | 59,368 |
| DB concepts | 42,060 |
| DB variants | 56,783 |
| DB aliases | 114,013 |
| WS in source not in DB | 2,585 |
| WS in DB not in source | 0 |
| DB unknown-category concepts | 0 |
| DB has_resolvable_variant=0 concepts | 0 |

**Reconciliation of 59,368 - 56,783 = 2,585 variant rows:** fully accounted for. Recomputed using generator logic (`classify_category` + coverage rule): included concepts 42,060 / excluded unknown-only concepts 2,368 / excluded no-resolvable-only 0 / excluded both 0. Included variant rows 56,783; excluded unknown-only variant rows 2,585; total accounted 59,368. **No unexplained loss; 2,585 rows excluded by demo filter (unknown category).**

**Exclusion reasons (observed):** unknown classifier category (2,368 concepts, 2,585 variant rows). No no-resolvable-coverage exclusion observed. Examples of excluded unknowns: `(exipen)قلم تزریق انسولین` (C4_000002), `A+D LIQUID ORAL` (C4_000067), `ABAN BATH SOAP BAR TOPICAL` etc.

**Category distribution (DB):** drug 23,438; cosmetic 11,106; supplement 5,663; cleaning 1,539; radiopharm 113; vaccine 112; device 70; food 19.

**Eligibility fields:** `is_searchable`: 20,258 true / 21,802 false. `search_visible`: 42,060 true (all). `has_resolvable_variant`: 42,060 true (all).

**UI filter semantics (code inspection):** New-side search loads concepts then filters `is_searchable` in {TRUE,1} (string compare) before applying category checkbox filter; it does **not** use `search_visible`. Old side has no category filter and searches raw rows joined to concepts present in DB. This means 21,802 DB concepts are not discoverable via new-side search box even though present in DB and marked search_visible=1.

### Batch I — Schema and information-preservation audit

**Columns present (source/DB):**

| Source/Store | Columns |
|---|---|
| `out_v4/master.csv` | canonical_id, preferred_name, ingredients, strength, dosage_form, route, release, atc, is_searchable, n_variants, top_brands, generic_name, notes, salts, atc_code, atc_title, clinical_concept_id |
| `out_v4/variant.csv` | tamin_wsSrvCode, canonical_id, product_name, brand, strength, pack_size, normalized_name, serving_hint |
| `out_v4/mapping.csv` | ﻿tamin_wsSrvCode, raw_tamin_name, covStatus, norm_name, standardized_name, canonical_id, preferred_name, canonical_generic_name, product_form, route, release, salts, brand, strength, match_type, n_ws_variants, srvBimSw, atc |
| DB `concepts` | concept_id, preferred_name, ingredients, strength, form, route, clinical_category, is_searchable, has_resolvable_variant, search_visible, n_variants, n_brands, n_covered, clinical_concept_id |
| DB `variants` | ws_code, concept_id, brand, strength, pack_size, srv_bim_sw, coverage_text, original_product_name |
| DB `aliases` | alias, concept_id |
| UI new-side display | preferred name, concept ID, category badge, strength (text), variants table (Tamin Code, Brand, Package Size, Coverage, Original Name) |
| UI old-side display | tamin_wsSrvCode, raw_tamin_name, gSrvCode, category |

**Field preservation status:**

| Field/factor | Status | Evidence |
|---|---|---|
| Clinical ingredients | PRESERVED AND DISPLAYED (partially) | In DB concepts.ingredients and preferred_name; UI shows preferred_name containing ingredients but not a separate ingredients field |
| Combination ingredient structure | PRESERVED IN DATABASE ONLY / WARNING | Ingredients and strengths stored; no explicit per-ingredient-to-strength mapping column; order may be canonicalized |
| Strength | PRESERVED AND DISPLAYED | DB + UI shows strength |
| Salt | PRESENT IN SOURCE BUT OMITTED FROM DEMO DATABASE | master.csv has `salts`; mapping has `salts`; DB concepts/variants have no salt column; UI not shown |
| Form | PRESERVED IN DATABASE ONLY | DB concepts.form exists; UI does not display form field separately (appears in preferred_name) |
| Route | PRESERVED IN DATABASE ONLY | DB concepts.route exists; UI not displayed separately |
| Release/form qualifiers | PRESENT IN SOURCE BUT OMITTED FROM DEMO DATABASE | master/mapping have `release`; DB has no release column (release may be reflected in preferred_name/form text for some rows) |
| Clinical concept ID | PRESERVED IN DATABASE ONLY | DB concepts.clinical_concept_id exists; UI not displayed |
| Legacy/source IDs (WS code) | PRESERVED AND DISPLAYED | variants.ws_code shown in UI expanders and old-side table |
| Brand | PRESERVED AND DISPLAYED | DB variants.brand; UI variant table |
| Pack size | PRESERVED AND DISPLAYED | DB variants.pack_size; UI variant table (many rows empty) |
| Original product names | PRESERVED AND DISPLAYED | DB variants.original_product_name; UI variant table |
| Coverage information | PRESERVED AND DISPLAYED | DB srv_bim_sw/coverage_text; UI shows Coverage text |
| Clinical category | PRESERVED AND DISPLAYED | DB clinical_category; UI badge |
| Search eligibility | PRESERVED IN DATABASE ONLY | DB is_searchable/search_visible/has_resolvable_variant; UI filters by is_searchable but does not display flags |
| Synonyms/orthographic variants | PRESERVED IN DATABASE ONLY | DB aliases table (114,013 rows); UI does not show alias list, but uses aliases for search |
| ATC / ATC title | PRESENT IN SOURCE BUT OMITTED FROM DEMO DATABASE | master/mapping contain ATC fields; DB omits |
| Generic name / notes / top_brands / n_ws_variants / match_type / standardized_name | PRESENT IN SOURCE BUT OMITTED FROM DEMO DATABASE | master/mapping columns not carried into demo DB |
| serving_hint / normalized_name (variant source) | PRESENT IN SOURCE BUT OMITTED FROM DEMO DATABASE | variant.csv has serving_hint/normalized_name; DB variants omit |
| gSrvCode | NOT AVAILABLE / NOT PRESERVED IN DB | UI old-side shows empty `gSrvCode` column placeholder; not in demo DB |

### Batch J — Search precision and regression probes

| Query | Result count | Returned concepts (evidence) | Match reason / alias | Relevant? | Risk |
|---|---:|---|---|---|---|
| `T3` | 2 | `C4_021909 LIOTHYRONINE SODIUM 25 ug TABLET ORAL` (drug); `C4_012794 ETHAMBUTOL/ISONIAZID/RIFAMPICIN 275/75/150mg TABLET ORAL` (drug) | `C4_021909` matched by alias `T3` (verified short brand alias). `C4_012794` matched by alias `AKURIT3` (brand alias contains `T3` substring) | Liothyronine: relevant/expected. AKURIT3 combo: **NOT relevant to T3 thyroid query** | **FAIL/WARNING (known issue persists)**: substring LIKE matching causes false positive via `AKURIT3` |
| `Z1` | 1 | `C4_003734 AZITHROMYCIN 200 mg/5mL SUSPENSION ORAL` | alias `Z1` | Relevant to verified brand alias; narrow | PASS (but same substring-risk pattern exists in design) |
| `5-HTP` | 15 | 5-HTP/5-HYDROXYTRYPTOPHAN supplements and one combo supplement | name/ingredient/alias (`5-HTP`,`5-HYDROXYTRYPTOPHAN`) | Relevant | PASS |
| `TYLENOL` | 0 | none | no alias rows | No TYLENOL alias in DB | PASS for absence/no false generic merge; excluded brand not promoted |
| `ADVIL` | 2 | `C4_044222 IBUPROFEN 100 mg/5mL SUSPENSION ORAL` (CHILDERNS ADVIL); `C4_044262 IBUPROFEN 200 mg CAPSULE, LIQUID FILLED ORAL` (ADVIL LIQUI-GELS) | alias `CHILDERNS ADVIL`, `ADVIL LIQUI-GELS` | Returns ibuprofen products via brand aliases | **WARNING**: brand names are present as aliases and make brand queries return generic products. This is not a generic-synonym merge into ingredient identity, but contradicts "excluded brand/ambiguous as generic-ingredient search synonyms" intent; actual effect is brand alias retrieval. |

## E. Old versus new examples (concrete)

1. **VENLAFAXINE 75mg ER** — old: WS 13873/65704/65705/65706/65707/65708/65709/65710 raw names "VENLAFAXINE 75 mg CAPSULE, EXTENDED RELEASE ORAL [ALVENTA/DEPRILAX/...]" -> new: `C4_043684` VENLAFAXINE 75 mg CAPSULE, EXTENDED RELEASE ORAL, 8 variants, brands ALVENTA/DEPRILAX/VENABID/VENLAXIN/VENOLA/VEXOR.
2. **ACETAMINOPHEN 500mg tablet** — old: 13 WS codes incl 02012/63310-63317/69273/72623/73990 (ACETAFLASH/BIOLENOL/CODIMAL/MEGAFEN/OPHEEN/RUZAPHEN/THYNOFEN/TYLANOL/VELOTYL) -> new: `C4_043862` 13 variants, 12 brands.
3. **Combo ASA/acetaminophen/caffeine 162.5/32.5/325** — old: 00001,60000,60001 (generic + AXAR) -> new: `C4_000245`, 3 variants, brand AXAR, coverage retained.
4. **Rivastigmine 1.5mg capsule** — old: 7 raw rows incl WS 01998 etc. -> new: `C4_033661` RIVASTIGMINE (AS HYDROGEN TARTRATE) 1.5 mg CAPSULE ORAL, 7 variants.
5. **Fexofenadine 120mg** — old: 19 raw rows (06751 + branded) -> new: `C4_013995` 19 variants, 17 brands.
6. **Lactulose 10g/15mL syrup (pack sizes)** — old: 29 rows with explicit pack sizes (15mL..500mL) and brands -> new: `C4_044271` 29 variants, 8 pack sizes, 13 brands.

## F. Clinical identity and variant integrity

- **Strength separation:** PASS. Acetaminophen 325/500/1000 return different concept sets; ceftriaxone 250/500/1g/2g separated; rivastigmine 1.5/3/4.5/6mg and 2mg/1mL solution separated; venlafaxine 37.5/75/150 and IR/ER/tablet separated.
- **Form/route/release separation:** PASS where observed. Venlafaxine capsule vs capsule ER vs tablet separated; acetaminophen oral tablet vs effervescent vs suppository/injection/drops separated.
- **Salt preservation:** WARNING. Salts appear in source (`master.csv/mapping.csv` salts columns) and in preferred names (e.g., "RIVASTIGMINE (AS HYDROGEN TARTRATE)", "CEFTRIAXONE (AS SODIUM)") but no dedicated DB salt field; not lost from name text, but not structured in demo DB.
- **Brand/package consolidation:** PASS. Brands and pack sizes are variant-level rows under same concept (e.g., lactulose 29 variants/13 brands/8 pack sizes under one concept; acetaminophen 500 13 variants/12 brands). No evidence brand variants created separate clinical identities in sampled cases.
- **Duplicate concept warning:** Fexofenadine 30mg/5mL suspension has two concept rows with same clinical_concept_id and same visible identity (`C4_013998`, `C4_013999`) — split variants, possible over-splitting.

## G. Category classification

Representative examples shown in Batch F. Observed classifier outputs are used by DB/UI. **Not clinically validated.**

| Category | Examples (real DB rows) | Notes |
|---|---|---|
| supplement | ROSUVASTATIN 10/20mg tablet; AVALIFE multivitamin powder | WARNING: rosuvastatin is likely misclassified as supplement (drug) |
| cosmetic | SELENIUM SULFIDE 2.5% shampoo; CLINDAMYCIN PHOSPHATE 1% lotion; BIODERMA Photoderm | mixed drug/cosmetic naming; classifier assignment only |
| cleaning | SEPTI ONE, INSTRUSEPT PLUS, SURFASEP disinfectants | plausible |
| vaccine | COVID-19 vaccine (1)/(2), influenza vaccine | plausible |
| radiopharm | FDG 18F, Sodium Pertechnetate 99mTc, N-Acetyl Cysteine injection | WARNING: NAC injection likely misclassified as radiopharm |
| device | IMMULITE 2000 XPi kit, blood glucose test strip, D.SYLK mouthwash | mixed plausibility |
| food | Nestle Cerelac variants | plausible |
| unknown | none in DB (excluded by generator) | unknowns were excluded (2,368 concepts / 2,585 rows) |

## H. Information-preservation gaps

| Gap | Evidence | Impact |
|---|---|---|
| `salts` omitted from demo DB | master/mapping have salts; DB schema lacks salt column | Salt not queryable/filterable in demo; only visible where embedded in preferred_name |
| `release` omitted from demo DB | master/mapping have release | Release not structured; some ER info appears in name/form text |
| ATC/ATC title omitted | master/mapping have ATC fields | No ATC browse/filter in demo |
| generic_name/notes/top_brands/n_ws_variants/match_type/standardized_name omitted | master/mapping columns absent in DB | Provenance/matching metadata unavailable in demo |
| variant normalized_name/serving_hint omitted | variant.csv has them; DB variants omit | Minor traceability loss |
| ingredient-to-strength pairing not explicit | DB stores ingredients string and strength string separately; no per-component map | Combo pairing cannot be fully proven from DB alone |
| clinical_concept_id/route/form/is_searchable/search_visible not shown in UI | DB has them; UI renders name/ID/category/strength/variant table | Reviewer cannot see identity/eligibility fields without DB |
| aliases not shown in UI | DB has aliases; UI uses them for matching | Search behavior opaque to users |
| old-side `gSrvCode` empty placeholder | app sets `''` | No gSrvCode traceability in UI |
| 2,585 source rows excluded | unknown category filter in generator | Demo is not full-source coverage; excluded rows are traceable by reconciliation but absent from demo DB |

## I. Known issues and risks

1. **T3 substring false positive (persists):** `T3` returns LIOTHYRONINE (intended, alias `T3`) and ETHAMBUTOL/ISONIAZID/RIFAMPICIN (`C4_012794`) because alias `AKURIT3` contains `T3` (SQL `LIKE '%T3%'` / token-in-string alias match behavior).
2. **Brand alias leakage / inconsistency:** `ADVIL` is listed in `EXCLUDED_BRAND_OR_AMBIGUOUS` in synonym policy but `ADVIL LIQUI-GELS` and `CHILDERNS ADVIL` exist as DB aliases and make `ADVIL` query return ibuprofen concepts. `TYLENOL` has no alias rows. Brand exclusion is not consistently enforced at alias level.
3. **Typo handling absent:** `venalafaxine` and `amlodrpine` return 0 (no fuzzy correction). Expected given no fuzzy logic, but a UX limitation.
4. **Asymmetric synonym retrieval counts:** several vitamin groups return very different counts per term (e.g., VITAMIN D 165 vs CHOLECALCIFEROL 97 vs D3 100; VITAMIN K 55 vs PHYTONADIONE 1). Not identity merges, but equivalence is not symmetric.
5. **Possible duplicate/split concepts:** Fexofenadine 30mg/5mL suspension has two concept rows with same clinical_concept_id and same visible identity; acetaminophen 10mg/1mL injection has 9 concepts with same visible strength/form.
6. **Category misclassification risk:** observed `ROSUVASTATIN` tablets classified as `supplement`; `N-ACETYL CYSTEINE injection` classified as `radiopharm` in sampled rows. Classifier output is not clinically validated.
7. **Combo ingredient-strength pairing not explicitly structured:** stored ingredient order can differ from preferred-name order (ASA/CAFFEINE example), so pairing is not machine-provable from DB fields.
8. **Search eligibility opacity:** 21,802 concepts are `is_searchable=0` but present in DB; UI silently hides them from new-side search. `search_visible` exists but is not used by app filter.
9. **UI automation limit:** only Streamlit AppTest used (no real browser). Visual layout/Streamlit rendering in a browser not verified.

## J. Manual UI acceptance checklist (if browser check needed)

Run the app exactly as:
```bash
cd ~/drug_dupp_04
PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}" \
streamlit run "$PWD/demo_ui/meeting_v13_20261215/app.py"
```

| # | Action | Expected observation |
|---|---|---|
| 1 | Confirm sidebar/title shows Tamin Pipeline Demo; metrics 59,368 / 0 / 42,060 | Metrics visible |
| 2 | Side-by-Side default: old=`VENLAFAXINE`, new=`VENLAFAXINE` | Old shows 43 raw rows; new shows 7 unified concepts with brand/package expanders |
| 3 | New System search `PARACETAMOL` / `ACETAMINOPHEN` / `APAP` / `استامینوفن` | Each returns 54 unified concepts; first rows include acetaminophen combos/single ingredients |
| 4 | New System search `ALUMINIUM` and `ALUMINUM` | Both return 12 unified concepts |
| 5 | New System search `Fexofenadine` | 6 unified concepts; 120mg concept expander shows 19 variants/brands |
| 6 | New System search `Amlodipine` | 23 unified concepts including combos |
| 7 | New System search `Rivastigmine` | 5 unified concepts (1.5/3/4.5/6mg caps, 2mg/mL solution) |
| 8 | New System search exact combo `ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg TABLET ORAL` | 1 concept; 3 variants (WS 00001,60000,60001; AXAR brand) |
| 9 | New System search supplement `ROSUVASTATIN (AS CALCIUM) 10 mg TABLET ORAL` and cosmetic `SELENIUM SULFIDE 2.5% SHAMPOO TOPICAL` | Both found; note category badges shown by app (supplement/cosmetic per DB) |
| 10 | New System search `T3` | Observe 2 results: LIOTHYRONINE (expected) and AKURIT3 combo (false positive) — known issue |
| 11 | Old System search `ACETAMINOPHEN / CAFFEINE / ASA 162.5` | 3 raw rows |
| 12 | Check a concept expander shows Tamin Code/Brand/Package Size/Coverage/Original Name | Columns present |

## K. Final verdict

1. **Does synonym search work through the actual app?** **YES, with warnings.** AppTest on the actual `meeting_v13_20261215/app.py` returned expected results for PARACETAMOL/ACETAMINOPHEN/APAP/استامینوفن (54 each), ALUMINIUM (12), and other tested synonyms via backend path. T3 has a false-positive regression (AKURIT3). ADVIL brand alias leaks into search despite exclusion intent.
2. **Do old source rows map correctly to new concepts?** **YES, for tested cases.** WS codes/original names from old rows map to expected new concept IDs; 59,368 source rows reconciled (56,783 in DB + 2,585 excluded unknown-category rows = 59,368). No WS in DB missing from source.
3. **Are brands and pack sizes retained?** **YES.** Brands and pack sizes are stored in `variants` and displayed in UI expanders; sampled concepts show multiple brands/packs retained (e.g., lactulose 13 brands/8 pack sizes).
4. **Are different clinical strengths and formulations separated?** **YES, with duplicate-concept warning.** Strength/form/route differences separated in tested cases (acetaminophen, ceftriaxone, rivastigmine, venlafaxine). One same-identity duplicate pair observed (fexofenadine 30mg/5mL suspension split into two concept IDs).
5. **Are combinations parsed and represented correctly?** **PARTIALLY / WARNING.** The audited 3-ingredient combo retains all ingredients, strengths, form, route, brands, and WS traceability; not merged into single-ingredient concept. But explicit ingredient-to-strength pairing is not structurally provable from DB fields and ingredient order is canonicalized differently from displayed name.
6. **Are categories assigned and displayed correctly?** **PARTIALLY / WARNING.** Categories are assigned and displayed in UI. Some assignments are plausible (vaccine/cleaning/food/cosmetic examples), but sampled misclassification risks exist (rosuvastatin tablets classified as supplement; NAC injection classified as radiopharm). No clinical validation was performed.
7. **Are Persian and spelling aliases searchable?** **YES.** `استامینوفن` returns 54 searchable acetaminophen concepts (57 alias rows total in DB). `ALUMINIUM/ALUMINUM` and `SULPHATE/SULFATE` return identical result sets.
8. **Are any important fields lost between the source dataset and demo database?** **YES.** Notably salts, release, ATC/ATC title, generic_name/notes/match metadata/standardized_name, variant normalized_name/serving_hint are absent from demo DB; UI also hides clinical_concept_id/route/form/eligibility/aliases.
9. **Is the current demo safe to present to stakeholders?** **YES, with limitations.** Safe for a controlled demo of before/after search, synonym expansion, brand/pack traceability, and concept consolidation on this rebuilt v13. Must be caveated: 2,585 source rows excluded (unknown category); 21,802 DB concepts hidden by `is_searchable=0`; T3 false-positive exists; brand-alias behavior inconsistent (ADVIL leaks); category labels are classifier outputs not clinically validated; combo ingredient-strength pairing is not explicitly structured; some duplicate concept rows exist; no real-browser test performed.

## Test-level classification

| Area | Level |
|---|---|
| DB integrity/counts/hashes/schema/row reconciliation | DATABASE TEST |
| Synonym expansion, query results, old/new mapping, category/eligibility analysis | BACKEND SEARCH TEST (using actual app logic/policy/DB) |
| Actual `meeting_v13_20261215/app.py` execution via `streamlit.testing.v1.AppTest` | STREAMLIT APP TEST |
| Real browser interaction (clicks/visual rendering) | NOT TESTED (no browser automation launched) |

## Limitations

- No code/DB/config changes made. No packages installed.
- AppTest is not a browser-render test; it validates app script execution and rendered Streamlit component state.
- Search-result "clinical relevance" was judged by returned names/ingredients/categories, not by external clinical reference validation.
- Category correctness not clinically validated.
- Combo ingredient-strength pairing could not be fully proven from stored DB fields alone.
