"""Graph algorithm, coverage union, budget, and baseline checks."""

from __future__ import annotations

import networkx as nx
import numpy as np

from src.evaluation import (
    duplicate_site_increment,
    independent_union_check,
    no_affordable_result,
)
from src.model import (
    candidate_metrics,
    coverage_mask,
    euclidean_gap_analysis,
    greedy_select,
    lowest_cost_baseline,
    selection_summary,
    shortest_path_distances,
)


def test_shortest_paths_around_river_on_small_known_graph():
    graph = nx.Graph()
    # Direct crossing A→B is absent. The two routes are A-C-D-B and A-E-B.
    graph.add_weighted_edges_from(
        [
            ("A", "C", 1),
            ("C", "D", 1),
            ("D", "B", 1),
            ("A", "E", 2),
            ("E", "B", 2),
        ]
    )
    lengths = shortest_path_distances(graph, "A")
    assert lengths["B"] == 3
    assert lengths["D"] == 2
    graph.add_node("unreachable")
    assert np.isinf(shortest_path_distances(graph, "A")["unreachable"])


def test_duplicate_site_adds_zero_coverage(region, distances):
    assert duplicate_site_increment(region, distances, 3, "C01") == 0


def test_union_counts_overlapping_households_once(region, distances):
    site_ids = [*region.existing["site_id"].tolist(), "C03", "C04"]
    mask = coverage_mask(distances, site_ids, 6)
    actual = int(region.households.loc[mask, "households"].sum())
    assert actual == independent_union_check(region, distances, 6, site_ids)
    raw = sum(
        int(region.households.loc[coverage_mask(distances, [site], 6), "households"].sum())
        for site in site_ids
    )
    assert actual <= raw


def test_candidate_metrics_reconcile_raw_incremental_and_overlap(region, distances):
    metrics = candidate_metrics(region, distances, 6)
    assert (
        metrics["raw_households"] == metrics["incremental_households"] + metrics["overlap_households"]
    ).all()
    assert metrics["households_per_thousand"].ge(0).all()


def test_greedy_first_step_matches_independent_ratio_rank(region, distances):
    metrics = candidate_metrics(region, distances, 3)
    result = greedy_select(region, distances, 3, 900)
    assert result.selected_ids[0] == metrics.iloc[0]["site_id"]
    assert result.total_cost <= 900
    assert len(result.selected_ids) == len(set(result.selected_ids))


def test_greedy_plan_matches_independent_union(region, distances):
    result = greedy_select(region, distances, 6, 900)
    summary = selection_summary(region, distances, 6, result)
    expected = independent_union_check(
        region,
        distances,
        6,
        [*region.existing["site_id"].tolist(), *result.selected_ids],
    )
    assert summary["covered_households"] == expected
    assert summary["incremental_households"] == expected - summary["baseline_households"]


def test_no_affordable_candidates_is_explicit(region, distances):
    cost, reason = no_affordable_result(region, distances, 3)
    assert cost == 0
    assert "No affordable" in reason


def test_lowest_cost_baseline_starts_with_cheapest_candidate(region, distances):
    result = lowest_cost_baseline(region, distances, 3, 900)
    cheapest = region.candidates.sort_values(["cost_thousands", "site_id"]).iloc[0]
    assert result.selected_ids[0] == cheapest["site_id"]
    assert result.total_cost <= 900


def test_unreachable_nodes_never_count_as_covered(region, distances):
    altered = distances.copy()
    altered.iloc[:] = np.inf
    mask = coverage_mask(altered, ["C01"], 100)
    assert not mask.any()


def test_straight_line_failure_is_measured(region, distances):
    gap = euclidean_gap_analysis(region, distances, 3)
    assert gap.iloc[0]["overestimated_households"] > 0
    assert gap["road_network_households"].ge(0).all()
