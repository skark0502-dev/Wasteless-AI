from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "data/demo/processed_data.csv"
SUPPLIED = ROOT / "data/supplied"
MODEL = ROOT / "models/demand_model.joblib"
DB = Path(os.getenv("WASTELESS_DB", ROOT / "data/runtime/wasteless.sqlite3"))
MEALS = ("Breakfast", "Lunch", "Supper")
FLAGS = ("exam_week", "public_holiday", "semester_break", "special_menu")
SETTINGS = {"cost": 0.0, "buffer": 5.0, "weight": 0.0, "emissions": 0.0, "shortage_cost": 0.0}
PROVENANCE = "Prototype dataset with unverified provenance. Quantities are meal equivalents."
