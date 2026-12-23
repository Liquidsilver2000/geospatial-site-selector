# Data dictionary

All geography, sites, and households are fictional. Coordinates describe a local 25×25 kilometer region, not real-world longitude or latitude.

| Field | Type / units | Description | Role |
|---|---|---|---|
| `graph` | NetworkX graph | 625 road nodes and 1,177 weighted road edges | Shortest-path calculation |
| `household_id` | string | Unique demand-cell identifier, `HH-001` onward | Cell identifier |
| `node` | `(x, y)` tuple | Road node to which the demand cell or site snaps | Graph join |
| `x`, `y` | integer km, 0–24 | Local east-west and north-south coordinates | Mapping and straight-line comparison |
| `households` | integer, 20–180 | Fictional household count in one demand cluster | Coverage weight |
| `river_side` | West / East | Bank relative to the river at x=11.5 | Opposite-bank analysis |
| `site_id` | E01–E04 / C01–C12 | Existing branch or candidate identifier | Distance-table index |
| `name` | string | Human-readable branch or candidate label | Display |
| `cost_thousands` | thousand USD | Candidate construction cost; existing branches cost 0 in this experiment | Budget constraint |
| `distance_to_selected_km` | float km or infinity | Dijkstra distance from inspected candidate to each demand cell | Detail and export |
| `covered_by_existing` | Boolean | Cell is within radius of at least one existing branch | Baseline coverage |
| `covered` | Boolean | Cell is covered by existing branches plus the greedy plan | Current plan output |
| `opposite_bank_selected` | Boolean | Newly covered inspected-candidate cell on the other river bank | River-separated highlight |
| `raw_households` | integer | Households within a candidate radius before overlap adjustment | Candidate detail |
| `incremental_households` | integer | Unique newly covered households beyond existing branches or prior plan steps | Ranking objective |
| `overlap_households` | integer | Raw candidate households already covered by existing branches | Overlap explanation |
| `opposite_bank_households` | integer | Incremental households on the candidate's opposite bank | Crossing explanation |
| `households_per_thousand` | households / $1k | Incremental households divided by candidate cost | Greedy ranking ratio |
| `cumulative_cost_thousands` | thousand USD | Running plan cost at a frontier step | Frontier chart |
| `cumulative_incremental_households` | integer | Running unique additional households | Frontier chart |

## Generation assumptions

- Demand cells are unique nodes sampled using four Gaussian demand centers plus background demand.
- Existing and candidate positions are fixed to make river, overlap, and budget comparisons interpretable. Their costs are fictional inputs, not estimates.
- Every road edge costs one kilometer. Only two edges cross the river, at y=6 and y=18.
- No simulator truth or hidden demand outcome is used by the optimization; coverage is a direct geometric calculation.

## Missingness, noise, and edge cases

The generator creates **no missing values**. Demand sampling introduces seed-controlled spatial and household-count variation, while graph structure and site costs remain fixed.

Unreachable nodes have infinite distance and cannot be covered. Duplicate sites add zero incremental households. A budget below the cheapest candidate returns an empty selection with zero cost and an explicit reason. Empty filtered exports preserve their CSV headers. Invalid seeds, household counts, radii, and budgets raise explicit errors.
