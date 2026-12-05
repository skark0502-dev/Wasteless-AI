from contextlib import contextmanager
from datetime import date
from math import isfinite
from pathlib import Path
import sqlite3

import pandas as pd

from src.config import DB, DEMO, FLAGS, MEALS, SETTINGS

REQUIRED = ("date", "meal_type", "meals_prepared", "meals_served", "students_turned_away")
FIELDS = ("date", "meal_type", "expected_attendance", "actual_attendance", "meals_prepared",
          "meals_served", "students_turned_away", "food_wasted", "meals_demanded", *FLAGS, "notes")
SCHEMA = """
CREATE TABLE IF NOT EXISTS organizations (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, kind TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS meals (
    id INTEGER PRIMARY KEY, org INTEGER NOT NULL REFERENCES organizations(id),
    date TEXT NOT NULL, meal_type TEXT NOT NULL CHECK(meal_type IN ('Breakfast','Lunch','Supper')),
    expected_attendance INTEGER CHECK(expected_attendance >= 0),
    actual_attendance INTEGER CHECK(actual_attendance >= 0),
    meals_prepared INTEGER NOT NULL CHECK(meals_prepared >= 0),
    meals_served INTEGER NOT NULL CHECK(meals_served BETWEEN 0 AND meals_prepared),
    students_turned_away INTEGER NOT NULL CHECK(students_turned_away >= 0),
    food_wasted INTEGER NOT NULL CHECK(food_wasted = meals_prepared - meals_served),
    meals_demanded INTEGER NOT NULL CHECK(meals_demanded = meals_served + students_turned_away),
    exam_week INTEGER NOT NULL CHECK(exam_week IN (0,1)),
    public_holiday INTEGER NOT NULL CHECK(public_holiday IN (0,1)),
    semester_break INTEGER NOT NULL CHECK(semester_break IN (0,1)),
    special_menu INTEGER NOT NULL CHECK(special_menu IN (0,1)),
    notes TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(org, date, meal_type)
);
CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY, org INTEGER NOT NULL REFERENCES organizations(id),
    forecast_date TEXT NOT NULL, meal_type TEXT NOT NULL,
    predicted_demand REAL NOT NULL CHECK(predicted_demand >= 0),
    recommended_quantity INTEGER NOT NULL CHECK(recommended_quantity >= 0),
    buffer_strategy TEXT NOT NULL, buffer_value REAL NOT NULL CHECK(buffer_value >= 0),
    model_version TEXT NOT NULL, mode TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS predictions_org_date ON predictions(org, forecast_date);
CREATE TABLE IF NOT EXISTS settings (
    org INTEGER NOT NULL REFERENCES organizations(id),
    key TEXT NOT NULL, value REAL NOT NULL, PRIMARY KEY(org,key)
);
CREATE TABLE IF NOT EXISTS migrations (name TEXT PRIMARY KEY);
"""


def integer(value, label, optional=False):
    if value is None or pd.isna(value) or str(value).strip() == "":
        if optional:
            return None
        raise ValueError(f"{label} is required.")
    try:
        number = float(value)
    except (ValueError, TypeError):
        raise ValueError(f"{label} must be a nonnegative whole number.") from None
    if not isfinite(number) or number < 0 or number > 1_000_000_000 or not number.is_integer():
        raise ValueError(f"{label} must be a whole number from 0 to 1 billion.")
    return int(number)


def clean_record(row):
    try:
        day = date.fromisoformat(str(row.get("date", "")).strip())
    except ValueError:
        raise ValueError("Date must use YYYY-MM-DD.") from None
    meal = str(row.get("meal_type", "")).strip().title()
    if meal not in MEALS:
        raise ValueError("Meal type must be Breakfast, Lunch or Supper.")
    result = {"date": day.isoformat(), "meal_type": meal}
    for key in ("expected_attendance", "actual_attendance", *REQUIRED[2:]):
        result[key] = integer(row.get(key), key.replace("_", " "), key.endswith("_attendance"))
    if result["meals_served"] > result["meals_prepared"]:
        raise ValueError("Meals served cannot exceed meals prepared.")
    result["meals_demanded"] = result["meals_served"] + result["students_turned_away"]
    result["food_wasted"] = result["meals_prepared"] - result["meals_served"]
    for key in ("food_wasted", "meals_demanded"):
        supplied = integer(row.get(key), key.replace("_", " "), optional=True)
        if supplied is not None and supplied != result[key]:
            raise ValueError(f"{key.replace('_', ' ')} does not match the derived quantity.")
    for key in FLAGS:
        flag = row.get(key, 0)
        flag = integer(flag, key.replace("_", " "), optional=True) or 0
        if flag not in (0, 1):
            raise ValueError(f"{key.replace('_', ' ')} must be 0 or 1.")
        result[key] = flag
    notes = row.get("notes")
    result["notes"] = "" if notes is None or pd.isna(notes) else str(notes).strip()
    if len(result["notes"]) > 2000:
        raise ValueError("Notes must be at most 2,000 characters.")
    return result


