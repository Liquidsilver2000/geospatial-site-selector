"""Distance quality and disconnected-graph checks."""

from __future__ import annotations

import networkx as nx
import numpy as np

from src.model import shortest_path_distances
from src.preprocessing import distance_quality


def test_default_distance_quality_has_no_unreachable_pairs(region, distances):
    quality = distance_quality(region.graph, distances)
    assert quality["road_nodes"] == 625
    assert quality["connected_components"] == 1
    assert quality["unreachable_pairs"] == 0


def test_unreachable_nodes_are_infinite():
    graph = nx.Graph()
    graph.add_edge((0, 0), (1, 0), weight=1)
    graph.add_node((9, 9))
    lengths = shortest_path_distances(graph, (0, 0))
    assert lengths[(1, 0)] == 1
    assert np.isinf(lengths[(9, 9)])
