"""SQLite-backed persistence for trivia answer stats.

One StatsStore holds the only connection; each module adds one area of queries.
"""

import os
import sqlite3

from .admin import AdminMixin
from .answers import AnswersMixin
from .configs import ConfigMixin
from .constants import INACTIVE_AFTER_DAYS, MIN_ANSWERS_TO_RANK, MIN_STREAK
from .leaderboard import LeaderboardMixin
from .questions import QuestionsMixin
from .schema import SchemaMixin

# src/data, one level above this package
_DATA_DIR = os.environ.get(
    "TRIVIA_DB_DIR",
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "data"),
)
os.makedirs(_DATA_DIR, exist_ok=True)


class StatsStore(
    SchemaMixin,
    AnswersMixin,
    LeaderboardMixin,
    QuestionsMixin,
    ConfigMixin,
    AdminMixin,
):
    def __init__(self, db_path: str | None = None) -> None:
        if db_path is None:
            db_path = os.path.join(_DATA_DIR, "trivia_stats.db")
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._migrate()

    def close(self) -> None:
        self._conn.close()
