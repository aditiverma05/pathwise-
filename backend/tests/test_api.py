"""API integration tests using FastAPI TestClient, mongomock, and monkeypatched LLM."""

import os
import sys

import mongomock
import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ.setdefault("GROQ_API_KEY", "dummy-test-key")

import main
from database import get_db


def _make_week(week_num: int, difficulty: str = "easy") -> dict:
    first_topic = f"Topic {week_num}A"
    return {
        "week": week_num,
        "theme": f"Theme {week_num}",
        "topics": [first_topic, f"Topic {week_num}B", f"Topic {week_num}C"],
        "difficulty": difficulty,
        "assignment": {
            "title": f"Assignment {week_num}",
            "tasks": ["Task 1", "Task 2", "Task 3"],
            "rubric": ["Clarity", "Correctness"],
        },
        "quiz": [
            {
                "question": f"Week {week_num} Q{i}?",
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "answer": 0,
                "topic": first_topic,
            }
            for i in range(1, 6)
        ],
    }


@pytest.fixture()
def captured_prompts():
    return []


@pytest.fixture()
def client(monkeypatch, captured_prompts):
    mock_client = mongomock.MongoClient()
    mock_db = mock_client["adaptive_curriculum_test"]

    def override_get_db():
        return mock_db

    def fake_call_llm(prompt: str) -> dict:
        captured_prompts.append(prompt)
        if "Generate exactly 2 week(s)" in prompt:
            return {
                "title": "Adapted Plan",
                "weeks": [_make_week(2, "medium"), _make_week(3, "medium")],
            }
        return {
            "title": "3-Week Python Plan",
            "weeks": [
                _make_week(1, "easy"),
                _make_week(2, "easy"),
                _make_week(3, "easy"),
            ],
        }

    main.app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(main, "call_llm", fake_call_llm)

    with TestClient(main.app) as test_client:
        signup = test_client.post("/api/auth/register", json={"email": "student@example.test", "password": "practice123"})
        assert signup.status_code == 201
        yield test_client

    main.app.dependency_overrides.clear()


def _create_plan(client: TestClient, level: str = "easy") -> dict:
    res = client.post(
        "/api/plans",
        json={"topic": "Python", "goal": "Learn fundamentals", "level": level, "weeks": 3},
    )
    assert res.status_code == 201
    return res.json()


def test_create_and_get_plan(client):
    created = _create_plan(client)
    assert created["id"]
    assert created["topic"] == "Python"
    assert len(created["weeks"]) == 3

    get_res = client.get(f"/api/plans/{created['id']}")
    assert get_res.status_code == 200
    assert get_res.json()["title"] == "3-Week Python Plan"


def test_empty_topic_returns_422(client):
    res = client.post(
        "/api/plans",
        json={"topic": "   ", "goal": "Learn fundamentals", "level": "easy", "weeks": 3},
    )
    assert res.status_code == 422


def test_adapt_week_1_updates_level_and_history(client):
    created = _create_plan(client, level="easy")
    plan_id = created["id"]

    adapt_res = client.post(
        f"/api/plans/{plan_id}/adapt",
        json={"completed_week": 1, "score": 90, "feedback": "just_right"},
    )
    assert adapt_res.status_code == 200
    body = adapt_res.json()
    assert body["decision"] == {"level": "medium", "action": "challenge", "revise": False}
    assert body["plan"]["level"] == "medium"
    assert len(body["plan"]["history"]) == 1
    assert body["plan"]["history"][0]["completed_week"] == 1
    assert body["plan"]["history"][0]["new_level"] == "medium"
    assert body["plan"]["history"][0]["source"] == "manual"
    assert len(body["plan"]["weeks"]) == 3


def test_adapt_last_week_returns_400(client):
    created = _create_plan(client)
    plan_id = created["id"]

    adapt_res = client.post(
        f"/api/plans/{plan_id}/adapt",
        json={"completed_week": 3, "score": 85, "feedback": "just_right"},
    )
    assert adapt_res.status_code == 400


def test_unknown_id_returns_404(client):
    unknown_id = str(ObjectId())
    res = client.get(f"/api/plans/{unknown_id}")
    assert res.status_code == 404


def test_create_and_get_hide_quiz_answers(client):
    created = _create_plan(client)
    for week in created["weeks"]:
        for question in week["quiz"]:
            assert "answer" not in question

    fetched = client.get(f"/api/plans/{created['id']}").json()
    for week in fetched["weeks"]:
        for question in week["quiz"]:
            assert "answer" not in question


