"""Region validation and graph-distance quality checks."""

from __future__ import annotations

import networkx as nx
import numpy as np
import pandas as pd

from data.generate_data import RegionData


def validate_region(region: RegionData) -> None:
    """Fail early on malformed or leaky synthetic inputs."""
    if region.graph.number_of_nodes() != 625:
        raise ValueError("road grid must contain 625 nodes")
    if region.households["household_id"].nunique() != len(region.households):
        raise ValueError("household IDs must be unique")
    if region.households["node"].nunique() != len(region.households):
        raise ValueError("each demand cell must have one unique road node")
    if region.households.isna().any().any():
        raise ValueError("household inputs contain missing values")
    if not region.households["households"].gt(0).all():
        raise ValueError("household counts must be positive")
    for sites in (region.existing, region.candidates):
        if sites["site_id"].nunique() != len(sites):
            raise ValueError("site IDs must be unique")
        if not set(sites["node"]).issubset(region.graph.nodes):
            raise ValueError("every site must lie on a road node")
    for crossing in region.crossings:
        if not region.graph.has_edge((11, crossing), (12, crossing)):
            raise ValueError("a required river crossing is missing")


def distance_quality(graph: nx.Graph, distances: pd.DataFrame) -> dict[str, int]:
    """Report unreachable site→cell pairs and graph connectivity explicitly."""
    values = distances.to_numpy(dtype=float)
    unreachable_pairs = int(np.isinf(values).sum())
    components = nx.number_connected_components(graph)
    return {
        "road_nodes": graph.number_of_nodes(),
        "road_edges": graph.number_of_edges(),
        "connected_components": components,
        "unreachable_pairs": unreachable_pairs,
    }
