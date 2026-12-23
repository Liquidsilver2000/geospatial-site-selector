"""Generate a fictional road grid, demand cells, branches, and candidates."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd

Node = tuple[int, int]


@dataclass
class RegionData:
    graph: nx.Graph
    households: pd.DataFrame
    existing: pd.DataFrame
    candidates: pd.DataFrame
    river_x: float = 11.5
    crossings: tuple[int, int] = (6, 18)


def river_side(x: float) -> str:
    return "West" if x < 11.5 else "East"


def generate_region(seed: int = 42, n_households: int = 500) -> RegionData:
    """Create a 25×25 kilometer grid with a river and two crossings."""
    if not 1 <= seed <= 999_999:
        raise ValueError("seed must be between 1 and 999,999")
    if not 100 <= n_households <= 625:
        raise ValueError("n_households must be between 100 and 625")
    rng = np.random.default_rng(seed)

    graph = nx.Graph()
    graph.add_nodes_from((x, y) for x in range(25) for y in range(25))
    crossings = {6, 18}
    for x, y in graph.nodes:
        if x < 24:
            crosses_river = x == 11
            if not crosses_river or y in crossings:
                graph.add_edge((x, y), (x + 1, y), weight=1.0)
        if y < 24:
            graph.add_edge((x, y), (x, y + 1), weight=1.0)

    nodes = np.array([(x, y) for x in range(25) for y in range(25)])
    centers = [(5, 6), (18, 6), (20, 19), (6, 19)]
    weights = np.full(len(nodes), 0.2)
    for cx, cy in centers:
        weights += np.exp(-((nodes[:, 0] - cx) ** 2 + (nodes[:, 1] - cy) ** 2) / 35)
    weights /= weights.sum()
    chosen = rng.choice(len(nodes), size=n_households, replace=False, p=weights)
    demand_nodes = nodes[chosen]
    household_counts = rng.integers(20, 181, size=n_households)
    households = pd.DataFrame(
        {
            "household_id": [f"HH-{i:03d}" for i in range(1, n_households + 1)],
            "node": [tuple(map(int, node)) for node in demand_nodes],
            "x": demand_nodes[:, 0].astype(int),
            "y": demand_nodes[:, 1].astype(int),
            "households": household_counts,
            "river_side": [river_side(x) for x in demand_nodes[:, 0]],
        }
    )

    existing_nodes = [(3, 4), (6, 20), (18, 4), (21, 20)]
    existing = pd.DataFrame(
        {
            "site_id": [f"E{i:02d}" for i in range(1, 5)],
            "name": [f"Existing branch {i}" for i in range(1, 5)],
            "node": existing_nodes,
            "x": [node[0] for node in existing_nodes],
            "y": [node[1] for node in existing_nodes],
            "cost_thousands": [0, 0, 0, 0],
        }
    )
    existing["river_side"] = existing["x"].map(river_side)

    candidate_nodes = [
        (4, 6),
        (7, 15),
        (10, 6),
        (11, 18),
        (13, 6),
        (14, 18),
        (17, 11),
        (20, 7),
        (23, 15),
        (2, 12),
        (12, 12),
        (16, 22),
    ]
    costs = [220, 300, 180, 260, 240, 210, 340, 290, 230, 160, 200, 310]
    candidates = pd.DataFrame(
        {
            "site_id": [f"C{i:02d}" for i in range(1, 13)],
            "name": [f"Candidate site {i:02d}" for i in range(1, 13)],
            "node": candidate_nodes,
            "x": [node[0] for node in candidate_nodes],
            "y": [node[1] for node in candidate_nodes],
            "cost_thousands": costs,
        }
    )
    candidates["river_side"] = candidates["x"].map(river_side)
    return RegionData(graph, households, existing, candidates)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--households", type=int, default=500)
    parser.add_argument("--output", type=Path, default=Path("data/household_clusters.csv"))
    args = parser.parse_args()
    region = generate_region(args.seed, args.households)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    region.households.drop(columns="node").to_csv(args.output, index=False)
    print(f"Wrote {len(region.households):,} demand cells to {args.output}")


if __name__ == "__main__":
    main()
