"""Unit tests for adaptive rules, JSON extraction, curriculum validation, and prompts."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from adaptive import decide_next_level
from prompts import build_prompt
from utils import extract_json, validate_curriculum


def _valid_quiz(topic: str = "Topic A") -> list[dict]:
    return [
        {
            "question": f"Question {i}?",
            "options": ["Opt 1", "Opt 2", "Opt 3", "Opt 4"],
            "answer": 0,
            "topic": topic,
        }
        for i in range(1, 6)
    ]


def _valid_week(week_num: int = 1) -> dict:
    return {
        "week": week_num,
        "theme": "Intro",
        "topics": ["Topic A", "Topic B", "Topic C"],
        "difficulty": "easy",
        "assignment": {
            "title": "HW 1",
            "tasks": ["T1", "T2", "T3"],
            "rubric": ["R1", "R2"],
        },
        "quiz": _valid_quiz("Topic A"),
    }


def test_decide_next_level_easy_high_score():
    result = decide_next_level("easy", 90, "just_right")
    assert result == {"level": "medium", "action": "challenge", "revise": False}


def test_decide_next_level_hard_low_score():
    result = decide_next_level("hard", 40, "just_right")
    assert result["level"] == "medium"
    assert result["revise"] is True


def test_decide_next_level_feedback_priority():
    result = decide_next_level("medium", 85, "too_hard")
    assert result["action"] == "simplify"
    assert result["level"] == "easy"
    assert result["revise"] is True


def test_extract_json_from_fenced_block():
    reply = (
        "Here is your curriculum:\n"
        "```json\n"
        '{"title": "Python Basics", "weeks": []}\n'
        "```\n"
        "Good luck!"
    )
    parsed = extract_json(reply)
    assert parsed == {"title": "Python Basics", "weeks": []}


def test_validate_curriculum_wrong_week_count():
    data = {"title": "Test Plan", "weeks": [_valid_week(1)]}
    with pytest.raises(ValueError):
        validate_curriculum(data, expected_weeks=3)


def test_validate_curriculum_rejects_missing_quiz():
    week = _valid_week(1)
    del week["quiz"]
    with pytest.raises(ValueError):
        validate_curriculum({"title": "Test", "weeks": [week]}, expected_weeks=1)


def test_validate_curriculum_rejects_wrong_quiz_length():
    week = _valid_week(1)
    week["quiz"] = week["quiz"][:4]
    with pytest.raises(ValueError):
        validate_curriculum({"title": "Test", "weeks": [week]}, expected_weeks=1)


def test_validate_curriculum_rejects_wrong_option_count():
    week = _valid_week(1)
    week["quiz"][0]["options"] = ["Only one", "Two", "Three"]
    with pytest.raises(ValueError):
        validate_curriculum({"title": "Test", "weeks": [week]}, expected_weeks=1)


def test_build_prompt_with_weak_topics():
    prompt = build_prompt(
        topic="SQL",
        goal="Master queries",
        weeks=2,
        level="medium",
        start_week=2,
        revise=True,
        weak_topics=["Joins", "Window Functions"],
    )
    assert "Joins" in prompt
    assert "Window Functions" in prompt
    assert "revise ONLY these weak topics" in prompt


def test_build_prompt_without_weak_topics_keeps_generic_revision():
    prompt = build_prompt(
        topic="SQL",
        goal="Master queries",
        weeks=2,
        level="medium",
        start_week=2,
        revise=True,
        weak_topics=[],
    )
    assert "The first of these weeks must revise earlier weak areas." in prompt
