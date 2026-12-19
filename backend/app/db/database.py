"""SQLite catalog & project persistence for Antenna Engineering Platform."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from typing import Any

from app.data.antennas_catalog import ALL_ANTENNAS
from app.data.formulas_catalog import FORMULA_CATEGORIES
from app.data.materials_and_learning import SUBSTRATE_MATERIALS

DB_PATH = (
    "/tmp/antenna_platform.db"
    if os.environ.get("VERCEL")
    else os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "antenna_platform.db"))
)


_INITIALIZED_DBS: set[str] = set()


def get_conn(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_init(db_path: str = DB_PATH) -> None:
    if db_path not in _INITIALIZED_DBS:
        init_db(db_path)


def init_db(db_path: str = DB_PATH) -> None:
    """Create tables and seed reference antennas, formulas, and substrates."""
    _INITIALIZED_DBS.add(db_path)
    with get_conn(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS antennas (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                payload_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS formula_categories (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                payload_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS substrates (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                payload_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS saved_designs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                antenna_type TEXT NOT NULL,
                frequency_hz REAL NOT NULL,
                params_json TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        for ant in ALL_ANTENNAS:
            conn.execute(
                "INSERT OR REPLACE INTO antennas (id, name, category, payload_json) VALUES (?, ?, ?, ?)",
                (ant["id"], ant["name"], ant["category"], json.dumps(ant)),
            )

        for cat in FORMULA_CATEGORIES:
            conn.execute(
                "INSERT OR REPLACE INTO formula_categories (id, title, payload_json) VALUES (?, ?, ?)",
                (cat["id"], cat["title"], json.dumps(cat)),
            )

        for sub in SUBSTRATE_MATERIALS:
            conn.execute(
                "INSERT OR REPLACE INTO substrates (id, name, payload_json) VALUES (?, ?, ?)",
                (sub["id"], sub["name"], json.dumps(sub)),
            )
        conn.commit()


def list_antennas(category: str | None = None, db_path: str = DB_PATH) -> list[dict[str, Any]]:
    _ensure_init(db_path)
    with get_conn(db_path) as conn:
        if category:
            rows = conn.execute("SELECT payload_json FROM antennas WHERE category = ?", (category,)).fetchall()
        else:
            rows = conn.execute("SELECT payload_json FROM antennas").fetchall()
        return [json.loads(r["payload_json"]) for r in rows]


def get_antenna(antenna_id: str, db_path: str = DB_PATH) -> dict[str, Any] | None:
    _ensure_init(db_path)
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT payload_json FROM antennas WHERE id = ?", (antenna_id,)).fetchone()
        return json.loads(row["payload_json"]) if row else None


def list_formula_categories(query: str | None = None, db_path: str = DB_PATH) -> list[dict[str, Any]]:
    _ensure_init(db_path)
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT payload_json FROM formula_categories").fetchall()
        cats = [json.loads(r["payload_json"]) for r in rows]
    if not query:
        return cats
    q = query.strip().lower()
    filtered = []
    for cat in cats:
        matches = [
            f for f in cat["formulas"]
            if q in f["name"].lower() or q in f["latex"].lower() or q in f["variables"].lower()
        ]
        if matches or q in cat["title"].lower():
            filtered.append({**cat, "formulas": matches if matches else cat["formulas"]})
    return filtered


def list_substrates(db_path: str = DB_PATH) -> list[dict[str, Any]]:
    _ensure_init(db_path)
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT payload_json FROM substrates").fetchall()
        return [json.loads(r["payload_json"]) for r in rows]


def save_design(
    title: str,
    antenna_type: str,
    frequency_hz: float,
    params: dict[str, Any],
    result: dict[str, Any],
    db_path: str = DB_PATH,
) -> int:
    _ensure_init(db_path)
    now_iso = datetime.now(timezone.utc).isoformat()
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO saved_designs (title, antenna_type, frequency_hz, params_json, result_json, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (title, antenna_type, frequency_hz, json.dumps(params), json.dumps(result), now_iso),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_saved_designs(db_path: str = DB_PATH) -> list[dict[str, Any]]:
    _ensure_init(db_path)
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT id, title, antenna_type, frequency_hz, params_json, result_json, created_at "
            "FROM saved_designs ORDER BY id DESC LIMIT 50"
        ).fetchall()
        return [
            {
                "id": r["id"],
                "title": r["title"],
                "antenna_type": r["antenna_type"],
                "frequency_hz": r["frequency_hz"],
                "params": json.loads(r["params_json"]),
                "result": json.loads(r["result_json"]),
                "created_at": r["created_at"],
            }
            for r in rows
        ]
