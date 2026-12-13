"""Tests for idempotent combo repair (Phase 1b V2)."""

import sys
import os

# Import from each script
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(SCRIPT_DIR, "..", "scripts"))

import export_publish_v12_1 as v12_1
import export_publish_v12_2 as v12_2
import export_publish_v12_3 as v12_3


def test_intact_pass_through_v12_1():
    """Intact combos should pass through unchanged in v12_1."""
    cases = [
        "ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg TABLET ORAL",
        "BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/12.5 mg TABLET ORAL",
        "BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/6.25 mg TABLET ORAL",
        "VALSARTAN / HYDROCHLOROTHIAZIDE 160 mg/12.5 mg TABLET ORAL",
        "ESOMEPRAZOLE (AS MAGNESIUM) / NAPROXEN 20 mg/500 mg TABLET, DELAYED RELEASE ORAL",
        "ARTICAINE / EPINEPHRINE 4 %/0.005 mg/1 mL INJECTION PARENTERAL",
        "ALUMINIUM HYDROXIDE / MAGNESIUM HYDROXIDE 200 mg/200 mg TABLET, CHEWABLE ORAL",
        "ALUMINIUM HYDROXIDE / MAGNESIUM HYDROXIDE / SIMETHICONE 200 mg/200 mg/25 mg TABLET, CHEWABLE ORAL",
    ]
    for case in cases:
        result, changed = v12_1.rebuild_display_name_with_combo(case, case)
        assert result == case, f"v12_1 failed for {case}: got {result}"
        assert changed is False, f"v12_1 should not change intact input: {case}"


def test_intact_pass_through_v12_2():
    """Intact combos should pass through unchanged in v12_2."""
    cases = [
        "ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg TABLET ORAL",
        "BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/12.5 mg TABLET ORAL",
        "BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/6.25 mg TABLET ORAL",
        "VALSARTAN / HYDROCHLOROTHIAZIDE 160 mg/12.5 mg TABLET ORAL",
        "ESOMEPRAZOLE (AS MAGNESIUM) / NAPROXEN 20 mg/500 mg TABLET, DELAYED RELEASE ORAL",
        "ARTICAINE / EPINEPHRINE 4 %/0.005 mg/1 mL INJECTION PARENTERAL",
        "ALUMINIUM HYDROXIDE / MAGNESIUM HYDROXIDE 200 mg/200 mg TABLET, CHEWABLE ORAL",
        "ALUMINIUM HYDROXIDE / MAGNESIUM HYDROXIDE / SIMETHICONE 200 mg/200 mg/25 mg TABLET, CHEWABLE ORAL",
    ]
    for case in cases:
        result, changed = v12_2.rebuild_display_name_with_combo(case, case)
        assert result == case, f"v12_2 failed for {case}: got {result}"
        assert changed is False, f"v12_2 should not change intact input: {case}"


def test_intact_pass_through_v12_3():
    """Intact combos should pass through unchanged in v12_3."""
    cases = [
        "ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg TABLET ORAL",
        "BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/12.5 mg TABLET ORAL",
        "BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/6.25 mg TABLET ORAL",
        "VALSARTAN / HYDROCHLOROTHIAZIDE 160 mg/12.5 mg TABLET ORAL",
        "ESOMEPRAZOLE (AS MAGNESIUM) / NAPROXEN 20 mg/500 mg TABLET, DELAYED RELEASE ORAL",
        "ARTICAINE / EPINEPHRINE 4 %/0.005 mg/1 mL INJECTION PARENTERAL",
        "ALUMINIUM HYDROXIDE / MAGNESIUM HYDROXIDE 200 mg/200 mg TABLET, CHEWABLE ORAL",
        "ALUMINIUM HYDROXIDE / MAGNESIUM HYDROXIDE / SIMETHICONE 200 mg/200 mg/25 mg TABLET, CHEWABLE ORAL",
    ]
    for case in cases:
        result, changed = v12_3.rebuild_display_name_with_combo(case, case)
        assert result == case, f"v12_3 failed for {case}: got {result}"
        assert changed is False, f"v12_3 should not change intact input: {case}"


def test_brand_strip():
    """Brand tokens in brackets should be stripped."""
    case = "ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg TABLET ORAL [AXAR]"
    expected = "ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg TABLET ORAL"
    for mod in (v12_1, v12_2, v12_3):
        result, changed = mod.rebuild_display_name_with_combo(case, case)
        assert result == expected, f"{mod.__name__} brand strip failed: got {result}"


def test_broken_input_repair():
    """Broken inputs should be flagged (not silently passed through)."""
    broken_cases = [
        "FUMARATE / FUMARATE 5 mg / FUMARATE 5 mg / ORAL 5 mg TABLET ORAL",
        "MAGNESIUM) / MAGNESIUM) 20 mg / ORAL 20 mg",
        "TOXOID / TOXOID / TOXOID / PARENTERAL INJECTION PARENTERAL",
        "VALSARTAN / VALSARTAN 160 mg / ORAL 160 mg TABLET ORAL",
        "FOO / FOO 5 mg / FOO 5 mg TABLET ORAL",
    ]
    for mod in (v12_1, v12_2, v12_3):
        for case in broken_cases:
            result, changed = mod.rebuild_display_name_with_combo(case, case)
            # Should either return repaired valid output OR flag as not repaired
            # Key: should NOT return the broken input unchanged
            assert not (
                result == case and changed is False
            ), f"{mod.__name__} silently passed broken input: {case}"


