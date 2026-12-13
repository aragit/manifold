"""Policy functions for search eligibility and naming warnings."""

from __future__ import annotations


def is_search_visible(in_scope: bool, has_resolvable_variant: bool) -> bool:
    """Return True if a concept is visible in search results.

    A concept is search-visible exactly when it is in scope AND has at least
    one resolvable variant (coverage code blank / 0 / 1 / 2).
    """
    return bool(in_scope and has_resolvable_variant)


def should_show_naming_warning(
    in_scope: bool,
    naming_ok: bool,
    has_resolvable_variant: bool,
) -> bool:
    """Return True if a naming-warning should be shown for the concept.

    A warning is shown when the concept is search-visible but its display name
    is not naming-ok.
    """
    return is_search_visible(in_scope, has_resolvable_variant) and not naming_ok