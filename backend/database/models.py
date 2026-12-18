import json
import os
import sqlite3
import time

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lockon.db")


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    return c


def init_db():
    c = _conn()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at REAL NOT NULL,
            ended_at REAL,
            source TEXT NOT NULL DEFAULT 'upload',
            metadata TEXT DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS detections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            frame_index INTEGER NOT NULL,
            timestamp_sec REAL NOT NULL,
            detections_json TEXT NOT NULL,
            tracking_json TEXT DEFAULT '{}',
            aim_json TEXT DEFAULT '{}',
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        );
        CREATE TABLE IF NOT EXISTS analytics_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            recorded_at REAL NOT NULL,
            fps REAL,
            latency_ms REAL,
            detection_count INTEGER,
            avg_confidence REAL,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        );
        CREATE INDEX IF NOT EXISTS idx_det_sess ON detections(session_id);
        CREATE INDEX IF NOT EXISTS idx_snap_sess ON analytics_snapshots(session_id);
    """)
    c.commit()
    c.close()


class SessionStore:
    def __init__(self):
        init_db()

    def create_session(self, source="upload", metadata=None):
        c = _conn()
        cur = c.execute(
            "INSERT INTO sessions (started_at, source, metadata) VALUES (?, ?, ?)",
            (time.time(), source, json.dumps(metadata or {})),
        )
        sid = cur.lastrowid
        c.commit()
        c.close()
        return sid

    def end_session(self, session_id):
        c = _conn()
        c.execute("UPDATE sessions SET ended_at=? WHERE id=?", (time.time(), session_id))
        c.commit()
        c.close()

    def save_detection(self, session_id, frame_index, ts, detections, tracking=None, aim=None):
        c = _conn()
        c.execute(
            "INSERT INTO detections (session_id, frame_index, timestamp_sec, detections_json, tracking_json, aim_json) VALUES (?,?,?,?,?,?)",
            (session_id, frame_index, ts, json.dumps(detections), json.dumps(tracking or {}), json.dumps(aim or {})),
        )
        c.commit()
        c.close()

    def save_analytics(self, session_id, fps, latency_ms, det_count, avg_conf):
        c = _conn()
        c.execute(
            "INSERT INTO analytics_snapshots (session_id, recorded_at, fps, latency_ms, detection_count, avg_confidence) VALUES (?,?,?,?,?,?)",
            (session_id, time.time(), fps, latency_ms, det_count, avg_conf),
        )
        c.commit()
        c.close()

    def list_sessions(self, limit=20):
        c = _conn()
        rows = c.execute("SELECT * FROM sessions ORDER BY started_at DESC LIMIT ?", (limit,)).fetchall()
        c.close()
        return [dict(r) for r in rows]

    def get_session_detections(self, session_id, limit=500):
        c = _conn()
        rows = c.execute(
            "SELECT * FROM detections WHERE session_id=? ORDER BY frame_index LIMIT ?",
            (session_id, limit),
        ).fetchall()
        c.close()
        return [dict(r) for r in rows]

    def get_session_analytics(self, session_id):
        c = _conn()
        rows = c.execute(
            "SELECT * FROM analytics_snapshots WHERE session_id=? ORDER BY recorded_at",
            (session_id,),
        ).fetchall()
        c.close()
        return [dict(r) for r in rows]
