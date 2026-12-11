"""Deterministic rules for adapting curriculum difficulty."""

LEVELS = ["easy", "medium", "hard"]
FEEDBACK = ["too_easy", "just_right", "too_hard"]


def decide_next_level(current: str, score: int, feedback: str) -> dict:
    """Decide the next difficulty level, action, and revision flag from score and feedback."""
    if current not in LEVELS:
        raise ValueError(f"Invalid current level: {current}")
    if feedback not in FEEDBACK:
        raise ValueError(f"Invalid feedback: {feedback}")

    idx = LEVELS.index(current)

    # Learner feedback ("too_hard") or a low score (< 50) always takes priority.
    if score < 50 or feedback == "too_hard":
        next_idx = max(0, idx - 1)
    elif score >= 80:
        next_idx = min(len(LEVELS) - 1, idx + 1)
    else:
        next_idx = idx

    next_level = LEVELS[next_idx]
    if next_idx > idx:
        action = "challenge"
    elif next_idx < idx:
        action = "simplify"
    else:
        action = "maintain"

    revise = score < 50 or feedback == "too_hard"
    return {"level": next_level, "action": action, "revise": revise}
