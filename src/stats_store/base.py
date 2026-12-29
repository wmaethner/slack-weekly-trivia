"""What every part of the store shares."""

import sqlite3


def percent(correct: int | None, total: int) -> float:
    """Accuracy to one decimal; 0 when nothing was answered."""
    return round((correct or 0) / total * 100, 1) if total else 0


class BaseStore:
    _conn: sqlite3.Connection
