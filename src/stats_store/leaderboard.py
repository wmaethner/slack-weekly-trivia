"""Rankings, streaks and the filter options for them."""

from datetime import datetime, timedelta, timezone

from .base import BaseStore, percent
from .constants import INACTIVE_AFTER_DAYS, MIN_ANSWERS_TO_RANK, MIN_STREAK


class LeaderboardMixin(BaseStore):
    @staticmethod
    def _active_user_filter() -> tuple[str, str]:
        """SQL condition + param limiting to users who answered recently."""
        cutoff = (
            datetime.now(timezone.utc) - timedelta(days=INACTIVE_AFTER_DAYS)
        ).isoformat()
        return "user_id IN (SELECT user_id FROM answers WHERE timestamp >= ?)", cutoff

    def _ranked_rows(self, category: str | None, difficulty: str | None) -> list[tuple]:
        """(user_id, total, correct) for every rankable player, best first."""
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

        return self._conn.execute(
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

    def get_leaderboard(
        self, limit: int = 3, category: str | None = None, difficulty: str | None = None
    ) -> list[dict]:
        rows = self._ranked_rows(category, difficulty)[:limit]

        return [
            {
                "user_id": r[0],
                "total": r[1],
                "correct": r[2] or 0,
                "accuracy": percent(r[2], r[1]),
            }
            for r in rows
        ]

    def get_user_rank(
        self, user_id: str, category: str | None = None, difficulty: str | None = None
    ) -> dict | None:
        rows = self._ranked_rows(category, difficulty)

        total_players = len(rows)
        for rank, row in enumerate(rows, start=1):
            if row[0] == user_id:
                t = row[1]
                c = row[2] or 0
                return {
                    "rank": rank,
                    "total_players": total_players,
                    "total": t,
                    "correct": c,
                    "accuracy": percent(c, t),
                }
        return None

    def get_streak_leaderboard(self, limit: int = 3) -> list[dict]:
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

    def get_active_categories(self) -> list[str]:
        rows = self._conn.execute(
            "SELECT DISTINCT category FROM answers ORDER BY category"
        ).fetchall()
        return [r[0] for r in rows]

    def get_active_difficulties(self) -> list[str]:
        rows = self._conn.execute(
            "SELECT DISTINCT difficulty FROM answers ORDER BY difficulty"
        ).fetchall()
        return [r[0] for r in rows]
