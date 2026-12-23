# Geospatial Site Selector

**Which fictional candidate sites add the most uniquely covered households per dollar when roads and a river shape accessibility?**

This standalone Streamlit project compares **3 km and 6 km travel radii** on a fixed road network. It computes actual shortest paths, ranks incremental coverage per cost, highlights river-separated clusters, and counts every household once.

![Populated Geospatial Site Selector dashboard](assets/screenshots/dashboard.png)

## Guided experiment

1. Open the app directly to the populated dashboard.
2. Select **Open guided experiment**.
3. Compare selected sites, cost, incremental households, total coverage, and underserved households.
4. Change radius, budget, or inspected candidate. The graph and shortest-path matrix stay fixed unless **Generate fixed region** is explicitly chosen.
5. Export filtered demand-cell coverage as CSV and reproducible settings as JSON.

![Guided 3 km versus 6 km experiment](assets/screenshots/experiment.png)

### Reproducible default findings

Seed **42**, **500** demand cells, **48,919** fictional households, and a **$900k** budget:

| Radius | Greedy selected sites | Cost | Incremental households | Total coverage | Underserved households |
|---|---|---:|---:|---:|---:|
| 3 km | C03, C10, C04, C09 | $830k | 7,523 | 31.65% | 33,435 |
| 6 km | C03, C10, C06, C07 | $890k | 16,264 | 85.11% | 7,282 |

At 3 km, the greedy plan covers **15,484 households** versus **14,547** for lowest-cost-first selection—a **937-household improvement** under identical conditions. These are geometric counts, not demand or revenue forecasts.

## Workflow

```mermaid
flowchart LR
    A[Inputs<br/>seed · cells · radius · budget] --> B[Preparation<br/>road graph · demand cells]
    B --> C[Analysis<br/>Dijkstra distances · candidate overlap]
    C --> D[Evaluation<br/>union checks · baseline · river gap]
    D --> E[Compare<br/>3 km vs 6 km · CSV/JSON]
    E -. decision only; fixed distances .-> A
```

Every workflow step exposes records, graph calculations, coverage sets, or measured results. A keyboard-accessible case-study dialog explains the executive summary, problem, data, method, current results, limitations, and guided experiment.

## Setup

Requires **Python 3.11**, CPU only. Runtime uses no network, keys, external fonts, remote tiles, or external map assets. Direct dependencies are pinned in `requirements.txt`; development tools are in `requirements-dev.txt`.

### Windows PowerShell

```powershell
cd geospatial-site-selector
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit, normally `http://localhost:8501`.

### Linux / macOS Bash

```bash
cd geospatial-site-selector
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m streamlit run app.py
```

## Verification

From the project root with the environment activated:

```bash
python -m pip check
python -m pytest -q
python -m ruff check .
jupyter execute --inplace notebooks/exploratory_analysis.ipynb
```

PowerShell uses the same commands after activation. The notebook begins with documented working-directory setup and imports the same local functions as the app. Tests cover reproducibility, schema, known shortest paths, duplicate sites, unreachable nodes, no-affordable budgets, independent union calculations, baselines, reset, exports, and Streamlit interactions.

## Project guide

```text
geospatial-site-selector/
├── app.py                         # Streamlit workflow and native accessible dialog
├── .streamlit/config.toml         # Offline launch and navy/cyan theme
├── data/generate_data.py          # Fictional grid, demand, river, and sites
├── src/preprocessing.py           # Schema and distance-quality checks
├── src/model.py                   # Dijkstra, coverage, greedy and baseline algorithms
├── src/evaluation.py              # Independent union and feasibility references
├── src/visualization.py           # Local coordinate map and frontier charts
├── src/workflow.py                # Defaults, filters, CSV/JSON exports
├── notebooks/exploratory_analysis.ipynb
├── tests/                        # Graph, unit, and app interaction checks
├── docs/methodology.md            # Algorithms, findings, and limitations
├── docs/data_dictionary.md        # Fields, units, and edge cases
└── assets/screenshots/            # Genuine app captures
```

To materialize the default demand cells outside the app:

```bash
python -m data.generate_data --seed 42 --households 500 --output data/household_clusters.csv
```

Generated CSVs and model artifacts are ignored; source generators remain tracked.

## Methodology and limitations

See [methodology](docs/methodology.md) for graph formulas, greedy selection, baseline comparisons, and the straight-line failure example. See the [data dictionary](docs/data_dictionary.md) for field-level definitions and generation assumptions.

The model omits congestion, travel time, public transport, zoning, land price variation, competition, and behavioral demand capture. Greedy selection is not guaranteed to find the global optimum. Nothing here represents real households, business impact, customers, or deployment history.
