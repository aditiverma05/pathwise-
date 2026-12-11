"""Prompt templates and builder for generating adaptive curricula."""

LEVEL_GUIDE = {
    "easy": "recall/understanding with guided step-by-step tasks",
    "medium": "application with tasks combining 2+ ideas",
    "hard": "analysis/creation with open-ended real-world problems",
}


def build_prompt(
    topic: str,
    goal: str,
    weeks: int,
    level: str,
    start_week: int = 1,
    revise: bool = False,
    weak_topics: list[str] | None = None,
    hours_per_week: int = 5,
    language: str = "English",
    instruction: str = "",
) -> str:
    """Build the curriculum generation prompt demanding strict JSON output."""
    end_week = start_week + weeks - 1
    level_meaning = LEVEL_GUIDE[level]

    if revise and weak_topics:
        topics_list = ", ".join(weak_topics)
        revise_note = (
            f"The first of these weeks must revise ONLY these weak topics: {topics_list}, "
            f"with fresh practice tasks instead of repeating earlier ones.\n"
        )
    elif revise:
        revise_note = "The first of these weeks must revise earlier weak areas.\n"
    else:
        revise_note = ""

    return (
        f"You are an expert curriculum designer.\n"
        f"Create a study plan for the topic: {topic}\n"
        f"Learner goal: {goal}\n"
        f"Generate exactly {weeks} week(s), numbered from week {start_week} to week {end_week}.\n"
        f"Difficulty level: {level} ({level_meaning}).\n"
        f"{revise_note}"
        f"{instruction}\n"
        f"Each week must include 3-4 topics, exactly 3 assignment tasks, and 2-3 rubric points.\n"
        f"Each week must also include a quiz of exactly 5 multiple-choice questions:\n"
        f"- Each question must have exactly 4 options.\n"
        f"- 'answer' must be the 0-based index (0 to 3) of the correct option.\n"
        f"- Spread correct answers across different positions (0, 1, 2, 3).\n"
        f"- 'topic' must be one of that week's topics.\n"
        f"Write all text values in {language}. Keep JSON keys and difficulty values in English. "
        f"The tasks of a week should fit about {hours_per_week} hours of work. "
        f"Each question must include an explanation of the answer in 1-2 sentences. "
        f"Each week must include resources: exactly three short search queries without URLs. "
        f"Respond with ONLY valid JSON matching this exact schema (no markdown, no extra text):\n"
        f'{{"title": "...", "weeks": [{{"week": {start_week}, "theme": "...", "topics": ["..."], '
        f'"resources": ["...", "...", "..."], "difficulty": "{level}", "assignment": {{"title": "...", "tasks": ["...", "...", "..."], '
        f'"rubric": ["...", "..."]}}, '
        f'"quiz": [{{"question": "...", "options": ["...", "...", "...", "..."], "answer": 0, "explanation": "...", "topic": "..."}}]}}]}}'
    )
