from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app.age_presets import compute_age_from_birthdate, get_age_preset
from app.config import DB_PATH

DEFAULT_PROFILE_ID = "default"


class Database:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS profiles (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    display_name TEXT NOT NULL DEFAULT '',
                    birth_date TEXT NOT NULL DEFAULT '',
                    thumbnail TEXT NOT NULL DEFAULT '',
                    age_group TEXT NOT NULL DEFAULT '13-15',
                    is_active INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS pillars (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id TEXT NOT NULL DEFAULT 'default',
                    name TEXT NOT NULL,
                    query TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    UNIQUE(profile_id, name)
                );

                CREATE TABLE IF NOT EXISTS rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id TEXT NOT NULL DEFAULT 'default',
                    rule_type TEXT NOT NULL CHECK(rule_type IN ('keyword', 'channel')),
                    pattern TEXT NOT NULL,
                    category TEXT NOT NULL CHECK(category IN ('toxic', 'growth')),
                    reason TEXT NOT NULL DEFAULT '',
                    UNIQUE(profile_id, rule_type, pattern)
                );

                CREATE TABLE IF NOT EXISTS action_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    profile_id TEXT NOT NULL DEFAULT 'default',
                    created_at TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    target_id TEXT NOT NULL,
                    target_title TEXT NOT NULL,
                    details TEXT NOT NULL DEFAULT ''
                );
                """
            )
            self._migrate_legacy_tables(conn)

            # Garantizar datos por defecto para el perfil fallback 'default' si no hay perfiles aún
            count = conn.execute("SELECT COUNT(*) FROM pillars").fetchone()[0]
            if count == 0:
                self._seed_profile_defaults_conn(conn, DEFAULT_PROFILE_ID, "13-15", replace=False)

    def _migrate_legacy_tables(self, conn: sqlite3.Connection) -> None:
        """Añade columnas nuevas si la BD venía de una versión anterior."""
        profile_cols = [r["name"] for r in conn.execute("PRAGMA table_info(profiles)").fetchall()]
        if "display_name" not in profile_cols:
            conn.execute("ALTER TABLE profiles ADD COLUMN display_name TEXT NOT NULL DEFAULT ''")
        if "birth_date" not in profile_cols:
            conn.execute("ALTER TABLE profiles ADD COLUMN birth_date TEXT NOT NULL DEFAULT ''")

        for table in ("pillars", "rules", "action_logs"):
            cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
            if "profile_id" not in cols:
                conn.execute(
                    f"ALTER TABLE {table} ADD COLUMN profile_id TEXT NOT NULL DEFAULT '{DEFAULT_PROFILE_ID}'"
                )

    def _enrich_profile(self, row: sqlite3.Row) -> dict:
        data = dict(row)
        age_years, _ = compute_age_from_birthdate(data.get("birth_date"))
        data["age_years"] = age_years
        data["effective_name"] = data.get("display_name") or data.get("title") or ""
        return data

    def _seed_profile_defaults_conn(
        self, conn: sqlite3.Connection, profile_id: str, age_group: str, replace: bool
    ) -> None:
        preset = get_age_preset(age_group)
        if replace:
            conn.execute("DELETE FROM pillars WHERE profile_id = ?", (profile_id,))
            conn.execute("DELETE FROM rules WHERE profile_id = ?", (profile_id,))

        for name, query, description in preset["pillars"]:
            conn.execute(
                "INSERT OR IGNORE INTO pillars (profile_id, name, query, description) VALUES (?, ?, ?, ?)",
                (profile_id, name, query, description),
            )
        for rule_type, pattern, category, reason in preset["rules"]:
            conn.execute(
                "INSERT OR IGNORE INTO rules (profile_id, rule_type, pattern, category, reason) VALUES (?, ?, ?, ?, ?)",
                (profile_id, rule_type, pattern, category, reason),
            )

    # --- Profiles ---
    def list_profiles(self) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, title, display_name, birth_date, thumbnail, age_group, is_active, created_at FROM profiles ORDER BY created_at"
            ).fetchall()
            return [self._enrich_profile(r) for r in rows]

    def get_active_profile(self) -> dict | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, title, display_name, birth_date, thumbnail, age_group, is_active, created_at FROM profiles WHERE is_active = 1 LIMIT 1"
            ).fetchone()
            if row:
                return self._enrich_profile(row)
            first = conn.execute(
                "SELECT id, title, display_name, birth_date, thumbnail, age_group, is_active, created_at FROM profiles ORDER BY created_at LIMIT 1"
            ).fetchone()
            return self._enrich_profile(first) if first else None

    def get_active_profile_id(self) -> str:
        active = self.get_active_profile()
        return active["id"] if active else DEFAULT_PROFILE_ID

    def upsert_profile(
        self, profile_id: str, title: str, thumbnail: str = "", age_group: str = "13-15", activate: bool = True
    ) -> dict:
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            existing = conn.execute("SELECT id FROM profiles WHERE id = ?", (profile_id,)).fetchone()
            if activate:
                conn.execute("UPDATE profiles SET is_active = 0")

            if existing:
                conn.execute(
                    "UPDATE profiles SET title = ?, thumbnail = ?, is_active = CASE WHEN ? THEN 1 ELSE is_active END WHERE id = ?",
                    (title, thumbnail, 1 if activate else 0, profile_id),
                )
            else:
                conn.execute(
                    "INSERT INTO profiles (id, title, display_name, birth_date, thumbnail, age_group, is_active, created_at) VALUES (?, ?, '', '', ?, ?, ?, ?)",
                    (profile_id, title, thumbnail, age_group, 1 if activate else 0, now),
                )
                self._seed_profile_defaults_conn(conn, profile_id, age_group, replace=False)

            row = conn.execute(
                "SELECT id, title, display_name, birth_date, thumbnail, age_group, is_active, created_at FROM profiles WHERE id = ?",
                (profile_id,),
            ).fetchone()
            return self._enrich_profile(row)

    def activate_profile(self, profile_id: str) -> dict | None:
        with self.connect() as conn:
            existing = conn.execute("SELECT id FROM profiles WHERE id = ?", (profile_id,)).fetchone()
            if not existing:
                return None
            conn.execute("UPDATE profiles SET is_active = 0")
            conn.execute("UPDATE profiles SET is_active = 1 WHERE id = ?", (profile_id,))
            row = conn.execute(
                "SELECT id, title, display_name, birth_date, thumbnail, age_group, is_active, created_at FROM profiles WHERE id = ?",
                (profile_id,),
            ).fetchone()
            return self._enrich_profile(row)

    def update_profile_settings(
        self,
        profile_id: str,
        display_name: str | None = None,
        birth_date: str | None = None,
        age_group: str | None = None,
        apply_preset: bool = False,
    ) -> dict | None:
        with self.connect() as conn:
            existing = conn.execute(
                "SELECT id, display_name, birth_date, age_group FROM profiles WHERE id = ?",
                (profile_id,),
            ).fetchone()
            if not existing:
                return None

            new_name = existing["display_name"] if display_name is None else display_name.strip()
            new_birth = existing["birth_date"] if birth_date is None else birth_date.strip()
            _, derived_group = compute_age_from_birthdate(new_birth)
            new_age_group = age_group or derived_group or existing["age_group"]

            conn.execute(
                "UPDATE profiles SET display_name = ?, birth_date = ?, age_group = ? WHERE id = ?",
                (new_name, new_birth, new_age_group, profile_id),
            )
            if apply_preset:
                self._seed_profile_defaults_conn(conn, profile_id, new_age_group, replace=True)
            row = conn.execute(
                "SELECT id, title, display_name, birth_date, thumbnail, age_group, is_active, created_at FROM profiles WHERE id = ?",
                (profile_id,),
            ).fetchone()
            return self._enrich_profile(row)

    def update_profile_age(self, profile_id: str, age_group: str, apply_preset: bool = False) -> dict | None:
        return self.update_profile_settings(
            profile_id=profile_id, age_group=age_group, apply_preset=apply_preset
        )

    def delete_profile(self, profile_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
            conn.execute("DELETE FROM pillars WHERE profile_id = ?", (profile_id,))
            conn.execute("DELETE FROM rules WHERE profile_id = ?", (profile_id,))
            conn.execute("DELETE FROM action_logs WHERE profile_id = ?", (profile_id,))
            # Activar otro perfil si queda alguno
            remaining = conn.execute("SELECT id FROM profiles ORDER BY created_at LIMIT 1").fetchone()
            if remaining:
                conn.execute("UPDATE profiles SET is_active = 1 WHERE id = ?", (remaining["id"],))
            return cur.rowcount > 0

    # --- Pillars ---
    def list_pillars(self, profile_id: str | None = None) -> list[dict]:
        pid = profile_id or self.get_active_profile_id()
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, name, query, description FROM pillars WHERE profile_id = ? ORDER BY id",
                (pid,),
            ).fetchall()
            return [dict(r) for r in rows]

    def add_pillar(self, name: str, query: str, description: str = "", profile_id: str | None = None) -> dict:
        pid = profile_id or self.get_active_profile_id()
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO pillars (profile_id, name, query, description) VALUES (?, ?, ?, ?)",
                (pid, name.strip(), query.strip(), description.strip()),
            )
            row = conn.execute(
                "SELECT id, name, query, description FROM pillars WHERE id = ?",
                (cur.lastrowid,),
            ).fetchone()
            return dict(row)

    def delete_pillar(self, pillar_id: int) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM pillars WHERE id = ?", (pillar_id,))
            return cur.rowcount > 0

    # --- Rules ---
    def list_rules(self, profile_id: str | None = None) -> list[dict]:
        pid = profile_id or self.get_active_profile_id()
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, rule_type, pattern, category, reason FROM rules WHERE profile_id = ? ORDER BY category, id",
                (pid,),
            ).fetchall()
            return [dict(r) for r in rows]

    def add_rule(
        self,
        rule_type: str,
        pattern: str,
        category: str,
        reason: str = "",
        profile_id: str | None = None,
    ) -> dict:
        pid = profile_id or self.get_active_profile_id()
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO rules (profile_id, rule_type, pattern, category, reason) VALUES (?, ?, ?, ?, ?)",
                (pid, rule_type.strip(), pattern.strip().lower(), category.strip(), reason.strip()),
            )
            row = conn.execute(
                "SELECT id, rule_type, pattern, category, reason FROM rules WHERE id = ?",
                (cur.lastrowid,),
            ).fetchone()
            return dict(row)

    def delete_rule(self, rule_id: int) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM rules WHERE id = ?", (rule_id,))
            return cur.rowcount > 0

    # --- Actions ---
    def log_action(
        self,
        action_type: str,
        target_id: str,
        target_title: str,
        details: str = "",
        profile_id: str | None = None,
    ) -> dict:
        pid = profile_id or self.get_active_profile_id()
        now = datetime.now(timezone.utc).isoformat()
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO action_logs (profile_id, created_at, action_type, target_id, target_title, details) VALUES (?, ?, ?, ?, ?, ?)",
                (pid, now, action_type, target_id, target_title, details),
            )
            row = conn.execute(
                "SELECT id, created_at, action_type, target_id, target_title, details FROM action_logs WHERE id = ?",
                (cur.lastrowid,),
            ).fetchone()
            return dict(row)

    def list_actions(self, limit: int = 50, profile_id: str | None = None) -> list[dict]:
        pid = profile_id or self.get_active_profile_id()
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, created_at, action_type, target_id, target_title, details FROM action_logs WHERE profile_id = ? ORDER BY id DESC LIMIT ?",
                (pid, limit),
            ).fetchall()
            return [dict(r) for r in rows]
