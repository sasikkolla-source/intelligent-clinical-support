"""Intelligent Clinical Support - base version (demo only, adults only)."""
import sqlite3
from contextlib import closing

from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)
DB = "clinical.db"

# field: (label, min allowed, max allowed)
VITALS = {
    "age": ("Age (years)", 18, 120),
    "heart_rate": ("Heart rate (bpm)", 20, 250),
    "systolic_bp": ("Systolic BP (mmHg)", 50, 260),
    "temperature": ("Temperature (°C)", 30, 45),
    "spo2": ("SpO2 (%)", 50, 100),
    "resp_rate": ("Respiratory rate (/min)", 5, 60),
}

# (field, test, level, message)
RULES = [
    ("spo2", lambda v: v < 92, "High", "Low oxygen saturation"),
    ("systolic_bp", lambda v: v < 90, "High", "Low blood pressure"),
    ("systolic_bp", lambda v: v >= 180, "High", "Severely raised blood pressure"),
    ("heart_rate", lambda v: v > 130 or v < 40, "High", "Dangerous heart rate"),
    ("heart_rate", lambda v: 100 < v <= 130, "Medium", "Fast heart rate"),
    ("resp_rate", lambda v: v >= 25 or v <= 8, "High", "Abnormal breathing rate"),
    ("temperature", lambda v: v >= 38, "Medium", "Fever"),
    ("temperature", lambda v: v < 35, "High", "Low body temperature"),
]
ORDER = {"Low": 0, "Medium": 1, "High": 2}


def assess(data):
    """Return (overall risk, list of alerts)."""
    alerts = [(level, msg) for field, test, level, msg in RULES if test(data[field])]

    allergies = [a.strip().lower() for a in data["allergies"].split(",") if a.strip()]
    medicine = data["medicine"].lower()
    for allergy in allergies:
        if allergy in medicine:
            alerts.append(("High", f"Allergy conflict: {allergy}"))

    risk = max((level for level, _ in alerts), key=ORDER.get, default="Low")
    return risk, alerts


def query(sql, args=()):
    with closing(sqlite3.connect(DB)) as con, con:
        con.row_factory = sqlite3.Row
        return con.execute(sql, args).fetchall()


def init_db():
    query("""CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY, name TEXT, age REAL, heart_rate REAL,
        systolic_bp REAL, temperature REAL, spo2 REAL, resp_rate REAL,
        allergies TEXT, medicine TEXT,
        created TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")


def read_form(form):
    data = {k: form.get(k, "").strip() for k in ("name", "allergies", "medicine")}
    if not data["name"]:
        raise ValueError("Enter the patient name.")
    for field, (label, low, high) in VITALS.items():
        try:
            value = float(form.get(field, ""))
        except ValueError:
            raise ValueError(f"{label} must be a number.")
        if not low <= value <= high:
            raise ValueError(f"{label} must be between {low} and {high}.")
        data[field] = value
    return data


@app.route("/", methods=["GET", "POST"])
def index():
    error = None
    if request.method == "POST":
        try:
            data = read_form(request.form)
            cols = ", ".join(data)
            marks = ", ".join("?" * len(data))
            query(f"INSERT INTO patients ({cols}) VALUES ({marks})", tuple(data.values()))
            return redirect(url_for("index"))
        except ValueError as exc:
            error = str(exc)

    patients = []
    for row in query("SELECT * FROM patients ORDER BY id DESC"):
        risk, alerts = assess(dict(row))
        patients.append({**dict(row), "risk": risk, "alerts": alerts})
    patients.sort(key=lambda p: ORDER[p["risk"]], reverse=True)
    return render_template("index.html", patients=patients, vitals=VITALS,
                           error=error, form=request.form)


init_db()

if __name__ == "__main__":
    app.run()
