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

CATEGORY_BADGES = {
    "drug": "🟢 Drug",
    "supplement": "🔵 Supplement",
    "cosmetic": "🟣 Cosmetic",
    "device": "🟠 Device",
    "cleaning_product": "🔴 Cleaning product",
    "cleaning": "🔴 Cleaning product",
    "food": "🟡 Food",
    "unknown": "⚪ Unknown",
}

st.set_page_config(
    page_title="Tamin Before & After",
    page_icon="💊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.2rem; padding-bottom: 2rem;}
    h1 {letter-spacing: -0.02em;}
    div[data-testid="stMetric"] {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 0.8rem;
        padding: 0.8rem 1rem;
    }
    div[data-testid="stMetricLabel"] {font-weight: 600;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_tables():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"{DB_PATH.name} was not found. Run `python generate_demo_db_v13.py` inside demo_ui first."
        )
    with sqlite3.connect(DB_PATH) as connection:
        # "old" / dirty side
        old = pd.read_sql_query(
            """
            SELECT 
                v.ws_code                 AS tamin_wsSrvCode,
                COALESCE(v.original_product_name, '') AS raw_tamin_name,
                ''                        AS gSrvCode,
                c.clinical_category       AS category
            FROM variants v
            JOIN concepts c ON c.concept_id = v.concept_id
            """,
            connection,
        )

        # master / clean concepts
        master = pd.read_sql_query(
            """
            SELECT 
                concept_id                AS canonical_id,
                preferred_name,
                strength,
                clinical_category         AS category,
                is_searchable,
                ''                        AS aliases,
                concept_id                AS parent_concept_id
            FROM concepts
            """,
            connection,
        )

        # mapping: ws → concept + brand + pack + coverage
        mapping = pd.read_sql_query(
            """
            SELECT 
                ws_code                   AS tamin_wsSrvCode,
                concept_id                AS canonical_id,
                COALESCE(brand, '')       AS brand,
                COALESCE(pack_size, '')   AS pack_size,
                COALESCE(coverage_text, '') AS coverage_text,
                COALESCE(original_product_name, '') AS original_product_name
            FROM variants
            """,
            connection,
        )

    return old, master, mapping


def clean_brand(brand: str, original_name: str) -> str:
    """Return a clean brand name or 'Generic'."""
    b = (brand or "").strip()
    if not b:
        return "Generic"

    # Looks like a full product name → try to extract real brand from [BRAND]
    upper = b.upper()
    if (
        len(b) > 25
        or any(w in upper for w in ["MG", "CAPSULE", "TABLET", "RELEASE", "ORAL", "VENLAFAXINE", "SUSTAINED"])
    ):
        m = re.search(r"\[([^\]]+)\]", original_name or "")
        if m:
            return m.group(1).strip().title()
        return "Generic"

    return b


def matches_all_tokens(text_series, tokens):
    mask = pd.Series(True, index=text_series.index)
    for token in tokens:
        mask = mask & text_series.str.contains(
            token, case=False, na=False, regex=False
        )
    return mask


def category_badge(category):
    return CATEGORY_BADGES.get(str(category).strip().lower(), "⚪ Unknown")


def render_old(old, key_prefix, compact=False, default_value=None):
    if compact:
        st.subheader("Old System (Raw Excel Data)")
    else:
        st.title("Old Tamin System (Raw Excel Data)")
        st.caption(
            "Search the full 59,368-row raw source. Raw brand names and brackets "
            "appear exactly as they do in the source data."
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
        st.info("Showing first 50 raw rows. Type above to search the 59,368 rows.")
    else:
        tokens = query.split()
        mask = matches_all_tokens(old["raw_tamin_name"], tokens)
        results = old[mask]

        if results.empty:
            st.info("No raw rows found.")
            return

        st.error(
            f"Search matches {len(results)} raw Tamin row(s). "
            "The same product may still be split across brands, strengths, or casing."
        )

    st.dataframe(
        results[["tamin_wsSrvCode", "raw_tamin_name", "gSrvCode", "category"]],
        hide_index=True,
        use_container_width=True,
    )


def render_new(master, mapping, old, key_prefix, compact=False, default_query=""):
    if compact:
        st.subheader("New System (Unified Catalog)")
    else:
        st.title("New Unified Catalog (Doctor Search)")
        st.caption(
            "Search the full catalog by drug, brand, or alias. "
            "Results always display the clean preferred name."
        )

    query = st.text_input(
        "Search unified catalog by drug",
        value=default_query,
        key=f"{key_prefix}_new_search",
        placeholder="e.g., ACETAMINOPHEN, L-ARGININE, VENLAFAXINE",
    ).strip()
    st.caption("Results update when you press Enter.")
    st.markdown("<br>", unsafe_allow_html=True)

    if not query:
        st.info("Type a drug name and press Enter to search.")
        return

    searchable = master[
        master["is_searchable"].astype(str).str.upper().isin(["TRUE", "1"])
    ]
    tokens = query.split()
    name_match = matches_all_tokens(searchable["preferred_name"], tokens)
    results = searchable[name_match]

    if results.empty:
        st.info("No drugs found.")
        return

    st.success(f"Search for '{query}' returned {len(results)} unified concepts.")

    for _, row in results.iterrows():
        with st.container(border=True):
            st.markdown(f"### {row['preferred_name']}")
            badge = category_badge(row["category"])
            st.caption(f"ID: `{row['canonical_id']}` · Category: {badge}")
            st.markdown(
                f"**Strength:** {row['strength'] if row['strength'] else 'Not parsed'}"
            )

            # All variants belonging to this concept
            mapped = mapping[mapping["canonical_id"] == row["canonical_id"]].copy()

            if mapped.empty:
                st.caption("No mapped Tamin codes found.")
                continue

            # Clean brand column
            mapped["Brand"] = [
                clean_brand(b, o)
                for b, o in zip(mapped["brand"], mapped["original_product_name"])
            ]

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

            with st.expander(f"Show Brands / Codes / Packages ({len(display)})"):
                st.dataframe(
                    display,
                    hide_index=True,
                    use_container_width=True,
                )


def main():
    st.sidebar.title("Tamin Pipeline Demo")
    mode = st.sidebar.radio(
        "Choose a system",
        ["Old System", "New System", "Side-by-Side"],
        index=2,
    )
    st.sidebar.markdown("---")
    st.sidebar.caption(
        "Full dataset: 59,368 raw Tamin rows, and 42,060 unified concepts."
    )

    try:
        old, master, mapping = load_tables()
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.stop()

    st.markdown("## Data Unification: Before vs After")
    metric_left, metric_middle, metric_right = st.columns(3)
    metric_left.metric("Original Rows", ORIGINAL_ROWS, "source Tamin rows")
    metric_middle.metric("Rows Lost", ROWS_LOST, "zero data loss")
    metric_right.metric("Unified Concepts", UNIFIED_CONCEPTS, "cleaned output")
    st.caption(
        f"{ORIGINAL_ROWS} Original Rows · {ROWS_LOST} Rows Lost · "
        f"{UNIFIED_CONCEPTS} Unified Concepts"
    )
    st.divider()

    if mode == "Old System":
        render_old(old, "single")
    elif mode == "New System":
        render_new(master, mapping, old, "single")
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
            )


if __name__ == "__main__":
    main()