class Database:
    def __init__(self, path=DB):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connection(self):
        conn = sqlite3.connect(self.path, timeout=15)
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def initialize(self, demo=True):
        with self.connection() as conn:
            conn.executescript(SCHEMA)
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("INSERT OR IGNORE INTO organizations VALUES(1, 'Campus Mess Demo', 'College mess', CURRENT_TIMESTAMP)")
            if demo and not conn.execute("SELECT 1 FROM migrations WHERE name = 'demo_v1'").fetchone():
                rows = pd.read_csv(DEMO).rename(columns={"hostel_students_present": "actual_attendance"}).to_dict("records")
                for row in rows:
                    self._insert(conn, 1, clean_record(row))
                conn.execute("INSERT INTO migrations VALUES('demo_v1')")

    def organizations(self):
        with self.connection() as conn:
            return conn.execute("SELECT id, name, kind FROM organizations ORDER BY id").fetchall()

    def add_org(self, name, kind):
        name = name.strip()
        if not 1 <= len(name) <= 80 or kind not in ("College mess", "Restaurant", "Cafeteria"):
            raise ValueError("Enter an organization name of 1–80 characters and a supported type.")
        with self.connection() as conn:
            return conn.execute("INSERT INTO organizations(name,kind) VALUES(?,?)", (name, kind)).lastrowid

    def records(self, org):
        with self.connection() as conn:
            frame = pd.read_sql_query("SELECT * FROM meals WHERE org = ? ORDER BY date, meal_type", conn, params=(org,))
        return frame

    @staticmethod
    def _insert(conn, org, row):
        columns = ",".join(FIELDS)
        placeholders = ",".join("?" for _ in FIELDS)
        return conn.execute(f"INSERT INTO meals(org,{columns}) VALUES(?,{placeholders})",
                            (org, *(row[key] for key in FIELDS))).lastrowid

    def save(self, org, row, record_id=None):
        row = clean_record(row)
        with self.connection() as conn:
            if record_id is None:
                return self._insert(conn, org, row)
            assignments = ",".join(f"{field} = ?" for field in FIELDS)
            cursor = conn.execute(f"UPDATE meals SET {assignments},updated_at=CURRENT_TIMESTAMP WHERE org=? AND id=?",
                                  (*(row[key] for key in FIELDS), org, record_id))
            if cursor.rowcount != 1:
                raise ValueError("The selected record is no longer available.")
            return record_id

    def delete(self, org, record_id):
        with self.connection() as conn:
            cursor = conn.execute("DELETE FROM meals WHERE org=? AND id=?", (org, record_id))
            return cursor.rowcount == 1

    def preview(self, org, frame):
        missing = set(REQUIRED) - set(frame)
        if missing:
            raise ValueError("Missing CSV columns: " + ", ".join(sorted(missing)))
        existing = self.records(org)
        seen = set(zip(existing.date, existing.meal_type))
        accepted, errors = [], []
        for index, row in enumerate(frame.to_dict("records"), start=2):
            try:
                cleaned = clean_record(row)
                key = (cleaned["date"], cleaned["meal_type"])
                if key in seen:
                    raise ValueError("Duplicate date and meal in this organization or file.")
                seen.add(key)
                accepted.append(cleaned)
            except ValueError as exc:
                errors.append({"CSV row": index, "Date": row.get("date"), "Meal": row.get("meal_type"), "Issue": str(exc)})
        return accepted, errors

    def import_rows(self, org, rows):
        with self.connection() as conn:
            for row in rows:
                self._insert(conn, org, clean_record(row))
        return len(rows)

    def settings(self, org):
        with self.connection() as conn:
            rows = conn.execute("SELECT key,value FROM settings WHERE org=?", (org,)).fetchall()
        return {**SETTINGS, **dict(rows)}

    def save_settings(self, org, values):
        for key, val in values.items():
            if key not in SETTINGS or not isfinite(val) or val < 0 or (key == "buffer" and val > 100):
                raise ValueError(f"Invalid setting: {key}")
        with self.connection() as conn:
            conn.executemany("INSERT INTO settings VALUES(?,?,?) ON CONFLICT(org,key) DO UPDATE SET value=excluded.value",
                             ((org, k, v) for k, v in values.items()))

    def save_prediction(self, org, result):
        keys = ("forecast_date", "meal_type", "predicted_demand", "recommended_quantity", "buffer_strategy",
                "buffer_value", "model_version", "mode")
        with self.connection() as conn:
            return conn.execute(
                "INSERT INTO predictions(org," + ",".join(keys) + ") VALUES(?,?,?,?,?,?,?,?,?)",
                (org, *(result[key] for key in keys)),
            ).lastrowid

    def predictions(self, org):
        with self.connection() as conn:
            return pd.read_sql_query("SELECT * FROM predictions WHERE org=? ORDER BY id DESC", conn, params=(org,))
