
#!/usr/bin/env python3
"""Interactive before/after demo for the Tamin drug normalization pipeline."""

import re
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st


DEMO_DIR = Path(__file__).resolve().parent
DB_PATH = DEMO_DIR / "demo_v13.db"

ORIGINAL_ROWS = "59,368"
ROWS_LOST = "0"
UNIFIED_CONCEPTS = "42,060"


# ---------------------------------------------------------------------
# CATEGORY DEFINITIONS
#
# Multiple pipeline category names can map to one user-facing category.
# This keeps the UI consistent across the different classification stages.
# ---------------------------------------------------------------------

CATEGORY_GROUPS = {
    "drug": {
        "label": "🟢 Drug",
        "aliases": {
            "drug",
            "medicine",
            "medication",
            "in_scope_drug",
        },
    },
    "vaccine_biologic": {
        "label": "💉 Vaccine / Biologic",
        "aliases": {
            "vaccine",
            "vaccine_biologic",
            "biologic",
        },
    },
    "radiopharmaceutical": {
        "label": "☢️ Radiopharmaceutical",
        "aliases": {
            "radiopharm",
            "radiopharmaceutical",
            "radio",
        },
    },
    "supplement": {
        "label": "🔵 Supplement",
        "aliases": {
            "supplement",
            "supplement_food",
        },
    },
    "cosmetic": {
        "label": "🟣 Cosmetic / Personal Care",
        "aliases": {
            "cosmetic",
            "cosmetic_personal_care",
            "beauty",
        },
    },
    "device": {
        "label": "🟠 Medical Device / Supply",
        "aliases": {
            "device",
            "medical_device",
        },
    },
    "cleaning_product": {
        "label": "🔴 Cleaning Product",
        "aliases": {
            "cleaning",
            "cleaning_product",
            "household",
        },
    },
    "food": {
        "label": "🟡 Food / Nutrition",
        "aliases": {
            "food",
        },
    },
    "veterinary": {
        "label": "🐾 Veterinary",
        "aliases": {
            "veterinary",
        },
    },
    "unknown": {
        "label": "⚪ Unknown / Review",
        "aliases": {
            "unknown",
            "unknown_non_drug",
        },
    },
    "other": {
        "label": "⚫ Other / Unmapped",
        "aliases": set(),
    },
}


# Build reverse mapping:
# internal pipeline category -> UI category.
CATEGORY_ALIAS_TO_GROUP = {
    alias: group_key
    for group_key, config in CATEGORY_GROUPS.items()
    for alias in config["aliases"]
}


# Every internal category gets the icon and label of its UI category.
CATEGORY_BADGES = {
    alias: CATEGORY_GROUPS[group_key]["label"]
    for alias, group_key in CATEGORY_ALIAS_TO_GROUP.items()
}


# ---------------------------------------------------------------------
# STREAMLIT CONFIGURATION
# ---------------------------------------------------------------------

st.set_page_config(
    page_title="Tamin Before & After",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="expanded",
)


st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2rem;
    }

    h1 {
        letter-spacing: -0.02em;
    }

    div[data-testid="stMetric"] {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 0.8rem;
        padding: 0.8rem 1rem;
    }

    div[data-testid="stMetricLabel"] {
        font-weight: 600;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------
# DATABASE
# ---------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def load_tables():

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"{DB_PATH.name} was not found. "
            "Run `python generate_demo_db_v13.py` inside demo_ui first."
        )

    with sqlite3.connect(DB_PATH) as connection:

        # Old / dirty side
        old = pd.read_sql_query(
            """
            SELECT
                v.ws_code AS tamin_wsSrvCode,
                COALESCE(v.original_product_name, '') AS raw_tamin_name,
                '' AS gSrvCode,
                c.clinical_category AS category
            FROM variants v
            JOIN concepts c ON c.concept_id = v.concept_id
            """,
            connection,
        )

        # New / unified concepts
        master = pd.read_sql_query(
            """
            SELECT
                concept_id AS canonical_id,
                preferred_name,
                ingredients,
                strength,
                clinical_category AS category,
                is_searchable,
                '' AS aliases,
                concept_id AS parent_concept_id
            FROM concepts
            """,
            connection,
        )

        # Original Tamin code -> unified concept mapping
        mapping = pd.read_sql_query(
            """
            SELECT
                ws_code AS tamin_wsSrvCode,
                concept_id AS canonical_id,
                COALESCE(brand, '') AS brand,
                COALESCE(pack_size, '') AS pack_size,
                COALESCE(coverage_text, '') AS coverage_text,
                COALESCE(original_product_name, '') AS original_product_name
            FROM variants
            """,
            connection,
        )

    return old, master, mapping


