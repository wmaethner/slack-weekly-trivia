"""Weekly leaderboard and monthly recap posts."""

import messages

from .primitives import (
    CATEGORY_EMOJI,
    header,
    section,
    context,
    category_display,
    board_lines,
    streaks_section,
)


def build_weekly_leaderboard_blocks(
    board: list[dict],
    category_tops: list[tuple],
    questions: list[dict],
    streaks: list[dict],
) -> list[dict]:
    blocks = [header(messages.WEEKLY_HEADER)]

    blocks.append(
        section(
            messages.OVERALL_TOP + "\n" + board_lines(board)
            if board
            else messages.WEEKLY_EMPTY
        )
    )

    if category_tops:
        cat_lines = []
        for cat, top in category_tops:
            emoji = CATEGORY_EMOJI.get(cat, ":grey_question:")
            cat_lines.append(f"{emoji}  {category_display(cat)}: <@{top['user_id']}> {top['accuracy']}%")
        blocks.append(section(messages.TOP_BY_CATEGORY + "\n" + "\n".join(cat_lines)))

    if streaks:
        blocks.append(streaks_section(streaks))

    extremes = build_extremes_block(questions, messages.WEEKLY_EXTREMES)
    if extremes:
        blocks.append(extremes)

    blocks.append(context(messages.WEEKLY_FOOTER))
    return blocks


def build_monthly_recap_blocks(questions: list[dict], month_label: str) -> list[dict]:
    blocks = [header(messages.MONTHLY_HEADER.format(month=month_label))]

    extremes = build_extremes_block(questions, None)
    blocks.append(extremes if extremes else section(messages.MONTHLY_EMPTY))
    return blocks


def build_extremes_block(questions: list[dict], heading: str | None) -> dict | None:
    """Section block showing the hardest/easiest question, or None if empty."""
    if not questions:
        return None

    hardest = questions[0]
    easiest = questions[-1]

    def line(emoji, label, q):
        emoji_cat = CATEGORY_EMOJI.get(q["category"], ":grey_question:")
        return messages.EXTREME_LINE.format(
            emoji=emoji,
            label=label,
            category_emoji=emoji_cat,
            question=q["question_text"],
            accuracy=q["accuracy"],
            correct=q["correct"],
            total=q["total"],
        )

    lines = [line(":skull:", messages.HARDEST, hardest)]
    if easiest["question_id"] != hardest["question_id"]:
        lines.append(line(":sparkles:", messages.EASIEST, easiest))

    text = "\n".join(lines)
    if heading:
        text = f"{heading}\n{text}"

    return section(text)
