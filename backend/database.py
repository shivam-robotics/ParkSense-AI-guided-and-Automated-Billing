
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "parksense.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plate TEXT,
            entry_time TEXT,
            exit_time TEXT,
            slot TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS occupancy_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            time TEXT,
            occupied_slots INTEGER
        )
    """)

    conn.commit()
    conn.close()

create_tables()
