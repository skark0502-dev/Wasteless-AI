import pandas as pd

from src.config import FLAGS, MEALS

CATEGORICAL = ["day_of_week", "meal_type"]
NUMERIC = ["month", *FLAGS, "historical_avg_4", "historical_avg_same_meal", "history_count"]
FEATURES = CATEGORICAL + NUMERIC


def calendar(frame):
    result = frame.copy()
    dates = pd.to_datetime(result["date"])
    result["day_of_week"] = dates.dt.day_name()
    result["month"] = dates.dt.month
    return result


def history_features(frame):
    """Input contains one observation per date and meal, for one organization."""
    frame = calendar(frame).sort_values(["date", "meal_type"]).reset_index(drop=True)
    if frame.duplicated(["date", "meal_type"]).any():
        raise ValueError("Each date and meal must be unique.")
    groups = frame.groupby("meal_type")["meals_demanded"]
    frame["history_count"] = groups.cumcount()
    frame["historical_avg_4"] = groups.transform(lambda s: s.shift().rolling(4, min_periods=1).mean())
    frame["historical_avg_same_meal"] = groups.transform(lambda s: s.shift().expanding().mean())
    return frame


def forecast_features(history, date, meal, flags):
    if meal not in MEALS:
        raise ValueError("Choose a supported meal type.")
    date = pd.Timestamp(date).date().isoformat()
    past = history.loc[(history["meal_type"] == meal) & (history["date"] < date)].sort_values("date")
    demand = past["meals_demanded"]
    row = {"date": date, "meal_type": meal, **{key: int(flags[key]) for key in FLAGS},
           "historical_avg_4": demand.tail(4).mean(), "historical_avg_same_meal": demand.mean(),
           "history_count": len(past)}
    return calendar(pd.DataFrame([row]))[FEATURES], past
