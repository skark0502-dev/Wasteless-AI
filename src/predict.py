import joblib

from src.config import MODEL
from src.features import forecast_features


def load_model(path=MODEL):
    return joblib.load(path)


def forecast(bundle, history, date, meal, flags):
    data, past = forecast_features(history, date, meal, flags)
    metadata = bundle["metadata"]
    data = data[metadata["features"]]
    pipeline = bundle["pipeline"]
    if pipeline is None:
        result = data.historical_avg_4.fillna(metadata["fallback_demand"]).iloc[0]
    else:
        result = pipeline.predict(data)[0]
    return max(0.0, float(result)), data, past