def test_concentration_not_treated_as_combo():
    """Concentration patterns (mg/mL) should not be treated as combos."""
    concentration_cases = [
        "ACETAMINOPHEN 100 mg/1mL 15 mL SOLUTION, DROPS ORAL",
        "PROSTAGLANDIN E1 (ALPROSTADIL) 0.5 mg/1mL 1 mL INJECTION PARENTERAL",
        "AMIKACIN (AS SULFATE) 50 mg/1mL 2 mL INJECTION PARENTERAL",
    ]
    for mod in (v12_1, v12_2, v12_3):
        for case in concentration_cases:
            result, changed = mod.rebuild_display_name_with_combo(case, case)
            # Should return unchanged (not a true combo)
            assert changed is False, f"{mod.__name__} incorrectly tried to repair concentration: {case}"


def test_dosing_slash_skipped():
    """Dosing-rate slashes should be skipped."""
    dosing_cases = [
        "SOMETHING 10 ug/1h TABLET ORAL",
        "SOMETHING 5 mg/5mL INJECTION PARENTERAL",
    ]
    for mod in (v12_1, v12_2, v12_3):
        for case in dosing_cases:
            result, changed = mod.rebuild_display_name_with_combo(case, case)
            assert changed is False, f"{mod.__name__} incorrectly tried to repair dosing slash: {case}"


def test_single_ingredient_no_slash():
    """Single ingredient without slash should return unchanged."""
    single_cases = [
        "ACETAMINOPHEN 500 mg TABLET ORAL",
        "IBUPROFEN 200 mg CAPSULE ORAL",
    ]
    for mod in (v12_1, v12_2, v12_3):
        for case in single_cases:
            result, changed = mod.rebuild_display_name_with_combo(case, case)
            assert result == case
            assert changed is False


def test_known_broken_patterns_rejected():
    """Known broken patterns should be rejected by _is_valid_intact_combo."""
    for mod in (v12_1, v12_2, v12_3):
        assert mod._is_valid_intact_combo("FUMARATE / FUMARATE 5 mg / FUMARATE 5 mg") is False
        assert mod._is_valid_intact_combo("VALSARTAN / VALSARTAN 160 mg") is False
        assert mod._is_valid_intact_combo("MAGNESIUM) / MAGNESIUM) 20 mg") is False
        assert mod._is_valid_intact_combo("TOXOID / TOXOID / TOXOID") is False
        assert mod._is_valid_intact_combo("HEALTH PIONEERS 833mg TABLET ORAL") is False


def test_valid_intact_combo_detected():
    """Valid intact combos should be detected by _is_valid_intact_combo."""
    for mod in (v12_1, v12_2, v12_3):
        assert mod._is_valid_intact_combo("BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/12.5 mg TABLET ORAL") is True
        assert mod._is_valid_intact_combo("ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg TABLET ORAL") is True
        assert mod._is_valid_intact_combo("ESOMEPRAZOLE (AS MAGNESIUM) / NAPROXEN 20 mg/500 mg TABLET, DELAYED RELEASE ORAL") is True


def test_consistency_across_versions():
    """All three versions should produce identical results for the same inputs."""
    test_cases = [
        "ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg TABLET ORAL",
        "BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/12.5 mg TABLET ORAL",
        "FUMARATE / FUMARATE 5 mg / FUMARATE 5 mg / ORAL 5 mg TABLET ORAL",
        "ACETAMINOPHEN 100 mg/1mL 15 mL SOLUTION, DROPS ORAL",
        "FOO / BAR 5 mg/10 mg TABLET ORAL [BRAND]",
    ]
    for case in test_cases:
        r1, c1 = v12_1.rebuild_display_name_with_combo(case, case)
        r2, c2 = v12_2.rebuild_display_name_with_combo(case, case)
        r3, c3 = v12_3.rebuild_display_name_with_combo(case, case)
        assert r1 == r2 == r3, f"Inconsistent results for {case}: v12_1={r1}, v12_2={r2}, v12_3={r3}"
        assert c1 == c2 == c3, f"Inconsistent changed flag for {case}: v12_1={c1}, v12_2={c2}, v12_3={c3}"


def test_idempotency():
    """Running the repair twice should produce the same result."""
    test_cases = [
        "ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg TABLET ORAL",
        "BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/12.5 mg TABLET ORAL",
        "FUMARATE / FUMARATE 5 mg / FUMARATE 5 mg / ORAL 5 mg TABLET ORAL",
    ]
    for mod in (v12_1, v12_2, v12_3):
        for case in test_cases:
            r1, c1 = mod.rebuild_display_name_with_combo(case, case)
            r2, c2 = mod.rebuild_display_name_with_combo(r1, r1)
            assert r1 == r2, f"{mod.__name__} idempotency failed for {case}: first={r1}, second={r2}"


def test_strip_brand_and_package():
    """Test _strip_brand_and_package helper directly."""
    for mod in (v12_1, v12_2, v12_3):
        assert mod._strip_brand_and_package("FOO 5 mg TABLET ORAL [BRAND]") == "FOO 5 mg TABLET ORAL"
        assert mod._strip_brand_and_package("FOO 5 mg TABLET ORAL 30 TAB") == "FOO 5 mg TABLET ORAL"
        assert mod._strip_brand_and_package("FOO 5 mg TABLET ORAL 100 mL") == "FOO 5 mg TABLET ORAL"
        assert mod._strip_brand_and_package("FOO 5 mg TABLET ORAL 5 SACHET") == "FOO 5 mg TABLET ORAL"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
