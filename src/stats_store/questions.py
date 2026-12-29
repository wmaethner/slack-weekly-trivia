"""Asked and posted questions."""

import json
from datetime import datetime, timezone

from .base import BaseStore, percent


class QuestionsMixin(BaseStore):
    def record_asked(self, channel_id: str, question_id: str) -> None:
        """Mark a question as having been asked in a channel."""
        self._conn.execute(
            "INSERT OR IGNORE INTO asked_questions (channel_id, question_id) "
            "VALUES (?, ?)",
            (channel_id, question_id),
        )
        self._conn.commit()

    def has_asked(self, channel_id: str, question_id: str) -> bool:
        """Check if a question has already been asked in a channel."""
        row = self._conn.execute(
            "SELECT 1 FROM asked_questions "
            "WHERE channel_id = ? AND question_id = ?",
            (channel_id, question_id),
        ).fetchone()
        return row is not None

    def record_question_state(self, channel_id: str, state: dict) -> None:
        """Persist posted question state. Keeps all states for historical access."""
        self._conn.execute(
            """
            INSERT INTO posted_questions
                (question_id, channel_id, correct_label, correct_answer,
                 answers, labels, question_text, category, difficulty, posted_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                state["question_id"],
                channel_id,
                state["correct_label"],
                state["correct_answer"],
                json.dumps(state["answers"]),
                json.dumps(state["labels"]),
                state["question_text"],
                state["category"],
                state["difficulty"],
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        self._conn.commit()

    def get_latest_question_state(self, channel_id: str) -> dict | None:
        """Most recently posted question in a channel, or None."""
        row = self._conn.execute(
            "SELECT question_id, correct_label, answers, labels, question_text "
            "FROM posted_questions WHERE channel_id = ? "
            "ORDER BY posted_at DESC LIMIT 1",
            (channel_id,),
        ).fetchone()
        if row is None:
            return None
        return {
            "question_id": row[0],
            "correct_label": row[1],
            "answers": json.loads(row[2]),
            "labels": json.loads(row[3]),
            "question_text": row[4],
        }

    def load_all_question_states(self) -> list[dict]:
        """Load all persisted question states back into memory."""
        rows = self._conn.execute(
            "SELECT * FROM posted_questions ORDER BY posted_at ASC"
        ).fetchall()
        results = []
        for row in rows:
            results.append(
                {
                    "question_id": row[0],
                    "channel_id": row[1],
                    "correct_label": row[2],
                    "correct_answer": row[3],
                    "answers": json.loads(row[4]),
                    "labels": json.loads(row[5]),
                    "question_text": row[6],
                    "category": row[7],
                    "difficulty": row[8],
                    "posted_at": row[9],
                }
            )
        return results

    def get_question_extremes(self, start: str, end: str) -> list[dict]:
        """Questions posted in [start, end) with at least one answer,
        ordered by accuracy ascending (hardest first, easiest last)."""
        rows = self._conn.execute(
            """
            SELECT p.question_id, p.question_text, p.category, p.difficulty,
                   p.correct_answer, COUNT(a.user_id) as total, SUM(a.correct) as correct
            FROM posted_questions p
            JOIN answers a ON a.question_id = p.question_id
            WHERE p.posted_at >= ? AND p.posted_at < ?
            GROUP BY p.question_id
            ORDER BY CAST(SUM(a.correct) AS REAL) / COUNT(a.user_id) ASC
            """,
            (start, end),
        ).fetchall()
        return [
            {
                "question_id": r[0],
                "question_text": r[1],
                "category": r[2],
                "difficulty": r[3],
                "correct_answer": r[4],
                "total": r[5],
                "correct": r[6] or 0,
                "accuracy": percent(r[6], r[5]),
            }
            for r in rows
        ]
