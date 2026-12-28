"""Question, answer result, public post and reveal messages."""

import messages

from .primitives import (
    CATEGORY_EMOJI,
    BUTTON_TEXT_LIMIT,
    SECTION_TEXT_LIMIT,
    header,
    section,
    context,
    category_display,
    truncate,
)


def build_question_blocks(state: dict, action_prefix: str = "trivia_answer_") -> list[dict]:
    emoji = CATEGORY_EMOJI.get(state["category"], ":grey_question:")
    category_title = category_display(state["category"])

    blocks = [
        header(f"{emoji}  {category_title}"),
        section(f"*{truncate(state['question_text'], SECTION_TEXT_LIMIT - 2)}*"),
    ]

    def button(label: str, text: str) -> dict:
        value = label
        if action_prefix != "trivia_answer_":
            value = f"{label}|{state['question_id']}"
        return {
            "type": "button",
            "text": {"type": "plain_text", "emoji": True, "text": text},
            "action_id": f"{action_prefix}{label.lower()}",
            "value": value,
        }

    full_texts = [
        f"{label}. {answer}" for label, answer in zip(state["labels"], state["answers"])
    ]

    if all(len(t) <= BUTTON_TEXT_LIMIT for t in full_texts):
        # Short answers: one full-text button per row
        for label, text in zip(state["labels"], full_texts):
            blocks.append({"type": "actions", "elements": [button(label, text)]})
    else:
        # A long answer would overflow a button: list answers in the message
        # and use a single row of letter-only buttons
        lines = [
            f"*{label})*  {answer}"
            for label, answer in zip(state["labels"], state["answers"])
        ]
        blocks.append(section(truncate("\n".join(lines), SECTION_TEXT_LIMIT)))
        blocks.append(
            {
                "type": "actions",
                "elements": [button(label, label) for label in state["labels"]],
            }
        )

    blocks.append(
        context(messages.PICK_AN_ANSWER.format(difficulty=state["difficulty"]))
    )

    return blocks


def build_result_blocks(state: dict, selected_label: str) -> list[dict]:
    correct_label = state["correct_label"]
    is_correct = selected_label == correct_label

    header_text = messages.CORRECT_HEADER if is_correct else messages.WRONG_HEADER

    blocks = [
        header(header_text),
        section(f"*{state['question_text']}*"),
    ]

    for label, answer in zip(state["labels"], state["answers"]):
        if label == correct_label:
            template = (
                messages.CORRECT_PICK_LINE
                if label == selected_label
                else messages.CORRECT_LINE
            )
            line = template.format(label=label, answer=answer)
        elif label == selected_label:
            line = messages.WRONG_PICK_LINE.format(label=label, answer=answer)
        else:
            line = f"     {label})  {answer}"

        blocks.append(section(line))

    category_title = category_display(state["category"])
    emoji = CATEGORY_EMOJI.get(state["category"], ":grey_question:")
    blocks.append(
        context(
            messages.RESULT_FOOTER.format(
                emoji=emoji, category=category_title, difficulty=state["difficulty"]
            )
        )
    )

    return blocks


def build_public_question_blocks(state: dict) -> list[dict]:
    """Public channel message with 'Answer' button."""
    emoji = CATEGORY_EMOJI.get(state["category"], ":grey_question:")
    category_title = category_display(state["category"])

    return [
        header(messages.QUESTION_HEADER),
        section(f"*{state['question_text']}*"),
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": messages.ANSWER_BUTTON,
                        "emoji": True,
                    },
                    "action_id": "start_answer",
                    "value": state["question_id"],
                }
            ],
        },
        context(
            messages.PUBLIC_QUESTION_FOOTER.format(
                emoji=emoji, category=category_title, difficulty=state["difficulty"]
            )
        ),
    ]


def build_reveal_blocks(state: dict, pick_counts: dict[str, int]) -> list[dict]:
    """Public results of a closed question: answer, % correct, pick spread."""
    total = sum(pick_counts.values())
    correct_label = state["correct_label"]

    lines = []
    for label, answer in zip(state["labels"], state["answers"]):
        line = f"{label})  {answer}"
        if label == correct_label:
            line = f":white_check_mark:  *{line}*"
        if total:
            line += f"  — {pick_counts.get(label, 0)}"
        lines.append(line)

    if total:
        correct = pick_counts.get(correct_label, 0)
        summary = messages.REVEAL_SUMMARY.format(
            correct=correct, total=total, percent=round(correct / total * 100)
        )
    else:
        summary = messages.REVEAL_NO_ANSWERS

    return [
        header(messages.REVEAL_HEADER),
        section(f"*{truncate(state['question_text'], SECTION_TEXT_LIMIT - 2)}*"),
        section(truncate("\n".join(lines), SECTION_TEXT_LIMIT)),
        context(summary),
    ]
