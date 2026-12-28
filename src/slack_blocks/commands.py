"""Replies to /stats and /leaderboard."""

import messages
from stats_store import MIN_ANSWERS_TO_RANK

from .primitives import (
    CATEGORY_EMOJI,
    header,
    section,
    context,
    category_display,
    find_option,
    category_emoji,
    board_lines,
    streaks_section,
)


def build_stats_blocks(stats: dict) -> list[dict]:
    total = stats["total"]
    correct = stats["correct"]
    accuracy = stats["accuracy"]

    blocks = [
        header(messages.STATS_HEADER),
        section(
            messages.STATS_TOTALS.format(
                total=total, correct=correct, wrong=total - correct, accuracy=accuracy
            )
        ),
    ]

    if stats["by_difficulty"]:
        lines = []
        for level in ["easy", "medium", "hard"]:
            d = stats["by_difficulty"].get(level)
            if d:
                lines.append(f"• {level.title()}: {d['correct']}/{d['total']} ({d['accuracy']}%)")
        blocks.append(section(messages.BY_DIFFICULTY + "\n" + "\n".join(lines)))

    if stats["by_category"]:
        lines = []
        for cat, d in stats["by_category"].items():
            emoji = CATEGORY_EMOJI.get(cat, ":grey_question:")
            display = category_display(cat)
            lines.append(f"{emoji}  {display}: {d['correct']}/{d['total']} ({d['accuracy']}%)")
        blocks.append(section(messages.BY_CATEGORY + "\n" + "\n".join(lines)))

    if total < MIN_ANSWERS_TO_RANK:
        need = MIN_ANSWERS_TO_RANK - total
        blocks.append(
            context(
                messages.STATS_QUALIFY.format(
                    need=need,
                    plural="s" if need > 1 else "",
                    minimum=MIN_ANSWERS_TO_RANK,
                )
            )
        )

    return blocks


def _option(text: str, value: str) -> dict:
    return {"text": {"type": "plain_text", "text": text, "emoji": True}, "value": value}


def _select(action_id: str, placeholder: str, options: list[dict], selected: str | None) -> dict:
    element = {
        "type": "static_select",
        "placeholder": {"type": "plain_text", "text": placeholder, "emoji": True},
        "options": options,
        "action_id": action_id,
    }
    if selected:
        element["initial_option"] = find_option(options, selected)
    return element


def _leaderboard_filters(
    categories: list[str],
    difficulties: list[str],
    selected_category: str | None,
    selected_difficulty: str | None,
) -> dict:
    """Actions block with the category and difficulty dropdowns."""
    cat_options = [_option(messages.ALL_CATEGORIES, "all")] + [
        _option(f"{category_emoji(c)}  {category_display(c)}", c) for c in categories
    ]
    diff_options = [_option(messages.ALL_DIFFICULTIES, "all")] + [
        _option(d.title(), d) for d in difficulties
    ]
    return {
        "type": "actions",
        "elements": [
            _select("leaderboard_category", messages.CATEGORY_PLACEHOLDER, cat_options, selected_category),
            _select("leaderboard_difficulty", messages.DIFFICULTY_PLACEHOLDER, diff_options, selected_difficulty),
        ],
    }


def _rank_section(my_rank: dict | None, answer_count: int) -> dict | None:
    """The viewer's rank, or how far they are from getting one."""
    if my_rank:
        return section(
            messages.YOUR_RANK.format(
                rank=my_rank["rank"],
                total=my_rank["total_players"],
                accuracy=my_rank["accuracy"],
            )
        )
    if 0 < answer_count < MIN_ANSWERS_TO_RANK:
        need = MIN_ANSWERS_TO_RANK - answer_count
        return section(
            messages.RANK_QUALIFY.format(
                need=need,
                plural="s" if need > 1 else "",
                minimum=MIN_ANSWERS_TO_RANK,
            )
        )
    return None


def _filter_summary(selected_category: str | None, selected_difficulty: str | None) -> dict:
    active = []
    if selected_category:
        active.append(f"{CATEGORY_EMOJI.get(selected_category, '')} {category_display(selected_category)}")
    if selected_difficulty:
        active.append(selected_difficulty.title())
    text = "  •  ".join(active) if active else messages.NO_FILTERS
    return context(
        messages.FILTER_SUMMARY.format(filters=text, minimum=MIN_ANSWERS_TO_RANK)
    )


def build_leaderboard_command_blocks(
    board: list[dict],
    categories: list[str],
    difficulties: list[str],
    selected_category: str | None,
    selected_difficulty: str | None,
    streaks: list[dict],
    my_rank: dict | None,
    answer_count: int,
) -> list[dict]:
    blocks = [
        header(messages.LEADERBOARD_HEADER),
        _leaderboard_filters(
            categories, difficulties, selected_category, selected_difficulty
        ),
    ]

    blocks.append(section(board_lines(board) if board else messages.EMPTY_LEADERBOARD))

    if streaks:
        blocks.append({"type": "divider"})
        blocks.append(streaks_section(streaks))

    rank = _rank_section(my_rank, answer_count)
    if rank:
        blocks.append(rank)

    blocks.append(_filter_summary(selected_category, selected_difficulty))

    return blocks
