"""Actual graph shortest paths and incremental coverage-cost selection."""

from __future__ import annotations

from dataclasses import dataclass

import networkx as nx
import numpy as np
import pandas as pd

from data.generate_data import RegionData


@dataclass
class SelectionResult:
    selected_ids: list[str]
    steps: pd.DataFrame
    total_cost: float
    covered_mask: np.ndarray
    baseline_households: int
    stop_reason: str


def shortest_path_distances(
    graph: nx.Graph, source: tuple[int, int], weight: str = "weight"
) -> dict[tuple[int, int], float]:
    """Return Dijkstra distances, marking unreachable nodes as infinite."""
    lengths = nx.single_source_dijkstra_path_length(graph, source, weight=weight)
    return {node: float(lengths.get(node, np.inf)) for node in graph.nodes}


def compute_distance_table(region: RegionData) -> pd.DataFrame:
    """Compute every existing/candidate site to every demand-cell road distance."""
    sites = pd.concat([region.existing, region.candidates], ignore_index=True)
    rows = {}
    for site in sites.itertuples(index=False):
        lengths = shortest_path_distances(region.graph, site.node)
        rows[site.site_id] = [lengths[node] for node in region.households["node"]]
    return pd.DataFrame(rows, index=region.households["household_id"]).T


def coverage_mask(distances: pd.DataFrame, site_ids: list[str], radius: float) -> np.ndarray:
    """Union site coverage; unreachable distances never qualify."""
    if radius <= 0:
        raise ValueError("radius must be positive")
    if not site_ids:
        return np.zeros(distances.shape[1], dtype=bool)
    values = distances.loc[site_ids].to_numpy(dtype=float)
    return np.any(np.isfinite(values) & (values <= radius), axis=0)


def household_total(mask: np.ndarray, households: pd.DataFrame) -> int:
    return int(households.loc[mask, "households"].sum())


def baseline_coverage(region: RegionData, distances: pd.DataFrame, radius: float) -> tuple[np.ndarray, int]:
    mask = coverage_mask(distances, region.existing["site_id"].tolist(), radius)
    return mask, household_total(mask, region.households)


def candidate_metrics(region: RegionData, distances: pd.DataFrame, radius: float) -> pd.DataFrame:
    """Rank each candidate by incremental households over existing branches."""
    base_mask, base_total = baseline_coverage(region, distances, radius)
    rows = []
    for candidate in region.candidates.itertuples(index=False):
        raw_mask = coverage_mask(distances, [candidate.site_id], radius)
        incremental_mask = raw_mask & ~base_mask
        raw_total = household_total(raw_mask, region.households)
        incremental = household_total(incremental_mask, region.households)
        overlap = raw_total - incremental
        opposite_mask = incremental_mask & region.households["river_side"].ne(candidate.river_side).to_numpy()
        rows.append(
            {
                "site_id": candidate.site_id,
                "name": candidate.name,
                "river_side": candidate.river_side,
                "cost_thousands": float(candidate.cost_thousands),
                "raw_households": raw_total,
                "incremental_households": incremental,
                "overlap_households": int(overlap),
                "opposite_bank_households": household_total(opposite_mask, region.households),
                "households_per_thousand": incremental / float(candidate.cost_thousands),
                "baseline_covered_households": base_total,
            }
        )
    return pd.DataFrame(rows).sort_values(
        ["households_per_thousand", "incremental_households", "site_id"],
        ascending=[False, False, True],
        ignore_index=True,
    )


def greedy_select(
    region: RegionData,
    distances: pd.DataFrame,
    radius: float,
    budget_thousands: float,
) -> SelectionResult:
    """Greedily maximize next incremental households per cost under a budget."""
    if budget_thousands < 0:
        raise ValueError("budget must be nonnegative")
    covered, base_total = baseline_coverage(region, distances, radius)
    selected: list[str] = []
    steps = [
        {
            "step": 0,
            "selected_id": "Existing branches",
            "step_cost_thousands": 0.0,
            "incremental_households": 0,
            "cumulative_cost_thousands": 0.0,
            "cumulative_incremental_households": 0,
            "households_per_thousand": np.nan,
        }
    ]
    remaining = float(budget_thousands)
    stop_reason = "No affordable candidates with positive incremental coverage"

    while True:
        best = None
        for candidate in region.candidates.itertuples(index=False):
            if candidate.site_id in selected or candidate.cost_thousands > remaining + 1e-9:
                continue
            candidate_mask = coverage_mask(distances, [candidate.site_id], radius)
            incremental_mask = candidate_mask & ~covered
            incremental = household_total(incremental_mask, region.households)
            ratio = incremental / float(candidate.cost_thousands)
            key = (ratio, incremental, -float(candidate.cost_thousands))
            if best is None or key > best[0]:
                best = (key, candidate, incremental_mask, incremental, ratio)
        if best is None or best[3] == 0:
            break
        _, candidate, incremental_mask, incremental, ratio = best
        selected.append(candidate.site_id)
        covered |= incremental_mask
        remaining -= float(candidate.cost_thousands)
        steps.append(
            {
                "step": len(steps),
                "selected_id": candidate.site_id,
                "step_cost_thousands": float(candidate.cost_thousands),
                "incremental_households": incremental,
                "cumulative_cost_thousands": float(budget_thousands - remaining),
                "cumulative_incremental_households": int(
                    steps[-1]["cumulative_incremental_households"] + incremental
                ),
                "households_per_thousand": ratio,
            }
        )
    if selected and remaining >= 0:
        stop_reason = "No remaining affordable candidate adds uncovered households"
    return SelectionResult(
        selected,
        pd.DataFrame(steps),
        float(budget_thousands - remaining),
        covered,
        base_total,
        stop_reason,
    )