# ---------------------------------------------------------------------
# CATEGORY NORMALIZATION
# ---------------------------------------------------------------------

def normalize_category(category: str) -> str:
    """
    Normalize pipeline category names into UI category groups.

    Missing categories become unknown.
    Unrecognized categories become other.
    """

    if category is None or pd.isna(category):
        return "unknown"

    value = str(category).strip().casefold()

    if not value:
        return "unknown"

    return CATEGORY_ALIAS_TO_GROUP.get(value, "other")


def category_badge(category: str) -> str:
    """Return the appropriate category badge."""

    group = normalize_category(category)

    return CATEGORY_GROUPS[group]["label"]


# ---------------------------------------------------------------------
# CATEGORY FILTER SIDEBAR
# ---------------------------------------------------------------------

def render_category_filter():
    """
    Render category filters in the sidebar.

    All Categories:
        Includes every available category.

    Individual categories:
        Enabled when All Categories is unchecked.

    Returns:
        selected_categories: set of normalized UI categories
        all_categories: bool
    """

    st.sidebar.markdown("---")

    st.sidebar.subheader("Filter by Product Category")

    st.sidebar.caption(
        "Choose which product categories appear "
        "in the New System search results."
    )

    # Distinct checkbox for selecting all categories.
    all_categories = st.sidebar.checkbox(
        "🌐 All Categories",
        value=True,
        key="filter_all_categories",
    )

    st.sidebar.caption(
        "Uncheck All Categories to select individual categories."
    )

    st.sidebar.markdown("---")

    selected_categories = set()

    for group_key, config in CATEGORY_GROUPS.items():

        # Individual category checkbox.
        # All are selected initially.
        selected = st.sidebar.checkbox(
            config["label"],
            value=True,
            disabled=all_categories,
            key=f"filter_category_{group_key}",
        )

        if all_categories or selected:
            selected_categories.add(group_key)

    return selected_categories, all_categories


# ---------------------------------------------------------------------
# BRAND CLEANING
# ---------------------------------------------------------------------

def clean_brand(brand: str, original_name: str) -> str:
    """Return a clean brand name or Generic."""

    b = (brand or "").strip()

    if not b:
        return "Generic"

    upper = b.upper()

    # Looks like a complete product name.
    # Try to extract the actual brand from [BRAND].
    if (
        len(b) > 25
        or any(
            w in upper
            for w in [
                "MG",
                "CAPSULE",
                "TABLET",
                "RELEASE",
                "ORAL",
                "VENLAFAXINE",
                "SUSTAINED",
            ]
        )
    ):
        m = re.search(
            r"\[([^\]]+)\]",
            original_name or "",
        )

        if m:
            return m.group(1).strip().title()

        return "Generic"

    return b


# ---------------------------------------------------------------------
# TEXT SEARCH
# ---------------------------------------------------------------------

def _norm_query_text(value: str) -> str:
    return " ".join(str(value or "").upper().split()).strip()


def _load_search_synonym_helpers():
    """Load approved synonym expansion; fail closed to plain normalized search."""
    try:
        from drug_eval.search_synonyms import build_query_predicate_tokens, norm_text
        return build_query_predicate_tokens, norm_text
    except Exception:
        def _build(tokens_text: str):
            base = _norm_query_text(tokens_text)
            return [[t for t in base.split() if t]] if base else []
        return _build, _norm_query_text


_BUILD_QUERY_PREDICATES, _NORM_TEXT = _load_search_synonym_helpers()


def matches_all_tokens(text_series, tokens):
    """Match every search token against the text (case-insensitive)."""

    mask = pd.Series(
        True,
        index=text_series.index,
    )

    for token in tokens:
        mask = mask & text_series.str.contains(
            token,
            case=False,
            na=False,
            regex=False,
        )

    return mask


def _matches_token_groups(text_series: pd.Series, token_groups: list[list[str]]) -> pd.Series:
    """OR of AND-token groups (for synonym/spelling query expansion)."""
    if not token_groups:
        return pd.Series(False, index=text_series.index)
    mask = pd.Series(False, index=text_series.index)
    for tokens in token_groups:
        if not tokens:
            continue
        mask = mask | matches_all_tokens(text_series, tokens)
    return mask


# ---------------------------------------------------------------------
# OLD SYSTEM
# ---------------------------------------------------------------------

