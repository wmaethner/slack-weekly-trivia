"""Recorded answers and per-user stats."""

from datetime import datetime, timezone

from .base import BaseStore, percent


class AnswersMixin(BaseStore):
    def record_answer(
        self,
        user_id: str,
        question_id: str,
        category: str,
        difficulty: str,
        correct: bool,
        selected: str,
        timestamp: str | None = None,
    ) -> None:
        if timestamp is None:
            timestamp = datetime.now(timezone.utc).isoformat()

        self._conn.execute(
            """
            INSERT OR IGNORE INTO answers
                (user_id, question_id, category, difficulty,
                 correct, selected, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, question_id, category, difficulty,
             int(correct), selected, timestamp),
        )
        self._conn.commit()

    def has_answered(self, user_id: str, question_id: str) -> bool:
        """Check if user already answered this question."""
        row = self._conn.execute(
            "SELECT 1 FROM answers WHERE user_id = ? AND question_id = ?",
            (user_id, question_id),
        ).fetchone()
        return row is not None

    def get_user_answer_count(self, user_id: str) -> int:
        row = self._conn.execute(
            "SELECT COUNT(*) FROM answers WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return row[0]

    def get_user_stats(self, user_id: str) -> dict:
        row = self._conn.execute(
            """
            SELECT COUNT(*), SUM(correct)
            FROM answers
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

        total = row[0]
        correct = row[1] or 0
        accuracy = percent(correct, total)

        by_category = self._group_by(user_id, "category")
        by_difficulty = self._group_by(user_id, "difficulty")

        return {
            "total": total,
            "correct": correct,
            "accuracy": accuracy,
            "by_category": by_category,
            "by_difficulty": by_difficulty,
        }

    def _group_by(self, user_id: str, column: str) -> dict:
        rows = self._conn.execute(
            f"""
            SELECT {column}, COUNT(*), SUM(correct)
            FROM answers
            WHERE user_id = ?
            GROUP BY {column}
            ORDER BY COUNT(*) DESC
            """,
            (user_id,),
        ).fetchall()

        result = {}
        for key, total, correct in rows:
            c = correct or 0
            result[key] = {
                "total": total,
                "correct": c,
                "accuracy": percent(c, total),
            }
        return result

    def get_pick_counts(self, question_id: str) -> dict[str, int]:
        """How many users picked each label on a question."""
        rows = self._conn.execute(
            "SELECT selected, COUNT(*) FROM answers "
            "WHERE question_id = ? GROUP BY selected",
            (question_id,),
        ).fetchall()
        return dict(rows)
