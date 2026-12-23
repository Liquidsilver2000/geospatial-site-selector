"""Synthetic region reproducibility, schema, and river checks."""

from __future__ import annotations

import pandas as pd

from data.generate_data import generate_region
from src.preprocessing import validate_region


def test_generation_is_reproducible():
    first = generate_region(seed=42, n_households=150)
    second = generate_region(seed=42, n_households=150)
    pd.testing.assert_frame_equal(first.households, second.households)
    assert first.graph.edges == second.graph.edges


def test_different_seed_changes_demand_not_road_network():
    first = generate_region(seed=42, n_households=150)
    second = generate_region(seed=43, n_households=150)
    assert first.graph.edges == second.graph.edges
    assert not first.households.equals(second.households)


def test_default_schema_counts_and_unique_cells(region):
    validate_region(region)
    assert region.graph.number_of_nodes() == 625
    assert len(region.households) == 200
    assert len(region.existing) == 4
    assert len(region.candidates) == 12
    assert region.households["household_id"].is_unique
    assert region.households["node"].is_unique
    assert not region.households.isna().any().any()


def test_river_has_exactly_two_crossings(region):
    crossing_edges = [(left, right) for left, right in region.graph.edges if {left[0], right[0]} == {11, 12}]
    assert len(crossing_edges) == 2
    assert {left[1] for left, _ in crossing_edges} == {6, 18}


def test_household_counts_and_site_costs_are_valid(region):
    assert region.households["households"].between(20, 180).all()
    assert region.households["x"].between(0, 24).all()
    assert region.households["y"].between(0, 24).all()
    assert region.candidates["cost_thousands"].gt(0).all()
    assert region.existing["cost_thousands"].eq(0).all()