def render_old(
    old,
    key_prefix,
    compact=False,
    default_value=None,
):

    if compact:
        st.subheader("Old System (Raw Excel Data)")
    else:
        st.title("Old Tamin System (Raw Excel Data)")

        st.caption(
            "Search the full 59,368-row raw source. "
            "Raw brand names and brackets appear exactly "
            "as they do in the source data."
        )

    query = st.text_input(
        "Search raw Tamin rows",
        value=default_value or "",
        key=f"{key_prefix}_old_search",
        placeholder="Type to instantly filter raw names...",
    )

    st.markdown("<br>", unsafe_allow_html=True)

    if not query:

        results = old.head(50)

        st.info(
            "Showing first 50 raw rows. "
            "Type above to search the 59,368 rows."
        )

    else:

        tokens = query.split()

        mask = matches_all_tokens(
            old["raw_tamin_name"],
            tokens,
        )

        results = old[mask]

        if results.empty:
            st.info("No raw rows found.")
            return

        st.error(
            f"Search matches {len(results)} raw Tamin row(s). "
            "The same product may still be split across "
            "brands, strengths, or casing."
        )

    st.dataframe(
        results[
            [
                "tamin_wsSrvCode",
                "raw_tamin_name",
                "gSrvCode",
                "category",
            ]
        ],
        hide_index=True,
        use_container_width=True,
    )


# ---------------------------------------------------------------------
# NEW SYSTEM
# ---------------------------------------------------------------------

def render_new(
    master,
    mapping,
    old,
    key_prefix,
    compact=False,
    default_query="",
    selected_categories=None,
    all_categories=True,
):

    if compact:

        st.subheader("New System (Unified Catalog)")

    else:

        st.title("New Unified Catalog (Doctor Search)")

        st.caption(
            "Search the full catalog by drug, brand, or alias. "
            "Results always display the clean preferred name."
        )

    # Search input
    query = st.text_input(
        "Search unified catalog by drug",
        value=default_query,
        key=f"{key_prefix}_new_search",
        placeholder="e.g., ACETAMINOPHEN, L-ARGININE, VENLAFAXINE",
    ).strip()

    st.caption("Results update when you press Enter.")

    st.markdown("<br>", unsafe_allow_html=True)

    # -------------------------------------------------------------
    # 1. Preserve original doctor-search eligibility.
    # -------------------------------------------------------------

    searchable = master[
        master["is_searchable"]
        .astype(str)
        .str.upper()
        .isin(["TRUE", "1"])
    ].copy()

    # -------------------------------------------------------------
    # 2. Normalize pipeline categories.
    # -------------------------------------------------------------

    searchable["_category_group"] = (
        searchable["category"]
        .map(normalize_category)
    )

    # -------------------------------------------------------------
    # 3. Apply selected category filters.
    # -------------------------------------------------------------

    if not all_categories:

        selected_categories = selected_categories or set()

        if not selected_categories:

            st.warning(
                "No product categories selected. "
                "Select at least one category in the sidebar."
            )

            return

        searchable = searchable[
            searchable["_category_group"].isin(
                selected_categories
            )
        ]

    # -------------------------------------------------------------
    # 4. Search (preferred_name + ingredients + approved aliases/variants).
    #    Query expansion is bidirectional for approved synonym/spelling
    #    groups only; clinical identity and eligibility are unchanged.
    # -------------------------------------------------------------

    if not query:

        st.info(
            "Type a drug name and press Enter to search."
        )

        return

    token_groups = _BUILD_QUERY_PREDICATES(query)
    if not token_groups:
        st.info("Type a drug name and press Enter to search.")
        return

    name_match = _matches_token_groups(
        searchable["preferred_name"].map(_NORM_TEXT),
        token_groups,
    )
    ing_match = _matches_token_groups(
        searchable["ingredients"].fillna("").map(_NORM_TEXT),
        token_groups,
    )

    # Alias search (approved synonym/orthographic aliases stored in demo DB).
    alias_match = pd.Series(False, index=searchable.index)
    try:
        with sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True) as _conn:
            alias_ids: set[str] = set()
            for toks in token_groups:
                # AND tokens within an alias string; OR across groups.
                clauses = " AND ".join(["upper(alias) LIKE ?" for _ in toks])
                params = [f"%{tok}%" for tok in toks]
                rows = _conn.execute(
                    f"SELECT DISTINCT concept_id FROM aliases WHERE {clauses}",
                    params,
                ).fetchall()
                alias_ids.update(r[0] for r in rows)
        if alias_ids:
            alias_match = searchable["canonical_id"].isin(alias_ids)
    except Exception:
        # Fail closed: keep name/ingredient matches only.
        alias_match = pd.Series(False, index=searchable.index)

    results = searchable[name_match | ing_match | alias_match].drop_duplicates(
        subset=["canonical_id"]
    )

    if results.empty:

        st.info(
            "No searchable concepts matched your search "
            "and selected product categories."
        )

        return

    st.success(
        f"Search for '{query}' returned "
        f"{len(results):,} unified concepts."
    )

    # -------------------------------------------------------------
    # 5. Display unified concepts and their original variants.
    # -------------------------------------------------------------

    for _, row in results.iterrows():

        with st.container(border=True):

            st.markdown(
                f"### {row['preferred_name']}"
            )

            badge = category_badge(
                row["category"]
            )

            st.caption(
                f"ID: `{row['canonical_id']}` "
                f"· Category: {badge}"
            )

            st.markdown(
                f"**Strength:** "
                f"{row['strength'] if row['strength'] else 'Not parsed'}"
            )

            # Find all original variants belonging to this concept.
            mapped = mapping[
                mapping["canonical_id"] == row["canonical_id"]
            ].copy()

            if mapped.empty:

                st.caption(
                    "No mapped Tamin codes found."
                )

                continue

            # Clean brand values.
            mapped["Brand"] = [
                clean_brand(b, o)
                for b, o in zip(
                    mapped["brand"],
                    mapped["original_product_name"],
                )
            ]

            # Display variant information.
            display = mapped[
                [
                    "tamin_wsSrvCode",
                    "Brand",
                    "pack_size",
                    "coverage_text",
                    "original_product_name",
                ]
            ].rename(
                columns={
                    "tamin_wsSrvCode": "Tamin Code",
                    "pack_size": "Package Size",
                    "coverage_text": "Coverage",
                    "original_product_name": "Original Name",
                }
            )

            with st.expander(
                f"Show Brands / Codes / Packages ({len(display)})"
            ):

                st.dataframe(
                    display,
                    hide_index=True,
                    use_container_width=True,
                )


