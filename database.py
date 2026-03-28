"""
database.py — Drone Security Analyst Agent
==========================================
This file handles ALL saving and loading of data.
We use SQLite — a simple database that saves as a single file.
No installation needed, it's built into Python!

Three tables:
  1. events  → every detected object/activity
  2. frames  → indexed video frames (searchable)
  3. alerts  → all generated security alerts
"""

import sqlite3
import os
from datetime import datetime

DB_FILE = "drone_security.db"


def get_connection():
    """Opens a connection to the database file."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row  # lets us access columns by name
    return conn


def init_database():
    """
    Creates all tables if they don't exist yet.
    Safe to call multiple times — won't overwrite existing data.
    """
    conn = get_connection()
    cursor = conn.cursor()

    # Table 1: every detected event
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            frame       INTEGER,
            time        TEXT,
            location    TEXT,
            object      TEXT,
            activity    TEXT,
            description TEXT,
            is_night    INTEGER,
            altitude    REAL,
            battery     INTEGER,
            speed       REAL,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table 2: frame index (for searching by time or object)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS frames (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            frame       INTEGER UNIQUE,
            time        TEXT,
            location    TEXT,
            object      TEXT,
            activity    TEXT,
            description TEXT,
            is_night    INTEGER,
            tags        TEXT,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Table 3: security alerts
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            frame       INTEGER,
            time        TEXT,
            location    TEXT,
            severity    TEXT,
            message     TEXT,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()
    print("[DB] Database initialised successfully.")


def save_event(frame_data: dict):
    """Saves one frame's detection data to the events table."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO events
            (frame, time, location, object, activity, description, is_night, altitude, battery, speed)
        VALUES
            (:frame, :time, :location, :object, :activity, :description, :is_night, :altitude, :battery, :speed)
    """, frame_data)
    conn.commit()
    conn.close()


def save_frame(frame_data: dict):
    """
    Indexes a frame for later searching.
    Builds a 'tags' string so we can search by keyword easily.
    """
    tags = f"{frame_data['object']} {frame_data['activity']} {frame_data['location']}"
    conn = get_connection()
    conn.execute("""
        INSERT OR REPLACE INTO frames
            (frame, time, location, object, activity, description, is_night, tags)
        VALUES
            (:frame, :time, :location, :object, :activity, :description, :is_night, :tags)
    """, {**frame_data, "tags": tags})
    conn.commit()
    conn.close()


def save_alert(alert: dict):
    """Saves a security alert to the alerts table."""
    conn = get_connection()
    conn.execute("""
        INSERT INTO alerts (frame, time, location, severity, message)
        VALUES (:frame, :time, :location, :severity, :message)
    """, alert)
    conn.commit()
    conn.close()


def get_all_events():
    """Returns every logged event."""
    conn = get_connection()
    rows = conn.execute("SELECT * FROM events ORDER BY frame").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_alerts():
    """Returns every alert, newest first."""
    conn = get_connection()
    rows = conn.execute("SELECT * FROM alerts ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_frames(keyword: str):
    """
    Search frames by any keyword — object, activity, or location.
    Example: search_frames("truck") → all truck events
    """
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM frames WHERE tags LIKE ? ORDER BY frame",
        (f"%{keyword}%",)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_frames_by_time(time_str: str):
    """
    Get all frames at a specific time.
    Example: get_frames_by_time("00:01")
    """
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM frames WHERE time = ? ORDER BY frame",
        (time_str,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def reset_database():
    """Deletes and recreates the database. Useful for testing."""
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
        print("[DB] Old database deleted.")
    init_database()


if __name__ == "__main__":
    reset_database()
    print("[DB] Ready to use.")