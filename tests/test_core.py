from datetime import date
import sqlite3

import numpy as np
import pandas as pd
import pytest

from src.config import DEMO, FLAGS, ROOT
from src.database import Database, clean_record
from src.features import FEATURES, forecast_features, history_features
from src.predict import forecast, load_model
from src.recommendation import recommend, simulate
from src.train_model import split_dates, train


@pytest.fixture
def row():
    return {"date": "2026-10-01", "meal_type": "Lunch", "meals_prepared": 120,
            "meals_served": 110, "students_turned_away": 2}


@pytest.fixture
def db(tmp_path):
    value = Database(tmp_path / "db.sqlite3")
    value.initialize(demo=False)
    return value


@pytest.mark.parametrize(
    "field,value", [("date", "today"), ("meal_type", "snack"), ("meals_served", 121),
                    ("meals_prepared", -1), ("students_turned_away", 1.5),
                    ("food_wasted", 3), ("exam_week", 2), ("meals_served", "many"),
                    ("expected_attendance", np.inf)],
)
def test_validation_rejects_bad_rows(row, field, value):
    with pytest.raises(ValueError):
        clean_record({**row, field: value})


def test_record_derivations(row):
    result = clean_record(row)
    assert result["meals_demanded"] == 112
    assert result["food_wasted"] == 10
    assert result["expected_attendance"] is None


def test_database_crud_and_isolation(db, row):
    other = db.add_org("Mock restaurant", "Restaurant")
    record = db.save(1, row)
    with pytest.raises(sqlite3.IntegrityError):
        db.save(1, row)
    db.save(other, row)
    with pytest.raises(ValueError):
        db.save(other, row, record)
    db.save(1, {**row, "meals_served": 111}, record)
    assert Database(db.path).records(1).iloc[0].meals_demanded == 113
    assert db.records(other).iloc[0].meals_demanded == 112
    assert not db.delete(other, record)
    assert db.delete(1, record)
    assert db.records(1).empty


def test_database_demo_idempotence(db):
    db.initialize()
    assert len(db.records(1)) == 3288
    db.delete(1, int(db.records(1).iloc[0].id))
    Database(db.path).initialize()
    assert len(db.records(1)) == 3287


def test_csv_preview_and_atomic_duplicate_handling(db, row):
    good, bad = db.preview(1, pd.DataFrame([row, row, {**row, "meal_type": "Dinner"}]))
    assert len(good) == 1 and len(bad) == 2
    with pytest.raises(sqlite3.IntegrityError):
        db.import_rows(1, good + good)
    assert db.records(1).empty
    assert db.import_rows(1, good) == 1
    assert len(db.preview(1, pd.DataFrame([row]))[1]) == 1
    with pytest.raises(ValueError, match="Missing CSV"):
        db.preview(1, pd.DataFrame(columns=["meal_type"]))


def test_prediction_and_settings_persist(db, row):
    db.save_settings(1, {"cost": 23.0, "buffer": 11.0})
    db.save_prediction(1, {"forecast_date": row["date"], "meal_type": "Lunch", "predicted_demand": 110.1,
                           "recommended_quantity": 120, "buffer_strategy": "Balanced",
                           "buffer_value": 9.2, "model_version": "test", "mode": "upcoming"})
    reopened = Database(db.path)
    reopened.initialize(demo=False)
    assert reopened.settings(1)["cost"] == 23.0
    assert reopened.predictions(1).iloc[0].recommended_quantity == 120
    with pytest.raises(ValueError):
        db.save_settings(1, {"buffer": 105.0})


def test_strictly_earlier_history_and_online_parity():
    sample = pd.read_csv(DEMO).iloc[:24].sample(frac=1, random_state=1)
    features = history_features(sample)
    day = "2023-01-04"
    original, past = forecast_features(sample, day, "Lunch", dict.fromkeys(FLAGS, False))
    changed = sample.copy()
    changed.loc[changed.date >= day, "meals_demanded"] = 99999
    modified, _ = forecast_features(changed, day, "Lunch", dict.fromkeys(FLAGS, False))
    pd.testing.assert_frame_equal(original, modified)
    offline = features.query("date == @day and meal_type == 'Lunch'").iloc[0]
    assert offline.historical_avg_4 == original.historical_avg_4.iloc[0]
    assert offline.historical_avg_same_meal == original.historical_avg_same_meal.iloc[0]
    assert max(past.date) < day
    assert list(original) == FEATURES
    assert pd.isna(features.query("date == '2023-01-01'").historical_avg_4).all()