def lowest_cost_baseline(
    region: RegionData,
    distances: pd.DataFrame,
    radius: float,
    budget_thousands: float,
) -> SelectionResult:
    """Select affordable sites cheapest-first under identical coverage rules."""
    covered, base_total = baseline_coverage(region, distances, radius)
    remaining = float(budget_thousands)
    selected: list[str] = []
    steps = [
        {
            "step": 0,
            "selected_id": "Existing branches",
            "step_cost_thousands": 0.0,
            "incremental_households": 0,
            "cumulative_cost_thousands": 0.0,
            "cumulative_incremental_households": 0,
            "households_per_thousand": np.nan,
        }
    ]
    for candidate in region.candidates.sort_values(["cost_thousands", "site_id"]).itertuples(index=False):
        if candidate.cost_thousands > remaining + 1e-9:
            continue
        candidate_mask = coverage_mask(distances, [candidate.site_id], radius)
        incremental_mask = candidate_mask & ~covered
        incremental = household_total(incremental_mask, region.households)
        covered |= incremental_mask
        selected.append(candidate.site_id)
        remaining -= float(candidate.cost_thousands)
        steps.append(
            {
                "step": len(steps),
                "selected_id": candidate.site_id,
                "step_cost_thousands": float(candidate.cost_thousands),
                "incremental_households": incremental,
                "cumulative_cost_thousands": float(budget_thousands - remaining),
                "cumulative_incremental_households": int(
                    steps[-1]["cumulative_incremental_households"] + incremental
                ),
                "households_per_thousand": incremental / float(candidate.cost_thousands),
            }
        )
    return SelectionResult(
        selected,
        pd.DataFrame(steps),
        float(budget_thousands - remaining),
        covered,
        base_total,
        "Lowest-cost-first baseline complete",
    )


def selection_summary(
    region: RegionData,
    distances: pd.DataFrame,
    radius: float,
    result: SelectionResult,
) -> dict[str, float | int]:
    """Summarize union coverage, overlap, cost, and underserved households."""
    all_households = int(region.households["households"].sum())
    covered_households = household_total(result.covered_mask, region.households)
    raw_total = 0
    for site_id in [*region.existing["site_id"].tolist(), *result.selected_ids]:
        raw_total += household_total(coverage_mask(distances, [site_id], radius), region.households)
    return {
        "total_households": all_households,
        "baseline_households": result.baseline_households,
        "covered_households": covered_households,
        "incremental_households": covered_households - result.baseline_households,
        "coverage_rate": covered_households / all_households,
        "underserved_households": all_households - covered_households,
        "overlap_households": raw_total - covered_households,
        "total_cost_thousands": result.total_cost,
        "selected_site_count": len(result.selected_ids),
    }


def euclidean_gap_analysis(region: RegionData, distances: pd.DataFrame, radius: float) -> pd.DataFrame:
    """Show how straight-line coverage can fail across the river."""
    base_mask, _ = baseline_coverage(region, distances, radius)
    rows = []
    for candidate in region.candidates.itertuples(index=False):
        xy = region.households[["x", "y"]].to_numpy(dtype=float)
        euclidean = np.sqrt((xy[:, 0] - candidate.x) ** 2 + (xy[:, 1] - candidate.y) ** 2)
        straight_increment = euclidean <= radius
        straight_increment &= ~base_mask
        road_mask = coverage_mask(distances, [candidate.site_id], radius) & ~base_mask
        straight_total = household_total(straight_increment, region.households)
        road_total = household_total(road_mask, region.households)
        rows.append(
            {
                "site_id": candidate.site_id,
                "straight_line_households": straight_total,
                "road_network_households": road_total,
                "overestimated_households": straight_total - road_total,
            }
        )
    return pd.DataFrame(rows).sort_values("overestimated_households", ascending=False, ignore_index=True)
