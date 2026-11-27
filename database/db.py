"""Small SQLite store for frame, detection, and alert records."""
from __future__ import annotations

import sqlite3
from functools import wraps
from pathlib import Path
from threading import RLock
from typing import Dict, Iterable, List


def _serialized(method):
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return wrapper


class Database:
    def __init__(self, path: str | Path = ":memory:"):
        self._lock = RLock()
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self._create_schema()

    @_serialized
    def _create_schema(self) -> None:
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS frames (
                frame_id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                drone_location TEXT NOT NULL,
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                altitude_m REAL NOT NULL,
                speed_mps REAL NOT NULL,
                description TEXT NOT NULL,
                simulated INTEGER NOT NULL CHECK(simulated = 1)
            );
            CREATE TABLE IF NOT EXISTS detections (
                detection_id INTEGER PRIMARY KEY,
                frame_id TEXT NOT NULL REFERENCES frames(frame_id) ON DELETE CASCADE,
                object_type TEXT NOT NULL,
                subtype TEXT NOT NULL,
                label TEXT NOT NULL,
                activity TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS alerts (
                alert_key TEXT PRIMARY KEY,
                severity TEXT NOT NULL,
                category TEXT NOT NULL,
                message TEXT NOT NULL,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                location TEXT NOT NULL,
                frame_id TEXT NOT NULL REFERENCES frames(frame_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS alert_status (
                alert_key TEXT PRIMARY KEY REFERENCES alerts(alert_key) ON DELETE CASCADE,
                status TEXT NOT NULL CHECK(status IN ('open', 'acknowledged', 'resolved')),
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS idx_frames_timestamp ON frames(timestamp);
            CREATE INDEX IF NOT EXISTS idx_detections_type ON detections(object_type, subtype);
            CREATE INDEX IF NOT EXISTS idx_detections_frame ON detections(frame_id);
            CREATE INDEX IF NOT EXISTS idx_alerts_severity ON alerts(severity);
        """)
        self.connection.commit()

    @_serialized
    def store_frame(self, frame: Dict) -> None:
        self.connection.execute("""
            INSERT INTO frames VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(frame_id) DO UPDATE SET
                timestamp=excluded.timestamp,
                drone_location=excluded.drone_location,
                lat=excluded.lat, lon=excluded.lon,
                altitude_m=excluded.altitude_m, speed_mps=excluded.speed_mps,
                description=excluded.description, simulated=excluded.simulated
        """, (frame["frame_id"], frame["timestamp"], frame["drone_location"], frame["lat"],
              frame["lon"], frame["altitude_m"], frame["speed_mps"], frame["description"],
              int(frame.get("simulated", True))))
        self.connection.execute("DELETE FROM detections WHERE frame_id = ?", (frame["frame_id"],))
        self.connection.commit()

    @_serialized
    def store_detections(self, frame_id: str, detections: Iterable[Dict]) -> None:
        self.connection.executemany(
            "INSERT INTO detections(frame_id, object_type, subtype, label, activity) VALUES (?, ?, ?, ?, ?)",
            [(frame_id, d["object_type"], d["subtype"], d["label"], d["activity"]) for d in detections],
        )
        self.connection.commit()

    @_serialized
    def store_alerts(self, alerts: Iterable[Dict]) -> None:
        """Synchronize current rule output while preserving status for stable keys."""
        records = list(alerts)
        self.connection.executemany("""
            INSERT INTO alerts VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(alert_key) DO UPDATE SET
                severity=excluded.severity, category=excluded.category,
                message=excluded.message, first_seen=excluded.first_seen,
                last_seen=excluded.last_seen, location=excluded.location,
                frame_id=excluded.frame_id
        """, [(a["alert_key"], a["severity"], a["category"], a["message"], a["first_seen"],
              a["last_seen"], a["location"], a["frame_id"]) for a in records])
        current_keys = {alert["alert_key"] for alert in records}
        stale_keys = [
            row["alert_key"] for row in self.connection.execute("SELECT alert_key FROM alerts")
            if row["alert_key"] not in current_keys
        ]
        self.connection.executemany(
            "DELETE FROM alerts WHERE alert_key = ?",
            [(key,) for key in stale_keys],
        )
        self.connection.commit()

    @_serialized
    def query_frames(self, object_name: str | None = None, since: str | None = None,
                     until: str | None = None, location: str | None = None,
                     text: str | None = None) -> List[Dict]:
        sql = "SELECT DISTINCT f.* FROM frames f"
        params = []
        conditions = []
        if object_name:
            sql += " JOIN detections d ON d.frame_id = f.frame_id"
            conditions.append("(lower(d.object_type) = lower(?) OR lower(d.subtype) = lower(?) OR lower(d.label) LIKE ?)")
            params.extend((object_name, object_name, f"%{object_name.lower()}%"))
        if since:
            conditions.append("f.timestamp >= ?")
            params.append(since)
        if until:
            conditions.append("f.timestamp <= ?")
            params.append(until)
        if location:
            conditions.append("lower(f.drone_location) = lower(?)")
            params.append(location)
        if text:
            conditions.append("lower(f.description) LIKE ?")
            params.append(f"%{text.lower()}%")
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY f.timestamp, f.frame_id"
        return [dict(row) for row in self.connection.execute(sql, params)]

    @_serialized
    def get_detections(self, frame_id: str | None = None) -> List[Dict]:
        sql = "SELECT * FROM detections"
        params = ()
        if frame_id:
            sql += " WHERE frame_id = ?"
            params = (frame_id,)
        sql += " ORDER BY detection_id"
        return [dict(row) for row in self.connection.execute(sql, params)]

    @_serialized
    def get_alerts(self, status: str | None = None) -> List[Dict]:
        if status is not None and status not in {"open", "acknowledged", "resolved"}:
            raise ValueError("status must be open, acknowledged, resolved, or None")
        query = """
            SELECT a.*, COALESCE(s.status, 'open') AS status,
                   s.updated_at AS status_updated_at
            FROM alerts a
            LEFT JOIN alert_status s ON s.alert_key = a.alert_key
        """
        params = ()
        if status:
            query += " WHERE COALESCE(s.status, 'open') = ?"
            params = (status,)
        query += """
            ORDER BY CASE a.severity
                WHEN 'critical' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3
            END, a.first_seen
        """
        return [dict(row) for row in self.connection.execute(query, params)]

    @_serialized
    def set_alert_status(self, alert_key: str, status: str) -> None:
        if status not in {"open", "acknowledged", "resolved"}:
            raise ValueError("status must be open, acknowledged, or resolved")
        exists = self.connection.execute(
            "SELECT 1 FROM alerts WHERE alert_key = ?", (alert_key,)
        ).fetchone()
        if exists is None:
            raise KeyError(f"Unknown alert: {alert_key}")
        self.connection.execute("""
            INSERT INTO alert_status(alert_key, status, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(alert_key) DO UPDATE SET
                status=excluded.status, updated_at=CURRENT_TIMESTAMP
        """, (alert_key, status))
        self.connection.commit()

    @_serialized
    def counts(self) -> Dict[str, int]:
        return {
            table: self.connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("frames", "detections", "alerts")
        }

    @_serialized
    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, *_exc) -> None:
        self.close()
