import os
import random
from flask import Flask, jsonify, request
import sqlite3
from datetime import date

app = Flask(__name__)

DB_NAME = os.environ.get("DB_NAME", "aceest_fitness.db")

PROGRAM_TEMPLATES = {
    "Fat Loss": ["Full Body HIIT", "Circuit Training", "Cardio + Weights"],
    "Muscle Gain": ["Push/Pull/Legs", "Upper/Lower Split", "Full Body Strength"],
    "Beginner": ["Full Body 3x/week", "Light Strength + Mobility"],
}


# ---------- DATABASE ----------

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            age INTEGER,
            height REAL,
            weight REAL,
            program TEXT,
            membership_status TEXT DEFAULT 'Active',
            membership_end TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS workouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT NOT NULL,
            date TEXT NOT NULL,
            workout_type TEXT,
            duration_min INTEGER,
            notes TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_name TEXT NOT NULL,
            week TEXT,
            adherence INTEGER
        )
    """)

    conn.commit()
    conn.close()


# ---------- ROUTES ----------

@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/clients", methods=["GET"])
def get_clients():
    conn = get_db()
    rows = conn.execute("SELECT * FROM clients ORDER BY name").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/clients", methods=["POST"])
def add_client():
    data = request.get_json()
    if not data or not data.get("name"):
        return jsonify({"error": "name is required"}), 400

    name = data["name"].strip()
    age = data.get("age")
    height = data.get("height")
    weight = data.get("weight")
    membership_status = data.get("membership_status", "Active")
    membership_end = data.get("membership_end")

    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO clients (name, age, height, weight, membership_status, membership_end) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (name, age, height, weight, membership_status, membership_end),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": f"Client '{name}' already exists"}), 409
    conn.close()
    return jsonify({"message": f"Client '{name}' added successfully"}), 201


@app.route("/clients/<name>", methods=["GET"])
def get_client(name):
    conn = get_db()
    row = conn.execute("SELECT * FROM clients WHERE name = ?", (name,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Client not found"}), 404
    return jsonify(dict(row))


@app.route("/clients/<name>", methods=["PATCH"])
def update_client(name):
    conn = get_db()
    if not conn.execute("SELECT id FROM clients WHERE name = ?", (name,)).fetchone():
        conn.close()
        return jsonify({"error": "Client not found"}), 404

    data = request.get_json()
    if not data:
        conn.close()
        return jsonify({"error": "JSON body required"}), 400

    fields = ["age", "height", "weight", "membership_status", "membership_end"]
    updates = {k: v for k, v in data.items() if k in fields}
    if not updates:
        conn.close()
        return jsonify({"error": "No valid fields to update"}), 400

    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [name]
    conn.execute(f"UPDATE clients SET {set_clause} WHERE name = ?", values)
    conn.commit()
    conn.close()
    return jsonify({"message": f"Client '{name}' updated successfully"})


@app.route("/clients/<name>", methods=["DELETE"])
def delete_client(name):
    conn = get_db()
    if not conn.execute("SELECT id FROM clients WHERE name = ?", (name,)).fetchone():
        conn.close()
        return jsonify({"error": "Client not found"}), 404

    conn.execute("DELETE FROM clients WHERE name = ?", (name,))
    conn.execute("DELETE FROM workouts WHERE client_name = ?", (name,))
    conn.execute("DELETE FROM progress WHERE client_name = ?", (name,))
    conn.commit()
    conn.close()
    return jsonify({"message": f"Client '{name}' deleted successfully"})


@app.route("/clients/<name>/program", methods=["POST"])
def generate_program(name):
    conn = get_db()
    row = conn.execute("SELECT id FROM clients WHERE name = ?", (name,)).fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Client not found"}), 404

    program_type = random.choice(list(PROGRAM_TEMPLATES.keys()))
    program_detail = random.choice(PROGRAM_TEMPLATES[program_type])

    conn.execute("UPDATE clients SET program = ? WHERE name = ?", (program_detail, name))
    conn.commit()
    conn.close()
    return jsonify({"client": name, "program": program_detail, "type": program_type})


@app.route("/clients/<name>/workouts", methods=["GET"])
def get_workouts(name):
    conn = get_db()
    if not conn.execute("SELECT id FROM clients WHERE name = ?", (name,)).fetchone():
        conn.close()
        return jsonify({"error": "Client not found"}), 404

    rows = conn.execute(
        "SELECT * FROM workouts WHERE client_name = ? ORDER BY date DESC", (name,)
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/clients/<name>/workouts", methods=["POST"])
def add_workout(name):
    conn = get_db()
    if not conn.execute("SELECT id FROM clients WHERE name = ?", (name,)).fetchone():
        conn.close()
        return jsonify({"error": "Client not found"}), 404

    data = request.get_json()
    if not data:
        conn.close()
        return jsonify({"error": "JSON body required"}), 400

    workout_date = data.get("date", date.today().isoformat())
    workout_type = data.get("workout_type", "")
    duration_min = data.get("duration_min", 0)
    notes = data.get("notes", "")

    conn.execute(
        "INSERT INTO workouts (client_name, date, workout_type, duration_min, notes) "
        "VALUES (?, ?, ?, ?, ?)",
        (name, workout_date, workout_type, duration_min, notes),
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Workout added"}), 201


@app.route("/clients/<name>/membership", methods=["GET"])
def get_membership(name):
    conn = get_db()
    row = conn.execute(
        "SELECT membership_status, membership_end FROM clients WHERE name = ?", (name,)
    ).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Client not found"}), 404
    return jsonify({"client": name, "membership_status": row["membership_status"],
                    "membership_end": row["membership_end"]})


@app.route("/clients/<name>/progress", methods=["GET"])
def get_progress(name):
    conn = get_db()
    rows = conn.execute(
        "SELECT week, adherence FROM progress WHERE client_name = ? ORDER BY id", (name,)
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/clients/<name>/progress", methods=["POST"])
def add_progress(name):
    conn = get_db()
    if not conn.execute("SELECT id FROM clients WHERE name = ?", (name,)).fetchone():
        conn.close()
        return jsonify({"error": "Client not found"}), 404

    data = request.get_json()
    if not data or "week" not in data or "adherence" not in data:
        conn.close()
        return jsonify({"error": "week and adherence are required"}), 400

    conn.execute(
        "INSERT INTO progress (client_name, week, adherence) VALUES (?, ?, ?)",
        (name, data["week"], data["adherence"]),
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Progress logged"}), 201


# ---------- ENTRY POINT ----------

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=False)
