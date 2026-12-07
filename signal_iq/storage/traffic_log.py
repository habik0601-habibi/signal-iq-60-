"""
signal_iq/storage/traffic_log.py
----------------------------------
Traffic data logging (M-19) for the central server.

SQLite file (``data/signal_iq.db``) with three tables:

``samples``    one row per approach every ``DB_SAMPLE_EVERY_S`` seconds:
               count, stopped queue, wait, signal colour, density label, control mode.
``decisions``  every edge decision (approach chosen, keep or switch, policy).
``events``     operator commands, emergencies, alerts, edge/camera online-offline.

Only counts are stored - never frames - so no personal data is kept (SEC-06).
The analytics, CSV and PDF exports on the dashboard all read from here.
"""

from __future__ import annotations

import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS samples (
    ts REAL NOT NULL, intersection_id TEXT NOT NULL, lane TEXT NOT NULL,
    count REAL, queue REAL, avg_wait REAL, signal TEXT, density TEXT,
    control TEXT, policy TEXT
);
CREATE INDEX IF NOT EXISTS ix_samples ON samples (intersection_id, ts);
CREATE TABLE IF NOT EXISTS decisions (
    ts REAL NOT NULL, intersection_id TEXT NOT NULL, approach INTEGER, keep INTEGER, policy TEXT
);
CREATE INDEX IF NOT EXISTS ix_decisions ON decisions (intersection_id, ts);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL, intersection_id TEXT NOT NULL, kind TEXT NOT NULL,
    lane TEXT, detail TEXT, user TEXT
);
CREATE INDEX IF NOT EXISTS ix_events ON events (intersection_id, ts);
"""

SAMPLE_COLUMNS = ["ts", "intersection_id", "lane", "count", "queue", "avg_wait", "signal", "density", "control", "policy"]
EVENT_COLUMNS = ["id", "ts", "intersection_id", "kind", "lane", "detail", "user"]


class TrafficLog:
    """Thread-safe wrapper around one SQLite connection."""

    def __init__(self, path: str) -> None:
        self.path = path
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._db.executescript(SCHEMA)
            self._db.commit()

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------

    def add_samples(self, rows: list[tuple]) -> None:
        with self._lock:
            self._db.executemany(f"INSERT INTO samples VALUES ({','.join('?' * len(SAMPLE_COLUMNS))})", rows)
            self._db.commit()

    def add_decision(self, ts: float, iid: str, approach: int, keep: bool, policy: str) -> None:
        with self._lock:
            self._db.execute("INSERT INTO decisions VALUES (?,?,?,?,?)", (ts, iid, approach, int(keep), policy))
            self._db.commit()

    def add_event(self, iid: str, kind: str, lane: Optional[str] = None, detail: str = "",
                  user: Optional[str] = None, ts: Optional[float] = None) -> dict:
        ts = time.time() if ts is None else ts
        with self._lock:
            cur = self._db.execute(
                "INSERT INTO events (ts, intersection_id, kind, lane, detail, user) VALUES (?,?,?,?,?,?)",
                (ts, iid, kind, lane, detail, user))
            self._db.commit()
        return {"id": cur.lastrowid, "ts": ts, "intersection_id": iid, "kind": kind,
                "lane": lane, "detail": detail, "user": user}

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------

    def _rows(self, sql: str, args: tuple = ()) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._db.execute(sql, args).fetchall()]

    def events(self, iid: Optional[str] = None, since: float = 0.0, limit: int = 100,
               kind: Optional[str] = None) -> list[dict]:
        sql, args = "SELECT * FROM events WHERE ts >= ?", [since]
        if iid:
            sql += " AND intersection_id = ?"
            args.append(iid)
        if kind:
            sql += " AND kind = ?"
            args.append(kind)
        sql += " ORDER BY ts DESC, id DESC LIMIT ?"
        args.append(limit)
        return self._rows(sql, tuple(args))

    def samples(self, iid: str, since: float) -> list[dict]:
        return self._rows("SELECT * FROM samples WHERE intersection_id = ? AND ts >= ? ORDER BY ts",
                          (iid, since))

    def series(self, iid: str, since: float, bucket_s: float) -> list[dict]:
        """Per-bucket averages: ``[{"t", "lane_0_queue", "lane_0_wait", "lane_0_count", ...}]``."""
        rows = self._rows(
            "SELECT CAST(ts / ? AS INTEGER) * ? AS t, lane, AVG(queue) AS queue, AVG(avg_wait) AS wait, "
            "AVG(count) AS count FROM samples WHERE intersection_id = ? AND ts >= ? GROUP BY t, lane ORDER BY t",
            (bucket_s, bucket_s, iid, since))
        out: dict[float, dict] = {}
        for r in rows:
            point = out.setdefault(r["t"], {"t": r["t"]})
            for key in ("queue", "wait", "count"):
                point[f"{r['lane']}_{key}"] = round(r[key] or 0.0, 2)
        return list(out.values())

    def lane_summary(self, iid: str, since: float) -> dict[str, dict]:
        rows = self._rows(
            "SELECT lane, COUNT(*) AS n, AVG(queue) AS avg_queue, MAX(queue) AS max_queue, AVG(avg_wait) AS avg_wait, "
            "AVG(count) AS avg_count, SUM(signal = 'GREEN') AS green, SUM(density = 'High') AS high "
            "FROM samples WHERE intersection_id = ? AND ts >= ? GROUP BY lane ORDER BY lane", (iid, since))
        decisions = {r["approach"]: r["n"] for r in self._rows(
            "SELECT approach, COUNT(*) AS n FROM decisions WHERE intersection_id = ? AND ts >= ? AND keep = 0 "
            "GROUP BY approach", (iid, since))}
        out = {}
        for r in rows:
            n = max(r["n"], 1)
            idx = int(r["lane"].split("_")[1])
            out[r["lane"]] = {
                "samples": r["n"],
                "avg_count": round(r["avg_count"] or 0.0, 2),
                "avg_queue": round(r["avg_queue"] or 0.0, 2),
                "max_queue": r["max_queue"] or 0,
                "avg_wait": round(r["avg_wait"] or 0.0, 1),
                "green_share": round((r["green"] or 0) / n, 3),
                "high_density_share": round((r["high"] or 0) / n, 3),
                "switches_to": decisions.get(idx, 0),
            }
        return out

    def event_counts(self, iid: str, since: float) -> dict[str, int]:
        return {r["kind"]: r["n"] for r in self._rows(
            "SELECT kind, COUNT(*) AS n FROM events WHERE intersection_id = ? AND ts >= ? GROUP BY kind",
            (iid, since))}

    def decision_count(self, iid: str, since: float) -> int:
        return self._rows("SELECT COUNT(*) AS n FROM decisions WHERE intersection_id = ? AND ts >= ?",
                          (iid, since))[0]["n"]

    def busiest_hour(self, iid: str, since: float) -> Optional[dict[str, Any]]:
        """Local clock hour with the highest mean total queue (the observed rush hour)."""
        rows = self._rows(
            "SELECT CAST(strftime('%H', ts, 'unixepoch', 'localtime') AS INTEGER) AS hour, AVG(queue) AS q "
            "FROM samples WHERE intersection_id = ? AND ts >= ? GROUP BY hour ORDER BY q DESC LIMIT 1",
            (iid, since))
        return {"hour": rows[0]["hour"], "avg_queue": round(rows[0]["q"] or 0.0, 2)} if rows else None

    def heatmap(self, iid: str, since: float) -> list[dict[str, Any]]:
        """
        Congestion hotspots (M-18, reduced form): one cell per approach x local clock hour,
        with the mean stopped vehicles, mean vehicles, sample count and congestion alerts.
        There is no accident data, so "hotspot" here means recurring congestion.
        """
        hour = "CAST(strftime('%H', ts, 'unixepoch', 'localtime') AS INTEGER)"
        cells = {(r["lane"], r["hour"]): {"lane": r["lane"], "hour": r["hour"], "samples": r["n"],
                                          "avg_queue": round(r["q"] or 0.0, 2), "avg_count": round(r["c"] or 0.0, 2),
                                          "congestion_alerts": 0}
                 for r in self._rows(
                     f"SELECT lane, {hour} AS hour, COUNT(*) AS n, AVG(queue) AS q, AVG(count) AS c FROM samples "
                     "WHERE intersection_id = ? AND ts >= ? GROUP BY lane, hour", (iid, since))}
        for r in self._rows(
                f"SELECT lane, {hour} AS hour, COUNT(*) AS n FROM events "
                "WHERE intersection_id = ? AND ts >= ? AND kind = 'congestion' AND lane IS NOT NULL GROUP BY lane, hour",
                (iid, since)):
            cell = cells.setdefault((r["lane"], r["hour"]), {"lane": r["lane"], "hour": r["hour"], "samples": 0,
                                                              "avg_queue": 0.0, "avg_count": 0.0, "congestion_alerts": 0})
            cell["congestion_alerts"] = r["n"]
        return sorted(cells.values(), key=lambda c: (c["lane"], c["hour"]))

    def close(self) -> None:
        with self._lock:
            self._db.close()
