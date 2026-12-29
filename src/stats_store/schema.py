"""Table creation."""

from .base import BaseStore


class SchemaMixin(BaseStore):
    def _migrate(self) -> None:
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS answers (
                user_id     TEXT NOT NULL,
                question_id TEXT NOT NULL,
                category    TEXT NOT NULL,
                difficulty  TEXT NOT NULL,
                correct     INTEGER NOT NULL,
                selected    TEXT NOT NULL,
                timestamp   TEXT NOT NULL,
                UNIQUE(user_id, question_id)
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS asked_questions (
                channel_id  TEXT NOT NULL,
                question_id TEXT NOT NULL,
                UNIQUE(channel_id, question_id)
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS workspace_configs (
                team_id    TEXT PRIMARY KEY,
                channel_id TEXT NOT NULL,
                post_time  TEXT NOT NULL DEFAULT '09:00'
            )
            """
        )
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS posted_questions (
                question_id   TEXT PRIMARY KEY,
                channel_id    TEXT NOT NULL,
                correct_label TEXT NOT NULL,
                correct_answer TEXT NOT NULL,
                answers       TEXT NOT NULL,
                labels        TEXT NOT NULL,
                question_text TEXT NOT NULL,
                category      TEXT NOT NULL,
                difficulty    TEXT NOT NULL,
                posted_at     TEXT NOT NULL
            )
            """
        )
        self._conn.commit()
