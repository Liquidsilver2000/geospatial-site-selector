"""Shared small-region fixtures for fast graph verification."""

from __future__ import annotations

import pytest

from data.generate_data import generate_region
from src.model import compute_distance_table


@pytest.fixture(scope="session")
def region():
    return generate_region(seed=42, n_households=200)


@pytest.fixture(scope="session")
def distances(region):
    return compute_distance_table(region)
