"""Plotly coordinate maps and coverage-cost visualizations."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from data.generate_data import RegionData

CYAN = "#42DCE8"
ORANGE = "#FFAD66"
PURPLE = "#B7A6FF"
MUTED = "#9DB0C3"
TEXT = "#F4F8FB"
GRID = "rgba(112, 157, 171, 0.16)"


def style_figure(figure: go.Figure, height: int = 410) -> go.Figure:
    figure.update_layout(
        height=height,
        margin={"l": 56, "r": 24, "t": 50, "b": 56},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Segoe UI, Helvetica Neue, Arial, sans-serif", "color": TEXT, "size": 13},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0},
        hoverlabel={"bgcolor": "#101827", "font": {"color": TEXT}},
        colorway=[CYAN, ORANGE, PURPLE],
    )
    figure.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    figure.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    return figure


def region_map_figure(
    region: RegionData,
    coverage: pd.DataFrame,
    selected_candidate: str,
    plan_site_ids: list[str],
) -> go.Figure:
    """Draw local coordinates only; no remote tiles or external map assets."""
    figure = go.Figure()
    road_x, road_y = [], []
    for left, right in region.graph.edges:
        road_x.extend([left[0], right[0], None])
        road_y.extend([left[1], right[1], None])
    figure.add_trace(
        go.Scatter(
            x=road_x,
            y=road_y,
            mode="lines",
            name="Roads",
            line={"color": "rgba(157,176,195,0.22)", "width": 1},
            hoverinfo="skip",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=[11.5, 11.5],
            y=[0, 24],
            mode="lines",
            name="River",
            line={"color": "#368EAE", "width": 5, "dash": "dot"},
            hoverinfo="skip",
        )
    )
    for covered, label, color, symbol in (
        (True, "Covered", CYAN, "circle"),
        (False, "Underserved", ORANGE, "x"),
    ):
        group = coverage.loc[coverage["covered"] == covered]
        figure.add_trace(
            go.Scatter(
                x=group["x"],
                y=group["y"],
                mode="markers",
                name=label,
                marker={
                    "size": 5 + group["households"] / 28,
                    "color": color,
                    "symbol": symbol,
                    "opacity": 0.72,
                },
                customdata=group[["household_id", "households", "distance_to_selected_km"]],
                hovertemplate=(
                    "%{customdata[0]}<br>Households %{customdata[1]:,}"
                    "<br>Distance to inspected site %{customdata[2]:.2f} km<extra></extra>"
                ),
            )
        )
    opposite = coverage.loc[coverage["opposite_bank_selected"]]
    if not opposite.empty:
        figure.add_trace(
            go.Scatter(
                x=opposite["x"],
                y=opposite["y"],
                mode="markers",
                name="Opposite bank",
                marker={"size": 13, "symbol": "diamond-open", "color": PURPLE, "line": {"width": 2}},
                hoverinfo="skip",
            )
        )
    existing = region.existing
    figure.add_trace(
        go.Scatter(
            x=existing["x"],
            y=existing["y"],
            mode="markers",
            name="Existing",
            marker={"size": 14, "symbol": "square", "color": TEXT, "line": {"color": "#080C16", "width": 1}},
            customdata=existing[["site_id"]],
            hovertemplate="%{customdata[0]} · existing<extra></extra>",
        )
    )
    candidates = region.candidates
    figure.add_trace(
        go.Scatter(
            x=candidates["x"],
            y=candidates["y"],
            mode="markers",
            name="Candidates",
            marker={"size": 12, "symbol": "circle-open", "color": PURPLE, "line": {"width": 2}},
            customdata=candidates[["site_id", "cost_thousands"]],
            hovertemplate="%{customdata[0]}<br>Cost $%{customdata[1]}k<extra></extra>",
        )
    )
    plan = candidates.loc[candidates["site_id"].isin(plan_site_ids)]
    if not plan.empty:
        figure.add_trace(
            go.Scatter(
                x=plan["x"],
                y=plan["y"],
                mode="markers",
                name="Plan sites",
                marker={"size": 17, "symbol": "cross", "color": CYAN, "line": {"width": 2}},
                customdata=plan[["site_id"]],
                hovertemplate="%{customdata[0]} · in plan<extra></extra>",
            )
        )
    inspected = candidates.loc[candidates["site_id"] == selected_candidate]
    figure.add_trace(
        go.Scatter(
            x=inspected["x"],
            y=inspected["y"],
            mode="markers",
            name="Inspected",
            marker={
                "size": 22,
                "symbol": "diamond",
                "color": "rgba(0,0,0,0)",
                "line": {"color": ORANGE, "width": 3},
            },
            customdata=inspected[["site_id"]],
            hovertemplate="Inspected %{customdata[0]}<extra></extra>",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=[11.5, 11.5],
            y=list(region.crossings),
            mode="markers",
            name="Crossings",
            marker={"size": 12, "symbol": "hourglass", "color": TEXT},
            hovertemplate="River crossing<extra></extra>",
        )
    )
    figure.update_xaxes(title="Local x coordinate (km)", range=[-1, 25], dtick=6, constrain="domain")
    figure.update_yaxes(
        title="Local y coordinate (km)", range=[-1, 25], dtick=6, scaleanchor="x", scaleratio=1
    )
    figure.update_layout(
        legend={"font": {"size": 10}, "orientation": "h", "yanchor": "bottom", "y": 1.01, "x": 0}
    )
    return style_figure(figure, height=640)


def frontier_figure(
    greedy_steps: pd.DataFrame,
    baseline_steps: pd.DataFrame,
    candidates: pd.DataFrame,
    selected_candidate: str,
) -> go.Figure:
    figure = go.Figure()
    for steps, name, color, dash in (
        (greedy_steps, "Greedy", CYAN, "solid"),
        (baseline_steps, "Lowest cost", MUTED, "dash"),
    ):
        figure.add_trace(
            go.Scatter(
                x=steps["cumulative_cost_thousands"],
                y=steps["cumulative_incremental_households"],
                mode="lines+markers",
                name=name,
                line={"color": color, "dash": dash, "width": 2.5},
                marker={"size": 8, "symbol": "circle"},
                customdata=steps[["selected_id"]],
                hovertemplate=(
                    "Cost $%{x}k<br>Incremental households %{y:,}<br>%{customdata[0]}<extra></extra>"
                ),
            )
        )
    figure.add_trace(
        go.Scatter(
            x=candidates["cost_thousands"],
            y=candidates["incremental_households"],
            mode="markers",
            name="Candidates",
            marker={"size": 10, "symbol": "diamond", "color": PURPLE},
            customdata=candidates[["site_id"]],
            hovertemplate="%{customdata[0]}<br>Cost $%{x}k<br>Incremental households %{y:,}<extra></extra>",
        )
    )
    selected = candidates.loc[candidates["site_id"] == selected_candidate]
    figure.add_trace(
        go.Scatter(
            x=selected["cost_thousands"],
            y=selected["incremental_households"],
            mode="markers",
            name="Inspected",
            marker={"size": 21, "symbol": "diamond-open", "color": ORANGE, "line": {"width": 3}},
            customdata=selected[["site_id"]],
            hovertemplate="Inspected %{customdata[0]}<extra></extra>",
        )
    )
    figure.update_xaxes(title="Cost (thousand USD)")
    figure.update_yaxes(title="Incremental households covered")
    return style_figure(figure, height=430)


def composition_figure(metrics: pd.Series) -> go.Figure:
    figure = go.Figure()
    for column, name, color in (
        ("incremental_households", "New unique coverage", CYAN),
        ("overlap_households", "Overlap with existing", ORANGE),
    ):
        figure.add_trace(
            go.Bar(
                x=[metrics[column]],
                y=["Inspected candidate"],
                orientation="h",
                name=name,
                marker={"color": color},
                text=[f"{int(metrics[column]):,}"],
                textposition="inside",
            )
        )
    figure.update_layout(barmode="stack", showlegend=True)
    figure.update_xaxes(title="Households within radius")
    figure.update_yaxes(title="")
    return style_figure(figure, height=250)


def demand_distribution_figure(households: pd.DataFrame) -> go.Figure:
    figure = go.Figure()
    for side, color in (("West", CYAN), ("East", ORANGE)):
        group = households.loc[households["river_side"] == side]
        figure.add_trace(
            go.Histogram(
                x=group["households"], name=f"{side} bank", nbinsx=25, opacity=0.62, marker={"color": color}
            )
        )
    figure.update_layout(barmode="overlay")
    figure.update_xaxes(title="Households per demand cluster")
    figure.update_yaxes(title="Demand cells")
    return style_figure(figure, height=350)