# ---------------------------------------------------------------------
# MAIN APPLICATION
# ---------------------------------------------------------------------

def main():

    # -------------------------------------------------------------
    # Sidebar: system selection and dataset information.
    # -------------------------------------------------------------

    st.sidebar.title(
        "Tamin Pipeline Demo"
    )

    mode = st.sidebar.radio(
        "Choose a system",
        [
            "Old System",
            "New System",
            "Side-by-Side",
        ],
        index=2,
    )

    st.sidebar.markdown("---")

    st.sidebar.caption(
        "Full dataset: 59,368 raw Tamin rows, "
        "and 42,060 unified concepts."
    )

    # Load database.
    try:

        old, master, mapping = load_tables()

    except FileNotFoundError as exc:

        st.error(str(exc))
        st.stop()

    # -------------------------------------------------------------
    # Sidebar: product category filters.
    # -------------------------------------------------------------

    selected_categories, all_categories = (
        render_category_filter()
    )

    # -------------------------------------------------------------
    # Main page: dataset metrics.
    # -------------------------------------------------------------

    st.markdown(
        "## Data Unification: Before vs After"
    )

    metric_left, metric_middle, metric_right = (
        st.columns(3)
    )

    metric_left.metric(
        "Original Rows",
        ORIGINAL_ROWS,
        "source Tamin rows",
    )

    metric_middle.metric(
        "Rows Lost",
        ROWS_LOST,
        "zero data loss",
    )

    metric_right.metric(
        "Unified Concepts",
        UNIFIED_CONCEPTS,
        "cleaned output",
    )

    st.caption(
        f"{ORIGINAL_ROWS} Original Rows · "
        f"{ROWS_LOST} Rows Lost · "
        f"{UNIFIED_CONCEPTS} Unified Concepts"
    )

    st.divider()

    # -------------------------------------------------------------
    # Mode 1: Old System.
    # -------------------------------------------------------------

    if mode == "Old System":

        render_old(
            old,
            "single",
        )

    # -------------------------------------------------------------
    # Mode 2: New System.
    # -------------------------------------------------------------

    elif mode == "New System":

        render_new(
            master,
            mapping,
            old,
            "single",
            selected_categories=selected_categories,
            all_categories=all_categories,
        )

    # -------------------------------------------------------------
    # Mode 3: Side-by-Side.
    #
    # Category filters affect ONLY the New System.
    # Original Tamin data remains unfiltered.
    # -------------------------------------------------------------

    else:

        left, right = st.columns(2)

        with left:

            render_old(
                old,
                "compare",
                compact=True,
                default_value="VENLAFAXINE",
            )

        with right:

            render_new(
                master,
                mapping,
                old,
                "compare",
                compact=True,
                default_query="VENLAFAXINE",
                selected_categories=selected_categories,
                all_categories=all_categories,
            )


if __name__ == "__main__":
    main()
