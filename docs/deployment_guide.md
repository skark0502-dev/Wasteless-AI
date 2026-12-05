# Deployment and retraining

## Local or private campus demo

Use the Python 3.12 instructions in README. Run on the demonstration computer and keep `data/runtime/wasteless.sqlite3` on its local disk. Set `WASTELESS_DB` before launching if you prefer a different database path. Stop the app before copying a database as a local backup, or use SQLite's backup API. CSV exports let you preserve operations records separately.

The application is a single-admin demonstration. Its organization selector partitions queries and data. An authenticated, role-based deployment with durable storage is needed for multiple independent administrators.

## GitHub and Streamlit Community Cloud

1. Confirm you have permission to publish the included data and any derived artifacts. If permissions are unknown, keep the supplied files private and use a dataset explicitly authorized for your demo.
2. Upload the contents of `WasteLess-AI` to the root of an authorized GitHub repository. Keep runtime databases, secrets, virtual environments and local logs out of Git.
3. In Streamlit Community Cloud, choose **Create app**, indicate you have a repository, enter its branch and set the main file to `app.py`.
4. Set Python **3.12** in Advanced settings. Deploy, check the logs and verify all pages at the generated URL.
5. For a temporary demo, back up records before a reboot or redeploy. Treat the cloud instance disk as disposable. Keep the local version for durable single-user SQLite or adopt a managed durable database for shared use.

[Streamlit's official deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

## Real college or restaurant configuration

In **Settings and about**, create an organization such as `Restaurant pilot` with type **Restaurant**, select it in the sidebar and import authorized meal-period records. Map the restaurant's morning/lunch/evening service to Breakfast/Lunch/Supper for this trial. Define served and unmet demand consistently across dates. POS or reservation data should be validated before use and the source should record timing explicitly. Forecasting in a new workspace uses only that organization's history, with the campus estimator labeled as a transfer trial. Its empirical calibration and evaluation report remain campus-specific.

### Review a new model

1. Export one organization's chronological records containing observed outcomes and known-before-preparation flags.
2. Run a candidate training build from the project directory.

```sh
python -m src.train_model --input /path/to/authorized-meals.csv --output candidate-model
```

3. Examine candidate validation and test errors, residuals by meal and high-shortage dates. The command requires at least 20 dates for splitting. Collect considerably more representative data for operational decisions and reserve a fresh independent period.
4. Review model routing, replay period, reports and buffer calibration together before wiring approved organization-specific artifacts into the UI. Candidate builds default to a separate directory. The delivered UI is wired to the versioned demo and does not promote candidates automatically.
5. Track live forecast errors and re-evaluate after material calendar, menu or capacity changes. Maintain the previous model version for comparison.

The prototype has no public deployment URL.
