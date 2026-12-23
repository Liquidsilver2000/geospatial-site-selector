# Methodology

## Question and scope

The project asks: **which fictional candidate sites add the most uniquely covered households per dollar when roads and a river shape accessibility?** It is a deterministic educational planning simulation, not a construction recommendation, customer forecast, or revenue model.

## Synthetic region

`data/generate_data.py` creates a 25×25 grid of road nodes at one-kilometer coordinate spacing. Orthogonal edges cost one kilometer. The river lies between x=11 and x=12; all 23 direct river-crossing edges except y=6 and y=18 are removed, leaving 1,177 of 1,200 possible edges.

The default region contains 500 unique demand cells sampled without replacement from the 625 road nodes. Demand weights include four Gaussian population centers plus a background level. Each cell contains 20–180 fictional households, totaling 48,919 for seed 42. Four existing branches and 12 candidates are placed on road nodes. Candidates cost 160–340 thousand USD.

The generator uses a single NumPy seed. It contains no missing values, external geography, remote tiles, personal locations, or deployment history.

## Road distances and coverage

NetworkX Dijkstra shortest paths compute every existing/candidate site to every demand cell. Unreachable nodes are assigned infinite distance and never become covered. For radius \(r\), site \(s\) covers:

\[
C_s(r)=\{i: d_{si}\le r,\ d_{si}<\infty\}
\]

Existing coverage is the union over existing branches. Candidate incremental coverage is:

\[
I_s(r)=C_s(r)\setminus\bigcup_{e\in Existing}C_e(r)
\]

Household totals sum the `households` field over unique cell sets. Overlap is raw site coverage minus incremental coverage. Opposite-bank coverage is the subset of incremental cells whose bank differs from the inspected candidate. Union operations count each household once across all selected sites.

## Greedy selection and baseline

Existing coverage starts the plan. At each step, the algorithm evaluates affordable, unselected candidates and chooses the highest:

\[
\frac{\text{newly covered households}}{\text{candidate cost in thousand USD}}
\]

Ties use incremental households, lower cost, and stable site order. Selection stops when no affordable candidate adds positive incremental coverage. The result reports that reason explicitly. A budget below the cheapest site produces no selected candidates and zero added cost.

The **lowest-cost-first baseline** selects affordable candidates by cost under the same graph, radius, budget, and union rules. Greedy selection is a transparent heuristic, not a guarantee of global optimality.

## Default measured findings

Seed 42, 500 demand cells, $900k budget, greedy incremental/cost selection:

| Radius | Selected sites | Cost | Existing coverage | Incremental households | Total coverage | Underserved households |
|---|---|---:|---:|---:|---:|---:|
| 3 km | C03, C10, C04, C09 | $830k | 7,961 | 7,523 | 31.65% | 33,435 |
| 6 km | C03, C10, C06, C07 | $890k | 25,373 | 16,264 | 85.11% | 7,282 |

At 3 km, the lowest-cost-first baseline covers 14,547 households in total, while the greedy plan covers 15,484—a 937-household improvement under identical conditions. An independent explicit-union implementation reproduces both greedy totals.

## Failure illustration and limitations

The Evaluation view compares straight-line and road-network incremental coverage. At 3 km, candidate C11 is the largest overstatement: straight-line distance suggests 1,975 incremental households, while the road network supports 1,177. The 798-household difference illustrates why ignoring river crossings can overstate access.

The model omits congestion, travel time, public transport, slope, zoning, land price variation, competition, and behavioral demand capture. Equal one-kilometer edge costs are an assumption, not a travel-time estimate. Deterministic feasibility checks cover known shortest paths, duplicate sites, unreachable nodes, no-affordable budgets, and independent union coverage.
