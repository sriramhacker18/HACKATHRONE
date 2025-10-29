

import sqlite3
from datetime import datetime

DB_PATH = "predictions.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT,
            model TEXT,
            age REAL,
            bmi REAL,
            glucose REAL,
            cholesterol REAL,
            blood_pressure REAL,
            prob REAL,
            label TEXT,
            user_id INTEGER,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def log_prediction(model_name, features: dict, prob: float, label: str, user_id: int):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO logs (ts, model, age, bmi, glucose, cholesterol, blood_pressure, prob, label, user_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
              (datetime.utcnow().isoformat(), model_name,
               features.get("age"), features.get("bmi"), features.get("glucose"),
               features.get("cholesterol"), features.get("blood_pressure"),
               float(prob), label, user_id))
    conn.commit()
    conn.close()

def fetch_last(n=10, user_id=None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    if user_id:
        c.execute("SELECT id, ts, model, age, bmi, glucose, cholesterol, blood_pressure, prob, label FROM logs WHERE user_id = ? ORDER BY id DESC LIMIT ?", (user_id, n))
    else:
        c.execute("SELECT id, ts, model, age, bmi, glucose, cholesterol, blood_pressure, prob, label FROM logs ORDER BY id DESC LIMIT ?", (n,))
    rows = c.fetchall()
    conn.close()
    return rows

if __name__ == "__main__":
    init_db()
    print("DB initialized at", DB_PATH)
