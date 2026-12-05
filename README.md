# WasteLess AI

**Predict Better. Prepare Smarter. Waste Less.**

WasteLess AI helps a college mess estimate meal demand and choose a preparation quantity. The local Streamlit app includes an overview dashboard, meal records and CSV management, upcoming forecasts and historical replay, impact reports, model evaluation and organization settings.

## Run the demo

Install **Python 3.12**, extract the complete ZIP and open a terminal in the extracted `WasteLess-AI` folder.

**Windows (Command Prompt)**

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m scripts.setup_demo
python -m streamlit run app.py
```

**macOS or Linux**

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.setup_demo
python -m streamlit run app.py
```

Open the **Local URL** printed in the terminal, normally `http://localhost:8501`. The app also initializes the demo on first launch. After dependencies are installed, `run.bat` and `sh run.sh` start the app from an activated environment. Press **Ctrl+C** to stop it.

Start with **AI forecast → Historical replay → Generate forecast**. The first replay date is 20 July 2025. View the recorded comparison, try the fixed and adaptive buffers, then save a forecast.

## Data and results

The 3,288 prototype meal records cover January 2023 through December 2025 and have unverified provenance. All quantities are meal equivalents. Descriptive charts use existing records. The impact report uses frozen chronological test predictions and simulates preparation outcomes.

| Random Forest | MAE | RMSE | R² |
|---|---:|---:|---:|
| Validation, 492 meals | 195.14 | 258.81 | 0.9813 |
| Test, 495 meals | 167.77 | 242.52 | 0.9921 |

The test period was already viewed in prior project work. Evaluation uses earlier observed outcomes as they become available. Independent field evaluation and realized savings remain unverified. Model behavior on other organizations requires a separate evaluation.

## Architecture and files

Python, Pandas and scikit-learn build and score strictly earlier same-meal features. Joblib stores the fitted pipeline. SQLite stores user records, settings and forecasts. Streamlit and Plotly deliver the dashboard.

- [Architecture and feedback loop](docs/architecture.md)
- [Beginner guide](docs/beginner_guide.md)
- [Data dictionary](docs/data_dictionary.md)
- [Data quality audit](reports/data_quality_report.md)
- [Model evaluation](reports/model_evaluation.md)
- [Test report](reports/test_results.md)
- [Deployment and controlled retraining](docs/deployment_guide.md)
- [Three-minute pitch and five-minute demo](docs/hackathon_demo.md)
- [Judge questions and answers](docs/judge_questions.md)
- [Actual application screenshots](docs/screenshots/)
- [Editable pitch deck](docs/WasteLess-AI-Presentation.pptx)

Reproduce the bundled training run with `python -m src.train_model`. Restart the app after training so cached artifacts reload. Run automated checks with `python -m pytest -q`.

The code uses the MIT License. The bundled data, model and prior analysis derive from materials supplied for this prototype. Their redistribution rights have not been established. See the deployment guide before sharing them.
