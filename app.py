"""Streamlit dashboard for the fictional Geospatial Site Selector."""

from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from data.generate_data import generate_region
from src.evaluation import (
    duplicate_site_increment,
    independent_union_check,
    no_affordable_result,
    radius_scenarios,
    scenario_table,
)
from src.model import (
    baseline_coverage,
    candidate_metrics,
    compute_distance_table,
    coverage_mask,
    euclidean_gap_analysis,
    greedy_select,
    lowest_cost_baseline,
    selection_summary,
)
from src.preprocessing import distance_quality, validate_region
from src.visualization import (
    composition_figure,
    demand_distribution_figure,
    frontier_figure,
    region_map_figure,
)
from src.workflow import (
    DEFAULT_SETTINGS,
    filter_results,
    reset_settings,
    results_to_csv,
    settings_changes,
    settings_to_json,
)

WORKFLOW_STEPS = ["1 · Inputs", "2 · Preparation", "3 · Analysis", "4 · Evaluation", "5 · Compare"]

st.set_page_config(
    page_title="Geospatial Site Selector", page_icon="◆", layout="wide", initial_sidebar_state="expanded"
)
st.markdown("""<style>
[data-testid="stMainBlockContainer"]{padding-top:3.75rem!important}
.simulation-label {
    display:inline-flex;
    align-items:center;
    width:fit-content;
    max-width:100%;
    color:#42DCE8;
    background:rgba(66,220,232,.08);
    border:1px solid rgba(66,220,232,.35);
    border-radius:999px;
    padding:7px 16px;
    font-size:11px;
    line-height:1.4;
    font-weight:700;
    letter-spacing:1.25px;
    text-transform:uppercase;
    white-space:normal;
    overflow-wrap:anywhere;
    margin:0 0 20px;
}
h1 {
    color:#F8FAFC!important;
    font-size:clamp(24px,4vw,44px)!important;
    font-weight:800!important;
    line-height:1.18!important;
    margin:0 0 8px!important;
    max-width:980px;
}
</style>""",unsafe_allow_html=True)
st.markdown(
    """
<style>
:root {
    --navy: #080C16; --panel: rgba(16, 24, 39, 0.84); --cyan: #42DCE8;
    --orange: #FFAD66; --heading: #F4F8FB; --muted: #A9BACA;
    --border: rgba(66, 220, 232, 0.22);
}
.stApp { background: var(--navy); color: var(--heading); }
[data-testid="stMainBlockContainer"] { max-width: 1500px; padding-top: 2rem; padding-bottom: 4rem; }
[data-testid="stSidebar"] { background: #0C1320; border-right: 1px solid var(--border); }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 1rem; }
html, body, [class*="css"] {
    font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; font-size: 16px; line-height: 1.6;
}
h1, h2, h3 { color: var(--heading); letter-spacing: -0.025em; line-height: 1.15; }
h1 { font-size: clamp(2.25rem, 4vw, 4.4rem); max-width: 980px; margin-bottom: 0.7rem; }
h2 { font-size: clamp(1.55rem, 2.3vw, 2.15rem); margin-top: 1.4rem; }
h3 { font-size: 1.15rem; }
p, li { color: #C5D1DD; }
.simulation-label {
    display: inline-block; color: var(--cyan); border: 1px solid var(--border); border-radius: 999px;
    padding: 0.25rem 0.72rem; font-size: 0.77rem; font-weight: 700;
    letter-spacing: 0.09em; text-transform: uppercase; margin-bottom: 1.25rem;
}
.lede { font-size: 1.16rem; max-width: 790px; color: #C5D1DD; }
.action-note { color: var(--cyan); font-weight: 650; margin: 0.5rem 0 1.4rem; }
.run-stamp {
    color: var(--muted); font-size: 0.84rem; font-variant-numeric: tabular-nums;
    border-top: 1px solid var(--border); padding-top: 0.9rem; margin-top: 1.5rem;
}
[data-testid="stMetric"] {
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
    padding: 1rem 1.1rem; min-height: 142px;
}
[data-testid="stMetricLabel"] { color: #B7C6D4; font-size: 0.88rem; }
[data-testid="stMetricValue"] { color: var(--heading); font-size: 2rem; font-variant-numeric: tabular-nums; }
[data-testid="stMetricDelta"] { font-size: 0.78rem; }
[data-testid="stDataFrame"], [data-testid="stPlotlyChart"], [data-testid="stExpander"] {
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
}
[data-testid="stPlotlyChart"] { padding: 0.3rem; overflow: hidden; }
[data-testid="stExpander"] { padding: 0 0.7rem; }
[data-testid="stRadio"] > div { gap: 0.45rem; }
[data-testid="stRadio"] label {
    background: rgba(16, 24, 39, 0.72); border: 1px solid transparent;
    padding: 0.55rem 0.8rem; border-radius: 8px;
}
[data-testid="stRadio"] label:has(input:checked) {
    border-color: var(--cyan); background: rgba(66, 220, 232, 0.09);
}
.stButton button, .stDownloadButton button {
    min-height: 44px; border-radius: 8px; border: 1px solid var(--border);
    background: #132333; color: var(--heading); font-weight: 650;
    transition: background-color 160ms ease-out, border-color 160ms ease-out;
}
.stButton button:hover, .stDownloadButton button:hover {
    background: #193142; border-color: var(--cyan); color: var(--heading);
}
.stButton button[kind="primary"] { background: var(--cyan); color: #071217; }
.stButton button[kind="primary"] p,
.stButton button[kind="primary"] span { color: #071217; }
.stButton button[kind="primary"]:hover,
.stButton button[kind="primary"]:hover p,
.stButton button[kind="primary"]:hover span { background: #7BE8F0; color: #071217; }
button:focus-visible, a:focus-visible, input:focus-visible, [tabindex]:focus-visible {
    outline: 3px solid var(--cyan) !important; outline-offset: 3px !important;
}
[role="dialog"] { max-height: 86vh; overflow-y: auto; }
.decision-callout {
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
    padding: 1rem 1.2rem; margin: 0.5rem 0 1rem;
}
.decision-callout strong { color: var(--heading); }
hr { border-color: var(--border) !important; }
@media (max-width: 700px) {
    [data-testid="stMainBlockContainer"] { padding: 4.5rem 0.85rem 3rem; }
    [data-testid="stHorizontalBlock"] { flex-direction: column; }
    [data-testid="stColumn"] { width: 100% !important; flex: 1 1 100% !important; min-width: 0 !important; }
    [data-testid="stRadio"] > div { flex-direction: column; }
    h1 { font-size: 2.35rem; }
}
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation-duration: 0.01ms !important; transition-duration: 0.01ms !important;
        scroll-behavior: auto !important;
    }
}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Building the road graph and computing shortest paths…")
def load_run(seed: int, n_households: int):
    """Cache graph and all-pairs site-to-cell distances by data inputs only."""
    region = generate_region(seed=seed, n_households=n_households)
    validate_region(region)
    distances = compute_distance_table(region)
    return region, distances


def open_compare() -> None:
    st.session_state.workflow = "5 · Compare"


def open_analysis() -> None:
    st.session_state.workflow = "3 · Analysis"


def open_case() -> None:
    st.session_state.show_case = True


def close_case() -> None:
    st.session_state.show_case = False


def generate_sample() -> None:
    st.session_state.active_seed = int(st.session_state.seed_input)
    st.session_state.active_households = int(st.session_state.households_input)


def restore_default_scenario() -> None:
    defaults = reset_settings()
    st.session_state.active_seed = defaults["seed"]
    st.session_state.active_households = defaults["n_households"]
    st.session_state.seed_input = defaults["seed"]
    st.session_state.households_input = defaults["n_households"]
    st.session_state.radius_input = defaults["radius"]
    st.session_state.budget_input = defaults["budget"]
    st.session_state.workflow = "5 · Compare"
    st.session_state.result_filter = defaults["result_filter"]
    st.session_state.selected_candidate = defaults["selected_candidate"]


def reset_all() -> None:
    restore_default_scenario()
    st.session_state.workflow = DEFAULT_SETTINGS["workflow"]
    st.session_state.show_case = False


def select_candidate() -> None:
    st.session_state.selected_candidate = st.session_state.candidate_select


for key, value in (
    ("active_seed", DEFAULT_SETTINGS["seed"]),
    ("active_households", DEFAULT_SETTINGS["n_households"]),
    ("workflow", DEFAULT_SETTINGS["workflow"]),
    ("show_case", False),
    ("selected_candidate", DEFAULT_SETTINGS["selected_candidate"]),
):
    st.session_state.setdefault(key, value)

with st.sidebar:
    st.markdown("### Experiment controls")
    st.caption("The region changes only when you explicitly generate a sample.")
    st.number_input("Random seed", min_value=1, max_value=999_999, value=42, key="seed_input")
    st.selectbox(
        "Dataset scale",
        options=[300, 500, 625],
        index=1,
        format_func=lambda value: f"{value:,} household clusters",
        key="households_input",
    )
    st.button("Generate fixed region", on_click=generate_sample, width="stretch")
    st.divider()
    st.slider("Travel radius (km)", min_value=1, max_value=10, value=3, step=1, key="radius_input")
    st.slider(
        "Site budget (thousand USD)",
        min_value=100,
        max_value=1_500,
        value=900,
        step=50,
        format="$%dk",
        key="budget_input",
    )
    st.button(
        "One-click default scenario",
        on_click=restore_default_scenario,
        width="stretch",
        help="Restore seed 42, 500 clusters, a 3 km radius, and a $900k budget.",
    )
    st.button("Reset everything", on_click=reset_all, width="stretch")
    st.divider()
    st.caption(
        "Fictional geography and households only. Coverage is a geometric planning measure, "
        "not revenue, demand capture, or a construction recommendation."
    )

region, distances = load_run(int(st.session_state.active_seed), int(st.session_state.active_households))
radius = int(st.session_state.radius_input)
budget = int(st.session_state.budget_input)
selection = greedy_select(region, distances, radius, budget)
summary = selection_summary(region, distances, radius, selection)
selection_at_6 = greedy_select(region, distances, 6, budget)
summary_at_6 = selection_summary(region, distances, 6, selection_at_6)
metrics = candidate_metrics(region, distances, radius)
selected_id = st.session_state.selected_candidate
selected_metrics = metrics.loc[metrics["site_id"] == selected_id].iloc[0]
selected_site = region.candidates.loc[region.candidates["site_id"] == selected_id].iloc[0]
base_mask, _ = baseline_coverage(region, distances, radius)
selected_raw_mask = coverage_mask(distances, [selected_id], radius)
selected_incremental_mask = selected_raw_mask & ~base_mask
opposite_mask = (
    selected_incremental_mask & region.households["river_side"].ne(selected_site["river_side"]).to_numpy()
)
coverage = region.households.drop(columns="node").copy()
coverage["distance_to_selected_km"] = distances.loc[selected_id].to_numpy()
coverage["covered_by_existing"] = base_mask
coverage["covered"] = selection.covered_mask
coverage["opposite_bank_selected"] = opposite_mask


@st.dialog("Geospatial Site Selector · Case study", width="large", on_dismiss=close_case)
def show_case_study() -> None:
    at_03 = selection_summary(region, distances, 3, greedy_select(region, distances, 3, budget))
    at_06 = selection_summary(region, distances, 6, greedy_select(region, distances, 6, budget))
    st.markdown("## Executive summary")
    st.write(
        f"This educational simulation asks which candidate sites add the most uniquely covered "
        f"households per dollar on a fictional road network. With a {radius} km radius and "
        f"${budget}k budget, the greedy plan selects {summary['selected_site_count']} candidates "
        f"and adds {summary['incremental_households']:,} households beyond existing branches. "
        f"Total coverage is {summary['coverage_rate']:.2%}; {summary['underserved_households']:,} "
        f"households remain underserved."
    )
    st.markdown("## Problem")
    st.write(
        "A site near many households may be a poor incremental choice if existing branches "
        "already cover them. Rivers can also make straight-line distance misleading. The "
        "experiment therefore uses shortest road paths and counts every household once across "
        "existing branches and selected candidates."
    )
    st.markdown("## Data")
    st.write(
        f"The fixed region uses seed {st.session_state.active_seed}, a 25×25 km road grid, "
        f"{len(region.households):,} demand cells, {int(region.households['households'].sum()):,} "
        f"households, four existing branches, and 12 candidates. A river separates the east and "
        f"west banks except for crossings at y=6 and y=18 km. Candidate costs are in thousand USD."
    )
    st.markdown("## Method")
    st.write(
        "NetworkX Dijkstra shortest paths measure each site-to-cell road distance. Cells within "
        "the radius form sets. Existing coverage is computed first; each candidate is evaluated "
        "by its uncovered incremental households. The greedy algorithm repeatedly selects the "
        "affordable candidate with the highest incremental households per cost. A lowest-cost-first "
        "baseline uses the same distances, budget, and union-counting rules."
    )
    st.markdown("## Measured results")
    comparison = pd.DataFrame(
        [
            {"Radius": "3 km", **at_03},
            {"Radius": "6 km", **at_06},
        ]
    )
    display = comparison[
        [
            "Radius",
            "selected_site_count",
            "total_cost_thousands",
            "incremental_households",
            "coverage_rate",
            "underserved_households",
        ]
    ].copy()
    display["coverage_rate"] = display["coverage_rate"].map(lambda value: f"{value:.2%}")
    display.columns = [
        "Radius",
        "Sites",
        "Cost ($k)",
        "Incremental households",
        "Coverage",
        "Underserved households",
    ]
    st.dataframe(display, hide_index=True, width="stretch")
    st.write(
        f"The 3 km plan selects {at_03['selected_site_count']} sites and covers "
        f"{at_03['covered_households']:,} households in total. The 6 km plan selects "
        f"{at_06['selected_site_count']} sites and covers {at_06['covered_households']:,}. "
        f"These are geometric counts, not predicted customers or revenue."
    )
    st.markdown("## Limitations")
    st.write(
        "The region is fictional and omits congestion, travel time, public transport, zoning, "
        "land price variation, competition, and behavior. Road edges have equal one-kilometer "
        "cost. Greedy selection is transparent but not guaranteed to find the global optimum. "
        "Unreachable nodes, no-affordable budgets, and duplicate coverage are handled explicitly."
    )
    st.markdown("## Guided experiment")
    st.write(
        "Compare 3 km and 6 km under the same budget and fixed distances. Inspect the candidate "
        "frontier and opposite-bank clusters. Evaluation also contrasts straight-line and road "
        "coverage to show where a simpler distance method performs poorly across the river."
    )
    if st.button("Close case study", type="primary"):
        close_case()
        st.rerun()


if st.session_state.show_case:
    show_case_study()

st.markdown(
    '<div class="simulation-label">SYNTHETIC DEMONSTRATION · EDUCATIONAL SIMULATION</div>',
    unsafe_allow_html=True,
)
st.title("Geospatial Site Selector")
header_left, header_right = st.columns([3.2, 1.1], vertical_alignment="center")
with header_left:
    st.markdown(
        '<p class="lede">Explore a location decision: which candidate sites add the most '
        "uniquely covered households per dollar when roads and a river shape accessibility?</p>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p class="action-note">First action → compare 3 km and 6 km coverage.</p>', unsafe_allow_html=True
    )
with header_right:
    st.button("View Case Study", on_click=open_case, width="stretch")
    st.button("Open guided experiment", on_click=open_compare, type="primary", width="stretch")

st.radio("Workflow", WORKFLOW_STEPS, horizontal=True, key="workflow", label_visibility="collapsed")
st.markdown(
    f'<div class="run-stamp">Fixed region · seed {st.session_state.active_seed} · '
    f"{len(region.households):,} demand cells · radius {radius} km · budget ${budget}k</div>",
    unsafe_allow_html=True,
)
workflow = st.session_state.workflow

if workflow == "1 · Inputs":
    st.subheader("Coverage at a glance")
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric(
        "Incremental households · count",
        f"{summary['incremental_households']:,}",
        delta=f"{summary['incremental_households'] - summary_at_6['incremental_households']:+,} vs 6 km",
        delta_color="off",
    )
    kpi2.metric(
        "Total coverage · household share",
        f"{summary['coverage_rate']:.2%}",
        delta=f"{(summary['coverage_rate'] - summary_at_6['coverage_rate']) * 100:+.2f} pp vs 6 km",
        delta_color="off",
    )
    kpi3.metric(
        "Plan cost · thousand USD",
        f"${summary['total_cost_thousands']:,.0f}k",
        delta=f"${summary['total_cost_thousands'] - summary_at_6['total_cost_thousands']:+,.0f}k vs 6 km",
        delta_color="off",
    )
    kpi4.metric(
        "Underserved households · count",
        f"{summary['underserved_households']:,}",
        delta=f"{summary['underserved_households'] - summary_at_6['underserved_households']:+,} vs 6 km",
        delta_color="inverse",
    )

    st.subheader("Ranked coverage-cost frontier")
    baseline = lowest_cost_baseline(region, distances, radius, budget)
    st.plotly_chart(frontier_figure(selection.steps, baseline.steps, metrics, selected_id))
    st.markdown(
        f"**What this means:** existing branches cover {summary['baseline_households']:,} households. "
        f"The current plan adds {summary['incremental_households']:,} unique households for "
        f"${summary['total_cost_thousands']:,.0f}k. Overlap accounts for "
        f"{summary['overlap_households']:,} household-coverages that would otherwise be counted "
        f"more than once. The plan is a greedy heuristic, not a proof of global optimality."
    )
    with st.expander("Table alternative · greedy frontier steps"):
        st.dataframe(selection.steps, hide_index=True, width="stretch")
    left, right = st.columns([1.4, 1])
    with left:
        st.subheader("The fixed experiment")
        st.write(
            "Only **Generate fixed region** regenerates households. Radius, budget, candidate, "
            "and filter changes reuse the same graph and shortest-path matrix. Union coverage "
            "ensures each household is counted once."
        )
    with right:
        st.subheader("Inspected candidate")
        st.write(
            f"**{selected_id}** · {selected_site['river_side']} bank · "
            f"cost ${selected_site['cost_thousands']}k · "
            f"{selected_metrics['incremental_households']:,} incremental households."
        )
        st.button("Inspect map and overlap", on_click=open_analysis)

elif workflow == "2 · Preparation":
    st.subheader("Inputs → graph and demand preparation")
    st.write(
        "Every road edge is one kilometer. Edges crossing the river are removed except at two "
        "bridges. Sites and demand cells snap to road nodes, so shortest paths are computed on "
        "the same graph used for coverage."
    )
    preview_left, preview_right = st.columns(2)
    with preview_left:
        st.markdown("### Demand-cell preview")
        st.dataframe(region.households.drop(columns="node").head(12), hide_index=True, width="stretch")
    with preview_right:
        st.markdown("### Candidate preview")
        st.dataframe(region.candidates.drop(columns="node"), hide_index=True, width="stretch")
    quality = distance_quality(region.graph, distances)
    quality_left, quality_right = st.columns([1, 1.5])
    with quality_left:
        st.markdown("### Graph quality checks")
        checks = pd.DataFrame(
            [
                {"Check": "Road nodes", "Value": quality["road_nodes"]},
                {"Check": "Road edges", "Value": quality["road_edges"]},
                {"Check": "Connected components", "Value": quality["connected_components"]},
                {"Check": "Unreachable site→cell pairs", "Value": quality["unreachable_pairs"]},
                {"Check": "River crossings", "Value": len(region.crossings)},
                {"Check": "Existing branches", "Value": len(region.existing)},
                {"Check": "Candidate sites", "Value": len(region.candidates)},
            ]
        )
        st.dataframe(checks, hide_index=True, width="stretch")
        st.write(
            f"Total synthetic households: **{int(region.households['households'].sum()):,}** · "
            f"missing values: **{int(region.households.isna().sum().sum())}**."
        )
        st.caption(
            "Unreachable pairs are infinite and never covered. The default graph remains connected "
            "through the two crossings; small disconnected graphs are also tested explicitly."
        )
    with quality_right:
        st.plotly_chart(demand_distribution_figure(region.households))
    st.info(
        "Modeling assumption: accessibility depends only on shortest road distance, with equal "
        "cost per kilometer and no congestion. This is useful for deterministic comparison, but "
        "it is not a travel-time or demand-capture model."
    )

elif workflow == "3 · Analysis":
    st.subheader("Analysis → coordinate map and inspected candidate")
    st.write(
        "Select a candidate to update its map diamond, distance column, coverage composition, "
        "and frontier marker. Crosses mark budget-plan sites; purple diamonds highlight "
        "opposite-bank cells newly reached by the inspected candidate."
    )
    options = region.candidates["site_id"].tolist()
    st.selectbox(
        "Inspected candidate",
        options=options,
        index=options.index(selected_id),
        key="candidate_select",
        on_change=select_candidate,
    )
    selected_id = st.session_state.selected_candidate
    selected_metrics = metrics.loc[metrics["site_id"] == selected_id].iloc[0]
    selected_site = region.candidates.loc[region.candidates["site_id"] == selected_id].iloc[0]
    selected_raw_mask = coverage_mask(distances, [selected_id], radius)
    selected_incremental_mask = selected_raw_mask & ~base_mask
    coverage["distance_to_selected_km"] = distances.loc[selected_id].to_numpy()
    coverage["opposite_bank_selected"] = (
        selected_incremental_mask & region.households["river_side"].ne(selected_site["river_side"]).to_numpy()
    )
    st.plotly_chart(region_map_figure(region, coverage, selected_id, selection.selected_ids))
    with st.expander("Table alternative · demand-cell coverage"):
        table = coverage.copy()
        table["distance_to_selected_km"] = table["distance_to_selected_km"].map(
            lambda value: "Unreachable" if np.isinf(value) else f"{value:.2f} km"
        )
        st.dataframe(table, hide_index=True, width="stretch")

    detail_left, detail_right = st.columns([0.85, 1.35])
    with detail_left:
        st.markdown("### Candidate detail")
        candidate_heading = f"{selected_id} · {selected_site['river_side']} bank"
        opposite_total = int(selected_metrics["opposite_bank_households"])
        st.markdown(
            f"<div class='decision-callout'><strong>{candidate_heading}</strong><br>"
            f"Cost · <strong>${selected_site['cost_thousands']}k</strong><br>"
            f"New unique households · <strong>{selected_metrics['incremental_households']:,}</strong><br>"
            f"Overlap with existing · <strong>{selected_metrics['overlap_households']:,}</strong><br>"
            f"Opposite-bank households · <strong>{opposite_total:,}</strong></div>",
            unsafe_allow_html=True,
        )
        plan_status = (
            "Included in the current greedy plan."
            if selected_id in selection.selected_ids
            else "Not included in the current greedy plan."
        )
        st.write(
            f"Households per $1k: **{selected_metrics['households_per_thousand']:.3f}** · "
            f"raw households within radius: **{selected_metrics['raw_households']:,}**. "
            f"{plan_status}"
        )
    with detail_right:
        st.markdown("### Unique coverage versus overlap")
        st.plotly_chart(composition_figure(selected_metrics))
        st.write(
            "New unique coverage excludes households already covered by existing branches. "
            "The opposite-bank count is a subset of that new coverage and shows which cells "
            "require a river crossing from the inspected candidate."
        )

    st.subheader("Candidate ranking and coverage-cost frontier")
    baseline = lowest_cost_baseline(region, distances, radius, budget)
    st.plotly_chart(frontier_figure(selection.steps, baseline.steps, metrics, selected_id))
    ranking = metrics.copy()
    ranking["households_per_thousand"] = ranking["households_per_thousand"].map(lambda value: f"{value:.3f}")
    ranking.columns = [
        "Site",
        "Name",
        "Bank",
        "Cost ($k)",
        "Raw households",
        "Incremental households",
        "Overlap households",
        "Opposite-bank households",
        "Households per $1k",
        "Existing coverage",
    ]
    st.dataframe(ranking, hide_index=True, width="stretch")

elif workflow == "4 · Evaluation":
    st.subheader("Evaluation → baseline and feasibility checks")
    st.write(
        "The greedy selector and lowest-cost baseline use the same fixed distances, radius, "
        "budget, and union coverage. Deterministic checks provide reference calculations rather "
        "than statistical performance claims."
    )
    comparison = scenario_table(region, distances, radius, budget)
    display = comparison[
        [
            "method",
            "selected_site_count",
            "total_cost_thousands",
            "incremental_households",
            "coverage_rate",
            "overlap_households",
            "selected_ids",
        ]
    ].copy()
    display["coverage_rate"] = display["coverage_rate"].map(lambda value: f"{value:.2%}")
    display.columns = [
        "Method",
        "Sites",
        "Cost ($k)",
        "Incremental households",
        "Coverage",
        "Overlap",
        "Selected IDs",
    ]
    st.dataframe(display, hide_index=True, width="stretch")

    reference_total = independent_union_check(
        region,
        distances,
        radius,
        [*region.existing["site_id"].tolist(), *selection.selected_ids],
    )
    duplicate = duplicate_site_increment(region, distances, radius, selected_id)
    no_affordable_cost, no_affordable_reason = no_affordable_result(region, distances, radius)
    quality = distance_quality(region.graph, distances)
    feasibility = pd.DataFrame(
        [
            {
                "Check": "Independent union equals plan",
                "Result": f"{reference_total:,} = {summary['covered_households']:,}",
                "Status": reference_total == summary["covered_households"],
            },
            {
                "Check": "Duplicate inspected site adds coverage",
                "Result": f"{duplicate} households",
                "Status": duplicate == 0,
            },
            {
                "Check": "Budget below cheapest site",
                "Result": no_affordable_reason,
                "Status": no_affordable_cost == 0,
            },
            {
                "Check": "Unreachable pairs in default graph",
                "Result": f"{quality['unreachable_pairs']} pairs",
                "Status": quality["unreachable_pairs"] == 0,
            },
        ]
    )
    st.dataframe(feasibility, hide_index=True, width="stretch")

    st.subheader("A case where the simpler method performs poorly")
    gap = euclidean_gap_analysis(region, distances, radius)
    worst = gap.iloc[0]
    st.write(
        f"Straight-line distance can ignore the river. The largest current overstatement is "
        f"**{worst['site_id']}**: a {radius} km straight-line radius suggests "
        f"**{int(worst['straight_line_households']):,} incremental households**, but actual "
        f"road-network coverage is **{int(worst['road_network_households']):,}**. The difference "
        f"of **{int(worst['overestimated_households']):,} households** is caused by routing "
        f"through the two crossings rather than crossing the river anywhere."
    )
    st.dataframe(gap, hide_index=True, width="stretch")

elif workflow == "5 · Compare":
    st.subheader("Guided experiment → 3 km versus 6 km")
    st.write(
        "Both scenarios use the same fictional households, road graph, candidate costs, and "
        "precomputed distances. Only the travel radius changes; the budget remains fixed."
    )
    st.button(
        "Run the one-click default scenario",
        on_click=restore_default_scenario,
        type="primary",
        help="Seed 42 · 500 cells · 3 km radius · $900k budget",
    )
    scenarios = radius_scenarios(region, distances, [3, 6, radius], budget)
    display = scenarios[
        [
            "radius_km",
            "selected_site_count",
            "total_cost_thousands",
            "incremental_households",
            "coverage_rate",
            "underserved_households",
            "selected_ids",
        ]
    ].copy()
    display["radius_km"] = display["radius_km"].map(
        lambda value: f"{value:.0f} km" + (" · current" if value == radius else "")
    )
    display["coverage_rate"] = display["coverage_rate"].map(lambda value: f"{value:.2%}")
    display.columns = [
        "Radius",
        "Sites",
        "Cost ($k)",
        "Incremental households",
        "Coverage",
        "Underserved households",
        "Selected IDs",
    ]
    st.dataframe(display, hide_index=True, width="stretch")

    at_03 = scenarios.loc[scenarios["radius_km"] == 3].iloc[0]
    at_06 = scenarios.loc[scenarios["radius_km"] == 6].iloc[0]
    st.markdown(
        f"**Plain-language reading:** moving from 3 km to 6 km changes incremental coverage "
        f"from **{int(at_03['incremental_households']):,}** to **{int(at_06['incremental_households']):,} "
        f"households**, and underserved households from **{int(at_03['underserved_households']):,}** "
        f"to **{int(at_06['underserved_households']):,}**. Cost changes from "
        f"**USD {at_03['total_cost_thousands']:,.0f}k** to **USD {at_06['total_cost_thousands']:,.0f}k**. "
        f"These are geometric counts, not demand or revenue forecasts."
    )
    current_settings = {
        "seed": int(st.session_state.active_seed),
        "n_households": int(st.session_state.active_households),
        "radius": radius,
        "budget": budget,
    }
    changes = settings_changes(current_settings)
    if changes:
        st.info(
            "Settings changed from the default scenario:\n" + "\n".join(f"- {change}" for change in changes)
        )
    else:
        st.success("No settings changed: this is the default 3 km scenario with seed 42 and 500 cells.")

    st.markdown("### Inspected candidate across radii")
    candidate_rows = []
    for scenario_radius in sorted({3, 6, radius}):
        scenario_metrics = candidate_metrics(region, distances, scenario_radius)
        candidate = scenario_metrics.loc[scenario_metrics["site_id"] == selected_id].iloc[0]
        candidate_rows.append(
            {
                "Radius": f"{scenario_radius} km",
                "Incremental households": int(candidate["incremental_households"]),
                "Overlap households": int(candidate["overlap_households"]),
                "Opposite-bank households": int(candidate["opposite_bank_households"]),
            }
        )
    st.write(f"**{selected_id}** keeps the same location and cost; only the travel radius changes.")
    st.dataframe(pd.DataFrame(candidate_rows), hide_index=True, width="stretch")

    st.subheader("Export the current coverage view")
    st.selectbox(
        "Filter demand cells",
        ["All demand cells", "Covered cells", "Underserved cells", "Opposite-bank cells"],
        key="result_filter",
    )
    filtered = filter_results(coverage, st.session_state.result_filter)
    if filtered.empty:
        st.info(
            "No cells match this filter. Choose another filter for a populated CSV; "
            "an empty export keeps its header."
        )
    st.write(
        f"**{len(filtered):,} demand cells** ready to export. "
        "Coverage reflects the current plan and inspected candidate."
    )
    export_settings = {
        **current_settings,
        "selected_candidate": selected_id,
        "greedy_selected_ids": selection.selected_ids,
        "result_filter": st.session_state.result_filter,
        "stop_reason": selection.stop_reason,
    }
    csv_col, json_col = st.columns(2)
    csv_col.download_button(
        "Download filtered coverage · CSV",
        data=results_to_csv(filtered),
        file_name="geospatial_coverage_results.csv",
        mime="text/csv",
        width="stretch",
    )
    json_col.download_button(
        "Download reproducible settings · JSON",
        data=settings_to_json(export_settings),
        file_name="geospatial_reproducible_settings.json",
        mime="application/json",
        width="stretch",
    )
    with st.expander("Preview exported rows"):
        st.dataframe(filtered.head(25), hide_index=True, width="stretch")

st.markdown("---")
st.caption(
    "Sital Nayee · Constellations of Intelligence · Geospatial Site Selector. "
    "Fictional geography and educational simulation only; no revenue, customer, or deployment claims."
)
