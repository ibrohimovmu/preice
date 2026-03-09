# FORCE_RESTART: Thu Feb 26 19:13:02 2026
from typing import Any, Dict, Optional
import json
import sqlite3
from aiogram.fsm.storage.base import BaseStorage, StorageKey, StateType

class SQLiteStorage(BaseStorage):
    """
    Simple SQLite-based FSM storage for Aiogram 3.x
    Persists states and data across bot restarts.
    """
    def __init__(self, db_path: str = "fsm_storage.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS fsm_states (
                    key TEXT PRIMARY KEY,
                    state TEXT,
                    data TEXT
                )
            """)
            conn.commit()

    def _get_key(self, key: StorageKey) -> str:
        return f"{key.bot_id}:{key.chat_id}:{key.user_id}:{key.destiny}"

    async def set_state(self, key: StorageKey, state: StateType = None) -> None:
        k = self._get_key(key)
        state_str = state.state if state else None
        
        with sqlite3.connect(self.db_path) as conn:
            if state_str is None:
                conn.execute("UPDATE fsm_states SET state = NULL WHERE key = ?", (k,))
            else:
                # Check if exists
                cur = conn.execute("SELECT 1 FROM fsm_states WHERE key = ?", (k,))
                if cur.fetchone():
                    conn.execute("UPDATE fsm_states SET state = ? WHERE key = ?", (state_str, k))
                else:
                    conn.execute("INSERT INTO fsm_states (key, state, data) VALUES (?, ?, '{}')", (k, state_str))
            conn.commit()

    async def get_state(self, key: StorageKey) -> Optional[str]:
        k = self._get_key(key)
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("SELECT state FROM fsm_states WHERE key = ?", (k,))
            res = cur.fetchone()
            return res[0] if res else None

    async def set_data(self, key: StorageKey, data: Dict[str, Any]) -> None:
        k = self._get_key(key)
        data_json = json.dumps(data)
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("SELECT 1 FROM fsm_states WHERE key = ?", (k,))
            if cur.fetchone():
                conn.execute("UPDATE fsm_states SET data = ? WHERE key = ?", (data_json, k))
            else:
                conn.execute("INSERT INTO fsm_states (key, state, data) VALUES (?, NULL, ?)", (k, data_json))
            conn.commit()

    async def get_data(self, key: StorageKey) -> Dict[str, Any]:
        k = self._get_key(key)
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("SELECT data FROM fsm_states WHERE key = ?", (k,))
            res = cur.fetchone()
            return json.loads(res[0]) if res and res[0] else {}

    async def close(self) -> None:
        pass