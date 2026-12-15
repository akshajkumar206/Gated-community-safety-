import os
import sqlite3
from datetime import datetime, timezone, timedelta

from flask import Flask, g, jsonify, redirect, render_template, request, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-me-in-render-env")

# Render's disk is temporary on the free plan; /tmp always works.
DB_PATH = os.environ.get("DB_PATH", os.path.join("/tmp", "safety.db"))
IST = timezone(timedelta(hours=5, minutes=30))

CATEGORIES = ["Theft", "Suspicious activity", "Road hazard", "Harassment", "Fire or smoke", "Streetlight or power", "Other"]
SEVERITIES = ["Low", "Medium", "High"]

EMERGENCY = [
    ("All emergencies", "112"),
    ("Police", "100"),
    ("Fire", "101"),
    ("Ambulance", "108"),
    ("Women helpline", "1091"),
    ("Child helpline", "1098"),
]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute(
        """CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location TEXT NOT NULL,
            category TEXT NOT NULL,
            severity TEXT NOT NULL,
            description TEXT NOT NULL,
            confirmations INTEGER NOT NULL DEFAULT 0,
            resolved INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )"""
    )
    db.commit()
    db.close()


init_db()


@app.route("/")
def home():
    category = request.args.get("category", "")
    show = request.args.get("show", "open")
    sql, params = "SELECT * FROM reports WHERE 1=1", []
    if category in CATEGORIES:
        sql += " AND category = ?"
        params.append(category)
    if show == "open":
        sql += " AND resolved = 0"
    elif show == "resolved":
        sql += " AND resolved = 1"
    sql += " ORDER BY id DESC LIMIT 100"
    rows = get_db().execute(sql, params).fetchall()
    return render_template(
        "index.html", reports=rows, categories=CATEGORIES, severities=SEVERITIES,
        emergency=EMERGENCY, current_category=category, show=show,
    )


@app.route("/report", methods=["POST"])
def add_report():
    location = request.form.get("location", "").strip()[:120]
    description = request.form.get("description", "").strip()[:600]
    category = request.form.get("category", "Other")
    severity = request.form.get("severity", "Low")
    if not location or not description:
        flash("Add a location and a description to submit a report.", "error")
        return redirect(url_for("home"))
    if category not in CATEGORIES:
        category = "Other"
    if severity not in SEVERITIES:
        severity = "Low"
    now = datetime.now(IST).strftime("%d %b %Y, %I:%M %p")
    db = get_db()
    db.execute(
        "INSERT INTO reports (location, category, severity, description, created_at) VALUES (?,?,?,?,?)",
        (location, category, severity, description, now),
    )
    db.commit()
    flash("Report submitted. Thank you for keeping your area safe.", "ok")
    return redirect(url_for("home"))


@app.route("/confirm/<int:report_id>", methods=["POST"])
def confirm(report_id):
    db = get_db()
    db.execute("UPDATE reports SET confirmations = confirmations + 1 WHERE id = ?", (report_id,))
    db.commit()
    return redirect(request.referrer or url_for("home"))


@app.route("/resolve/<int:report_id>", methods=["POST"])
def resolve(report_id):
    db = get_db()
    db.execute("UPDATE reports SET resolved = 1 WHERE id = ?", (report_id,))
    db.commit()
    flash("Report marked as resolved.", "ok")
    return redirect(request.referrer or url_for("home"))


@app.route("/api/reports")
def api_reports():
    rows = get_db().execute("SELECT * FROM reports ORDER BY id DESC LIMIT 100").fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/health")
def health():
    return "ok"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
