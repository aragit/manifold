#!/usr/bin/env python3
"""Interactive before/after demo for the Tamin drug normalization pipeline."""

import json
import re
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

DEMO_DIR = Path(__file__).resolve().parent
# UPDATED: Pointing to the new v13 database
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

NON_BRAND_BRACKET_TOKENS = {"IU", "PFU"}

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
        # Map the actual demo_v13.db schema to what the UI expects
        old = pd.read_sql_query("""
            SELECT ws_srv_code as tamin_wsSrvCode, 
                   name as raw_tamin_name, 
                   g_srv_code as gSrvCode, 
                   coverage_text as category 
            FROM dirty_data
        """, connection)
        
        master = pd.read_sql_query("""
            SELECT concept_id as canonical_id, 
                   preferred_name, 
                   strength, 
                   clinical_category as category, 
                   is_searchable, 
                   '' as aliases,
                   concept_id as parent_concept_id
            FROM concepts
        """, connection)
        
        mapping = pd.read_sql_query("""
            SELECT ws_srv_code as tamin_wsSrvCode, 
                   concept_id as canonical_id 
            FROM variants
        """, connection)
    return old, master, mapping

@st.cache_data(show_spinner=False)
def build_parent_lookup(mapping):
    if "parent_concept_id" not in mapping.columns:
        return {
            str(canonical_id): str(canonical_id)
            for canonical_id in mapping["canonical_id"].dropna().unique()
        }

    lookup = {}
    for canonical_id, parent_id in zip(
        mapping["canonical_id"], mapping["parent_concept_id"]
    ):
        canonical_id = str(canonical_id)
        parent_id = str(parent_id).strip()
        if canonical_id not in lookup or (not lookup[canonical_id] and parent_id):
            lookup[canonical_id] = parent_id or canonical_id
    return lookup

def strength_regex(strength):
    text = str(strength).strip()
    if not text:
        return None
    parts = []
    for character in text:
        if character.isalpha():
            parts.append(r"\s*" + re.escape(character))
        elif character.isspace():
            parts.append(r"\s*")
        else:
            parts.append(re.escape(character))
    return "".join(parts)

def base_name_without_strength(preferred_name, strength):
    pattern = strength_regex(strength)
    name = str(preferred_name)
    if pattern:
        name = re.sub(pattern, " ", name, count=1, flags=re.IGNORECASE)
    name = re.sub(r"\s+", " ", name).strip()
    return name or str(preferred_name)

def extract_brand(raw_name):
    match = re.search(r"\[([^\]]+)\]", str(raw_name))
    return match.group(1).strip().title() if match else "Generic"

def matches_all_tokens(text_series, tokens):
    mask = pd.Series(True, index=text_series.index)
    for token in tokens:
        mask = mask & text_series.str.contains(
            token, case=False, na=False, regex=False
        )
    return mask

def extract_strength(raw_name):
    match = re.search(
        r"(\d+(?:\.\d+)?\s*(?:mg|g|ml|mcg|kg|iu|%|l)\b)",
        str(raw_name),
        flags=re.IGNORECASE,
    )
    return match.group(1) if match else "—"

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

    # FIXED: Replaced laggy st.selectbox with st.text_input for instant filtering
    query = st.text_input(
        "Search raw Tamin rows",
        value=default_value or "",
        key=f"{key_prefix}_old_search",
        placeholder="Type to instantly filter raw names...",
    )
    st.markdown("<br>", unsafe_allow_html=True)

    if not query:
        results = old.head(50) # Show top 50 by default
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
        placeholder="e.g., ACETAMINOPHEN, L-ARGININE, ABIRATERONE",
    ).strip()
    st.caption("Results update when you press Enter.")
    st.markdown("<br>", unsafe_allow_html=True)

    if not query:
        st.info("Type a drug name and press Enter to search.")
        return

    searchable = master[master["is_searchable"].astype(str).str.upper().isin(["TRUE", "1"])]
    tokens = query.split()
    name_match = matches_all_tokens(searchable["preferred_name"], tokens)
    
    # In demo_v13.db aliases column is empty, so we only match on name for now
    results = searchable[name_match]

    if results.empty:
        st.info("No drugs found.")
        return

    concept_count = len(results)
    st.success(
        f"Search for '{query}' returned {concept_count} unified concepts."
    )

    for _, row in results.iterrows():
        with st.container(border=True):
            st.markdown(f"### {row['preferred_name']}")
            badge = category_badge(row['category'])
            
            st.caption(f"ID: `{row['canonical_id']}` · Category: {badge}")
            st.markdown(f"**Strength:** {row['strength'] if row['strength'] else 'Not parsed'}")
            
            # Show mapped raw variants
            mapped_codes = mapping.loc[
                mapping["canonical_id"] == row["canonical_id"], "tamin_wsSrvCode"
            ].tolist()
            raw = old[old["tamin_wsSrvCode"].isin(mapped_codes)].copy()
            
            with st.expander(f"Show Mapped Tamin Codes ({len(raw)})"):
                if raw.empty:
                    st.caption("No mapped Tamin codes found.")
                    continue
                raw["brand"] = raw["raw_tamin_name"].map(extract_brand)
                st.dataframe(
                    raw[["tamin_wsSrvCode", "raw_tamin_name", "brand"]],
                    hide_index=True,
                    use_container_width=True,
                )


def main():
    st.sidebar.title("Tamin Pipeline Demo")
    mode = st.sidebar.radio(
        "Choose a system",
        ["Old System", "New System", "Side-by-Side"],
        index=2, # Default to Side-by-Side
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
                default_value="L-ARGININE",
            )
        with right:
            render_new(
                master,
                mapping,
                old,
                "compare",
                compact=True,
                default_query="L-ARGININE",
            )

if __name__ == "__main__":
    main()