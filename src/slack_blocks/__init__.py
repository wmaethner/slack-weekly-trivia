"""Slack Block Kit builders — the single place all trivia messages are assembled.

Pure functions: no Slack client, no DB/service access, no APScheduler —
data in, blocks out.
"""

from .commands import build_leaderboard_command_blocks, build_stats_blocks
from .questions import (
    build_public_question_blocks,
    build_question_blocks,
    build_result_blocks,
    build_reveal_blocks,
)
from .scheduled import (
    build_extremes_block,
    build_monthly_recap_blocks,
    build_weekly_leaderboard_blocks,
)
