"""Phase 3 eligibility split — unit tests for policy functions."""

from __future__ import annotations

from drug_eval.policy import is_search_visible, should_show_naming_warning


# ---------------------------------------------------------------------------
# Helper test functions (T1-T6)
# ---------------------------------------------------------------------------


def test_T1():
    """T1: in_scope=False, has_resolvable_variant=True → search_eligible=False."""
    result = is_search_visible(in_scope=False, has_resolvable_variant=True)
    assert result is False, f"Expected False, got {result}"
    print("T1 PASSED: in_scope=False, has_resolvable_variant=True → search_eligible=False")


def test_T2():
    """T2: in_scope=True, has_resolvable_variant=False → search_eligible=False."""
    result = is_search_visible(in_scope=True, has_resolvable_variant=False)
    assert result is False, f"Expected False, got {result}"
    print("T2 PASSED: in_scope=True, has_resolvable_variant=False → search_eligible=False")


def test_T3():
    """T3: in_scope=True, has_resolvable_variant=True, naming_ok=False →
    search_eligible=True, show_warning=True."""
    se = is_search_visible(in_scope=True, has_resolvable_variant=True)
    assert se is True, f"Expected True, got {se}"
    sw = should_show_naming_warning(in_scope=True, naming_ok=False, has_resolvable_variant=True)
    assert sw is True, f"Expected True, got {sw}"
    print("T3 PASSED: in_scope=True, has_resolvable_variant=True, naming_ok=False → "
          "search_eligible=True, show_warning=True")


def test_T4():
    """T4: in_scope=True, has_resolvable_variant=True, naming_ok=True →
    search_eligible=True, show_warning=False."""
    se = is_search_visible(in_scope=True, has_resolvable_variant=True)
    assert se is True, f"Expected True, got {se}"
    sw = should_show_naming_warning(in_scope=True, naming_ok=True, has_resolvable_variant=True)
    assert sw is False, f"Expected False, got {sw}"
    print("T4 PASSED: in_scope=True, has_resolvable_variant=True, naming_ok=True → "
          "search_eligible=True, show_warning=False")


def test_T5():
    """T5: in_scope=False, naming_ok=False, has_resolvable_variant=False →
    all false, no warning."""
    se = is_search_visible(in_scope=False, has_resolvable_variant=False)
    assert se is False, f"Expected False, got {se}"
    sw = should_show_naming_warning(
        in_scope=False, naming_ok=False, has_resolvable_variant=False
    )
    assert sw is False, f"Expected False, got {sw}"
    print("T5 PASSED: in_scope=False, naming_ok=False, has_resolvable_variant=False → "
          "all false, no warning")


def test_T6():
    """T6: Consistency — any combination → search_eligible == (in_scope AND
    has_resolvable_variant)."""
    import itertools

    for in_scope, has_resolvable in itertools.product([True, False], repeat=2):
        se = is_search_visible(in_scope=in_scope, has_resolvable_variant=has_resolvable)
        expected = in_scope and has_resolvable
        assert se == expected, (
            f"is_search_visible({in_scope}, {has_resolvable}) = {se}, "
            f"expected {expected}"
        )

    for in_scope, naming_ok, has_resolvable in itertools.product(
        [True, False], [True, False], [True, False]
    ):
        sw = should_show_naming_warning(
            in_scope=in_scope, naming_ok=naming_ok, has_resolvable_variant=has_resolvable
        )
        visible = is_search_visible(in_scope, has_resolvable)
        expected_sw = visible and not naming_ok
        assert sw == expected_sw, (
            f"should_show_naming_warning({in_scope}, {naming_ok}, {has_resolvable}) = {sw}, "
            f"expected {expected_sw}"
        )
    print("T6 PASSED: Consistency invariant holds for all combinations")


# ---------------------------------------------------------------------------
# Convenience runner
# ---------------------------------------------------------------------------


def test_all():
    """Run all 6 tests sequentially."""
    test_T1()
    test_T2()
    test_T3()
    test_T4()
    test_T5()
    test_T6()
    print("\nAll 6 tests PASSED")


if __name__ == "__main__":
    test_all()