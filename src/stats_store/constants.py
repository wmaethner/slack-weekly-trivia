"""Leaderboard rules."""

# Users with no answer in this many days are hidden from leaderboards
# (data is kept; they reappear as soon as they answer again).
INACTIVE_AFTER_DAYS = 14

# A single correct answer isn't a streak
MIN_STREAK = 2

# Answers needed (within the active filter) to appear on leaderboards
MIN_ANSWERS_TO_RANK = 20
