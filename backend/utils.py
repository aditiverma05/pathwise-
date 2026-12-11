"""Helpers for extracting and validating curriculum JSON from LLM responses."""

import json
import re


def _extract_first_braced_json(text: str) -> dict | None:
    """Find and parse the first balanced {...} JSON object in text."""
    start = text.find("{")
    if start == -1:
        return None

    depth = 0
    in_string = False
    escape = False

    for i in range(start, len(text)):
        ch = text[i]
        if escape:
            escape = False
            continue
        if ch == "\\" and in_string:
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if not in_string:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = text[start : i + 1]
                    try:
                        parsed = json.loads(candidate)
                        if isinstance(parsed, dict):
                            return parsed
                    except json.JSONDecodeError:
                        return None
    return None


def extract_json(text: str) -> dict:
    """Parse JSON directly, from a ```json fenced block, or from the first {...} block."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty response from AI.")

    cleaned = text.strip()

    # 1. Direct JSON parse
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # 2. ```json fenced block
    fenced = re.search(r"```json\s*([\s\S]*?)\s*```", cleaned, re.IGNORECASE)
    if fenced:
        try:
            parsed = json.loads(fenced.group(1).strip())
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

    # 3. First {...} block
    braced = _extract_first_braced_json(cleaned)
    if braced is not None:
        return braced

    raise ValueError("Could not extract valid JSON object from AI reply.")


def validate_curriculum(data: dict, expected_weeks: int, start_week: int = 1) -> None:
    """Validate curriculum structure, week count, and 5-question weekly quizzes."""
    if not isinstance(data, dict):
        raise ValueError("Curriculum must be a JSON object.")

    weeks = data.get("weeks")
    if not isinstance(weeks, list) or len(weeks) != expected_weeks:
        raise ValueError(f"'weeks' must be a list of {expected_weeks} items.")

    required_week_keys = ("week", "theme", "topics", "difficulty", "assignment", "quiz")
    required_assignment_keys = ("title", "tasks", "rubric")

    for idx, week_item in enumerate(weeks, start=1):
        if not isinstance(week_item, dict):
            raise ValueError(f"Week {idx} must be a JSON object.")
        for key in required_week_keys:
            if key not in week_item:
                raise ValueError(f"Week {idx} is missing required field '{key}'.")

        assignment = week_item["assignment"]
        if not isinstance(assignment, dict):
            raise ValueError(f"Week {idx} assignment must be a JSON object.")
        for key in required_assignment_keys:
            if key not in assignment:
                raise ValueError(f"Week {idx} assignment is missing required field '{key}'.")

        if type(week_item["week"]) is not int or week_item["week"] != start_week + idx - 1:
            raise ValueError("AI returned weeks out of sequence.")
        if week_item["difficulty"] not in ("easy", "medium", "hard"):
            raise ValueError("Invalid difficulty.")
        for value in (week_item["theme"], assignment["title"], data.get("title", "Study plan")):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Expected a nonempty title or theme.")
        for values in (week_item["topics"], assignment["tasks"], assignment["rubric"]):
            if not isinstance(values, list) or not values or not all(isinstance(v, str) and v.strip() for v in values):
                raise ValueError("Expected a list of nonempty text items.")

        resources = week_item.get("resources", [])
        if not isinstance(resources,list) or any(not isinstance(r,str) or "://" in r or len(r)>250 for r in resources):
            raise ValueError("Resources must be short search queries.")
        quiz = week_item["quiz"]
        if not isinstance(quiz, list) or len(quiz) != 5:
            raise ValueError(f"Week {idx} quiz must be a list of 5 questions.")

        for q_idx, q_item in enumerate(quiz, start=1):
            if not isinstance(q_item, dict):
                raise ValueError(f"Week {idx} quiz question {q_idx} must be a JSON object.")
            if not isinstance(q_item.get("question"), str):
                raise ValueError(f"Week {idx} quiz question {q_idx} needs a string 'question'.")
            if not isinstance(q_item.get("explanation",""),str):
                raise ValueError("Invalid quiz explanation.")
            options = q_item.get("options")
            if not isinstance(options, list) or len(options) != 4 or not all(isinstance(v, str) and v.strip() for v in options):
                raise ValueError(f"Week {idx} quiz question {q_idx} must have 4 options.")
            answer = q_item.get("answer")
            if not isinstance(answer, int) or isinstance(answer, bool) or not (0 <= answer <= 3):
                raise ValueError(f"Week {idx} quiz question {q_idx} needs integer 'answer' from 0 to 3.")
            if q_item.get("topic") not in week_item["topics"]:
                raise ValueError(f"Week {idx} quiz question {q_idx} needs a string 'topic'.")
