# -*- coding: utf-8 -*-
import sqlite3
from typing import Optional, Tuple, List
from pathlib import Path
from config import DB_PATH

class Database:
    def __init__(self, path: str = DB_PATH):
        self.path = path
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def _connect(self):
        return sqlite3.connect(self.path, check_same_thread=False)

    def _init(self):
        with self._connect() as con:
            cur = con.cursor()
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id     INTEGER PRIMARY KEY,
                    username    TEXT,
                    first_name  TEXT,
                    last_name   TEXT,
                    score       INTEGER DEFAULT 0,
                    level       TEXT DEFAULT NULL,    -- a2/b1/b2/c1/mix
                    mode        TEXT DEFAULT NULL,    -- quiz/fast/translate
                    lang_pair   TEXT DEFAULT 'uz-en'  -- translate default
                );
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    user_id     INTEGER PRIMARY KEY,
                    context     TEXT,     -- arbitrary json for current question, etc.
                    updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            con.commit()

    # --- Users ---
    def upsert_user(self, user_id: int, username: Optional[str], first: Optional[str], last: Optional[str]):
        with self._connect() as con:
            cur = con.cursor()
            cur.execute(
                """
                INSERT INTO users(user_id, username, first_name, last_name)
                VALUES(?,?,?,?)
                ON CONFLICT(user_id) DO UPDATE SET
                   username=excluded.username,
                   first_name=excluded.first_name,
                   last_name=excluded.last_name;
                """,
                (user_id, username, first, last)
            )
            con.commit()

    def set_level(self, user_id: int, level: str):
        with self._connect() as con:
            cur = con.cursor()
            cur.execute("UPDATE users SET level=?, mode=? WHERE user_id=?", (level, None, user_id))
            con.commit()

    def set_mode(self, user_id: int, mode: Optional[str]):
        with self._connect() as con:
            cur = con.cursor()
            cur.execute("UPDATE users SET mode=? WHERE user_id=?", (mode, user_id))
            con.commit()

    def set_lang_pair(self, user_id: int, pair: str):
        with self._connect() as con:
            cur = con.cursor()
            cur.execute("UPDATE users SET lang_pair=? WHERE user_id=?", (pair, user_id))
            con.commit()

    def get_user(self, user_id: int) -> Optional[Tuple]:
        with self._connect() as con:
            cur = con.cursor()
            cur.execute("SELECT user_id, username, first_name, last_name, score, level, mode, lang_pair FROM users WHERE user_id=?", (user_id,))
            return cur.fetchone()

    def add_score(self, user_id: int, delta: int = 1):
        with self._connect() as con:
            cur = con.cursor()
            cur.execute("UPDATE users SET score = COALESCE(score,0) + ? WHERE user_id=?", (delta, user_id))
            con.commit()

    def top10(self) -> List[Tuple]:
        with self._connect() as con:
            cur = con.cursor()
            cur.execute("SELECT user_id, username, first_name, last_name, score FROM users ORDER BY score DESC, user_id ASC LIMIT 10")
            return cur.fetchall()

    def user_rank(self, user_id: int) -> Optional[Tuple[int, int]]:
        with self._connect() as con:
            cur = con.cursor()
            cur.execute("SELECT score FROM users WHERE user_id=?", (user_id,))
            row = cur.fetchone()
            if not row:
                return None
            score = row[0] or 0
            # compute rank
            cur.execute("SELECT COUNT(*)+1 FROM users WHERE score > ?", (score,))
            rank = cur.fetchone()[0]
            return rank, score

    # --- Sessions (simple KV by user) ---
    def set_context(self, user_id: int, context_json: str):
        with self._connect() as con:
            cur = con.cursor()
            cur.execute(
                """
                INSERT INTO sessions(user_id, context) VALUES(?,?)
                ON CONFLICT(user_id) DO UPDATE SET context=excluded.context, updated_at=CURRENT_TIMESTAMP
                """,
                (user_id, context_json)
            )
            con.commit()

    def get_context(self, user_id: int) -> Optional[str]:
        with self._connect() as con:
            cur = con.cursor()
            cur.execute("SELECT context FROM sessions WHERE user_id=?", (user_id,))
            row = cur.fetchone()
            return row[0] if row else None