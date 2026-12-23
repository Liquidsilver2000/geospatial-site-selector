"""Settings, result filtering, and reproducible export helpers."""

from __future__ import annotations

import json
from typing import Any

import pandas as pd

DEFAULT_SETTINGS: dict[str, Any] = {
    "seed": 42,
    "n_households": 500,
    "radius": 3,
    "budget": 900,
    "workflow": "1 · Inputs",
    "result_filter": "All demand cells",
    "selected_candidate": "C01",
}


def reset_settings() -> dict[str, Any]:
    return DEFAULT_SETTINGS.copy()


def settings_changes(current: dict[str, Any], reference: dict[str, Any] | None = None) -> list[str]:
    base = reset_settings() if reference is None else reference
    labels = {
        "seed": "random seed",
        "n_households": "demand-cell count",
        "radius": "travel radius",
        "budget": "site budget",
    }
    changes: list[str] = []
    for key, label in labels.items():
        if current.get(key) != base.get(key):
            before = base.get(key)
            after = current.get(key)
            if key == "radius":
                before = f"{before} km"
                after = f"{after} km"
            elif key == "budget":
                before = f"${before}k"
                after = f"${after}k"
            elif key == "n_households":
                before = f"{before} cells"
                after = f"{after} cells"
            changes.append(f"{label}: {before} → {after}")
    return changes


def filter_results(results: pd.DataFrame, filter_name: str) -> pd.DataFrame:
    if filter_name == "All demand cells":
        return results.copy()
    if filter_name == "Covered cells":
        return results.loc[results["covered"]].copy()
    if filter_name == "Underserved cells":
        return results.loc[~results["covered"]].copy()
    if filter_name == "Opposite-bank cells":
        return results.loc[results["opposite_bank_selected"]].copy()
    raise ValueError(f"Unknown result filter: {filter_name}")


def results_to_csv(results: pd.DataFrame) -> bytes:
    ordered = [
        "household_id",
        "x",
        "y",
        "river_side",
        "households",
        "distance_to_selected_km",
        "covered_by_existing",
        "covered",
        "opposite_bank_selected",
    ]
    missing = set(ordered).difference(results.columns)
    if missing:
        raise ValueError(f"Cannot export; missing columns: {sorted(missing)}")
    return results[ordered].to_csv(index=False, float_format="%.6f").encode("utf-8")


def settings_to_json(settings: dict[str, Any]) -> bytes:
    payload = {
        "project": "Geospatial Site Selector",
        "data_kind": "fictional coordinate grid and demand cells",
        "settings": settings,
        "distance": "NetworkX Dijkstra shortest path on one-kilometer road edges",
        "coverage": "union of cells within radius; each household counted once",
        "river_crossings_y_km": [6, 18],
    }
    return (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")
