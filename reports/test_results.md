# WasteLess AI test report

**Release result:** 37 passed, zero failures in the final Pytest run. Linux, Python 3.12, Streamlit 1.52.2, Chromium and a disposable SQLite database.

| Area | Checks executed | Final result |
|---|---|---|
| Data validation and SQLite | Invalid quantities and dates, balance equations, unique keys, edit and deletion, atomic import, organization isolation, seed idempotence, settings and predictions | Passed |
| Model training and inference | Full model built, serialized and loaded. Candidate training exercised in Pytest. Same-date / future outcome exclusion, online and offline history parity, missing lag handling, unseen categorical values and nonnegative forecasts | Passed |
| Buffer and simulation | Fixed zero, normal and high buffers, zero and extreme demand, dynamic strategies, insufficient calibration, negative inputs, rounding, surplus and shortage signs, optional cost and environmental assumptions | Passed |
| Streamlit AppTest | Six pages, chart elements, empty meal filters, record form checks, buffer what-if and forecast saving | Passed |
| Chromium | Six rendered pages, chart presence and aggregation control, historical replay, upcoming forecast and stale-data warning, saved forecast, invalid and valid record submissions, mixed valid/duplicate CSV import, CSV downloads and settings after a page reload | Passed |
| Process restart | Reopened Streamlit in a fresh process against the browser test database. Verified 3,290 records, the saved forecast and ₹17 setting | Passed |
| Presentation and images | 12 editable slides, notes on every slide, two embedded editable chart workbooks and six screenshots captured from Chromium | Passed |

During testing, Streamlit AppTest could not serialize single-select segmented control state. The final chart interval controls use horizontal radio inputs. A browser run also exposed a file-upload rerun that switched away from the CSV preview. The final record-management control retains the selected view. The final browser run completed the import.

## Reproduce

```sh
python -m pytest -q
python -m src.train_model
python -m streamlit run app.py
```

For the optional browser script, install `playwright==1.62.0`, obtain a compatible Chromium binary, start Streamlit with an empty, disposable `WASTELESS_DB` and run:

```sh
python scripts/browser_check.py --chromium /path/to/chromium --screenshots /path/to/captures
```

Browser instrumentation checked representative interactions rather than every plot button or form permutation. Windows and macOS launchers have setup instructions and were not executed in this Linux workspace. Community Cloud deployment, field model accuracy and realized savings remain unverified.
