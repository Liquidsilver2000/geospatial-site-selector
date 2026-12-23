"""Streamlit smoke and guided-interaction tests for the geospatial app."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def make_app() -> AppTest:
    return AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=180).run()


def click(app: AppTest, label: str) -> AppTest:
    return next(item for item in app.button if item.label == label).click().run()


def test_app_opens_populated_without_exceptions():
    app = make_app()
    assert not app.exception
    assert app.title[0].value == "Geospatial Site Selector"
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["Incremental households · count"] == "7,523"
    assert metrics["Total coverage · household share"] == "31.65%"
    assert metrics["Plan cost · thousand USD"] == "$830k"
    assert metrics["Underserved households · count"] == "33,435"


def test_guided_radius_change_reuses_fixed_distances():
    app = make_app()
    next(item for item in app.slider if item.key == "radius_input").set_value(6).run()
    assert not app.exception
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["Incremental households · count"] == "16,264"
    assert metrics["Total coverage · household share"] == "85.11%"
    assert metrics["Plan cost · thousand USD"] == "$890k"
    assert metrics["Underserved households · count"] == "7,282"


def test_reset_restores_default_data_selection_and_metrics():
    app = make_app()
    next(item for item in app.slider if item.key == "radius_input").set_value(8).run()
    app = click(app, "Open guided experiment")
    app = click(app, "Reset everything")
    assert not app.exception
    assert app.session_state["active_seed"] == 42
    assert app.session_state["active_households"] == 500
    assert app.session_state["workflow"] == "1 · Inputs"
    assert app.session_state["selected_candidate"] == "C01"
    assert next(item for item in app.slider if item.key == "radius_input").value == 3
    assert (
        next(item for item in app.metric if item.label == "Incremental households · count").value == "7,523"
    )


def test_case_study_dialog_opens_with_dynamic_results():
    app = make_app()
    app = click(app, "View Case Study")
    assert not app.exception
    markdown = "\n".join(item.value for item in app.markdown)
    assert "Executive summary" in markdown
    assert "7,523" in markdown
    assert "Measured results" in markdown
    assert "Guided experiment" in markdown
    app = click(app, "Close case study")
    assert not app.exception
    assert not app.session_state["show_case"]


def test_analysis_selection_updates_candidate_detail():
    app = make_app()
    app = click(app, "Inspect map and overlap")
    assert not app.exception
    assert app.session_state["workflow"] == "3 · Analysis"
    selector = next(item for item in app.selectbox if item.key == "candidate_select")
    selector.set_value("C02").run()
    assert not app.exception
    assert app.session_state["selected_candidate"] == "C02"
    text = "\n".join(item.value for item in app.markdown)
    assert "C02 · West bank" in text


def test_comparison_and_export_view_is_populated():
    app = make_app()
    app = click(app, "Open guided experiment")
    assert not app.exception
    assert app.session_state["workflow"] == "5 · Compare"
    text = "\n".join(item.value for item in app.markdown)
    assert "from **7,523** to **16,264 households**" in text
    filters = [item for item in app.selectbox if item.key == "result_filter"]
    assert len(filters) == 1
    filters[0].set_value("Underserved cells").run()
    assert not app.exception
    assert app.session_state["result_filter"] == "Underserved cells"
    text = "\n".join(item.value for item in app.markdown)
    assert "demand cells** ready to export" in text
