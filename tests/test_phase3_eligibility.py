"""Phase 3 eligibility split — unit tests for policy functions."""

from __future__ import annotations

from drug_eval.policy import is_search_visible, is_drug_template_match, should_show_naming_warning


# ---------------------------------------------------------------------------
# New signature tests for is_search_visible (single-argument)
# ---------------------------------------------------------------------------

def test_T1():
    """T1: is_search_visible(True) → True.""" 
    result = is_search_visible(True)
    assert result is True, f"Expected True, got {result}"
    print("T1 PASSED: is_search_visible(True) → True")


def test_T2():
    """T2: is_search_visible(False) → False.""" 
    result = is_search_visible(False)
    assert result is False, f"Expected False, got {result}"
    print("T2 PASSED: is_search_visible(False) → False")


def test_T3():
    """T3: is_drug_template_match for all 8 categories."""
    # Drug categories (True)
    assert is_drug_template_match("drug") is True, "drug should match"
    assert is_drug_template_match("vaccine") is True, "vaccine should match"
    assert is_drug_template_match("radiopharm") is True, "radiopharm should match"
    # Non-drug categories (False)
    assert is_drug_template_match("cosmetic") is False, "cosmetic should not match"
    assert is_drug_template_match("supplement") is False, "supplement should not match"
    assert is_drug_template_match("cleaning") is False, "cleaning should not match"
    assert is_drug_template_match("food") is False, "food should not match"
    assert is_drug_template_match("device") is False, "device should not match"
    print("T3 PASSED: is_drug_template_match for all 8 categories")


def test_T4():
    """T4: should_show_naming_warning with new signature."""
    sw = should_show_naming_warning(has_resolvable_variant=True, naming_ok=False)
    assert sw is True, f"Expected True, got {sw}"
    sw = should_show_naming_warning(has_resolvable_variant=True, naming_ok=True)
    assert sw is False, f"Expected False, got {sw}"
    sw = should_show_naming_warning(has_resolvable_variant=False, naming_ok=False)
    assert sw is False, f"Expected False, got {sw}"
    sw = should_show_naming_warning(has_resolvable_variant=False, naming_ok=True)
    assert sw is False, f"Expected False, got {sw}"
    print("T4 PASSED: should_show_naming_warning with new signature")


def test_T5():
    """T5: Consistency — is_search_visible matches has_resolvable_variant."""
    for has_resolvable in [True, False]:
        se = is_search_visible(has_resolvable)
        expected = has_resolvable
        assert se == expected, (
            f"is_search_visible(has_resolvable={has_resolvable}) = {se}, "
            f"expected {expected}"
        )
    print("T5 PASSED: Consistency invariant holds")


# ---------------------------------------------------------------------------
# Convenience runner
# ---------------------------------------------------------------------------

def test_all():
    """Run all tests sequentially."""
    test_T1()
    test_T2()
    test_T3()
    test_T4()
    test_T5()
    print("\nAll tests PASSED")


if __name__ == "__main__":
    test_all()