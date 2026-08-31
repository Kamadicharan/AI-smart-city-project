import sqlite3
from datetime import datetime
import pandas as pd
from config import DB_PATH


def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def init_db():
    conn = get_conn()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            citizen_name TEXT,
            phone TEXT,
            email TEXT DEFAULT '',
            description TEXT NOT NULL,
            category TEXT,
            priority TEXT,
            department TEXT,
            status TEXT DEFAULT 'Submitted',
            latitude REAL,
            longitude REAL,
            image_path TEXT,
            ai_response TEXT,
            resolution_message TEXT DEFAULT '',
            created_at TEXT
        )
    ''')
    # Safely add columns when opening an older database created by the original project.
    columns = {row[1] for row in conn.execute("PRAGMA table_info(complaints)").fetchall()}
    if "email" not in columns:
        conn.execute("ALTER TABLE complaints ADD COLUMN email TEXT DEFAULT ''")
    if "resolution_message" not in columns:
        conn.execute("ALTER TABLE complaints ADD COLUMN resolution_message TEXT DEFAULT ''")
    conn.commit()
    conn.close()


def add_complaint(data):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO complaints
        (citizen_name, phone, email, description, category, priority, department,
         status, latitude, longitude, image_path, ai_response, resolution_message, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        data.get("citizen_name", ""), data.get("phone", ""), data.get("email", ""),
        data["description"], data["category"], data["priority"], data["department"],
        data.get("status", "Submitted"), data.get("latitude"), data.get("longitude"),
        data.get("image_path"), data.get("ai_response", ""), data.get("resolution_message", ""),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))
    conn.commit()
    complaint_id = cur.lastrowid
    conn.close()
    return complaint_id


def get_complaints():
    conn = get_conn()
    df = pd.read_sql_query("SELECT * FROM complaints ORDER BY id DESC", conn)
    conn.close()
    return df


def get_complaint(complaint_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM complaints WHERE id=?", (complaint_id,)).fetchone()
    columns = [d[0] for d in conn.execute("SELECT * FROM complaints LIMIT 0").description]
    conn.close()
    return dict(zip(columns, row)) if row else None


def update_status(complaint_id, status, resolution_message=None):
    conn = get_conn()
    if resolution_message is None:
        conn.execute("UPDATE complaints SET status=? WHERE id=?", (status, complaint_id))
    else:
        conn.execute(
            "UPDATE complaints SET status=?, resolution_message=? WHERE id=?",
            (status, resolution_message, complaint_id),
        )
    conn.commit()
    conn.close()
