import argparse
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

from src.config import DEMO, ROOT, SUPPLIED, PROVENANCE, FLAGS
from src.features import CATEGORICAL, NUMERIC, FEATURES, history_features

SUSPECT = ("2025-01-09", "Lunch")


def split_dates(frame):
    dates = sorted(frame.date.unique())
    train_end, val_end = int(len(dates) * .70), int(len(dates) * .85)
    if train_end < 14 or len(dates) - val_end < 2:
        raise ValueError("Supply at least 20 distinct dates for chronological evaluation.")
    return dates[train_end - 1], dates[val_end - 1]


def forest():
    return RandomForestRegressor(n_estimators=160, min_samples_leaf=3, random_state=42, n_jobs=2)


def pipeline(estimator):
    return make_pipeline(ColumnTransformer([
        ("category", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
        ("number", SimpleImputer(strategy="median", keep_empty_features=True), NUMERIC),
    ]), estimator)


def metrics(actual, pred):
    errors = np.asarray(actual) - np.asarray(pred)
    return {"MAE": mean_absolute_error(actual, pred), "RMSE": root_mean_squared_error(actual, pred),
            "R2": r2_score(actual, pred) if len(errors) >= 2 else None,
            "underprediction_pct": 100 * np.mean(errors > 0),
            "overprediction_pct": 100 * np.mean(errors < 0), "signed_error": -np.mean(errors),
            "rows": len(errors)}


def train(source, output):
    source = Path(source)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(source)
    required = {"date", "meal_type", "meals_demanded", "meals_prepared", "meals_served",
                "students_turned_away", *FLAGS}
    if not required.issubset(raw):
        raise ValueError(f"Missing training columns: {sorted(required - set(raw))}")
    from src.database import clean_record
    if raw.empty:
        raise ValueError("Training data is empty.")
    cleaned_rows = []
    for row in raw.to_dict("records"):
        clean = clean_record(row)
        if pd.isna(row["meals_demanded"]) or clean["meals_demanded"] != row["meals_demanded"]:
            raise ValueError(f"Demand differs from served plus turned away on {row['date']}.")
        cleaned_rows.append(clean)
    raw = pd.DataFrame(cleaned_rows)
    frame = history_features(raw)
    train_end, val_end = split_dates(frame)
    masks = {"training": frame.date <= train_end,
             "validation": (frame.date > train_end) & (frame.date <= val_end), "test": frame.date > val_end}
    splits = {key: frame.loc[mask].copy() for key, mask in masks.items()}
    training = splits["training"]
    default = float(training.meals_demanded.median())
    fitted = {"Linear regression": pipeline(LinearRegression()), "Random forest": pipeline(forest())}
    for model in fitted.values():
        model.fit(training[FEATURES], training.meals_demanded)
    results, by_meal, predictions = [], [], {}
    for split in ("validation", "test"):
        part = splits[split]
        saved = part[["date", "meal_type", "meals_demanded", "meals_prepared", "semester_break"]].copy()
        saved["Historical average"] = part.historical_avg_4.fillna(default)
        for name, model in fitted.items():
            saved[name] = np.maximum(0, model.predict(part[FEATURES]))
        for name in ("Historical average", *fitted):
            results.append({"model": name, "split": split, **metrics(saved.meals_demanded, saved[name])})
            for meal, group in saved.groupby("meal_type"):
                by_meal.append({"model": name, "split": split, "meal_type": meal,
                                **metrics(group.meals_demanded, group[name])})
        predictions[split] = saved
    evaluation = pd.DataFrame(results)
    selected = evaluation.query("split == 'validation'").sort_values(["MAE", "RMSE"]).iloc[0].model
    model = fitted.get(selected)
    validation = predictions["validation"]
    test = predictions["test"]
    for dataset in (validation, test):
        dataset["prediction"] = dataset[selected]
        dataset["residual"] = dataset.meals_demanded - dataset.prediction
    residuals = {meal: group.residual.tolist() for meal, group in validation.groupby("meal_type")}
    is_demo = source.resolve() == DEMO.resolve()
    sensitivity = None
    if is_demo and selected == "Random forest":
        keep = ~((raw.date == SUSPECT[0]) & (raw.meal_type == SUSPECT[1]))
        sensitivity_frame = history_features(raw.loc[keep])
        alternative = pipeline(forest())
        subset = sensitivity_frame[sensitivity_frame.date <= train_end]
        alternative.fit(subset[FEATURES], subset.meals_demanded)
        sensitivity = {}
        for split, mask in (("validation", sensitivity_frame.date.between(train_end, val_end, inclusive="right")),
                            ("test", sensitivity_frame.date > val_end)):
            group = sensitivity_frame.loc[mask]
            pred = np.maximum(0, alternative.predict(group[FEATURES]))
            sensitivity[split] = metrics(group.meals_demanded, pred)
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    importance = {}
    if selected == "Random forest":
        prep, estimator = model.steps[0][1], model.steps[1][1]
        for name, value in zip(prep.get_feature_names_out(), estimator.feature_importances_):
            base = name.split("__", 1)[1]
            key = next((f for f in CATEGORICAL if base.startswith(f + "_")), base)
            importance[key] = importance.get(key, 0.0) + float(value)
    metadata = {
        "version": f"1.0-{sha[:10]}", "selected": selected, "features": FEATURES, "demo": is_demo,
        "sha256": sha, "provenance": PROVENANCE if is_demo else "Operator-supplied source. Verify provenance locally.",
        "limitations": ["Rolling one-date-ahead evaluation uses earlier recorded outcomes.",
                        "External validation and verified savings remain pending."],
        "periods": {k: {"start": v.date.min(), "end": v.date.max(), "rows": len(v)} for k, v in splits.items()},
        "metrics": results, "validation_residuals": residuals, "fallback_demand": default,
        "importance": importance, "sensitivity": sensitivity,
    }
    joblib.dump({"pipeline": model, "metadata": metadata}, output / "demand_model.joblib", compress=3)
    (output / "model_metadata.json").write_text(json.dumps(metadata, indent=2, allow_nan=False), encoding="utf-8")
    evaluation.to_csv(output / "evaluation.csv", index=False)
    pd.DataFrame(by_meal).to_csv(output / "performance_by_meal.csv", index=False)
    for key, dataset in predictions.items():
        dataset.to_csv(output / f"{key}_predictions.csv", index=False)
    print(evaluation.round(2).to_string(index=False))
    print(f"Selected {selected}. Version {metadata['version']}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train and evaluate a local meal demand model.")
    parser.add_argument("--input", type=Path, default=DEMO)
    parser.add_argument("--output", type=Path, default=ROOT / "models")
    args = parser.parse_args()
    if args.input.resolve() != DEMO.resolve() and args.output.resolve() == (ROOT / "models").resolve():
        parser.error("Use a separate --output directory for operator-supplied data.")
    train(args.input, args.output)
