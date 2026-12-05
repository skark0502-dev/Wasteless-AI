# System architecture

```mermaid
flowchart TD
    source["Meal outcomes in CSV or SQLite"] --> validation["Schema and balance validation"]
    validation --> history["Strictly earlier same-meal features"]
    history --> model["Fitted scikit-learn pipeline"]
    model --> forecast["Expected demand"]
    forecast --> buffer["Fixed or adaptive buffer"]
    buffer --> dashboard["Streamlit recommendation"]
    dashboard --> saved["Save forecast to SQLite"]
    dashboard --> feedback["Administrator records actual outcomes"]
    feedback --> source
```

Training reads the frozen dataset, builds the same feature definitions used online, splits full dates, fits the preprocessing and estimators, measures error on validation/test and writes a Joblib bundle plus report files. The live model loads once per Streamlit process.

Upcoming forecasts read only the selected organization's earlier meal outcomes. Demo historical replay uses the frozen CSV so edits to the local demo workspace cannot rewrite the historical evidence. Impact simulations use saved test predictions and realized demo demand. SQL writes are transactional and use foreign keys, a uniqueness constraint, and bound values.

Actual outcomes affect the next forecasts through recent same-meal averages and history count. A new estimator requires explicit retraining and evaluation. The application currently serves the bundled campus model. A future model registry can route separately validated models and calibration data to each organization.

Possible extensions include sensor-based weighing, plate-waste measurement with computer vision, QR attendance, menu-level demand models, ingredient procurement, restaurant POS mapping, surplus redistribution, supermarket expiry tracking and mobile data capture. These are future work.
