from pathlib import Path

from streamlit.testing.v1 import AppTest

import pytest


@pytest.fixture
def app(tmp_path, monkeypatch):
    import src.config
    monkeypatch.setattr(src.config, "DB", tmp_path / "app.sqlite3")
    return AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30).run()


def select_page(app, name):
    app.sidebar.radio(key="page").set_value(name).run()
    assert not app.exception


def button(app, label):
    return next(widget for widget in app.button if widget.label == label)


@pytest.mark.parametrize("page,chart_count", [("Overview", 4), ("Meal records", 0), ("AI forecast", 0),
                                              ("Impact reports", 3), ("Model insights", 4), ("Settings & about", 0)])
def test_navigation(app, page, chart_count):
    select_page(app, page)
    assert len(app.get("plotly_chart")) == chart_count


def test_forecast_journey(app):
    select_page(app, "AI forecast")
    button(app, "Generate forecast").click().run()
    assert not app.exception
    assert len(app.metric) == 5
    strategy = next(w for w in app.selectbox if w.label == "Buffer strategy")
    strategy.set_value("Fixed percentage").run()
    initial = next(w.value for w in app.metric if w.label == "Prepare")
    app.slider(key="buffer_1").set_value(20).run()
    assert initial != next(w.value for w in app.metric if w.label == "Prepare")
    button(app, "Save forecast").click().run()
    assert any(w.value == "Forecast saved." for w in app.success)


def test_record_form_and_empty_filter(app):
    app.multiselect(key="overview_1_meal").set_value([]).run()
    assert any("No meal records" in w.value for w in app.info)
    select_page(app, "Meal records")
    app.radio(key="management_1").set_value("Add record").run()
    next(w for w in app.number_input if w.label == "Meals served").set_value(10)
    button(app, "Add meal record").click().run()
    assert any("cannot exceed" in w.value for w in app.error)
    next(w for w in app.number_input if w.label == "Meals prepared").set_value(15)
    button(app, "Add meal record").click().run()
    assert any("Meal record saved" in w.value for w in app.success)
