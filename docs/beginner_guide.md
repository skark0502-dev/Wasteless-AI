# Beginner guide

## Start with one meal

Suppose the mess prepares 120 meals, serves 110 and turns two people away. Enter these three quantities on **Meal records**. The application records demand of 112 and an unserved surplus of 10. It treats the two unmet requests as one meal equivalent each. If you measure leftovers from plates later, keep those measurements in a separate field with their own unit.

## Follow a forecast

Choose a date, lunch and any calendar flags known before preparation. The app derives the weekday and month, fetches lunches with earlier dates and calculates a recent four-lunch average and an overall prior lunch average. It sends these numbers and the calendar information to the Joblib pipeline. In an upcoming forecast, entering a meal outcome in the past can therefore change subsequent features without retraining anything.

The forest contains 160 decision trees. Each tree learns combinations of inputs that split historical demand into more similar groups. The forecast averages the trees' predictions. Preprocessing encodes the meal and weekday, and fills missing numeric features using training medians.

The buffer is a separate kitchen policy. A 5% fixed buffer on 500 predicted meals produces 525 meals. Under Balanced, the system takes the 75th percentile of positive validation misses for that meal type and adds it to the forecast. The result rounds upward. The empirical band adds the 10th and 90th percentile signed errors to forecast demand. A displayed risk of 10% would mean 10% of comparable validation errors exceeded the selected buffer.

## Read the code

| File | Responsibility |
|---|---|
| `app.py` | Initializes the database, loads the model and routes the six pages |
| `src/views.py` | Streamlit forms, data views and interactive Plotly charts |
| `src/database.py` | Validates records and writes SQLite transactions |
| `src/features.py` | Derives the calendar and strictly earlier historical features |
| `src/train_model.py` | Fits and evaluates models on chronological splits, then exports artifacts |
| `src/predict.py` | Loads the trusted bundle and produces one forecast |
| `src/recommendation.py` | Applies buffers and computes simulated operational differences |
| `models/` | Fitted pipeline, input schema, calibration and evaluation CSVs |
| `data/demo/` | Frozen demo CSV used for initialization and replay |
| `data/prior/` | Revision materials available in the earlier project archive |
| `tests/` | Backend, model and Streamlit state checks |

Use Settings to change cost assumptions, and `assets/styles.css` for visual changes. To add a validated model feature, update both feature-building paths, add a parity check, retrain and compare validation performance.

## Troubleshoot

- **Missing module**. Reopen the extracted project directory, activate its virtual environment and reinstall requirements.
- **Port in use**. Run `python -m streamlit run app.py --server.port 8502` and open the URL shown.
- **Bad CSV row**. Read the preview issue and correct the date, counts or duplicate key.
- **Empty forecast or stale history**. Add a completed earlier record for the same meal type. Use replay to demonstrate with complete prototype history.
- **Model load error after changing packages**. Reinstall the pinned package versions, or retrain with the intended deployment stack. Use only trusted Joblib files.
- **Reset a demo**. Stop Streamlit and launch with a new `WASTELESS_DB` path if you want a fresh copy while retaining the original database.

For local-data model evaluation and review, follow the [deployment guide](deployment_guide.md).
