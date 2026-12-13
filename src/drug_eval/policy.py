"""Policy functions for search eligibility and naming warnings."""

from __future__ import annotations


def is_search_visible(has_resolvable_variant: bool) -> bool:
    """Return True if a concept is visible in search results.

    A concept is search-visible exactly when it has at least one resolvable
    variant (coverage code blank / 0 / 1 / 2).
    """
    return bool(has_resolvable_variant)


def is_drug_template_match(clinical_category: str) -> bool:
    """Return True if the clinical category is a drug template match.

    Matches drug, vaccine, or radiopharm categories for pipeline targeting.
    """
    return clinical_category in {"drug", "vaccine", "radiopharm"}


def should_show_naming_warning(
    has_resolvable_variant: bool,
    naming_ok: bool,
) -> bool:
    """Return True if a naming-warning should be shown for the concept.

    A warning is shown when the concept is search-visible but its display name
    is not naming-ok.
    """
    return is_search_visible(has_resolvable_variant) and not naming_ok