def test_submit_all_correct_quiz_returns_100_and_review(client):
    created = _create_plan(client)
    plan_id = created["id"]

    res = client.post(
        f"/api/plans/{plan_id}/weeks/1/quiz",
        json={"answers": [0, 0, 0, 0, 0]},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["result"]["score"] == 100
    assert body["result"]["correct"] == 5
    assert body["result"]["weak_topics"] == []
    assert len(body["result"]["review"]) == 5
    assert all(item["correct"] is True and item["correct_answer"] == 0 for item in body["result"]["review"])

    # Answer keys remain hidden in the returned plan and subsequent GET
    for question in body["plan"]["weeks"][0]["quiz"]:
        assert "answer" not in question
    fetched = client.get(f"/api/plans/{plan_id}").json()
    for question in fetched["weeks"][0]["quiz"]:
        assert "answer" not in question


def test_submit_quiz_twice_returns_409(client):
    created = _create_plan(client)
    plan_id = created["id"]

    first = client.post(f"/api/plans/{plan_id}/weeks/1/quiz", json={"answers": [0, 0, 0, 0, 0]})
    assert first.status_code == 200

    second = client.post(f"/api/plans/{plan_id}/weeks/1/quiz", json={"answers": [0, 0, 0, 0, 0]})
    assert second.status_code == 409


def test_wrong_quiz_answers_produce_weak_topics_and_rounded_score(client):
    created = _create_plan(client)
    plan_id = created["id"]

    res = client.post(
        f"/api/plans/{plan_id}/weeks/1/quiz",
        json={"answers": [0, 1, 2, 0, 0]},
    )
    assert res.status_code == 200
    result = res.json()["result"]
    assert result["correct"] == 3
    assert result["score"] == round(3 / 5 * 100)
    assert result["weak_topics"] == ["Topic 1A"]


def test_quiz_for_non_existing_week_returns_404(client):
    created = _create_plan(client)
    res = client.post(
        f"/api/plans/{created['id']}/weeks/9/quiz",
        json={"answers": [0, 0, 0, 0, 0]},
    )
    assert res.status_code == 404


def test_adapt_without_quiz_or_score_returns_400(client):
    created = _create_plan(client)
    res = client.post(
        f"/api/plans/{created['id']}/adapt",
        json={"completed_week": 1, "feedback": "just_right"},
    )
    assert res.status_code == 400
    assert res.json()["detail"] == "Take the quiz first or enter a score."


def test_adapt_after_perfect_quiz_on_medium_raises_to_hard(client):
    created = _create_plan(client, level="medium")
    plan_id = created["id"]

    quiz_res = client.post(
        f"/api/plans/{plan_id}/weeks/1/quiz",
        json={"answers": [0, 0, 0, 0, 0]},
    )
    assert quiz_res.status_code == 200

    adapt_res = client.post(
        f"/api/plans/{plan_id}/adapt",
        json={"completed_week": 1, "feedback": "just_right"},
    )
    assert adapt_res.status_code == 200
    body = adapt_res.json()
    assert body["decision"]["level"] == "hard"
    assert body["decision"]["action"] == "challenge"
    assert body["plan"]["history"][0]["source"] == "quiz"
    assert body["plan"]["history"][0]["score"] == 100


def test_adapt_with_weak_topics_sets_revise_and_updates_prompt(client, captured_prompts):
    created = _create_plan(client, level="medium")
    plan_id = created["id"]

    adapt_res = client.post(
        f"/api/plans/{plan_id}/adapt",
        json={
            "completed_week": 1,
            "score": 85,
            "feedback": "just_right",
            "weak_topics": ["Topic 1B"],
        },
    )
    assert adapt_res.status_code == 200
    body = adapt_res.json()
    assert body["decision"]["revise"] is True
    assert "Topic 1B" in captured_prompts[-1]


def test_get_progress_after_quiz_and_adaptation(client):
    created = _create_plan(client, level="medium")
    plan_id = created["id"]

    quiz_res = client.post(
        f"/api/plans/{plan_id}/weeks/1/quiz",
        json={"answers": [0, 1, 2, 0, 0]},
    )
    assert quiz_res.status_code == 200

    adapt_res = client.post(
        f"/api/plans/{plan_id}/adapt",
        json={
            "completed_week": 1,
            "feedback": "just_right",
            "weak_topics": ["Topic 1B"],
        },
    )
    assert adapt_res.status_code == 200

    prog_res = client.get(f"/api/plans/{plan_id}/progress")
    assert prog_res.status_code == 200
    prog = prog_res.json()
    assert prog["scores"] == [{"week": 1, "score": 60, "source": "quiz"}]
    assert prog["levels"] == [
        {"after_week": 0, "level": "medium"},
        {"after_week": 1, "level": "medium"},
    ]
    assert prog["summary"] == {
        "weeks_completed": 1,
        "average_score": 60,
        "current_level": "medium",
        "total_weeks": 3,
    }
    assert prog["weak_topics"] == [
        {"topic": "Topic 1A", "count": 1},
        {"topic": "Topic 1B", "count": 1},
    ]


def test_sessions_and_private_plans(client):
    plan = _create_plan(client)
    old_session = client.cookies.get("curriculum_session")
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/plans").status_code == 401
    client.cookies.set("curriculum_session", old_session)
    assert client.get("/api/auth/me").status_code == 401
    client.cookies.clear()
    creds = {"email": "other@example.test", "password": "second-password"}
    assert client.post("/api/auth/register", json=creds).status_code == 201
    assert client.get("/api/plans").json() == []
    url = "/api/plans/" + plan["id"]
    assert client.get(url).status_code == 404
    assert client.get(url + "/progress").status_code == 404
    assert client.post(url + "/weeks/1/quiz", json={"answers": [0]*5}).status_code == 404
    assert client.post(url + "/adapt", json={"completed_week": 1, "feedback": "just_right", "score": 90}).status_code == 404
    assert client.delete(url).status_code == 404
    client.post("/api/auth/logout")
    assert client.post("/api/auth/login", json={**creds, "password": "bad-password"}).status_code == 401
    assert client.post("/api/auth/login", json=creds).status_code == 200
    assert client.get("/api/auth/me").json()["email"] == creds["email"]
