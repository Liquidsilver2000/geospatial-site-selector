"""Scenario, baseline, and deterministic feasibility evaluations."""

from __future__ import annotations

import numpy as np
import pandas as pd

from data.generate_data import RegionData
from src.model import (
    coverage_mask,
    greedy_select,
    household_total,
    lowest_cost_baseline,
    selection_summary,
)


def scenario_table(
    region: RegionData,
    distances: pd.DataFrame,
    radius: float,
    budget: float,
) -> pd.DataFrame:
    """Compare greedy incremental selection with the lowest-cost baseline."""
    rows = []
    for method, selector in (
        ("Greedy incremental/cost", greedy_select),
        ("Lowest-cost first", lowest_cost_baseline),
    ):
        result = selector(region, distances, radius, budget)
        rows.append(
            {
                "method": method,
                **selection_summary(region, distances, radius, result),
                "selected_ids": ", ".join(result.selected_ids) or "None",
            }
        )
    return pd.DataFrame(rows)


def radius_scenarios(
    region: RegionData,
    distances: pd.DataFrame,
    radii: list[float],
    budget: float,
) -> pd.DataFrame:
    rows = []
    for radius in sorted(set(radii)):
        result = greedy_select(region, distances, radius, budget)
        rows.append(
            {
                "radius_km": radius,
                **selection_summary(region, distances, radius, result),
                "selected_ids": ", ".join(result.selected_ids) or "None",
                "stop_reason": result.stop_reason,
            }
        )
    return pd.DataFrame(rows)


def duplicate_site_increment(region: RegionData, distances: pd.DataFrame, radius: float, site_id: str) -> int:
    """A second copy of an already-covered site must add zero households."""
    covered = coverage_mask(distances, [site_id], radius)
    duplicate = coverage_mask(distances, [site_id], radius) & ~covered
    return household_total(duplicate, region.households)


def no_affordable_result(region: RegionData, distances: pd.DataFrame, radius: float) -> tuple[int, str]:
    """Use a budget below the cheapest site to expose the empty-selection state."""
    minimum = float(region.candidates["cost_thousands"].min())
    result = greedy_select(region, distances, radius, max(0, minimum - 1))
    assert not result.selected_ids
    return int(result.total_cost), result.stop_reason


def independent_union_check(
    region: RegionData, distances: pd.DataFrame, radius: float, site_ids: list[str]
) -> int:
    """Reference implementation: explicitly OR each household's coverage flags."""
    flags = np.zeros(len(region.households), dtype=bool)
    for index, _ in enumerate(flags):
        for site_id in site_ids:
            distance = distances.iloc[:, index].loc[site_id]
            if np.isfinite(distance) and distance <= radius:
                flags[index] = True
                break
    return int(region.households.loc[flags, "households"].sum())
