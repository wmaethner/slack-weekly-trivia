import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone

_DATA_DIR = os.environ.get(
    "TRIVIA_DB_DIR",
    os.path.join(os.path.dirname(__file__), "data"),
)
os.makedirs(_DATA_DIR, exist_ok=True)

# Users with no answer in this many days are hidden from leaderboards
# (data is kept; they reappear as soon as they answer again).
INACTIVE_AFTER_DAYS = 14

# A single correct answer isn't a streak
MIN_STREAK = 2

# Answers needed (within the active filter) to appear on leaderboards
MIN_ANSWERS_TO_RANK = 20


class StatsStore:
    """SQLite-backed persistence for trivia answer stats."""

    def __init__(self, db_path=None):
        if db_path is None:
            db_path = os.path.join(_DATA_DIR, "trivia_stats.db")
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._migrate()

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------

    def _migrate(self):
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

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    def record_answer(
        self,
        user_id,
        question_id,
        category,
        difficulty,
        correct,
        selected,
        timestamp=None,
    ):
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

    def record_asked(self, channel_id, question_id):
        """Mark a question as having been asked in a channel."""
        self._conn.execute(
            "INSERT OR IGNORE INTO asked_questions (channel_id, question_id) "
            "VALUES (?, ?)",
            (channel_id, question_id),
        )
        self._conn.commit()

    def has_answered(self, user_id, question_id):
        """Check if user already answered this question."""
        row = self._conn.execute(
            "SELECT 1 FROM answers WHERE user_id = ? AND question_id = ?",
            (user_id, question_id),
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

    def get_pick_counts(self, question_id: str) -> dict[str, int]:
        """How many users picked each label on a question."""
        rows = self._conn.execute(
            "SELECT selected, COUNT(*) FROM answers "
            "WHERE question_id = ? GROUP BY selected",
            (question_id,),
        ).fetchall()
        return dict(rows)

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

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    @staticmethod
    def _active_user_filter() -> tuple[str, str]:
        """SQL condition + param limiting to users who answered recently."""
        cutoff = (
            datetime.now(timezone.utc) - timedelta(days=INACTIVE_AFTER_DAYS)
        ).isoformat()
        return "user_id IN (SELECT user_id FROM answers WHERE timestamp >= ?)", cutoff

    def get_user_answer_count(self, user_id: str) -> int:
        row = self._conn.execute(
            "SELECT COUNT(*) FROM answers WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return row[0]

    def has_asked(self, channel_id, question_id):
        """Check if a question has already been asked in a channel."""
        row = self._conn.execute(
            "SELECT 1 FROM asked_questions "
            "WHERE channel_id = ? AND question_id = ?",
            (channel_id, question_id),
        ).fetchone()
        return row is not None

    def get_user_stats(self, user_id):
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
        accuracy = round(correct / total * 100, 1) if total else 0

        by_category = self._group_by(user_id, "category")
        by_difficulty = self._group_by(user_id, "difficulty")

        return {
            "total": total,
            "correct": correct,
            "accuracy": accuracy,
            "by_category": by_category,
            "by_difficulty": by_difficulty,
        }

    def get_leaderboard(self, limit=3, category=None, difficulty=None):
        active_sql, cutoff = self._active_user_filter()
        where = [active_sql]
        params = [cutoff]

        if category:
            where.append("category = ?")
            params.append(category)
        if difficulty:
            where.append("difficulty = ?")
            params.append(difficulty)

        clause = "WHERE " + " AND ".join(where)

        rows = self._conn.execute(
            f"""
            SELECT user_id, COUNT(*) AS total, SUM(correct) AS correct
            FROM answers
            {clause}
            GROUP BY user_id
            HAVING COUNT(*) >= {MIN_ANSWERS_TO_RANK}
            ORDER BY CAST(SUM(correct) AS REAL) / COUNT(*) DESC, SUM(correct) DESC
            LIMIT ?
            """,
            (*params, limit),
        ).fetchall()

        return [
            {
                "user_id": r[0],
                "total": r[1],
                "correct": r[2] or 0,
                "accuracy": round(r[2] / r[1] * 100, 1) if r[1] else 0,
            }
            for r in rows
        ]

    def get_streak_leaderboard(self, limit=3):
        active_sql, cutoff = self._active_user_filter()
        rows = self._conn.execute(
            f"SELECT user_id, correct FROM answers WHERE {active_sql} "
            "ORDER BY user_id, timestamp DESC",
            (cutoff,),
        ).fetchall()

        streaks = {}
        done = set()
        for user_id, correct in rows:
            if user_id in done:
                continue
            if user_id not in streaks:
                if correct == 1:
                    streaks[user_id] = 1
                else:
                    done.add(user_id)
            elif correct == 1:
                streaks[user_id] += 1
            else:
                done.add(user_id)

        result = [(uid, s) for uid, s in streaks.items() if s >= MIN_STREAK]
        result.sort(key=lambda x: (-x[1], x[0]))

        return [
            {"user_id": uid, "streak": s}
            for uid, s in result[:limit]
        ]

    def get_user_rank(self, user_id, category=None, difficulty=None):
        active_sql, cutoff = self._active_user_filter()
        where = [active_sql]
        params = [cutoff]

        if category:
            where.append("category = ?")
            params.append(category)
        if difficulty:
            where.append("difficulty = ?")
            params.append(difficulty)

        clause = "WHERE " + " AND ".join(where)

        rows = self._conn.execute(
            f"""
            SELECT user_id, COUNT(*) AS total, SUM(correct) AS correct
            FROM answers
            {clause}
            GROUP BY user_id
            HAVING COUNT(*) >= {MIN_ANSWERS_TO_RANK}
            ORDER BY CAST(SUM(correct) AS REAL) / COUNT(*) DESC, SUM(correct) DESC
            """,
            params,
        ).fetchall()

        total_players = len(rows)
        for rank, row in enumerate(rows, start=1):
            if row[0] == user_id:
                t = row[1]
                c = row[2] or 0
                accuracy = round(c / t * 100, 1) if t else 0
                return {
                    "rank": rank,
                    "total_players": total_players,
                    "total": t,
                    "correct": c,
                    "accuracy": accuracy,
                }
        return None

    def get_active_categories(self):
        rows = self._conn.execute(
            "SELECT DISTINCT category FROM answers ORDER BY category"
        ).fetchall()
        return [r[0] for r in rows]

    def get_active_difficulties(self):
        rows = self._conn.execute(
            "SELECT DISTINCT difficulty FROM answers ORDER BY difficulty"
        ).fetchall()
        return [r[0] for r in rows]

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
                "accuracy": round(r[6] / r[5] * 100, 1) if r[5] else 0,
            }
            for r in rows
        ]

    def _group_by(self, user_id, column):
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
                "accuracy": round(c / total * 100, 1) if total else 0,
            }
        return result

    # ------------------------------------------------------------------
    # Admin / Dashboard queries
    # ------------------------------------------------------------------

    def get_daily_answer_counts(self, days: int = 30) -> list[dict]:
        rows = self._conn.execute(
            """
            SELECT substr(timestamp, 1, 10) as day,
                   COUNT(*) as total,
                   SUM(correct) as correct,
                   COUNT(DISTINCT user_id) as unique_users
            FROM answers
            WHERE timestamp >= date('now', '-' || ? || ' days')
            GROUP BY day
            ORDER BY day ASC
            """,
            (str(days),),
        ).fetchall()
        return [
            {"date": r[0], "total": r[1], "correct": r[2] or 0, "unique_users": r[3]}
            for r in rows
        ]

    def get_all_user_summaries(self, page: int = 1, per_page: int = 50,
                                sort: str = "answers") -> dict:
        sort_map = {
            "answers": "total DESC",
            "accuracy": "accuracy DESC, total DESC",
            "correct": "correct DESC",
        }
        order = sort_map.get(sort, "total DESC")

        count_row = self._conn.execute(
            "SELECT COUNT(DISTINCT user_id) FROM answers"
        ).fetchone()
        total_users = count_row[0]

        offset = (page - 1) * per_page
        rows = self._conn.execute(
            f"""
            SELECT user_id, COUNT(*) as total, SUM(correct) as correct,
                   CAST(SUM(correct) AS REAL) / COUNT(*) as accuracy
            FROM answers
            GROUP BY user_id
            ORDER BY {order}
            LIMIT ? OFFSET ?
            """,
            (per_page, offset),
        ).fetchall()

        users = [
            {
                "user_id": r[0],
                "total": r[1],
                "correct": r[2] or 0,
                "accuracy": round(r[3] * 100, 1) if r[3] else 0,
            }
            for r in rows
        ]

        return {
            "users": users,
            "total": total_users,
            "page": page,
            "per_page": per_page,
            "total_pages": max(1, (total_users + per_page - 1) // per_page),
        }

    def get_total_answer_count(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) FROM answers").fetchone()
        return row[0]

    def get_total_user_count(self) -> int:
        row = self._conn.execute(
            "SELECT COUNT(DISTINCT user_id) FROM answers"
        ).fetchone()
        return row[0]

    def get_global_accuracy(self) -> float:
        row = self._conn.execute(
            "SELECT COUNT(*), SUM(correct) FROM answers"
        ).fetchone()
        total = row[0]
        correct = row[1] or 0
        return round(correct / total * 100, 1) if total else 0

    def get_category_stats(self) -> list[dict]:
        rows = self._conn.execute(
            """
            SELECT category, COUNT(*) as total, SUM(correct) as correct
            FROM answers
            GROUP BY category
            ORDER BY total DESC
            """
        ).fetchall()
        return [
            {
                "category": r[0],
                "total": r[1],
                "correct": r[2] or 0,
                "accuracy": round(r[2] / r[1] * 100, 1) if r[1] else 0,
            }
            for r in rows
        ]

    def get_difficulty_stats(self) -> list[dict]:
        rows = self._conn.execute(
            """
            SELECT difficulty, COUNT(*) as total, SUM(correct) as correct
            FROM answers
            GROUP BY difficulty
            ORDER BY CASE difficulty
                WHEN 'easy' THEN 1 WHEN 'medium' THEN 2 WHEN 'hard' THEN 3 ELSE 4
            END
            """
        ).fetchall()
        return [
            {
                "difficulty": r[0],
                "total": r[1],
                "correct": r[2] or 0,
                "accuracy": round(r[2] / r[1] * 100, 1) if r[1] else 0,
            }
            for r in rows
        ]

    def get_workspace_count(self) -> int:
        row = self._conn.execute(
            "SELECT COUNT(*) FROM workspace_configs"
        ).fetchone()
        return row[0]

    def get_active_user_count(self, days: int = 7) -> int:
        row = self._conn.execute(
            """
            SELECT COUNT(DISTINCT user_id) FROM answers
            WHERE timestamp >= date('now', '-' || ? || ' days')
            """,
            (str(days),),
        ).fetchone()
        return row[0]

    def get_weekly_active_users(self, weeks: int = 12) -> list[dict]:
        rows = self._conn.execute(
            """
            SELECT strftime('%Y-%W', timestamp) as week,
                   MIN(substr(timestamp, 1, 10)) as week_start,
                   COUNT(DISTINCT user_id) as unique_users,
                   COUNT(*) as total
            FROM answers
            WHERE timestamp >= date('now', '-' || ? || ' days')
            GROUP BY week
            ORDER BY week ASC
            """,
            (str(weeks * 7),),
        ).fetchall()
        return [
            {"week": r[0], "week_start": r[1], "unique_users": r[2], "total": r[3]}
            for r in rows
        ]

    # ------------------------------------------------------------------
    # Workspace config
    # ------------------------------------------------------------------

    def set_channel_config(self, team_id, channel_id):
        self._conn.execute(
            "INSERT INTO workspace_configs (team_id, channel_id) "
            "VALUES (?, ?) "
            "ON CONFLICT(team_id) DO UPDATE SET channel_id = excluded.channel_id",
            (team_id, channel_id),
        )
        self._conn.commit()

    def get_channel_config(self, team_id):
        row = self._conn.execute(
            "SELECT channel_id, post_time FROM workspace_configs WHERE team_id = ?",
            (team_id,),
        ).fetchone()
        if row is None:
            return None, None
        return row[0], row[1]

    def set_post_time(self, team_id, post_time):
        self._conn.execute(
            "INSERT INTO workspace_configs (team_id, channel_id, post_time) "
            "VALUES (?, '', ?) "
            "ON CONFLICT(team_id) DO UPDATE SET post_time = excluded.post_time",
            (team_id, post_time),
        )
        self._conn.commit()

    def get_all_configs(self):
        rows = self._conn.execute(
            "SELECT team_id, channel_id, post_time FROM workspace_configs"
        ).fetchall()
        return [
            {"team_id": r[0], "channel_id": r[1], "post_time": r[2]}
            for r in rows
        ]

    def close(self):
        self._conn.close()