def test_split_and_model_outputs_match_live_predictions():
    data = pd.read_csv(DEMO)
    ends = split_dates(data)
    assert ends == ("2025-02-05", "2025-07-19")
    bundle = load_model()
    evaluation = pd.read_csv(ROOT / "models/test_predictions.csv")
    for row in evaluation.iloc[[0, 11, -1]].itertuples():
        actual = data.loc[(data.date == row.date) & (data.meal_type == row.meal_type)].iloc[0]
        value, _, past = forecast(bundle, data, row.date, row.meal_type, actual)
        assert value == pytest.approx(row.prediction)
        assert past.date.max() < row.date


def test_model_handles_unseen_categories_and_missing_lags():
    bundle = load_model()
    data = pd.read_csv(DEMO)
    value, frame, past = forecast(bundle, data, date(2023, 1, 1), "Lunch", dict.fromkeys(FLAGS, False))
    assert past.empty and value >= 0
    assert pd.isna(frame.historical_avg_4.iloc[0])
    frame.loc[0, "day_of_week"] = "Unrecognized"
    assert np.isfinite(bundle["pipeline"].predict(frame)).all()


def test_training_serializes_reproducibly(tmp_path):
    x = pd.read_csv(DEMO).iloc[:180]
    filename = tmp_path / "data.csv"
    x.to_csv(filename, index=False)
    output = tmp_path / "model"
    train(filename, output)
    fitted = load_model(output / "demand_model.joblib")
    assert fitted["metadata"]["features"] == FEATURES
    assert not fitted["metadata"]["demo"]
    assert fitted["metadata"]["periods"]["test"]["rows"] == 27
    assert (output / "performance_by_meal.csv").is_file()


@pytest.mark.parametrize("demand,pct,quantity", [(0, 5, 0), (10.1, 0, 11), (100, 5, 105),
                                                   (10.5, 100, 21), (15000, 10, 16500)])
def test_fixed_buffer(demand, pct, quantity):
    assert recommend(demand, "Fixed percentage", pct, [])["quantity"] == quantity


@pytest.mark.parametrize("demand,pct", [(-1, 5), (100, -1), (100, 101), (np.nan, 1)])
def test_invalid_buffer_inputs(demand, pct):
    with pytest.raises(ValueError):
        recommend(demand, "Fixed percentage", pct, [])


def test_dynamic_buffer_and_fallback():
    residuals = list(range(-10, 21))
    results = [recommend(100, strategy, 10, residuals) for strategy in
               ("Waste reduction", "Balanced", "Shortage prevention")]
    assert [r["quantity"] for r in results] == [111, 116, 119]
    assert results[2]["risk"] < results[0]["risk"]
    assert results[0]["range"] == (93, 117)
    fallback = recommend(100, "Balanced", 7, [100])
    assert fallback["fallback"] and fallback["quantity"] == 107 and fallback["risk"] is None


def test_simulation_signs_and_optional_assumptions():
    frame = pd.DataFrame({"meal_type": ["Lunch"] * 3, "meals_prepared": [120, 80, 100],
                          "meals_demanded": [100, 100, 100], "prediction": [80, 110, 100]})
    x = simulate(frame, "Fixed percentage", 0, {}, cost=10, shortage_cost=3, weight=.5, emissions=2)
    assert x.surplus_avoided.to_list() == [20, -10, 0]
    assert x.extra_shortage.to_list() == [20, -20, 0]
    assert x.potential_savings_inr.to_list() == [200, -100, 0]
    assert x.net_scenario_value_inr.to_list() == [140, -40, 0]
    assert x.estimated_co2e_kg.to_list() == [20, -10, 0]
    optional = simulate(frame, "Fixed percentage", 0, {}, emissions=2)
    assert "estimated_co2e_kg" not in optional and "potential_savings_inr" not in optional
