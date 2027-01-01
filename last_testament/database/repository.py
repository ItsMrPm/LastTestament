"""Persistence layer (DB-API, portable SQLite ⇄ PostgreSQL).

- Local play: ``sqlite:///data/last_testament.db`` (stdlib sqlite3).
- Production: ``postgresql://...`` via psycopg (`pip install .[postgres]`).
- All writes go through transactions; callback de-duplication and the
  reward ledger make bot restarts and Telegram callback re-delivery safe.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from ..game.models import Player

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Repository:
    def __init__(self, database_url: str = "sqlite:///data/last_testament.db"):
        self.url = database_url
        self._is_pg = database_url.startswith(("postgres://", "postgresql://"))
        self._lock = threading.Lock()
        if not self._is_pg:
            self._sqlite_path = self._parse_sqlite_path(database_url)
            if self._sqlite_path != ":memory:":
                Path(self._sqlite_path).parent.mkdir(parents=True, exist_ok=True)
            self._memory_conn: sqlite3.Connection | None = None
            if self._sqlite_path == ":memory:":
                self._memory_conn = self._new_sqlite()
        self.init_schema()

    # ---------- connections ----------
    @staticmethod
    def _parse_sqlite_path(url: str) -> str:
        if url in ("sqlite:///:memory:", "sqlite::memory:"):
            return ":memory:"
        prefix = "sqlite:///"
        if url.startswith(prefix):
            return url[len(prefix):] or ":memory:"
        if url.startswith("sqlite://"):
            return url[len("sqlite://"):]
        return url  # treat a bare path as a sqlite file

    def _new_sqlite(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._sqlite_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _connect(self):
        if self._is_pg:
            import psycopg  # optional dependency, imported lazily

            return psycopg.connect(self.url)
        if self._memory_conn is not None:
            return _MemoryConn(self._memory_conn, self._lock)
        return self._new_sqlite()

    def _q(self, sql: str) -> str:
        """Translate ? placeholders to %s for psycopg."""
        return sql.replace("?", "%s") if self._is_pg else sql

    def init_schema(self) -> None:
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        statements = [s.strip() for s in schema.split(";") if s.strip()]
        with self._connect() as conn:
            cur = conn.cursor()
            for stmt in statements:
                cur.execute(stmt)
            conn.commit()

    # ---------- players ----------
    def get_player(self, telegram_id: int) -> Player | None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(self._q("SELECT data_json FROM players WHERE telegram_id = ?"), (telegram_id,))
            row = cur.fetchone()
            if row is None:
                return None
            raw = row[0] if not isinstance(row, sqlite3.Row) else row["data_json"]
            return Player.from_dict(json.loads(raw))

    def save_player(self, player: Player) -> None:
        player.touch()
        data = json.dumps(player.to_dict(), ensure_ascii=False)
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                self._q("SELECT telegram_id FROM players WHERE telegram_id = ?"),
                (player.telegram_id,),
            )
            exists = cur.fetchone() is not None
            if exists:
                cur.execute(
                    self._q(
                        "UPDATE players SET name=?, level=?, xp=?, currency=?, location=?, data_json=?, updated_at=? "
                        "WHERE telegram_id=?"
                    ),
                    (player.name, player.level, player.xp, player.currency,
                     player.location, data, _now(), player.telegram_id),
                )
            else:
                cur.execute(
                    self._q(
                        "INSERT INTO players (telegram_id,name,level,xp,currency,location,data_json,updated_at) "
                        "VALUES (?,?,?,?,?,?,?,?)"
                    ),
                    (player.telegram_id, player.name, player.level, player.xp,
                     player.currency, player.location, data, _now()),
                )
            conn.commit()

    def delete_player(self, telegram_id: int) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(self._q("DELETE FROM players WHERE telegram_id=?"), (telegram_id,))
            conn.commit()

    # ---------- combat sessions (survive restarts) ----------
    def save_combat_session(self, session: dict) -> None:
        data = json.dumps(session, ensure_ascii=False)
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(self._q("SELECT session_id FROM combat_sessions WHERE session_id=?"), (session["session_id"],))
            if cur.fetchone() is not None:
                cur.execute(
                    self._q("UPDATE combat_sessions SET status=?, turn=?, data_json=?, updated_at=? WHERE session_id=?"),
                    (session.get("status", "active"), int(session.get("turn", 0)), data, _now(), session["session_id"]),
                )
            else:
                cur.execute(
                    self._q("INSERT INTO combat_sessions (session_id,player_id,enemy_id,status,turn,data_json,updated_at) VALUES (?,?,?,?,?,?,?)"),
                    (session["session_id"], int(session["player_id"]), session["enemy_id"],
                     session.get("status", "active"), int(session.get("turn", 0)), data, _now()),
                )
            conn.commit()

    def get_combat_session(self, session_id: str) -> dict | None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(self._q("SELECT data_json FROM combat_sessions WHERE session_id=?"), (session_id,))
            row = cur.fetchone()
            if row is None:
                return None
            raw = row["data_json"] if isinstance(row, sqlite3.Row) else row[0]
            return json.loads(raw)

    def active_session_for_player(self, telegram_id: int) -> dict | None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                self._q("SELECT data_json FROM combat_sessions WHERE player_id=? AND status='active' ORDER BY updated_at DESC"),
                (telegram_id,),
            )
            row = cur.fetchone()
            if row is None:
                return None
            raw = row["data_json"] if isinstance(row, sqlite3.Row) else row[0]
            return json.loads(raw)

    # ---------- idempotency ----------
    def record_callback_once(self, callback_id: str, telegram_id: int, action: str) -> bool:
        """True the first time a Telegram callback_query id is seen."""
        if not callback_id:
            return True  # CLI/tests: no Telegram id to dedupe on
        try:
            with self._connect() as conn:
                cur = conn.cursor()
                cur.execute(
                    self._q("INSERT INTO processed_callbacks (callback_id,telegram_id,action,created_at) VALUES (?,?,?,?)"),
                    (str(callback_id), telegram_id, action, _now()),
                )
                conn.commit()
            return True
        except Exception:
            return False

    def grant_reward_once(self, source_id: str, telegram_id: int, kind: str, payload: dict) -> bool:
        """Atomically claim a reward: True only for the first caller."""
        try:
            with self._connect() as conn:
                cur = conn.cursor()
                cur.execute(
                    self._q("INSERT INTO reward_ledger (source_id,telegram_id,kind,payload_json,created_at) VALUES (?,?,?,?,?)"),
                    (source_id, telegram_id, kind, json.dumps(payload, ensure_ascii=False), _now()),
                )
                conn.commit()
            return True
        except Exception:
            return False

    # ---------- groups / world ----------
    def touch_group_member(self, chat_id: int, telegram_id: int) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(self._q("SELECT telegram_id FROM group_members WHERE chat_id=? AND telegram_id=?"), (chat_id, telegram_id))
            if cur.fetchone() is None:
                cur.execute(
                    self._q("INSERT INTO group_members (chat_id,telegram_id,last_seen_at) VALUES (?,?,?)"),
                    (chat_id, telegram_id, _now()),
                )
            else:
                cur.execute(
                    self._q("UPDATE group_members SET last_seen_at=? WHERE chat_id=? AND telegram_id=?"),
                    (_now(), chat_id, telegram_id),
                )
            conn.commit()

    def group_members(self, chat_id: int) -> list[int]:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(self._q("SELECT telegram_id FROM group_members WHERE chat_id=? ORDER BY telegram_id"), (chat_id,))
            rows = cur.fetchall()
        return [(r["telegram_id"] if isinstance(r, sqlite3.Row) else r[0]) for r in rows]

    def get_state(self, key: str, default: dict | None = None) -> dict:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(self._q("SELECT data_json FROM world_state WHERE state_key=?"), (key,))
            row = cur.fetchone()
            if row is None:
                return dict(default or {})
            raw = row["data_json"] if isinstance(row, sqlite3.Row) else row[0]
            return json.loads(raw)

    def save_state(self, key: str, data: dict) -> None:
        payload = json.dumps(data, ensure_ascii=False)
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(self._q("SELECT state_key FROM world_state WHERE state_key=?"), (key,))
            if cur.fetchone() is None:
                cur.execute(self._q("INSERT INTO world_state (state_key,data_json,updated_at) VALUES (?,?,?)"), (key, payload, _now()))
            else:
                cur.execute(self._q("UPDATE world_state SET data_json=?, updated_at=? WHERE state_key=?"), (payload, _now(), key))
            conn.commit()

    def log_decision(self, telegram_id: int | None, chat_id: int | None, key: str, choice: str, context: dict | None = None) -> None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                self._q("INSERT INTO decision_log (id,telegram_id,chat_id,decision_key,choice,context_json,created_at) VALUES (?,?,?,?,?,?,?)"),
                (uuid.uuid4().hex, telegram_id, chat_id, key, choice, json.dumps(context or {}, ensure_ascii=False), _now()),
            )
            conn.commit()

    # ---------- group bosses ----------
    def save_group_boss(self, boss: dict) -> None:
        payload = json.dumps(boss, ensure_ascii=False)
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(self._q("SELECT boss_session_id FROM group_bosses WHERE boss_session_id=?"), (boss["boss_session_id"],))
            if cur.fetchone() is None:
                cur.execute(
                    self._q("INSERT INTO group_bosses (boss_session_id,chat_id,enemy_id,status,data_json,updated_at) VALUES (?,?,?,?,?,?)"),
                    (boss["boss_session_id"], int(boss["chat_id"]), boss["enemy_id"], boss.get("status", "active"), payload, _now()),
                )
            else:
                cur.execute(
                    self._q("UPDATE group_bosses SET status=?, data_json=?, updated_at=? WHERE boss_session_id=?"),
                    (boss.get("status", "active"), payload, _now(), boss["boss_session_id"]),
                )
            conn.commit()

    def get_group_boss(self, boss_session_id: str) -> dict | None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(self._q("SELECT data_json FROM group_bosses WHERE boss_session_id=?"), (boss_session_id,))
            row = cur.fetchone()
            if row is None:
                return None
            raw = row["data_json"] if isinstance(row, sqlite3.Row) else row[0]
            return json.loads(raw)

    def active_group_boss(self, chat_id: int) -> dict | None:
        with self._connect() as conn:
            cur = conn.cursor()
            cur.execute(
                self._q("SELECT data_json FROM group_bosses WHERE chat_id=? AND status='active' ORDER BY updated_at DESC"),
                (chat_id,),
            )
            row = cur.fetchone()
            if row is None:
                return None
            raw = row["data_json"] if isinstance(row, sqlite3.Row) else row[0]
            return json.loads(raw)


class _MemoryConn:
    """Context-manager wrapper locking a shared in-memory sqlite connection."""

    def __init__(self, conn: sqlite3.Connection, lock: threading.Lock):
        self._conn = conn
        self._lock = lock

    def __enter__(self):
        self._lock.acquire()
        return self._conn

    def __exit__(self, *exc):
        self._lock.release()
        return False

    def cursor(self):
        return self._conn.cursor()

    def commit(self):
        self._conn.commit()
