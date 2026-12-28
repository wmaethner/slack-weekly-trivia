"""Shared block helpers, formatting, emoji and Slack limits."""

import messages

CATEGORY_EMOJI = {
    "music": ":musical_note:",
    "sport_and_leisure": ":soccer:",
    "film_and_tv": ":clapper:",
    "arts_and_literature": ":art:",
    "history": ":hourglass:",
    "society_and_culture": ":globe_with_meridians:",
    "science": ":microscope:",
    "geography": ":earth_americas:",
    "food_and_drink": ":fork_and_knife:",
    "general_knowledge": ":brain:",
}

# Slack Block Kit limits
BUTTON_TEXT_LIMIT = 75
SECTION_TEXT_LIMIT = 3000

TROPHIES = [
    ":first_place_medal:",
    ":second_place_medal:",
    ":third_place_medal:",
]


def header(text: str) -> dict:
    return {"type": "header", "text": {"type": "plain_text", "text": text, "emoji": True}}


def section(text: str) -> dict:
    return {"type": "section", "text": {"type": "mrkdwn", "text": text}}


def context(text: str) -> dict:
    return {"type": "context", "elements": [{"type": "mrkdwn", "text": text}]}


def category_display(category: str) -> str:
    return category.replace("_", " ").title()


def trophy(i: int) -> str:
    return TROPHIES[i] if i < len(TROPHIES) else f"{i + 1}."


def truncate(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def find_option(options: list[dict], value: str) -> dict:
    for opt in options:
        if opt["value"] == value:
            return opt
    return options[0]


def category_emoji(category: str) -> str:
    return CATEGORY_EMOJI.get(category, ":grey_question:")


def board_lines(board: list[dict]) -> str:
    """Ranked accuracy lines, one per player."""
    return "\n".join(
        f"{trophy(i)}  <@{entry['user_id']}>  "
        f"{entry['accuracy']}%  ({entry['correct']}/{entry['total']})"
        for i, entry in enumerate(board)
    )


def streaks_section(streaks: list[dict]) -> dict:
    lines = "\n".join(
        messages.STREAK_LINE.format(
            trophy=trophy(i), user_id=s["user_id"], streak=s["streak"]
        )
        for i, s in enumerate(streaks)
    )
    return section(messages.TOP_STREAKS + "\n" + lines)
