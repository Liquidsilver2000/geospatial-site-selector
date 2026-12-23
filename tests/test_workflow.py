"""Reset, settings changes, coverage filters, and exports."""

from __future__ import annotations

import io
import json

import pandas as pd

from src.workflow import (
    DEFAULT_SETTINGS,
    filter_results,
    reset_settings,
    results_to_csv,
    settings_changes,
    settings_to_json,
)


def coverage_frame(region, distances):
    from src.model import coverage_mask, greedy_select

    result = greedy_select(region, distances, 3, 900)
    frame = region.households.drop(columns="node").copy()
    frame["distance_to_selected_km"] = distances.loc["C01"].to_numpy()
    frame["covered_by_existing"] = coverage_mask(distances, region.existing["site_id"].tolist(), 3)
    frame["covered"] = result.covered_mask
    frame["opposite_bank_selected"] = False
    return frame


def test_reset_restores_fresh_defaults():
    first = reset_settings()
    first["radius"] = 9
    second = reset_settings()
    assert second == DEFAULT_SETTINGS
    assert second["seed"] == 42
    assert second["n_households"] == 500
    assert second["radius"] == 3
    assert second["budget"] == 900


def test_comparison_states_changed_settings():
    current = {**reset_settings(), "radius": 6, "budget": 1_200}
    changes = settings_changes(current)
    assert any("3 km → 6 km" in change for change in changes)
    assert any("$900k → $1200k" in change for change in changes)
    assert settings_changes(reset_settings()) == []


def test_filters_preserve_coverage_rows(region, distances):
    frame = coverage_frame(region, distances)
    covered = filter_results(frame, "Covered cells")
    underserved = filter_results(frame, "Underserved cells")
    assert covered["covered"].all()
    assert not underserved["covered"].any()
    assert len(covered) + len(underserved) == len(frame)


def test_csv_export_round_trip_has_exact_filtered_rows(region, distances):
    frame = coverage_frame(region, distances)
    covered = filter_results(frame, "Covered cells")
    restored = pd.read_csv(io.BytesIO(results_to_csv(covered)))
    assert len(restored) == len(covered)
    assert restored["household_id"].tolist() == covered["household_id"].tolist()
    assert restored["covered"].all()


def test_empty_export_keeps_header(region, distances):
    empty = coverage_frame(region, distances).iloc[0:0]
    restored = pd.read_csv(io.BytesIO(results_to_csv(empty)))
    assert restored.empty
    assert "household_id" in restored.columns


def test_json_export_contains_graph_reproduction_controls():
    payload = json.loads(settings_to_json(reset_settings()))
    assert payload["settings"]["seed"] == 42
    assert payload["settings"]["n_households"] == 500
    assert payload["river_crossings_y_km"] == [6, 18]
    assert "Dijkstra" in payload["distance"]
