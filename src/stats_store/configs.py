"""Per-workspace channel and post time."""

from .base import BaseStore


class ConfigMixin(BaseStore):
    def set_channel_config(self, team_id: str, channel_id: str) -> None:
        self._conn.execute(
            "INSERT INTO workspace_configs (team_id, channel_id) "
            "VALUES (?, ?) "
            "ON CONFLICT(team_id) DO UPDATE SET channel_id = excluded.channel_id",
            (team_id, channel_id),
        )
        self._conn.commit()

    def get_channel_config(self, team_id: str) -> tuple[str | None, str | None]:
        row = self._conn.execute(
            "SELECT channel_id, post_time FROM workspace_configs WHERE team_id = ?",
            (team_id,),
        ).fetchone()
        if row is None:
            return None, None
        return row[0], row[1]

    def set_post_time(self, team_id: str, post_time: str) -> None:
        self._conn.execute(
            "INSERT INTO workspace_configs (team_id, channel_id, post_time) "
            "VALUES (?, '', ?) "
            "ON CONFLICT(team_id) DO UPDATE SET post_time = excluded.post_time",
            (team_id, post_time),
        )
        self._conn.commit()

    def get_all_configs(self) -> list[dict]:
        rows = self._conn.execute(
            "SELECT team_id, channel_id, post_time FROM workspace_configs"
        ).fetchall()
        return [
            {"team_id": r[0], "channel_id": r[1], "post_time": r[2]}
            for r in rows
        ]
