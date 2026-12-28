"""All user-facing text. Templates are filled with str.format."""

# Titles and notification text
DAILY_TRIVIA = "Daily Trivia"
LAST_QUESTION = "Last question results"
TRIVIA_QUESTION = "Trivia Question"
TRIVIA_STATS = "Trivia Stats"
LEADERBOARD = "Leaderboard"
WEEKLY_LEADERBOARD = "Weekly Leaderboard"
MONTHLY_RECAP = "Monthly Trivia Recap — {month}"

# Replies
READY = "Ready for trivia!"
EXPIRED = "This question has expired. Wait for the next daily trivia!"
ALREADY_ANSWERED = "You already answered this one! :white_check_mark:"
STATS_FAILED = "Something went wrong fetching stats. Try again."
NO_STATS_YET = "No trivia stats yet. Answer a daily question to get started!"
CHANNEL_SET = (
    "Daily trivia set to post in <#{channel}>. "
    "(Add me to this channel with `/invite @YourBotName`)"
)
TIME_USAGE = "Usage: `/set-trivia-time HH:MM` (ET, 24-hour). Example: `/set-trivia-time 12:00`"
TIME_INVALID = "Invalid time format. Use HH:MM (ET, 24-hour). Example: `/set-trivia-time 12:00`"
TIME_SET = "Daily trivia post time set to {time} ET"

# Question and result
QUESTION_HEADER = ":trophy:  Daily Trivia"
ANSWER_BUTTON = "Answer"
PICK_AN_ANSWER = "Difficulty: {difficulty}  •  Pick an answer above"
PUBLIC_QUESTION_FOOTER = (
    "{emoji}  {category}  •  Difficulty: {difficulty}"
    "  •  Click *Answer* to submit yours privately"
)
CORRECT_HEADER = ":white_check_mark:  Correct!"
WRONG_HEADER = ":x:  Wrong!"
CORRECT_PICK_LINE = ":white_check_mark:  *{label})  {answer}*  ← correct  (your pick)"
CORRECT_LINE = ":white_check_mark:  *{label})  {answer}*  ← correct"
WRONG_PICK_LINE = ":x:  {label})  {answer}  ← your answer"
RESULT_FOOTER = "{emoji}  {category}  •  Difficulty: {difficulty}"

# Previous question reveal
REVEAL_HEADER = ":mag:  Last Question"
REVEAL_SUMMARY = "{correct} of {total} got it ({percent}% correct)"
REVEAL_NO_ANSWERS = "No one answered this one."

# /stats
STATS_HEADER = ":bar_chart:  Your Trivia Stats"
STATS_TOTALS = (
    "*Total:* {total}  |  *Correct:* {correct}  |"
    "  *Wrong:* {wrong}  |  *Accuracy:* {accuracy}%"
)
BY_DIFFICULTY = "*By Difficulty*"
BY_CATEGORY = "*By Category*"
STATS_QUALIFY = (
    ":hourglass_flowing_sand:  {need} more answer{plural}"
    " to qualify for the leaderboard (min {minimum})."
)

# /leaderboard
LEADERBOARD_HEADER = ":trophy:  Leaderboard"
CATEGORY_PLACEHOLDER = "Category"
DIFFICULTY_PLACEHOLDER = "Difficulty"
ALL_CATEGORIES = "All Categories"
ALL_DIFFICULTIES = "All Difficulties"
EMPTY_LEADERBOARD = "No stats yet! Answer daily questions to get on the board."
YOUR_RANK = "*Your rank:* #{rank} of {total}  ({accuracy}%)"
RANK_QUALIFY = (
    ":hourglass_flowing_sand:  Answer *{need} more* question{plural}"
    " to get ranked on the leaderboard (min {minimum} required)."
)
NO_FILTERS = "All"
FILTER_SUMMARY = "Filters: {filters}  •  Min {minimum} answers to rank"
TOP_STREAKS = ":fire:  *Top Streaks*"
STREAK_LINE = "{trophy}  <@{user_id}>  {streak} correct in a row"

# Scheduled posts
WEEKLY_HEADER = ":trophy:  Weekly Leaderboard"
WEEKLY_EMPTY = "No stats this week! Play daily trivia to get on the board."
OVERALL_TOP = "*Overall Top 5*"
TOP_BY_CATEGORY = "*Top by Category*"
WEEKLY_EXTREMES = "*This Week's Toughest & Easiest*"
WEEKLY_FOOTER = "Use `/leaderboard` for filters and `/stats` for your own results."
MONTHLY_HEADER = ":calendar: Monthly Recap — {month}"
MONTHLY_EMPTY = "No questions answered last month."
HARDEST = "Hardest"
EASIEST = "Easiest"
EXTREME_LINE = (
    "{emoji} *{label}:* {category_emoji} {question} "
    "— {accuracy}% correct ({correct}/{total})"
)
