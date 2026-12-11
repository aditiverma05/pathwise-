from datetime import date
import pytest
from test_api import client, captured_prompts, _create_plan
from workspace import summary


def plan_url(client):
    return "/api/plans/"+_create_plan(client)["id"]


def test_checklist_notes_and_completion(client):
    p=plan_url(client)
    w=p+"/weeks/1"
    state=client.patch(w,json={"task_done":[True,False,False],"notes":"private note"}).json()["weeks"][0]
    assert state["status"]=="in_progress" and state["notes"]=="private note"
    saved=client.patch(w,json={"status":"completed"}).json()
    assert saved["weeks"][0]["completed_at"] and saved["progress"]==33
    assert client.get(p+"/progress").json()["summary"]["weeks_completed"]==1
    assert client.get("/api/dashboard").json()["stats"]["Weeks completed"]==1


@pytest.mark.parametrize("body",[{"notes":"x"*5001},{"task_done":[1,0,0]},{"task_done":[True]},{"status":"other"},{"quiz_result":{}},{"notes":None}])
def test_invalid_week_updates(client,body):
    assert client.patch(plan_url(client)+"/weeks/1",json=body).status_code==422


def test_private_week_exports_and_practice(client):
    p=plan_url(client)
    client.post("/api/auth/register",json={"email":"second@example.test","password":"testing-password"})
    assert client.patch(p+"/weeks/1",json={"notes":"x"}).status_code==404
    assert client.get(p+"/calendar.ics").status_code==404
    assert client.post(p+"/weeks/1/quiz/practice",json={"answers":[0]*5}).status_code==404
    assert client.post(p+"/share").status_code==404


def test_schedule_calendar_language(client,captured_prompts):
    response=client.post("/api/plans",json={"topic":"Math","level":"easy","weeks":3,"start_date":"2020-02-28","hours_per_week":9,"language":"Hindi"})
    p=response.json()
    assert p["weeks"][0]["end"]=="2020-03-05" and p["weeks"][1]["start"]=="2020-03-06"
    assert p["weeks"][0]["overdue"]
    assert "Hindi" in captured_prompts[-1] and "9 hours" in captured_prompts[-1]
    cal=client.get("/api/plans/"+p["id"]+"/calendar.ics").text
    assert cal.startswith("BEGIN:VCALENDAR\r\n") and cal.count("BEGIN:VEVENT")==3
    assert "DTEND;VALUE=DATE:20200306" in cal and "answer" not in cal


def test_unscheduled_calendar(client):
    assert client.get(plan_url(client)+"/calendar.ics").status_code==400


def test_practice_is_ephemeral(client):
    p=plan_url(client)
    url=p+"/weeks/1/quiz"
    assert client.post(url+"/practice",json={"answers":[0]*5}).status_code==409
    client.post(url,json={"answers":[1]*5})
    before=client.get(p).json()
    stats=client.get("/api/dashboard").json()
    assert client.post(url+"/practice",json={"answers":[0]*5}).json()["result"]["score"]==100
    assert client.get(p).json()==before and client.get("/api/dashboard").json()==stats


def test_hidden_explanation(client):
    import main
    from database import get_db
    p=plan_url(client)
    db=main.app.dependency_overrides[get_db]()
    db.plans.update_one({},{"$set":{"weeks.0.quiz.0.explanation":"Worked solution"}})
    assert "explanation" not in client.get(p).text
    assert "Worked solution" not in client.get("/api/account/export").text
    result=client.post(p+"/weeks/1/quiz",json={"answers":[0]*5}).json()
    assert result["result"]["review"][0]["explanation"]=="Worked solution"


def test_activity_and_achievements(client):
    p=plan_url(client)
    client.post(p+"/weeks/1/quiz",json={"answers":[0]*5})
    client.post(p+"/adapt",json={"completed_week":1,"feedback":"just_right"})
    data=client.get("/api/dashboard").json()
    assert set(data["achievements"])>={"First plan","First quiz","Perfect quiz"}
    assert data["stats"]["Current streak"]==1 and data["stats"]["Weeks completed"]==1
    assert len(data["recent"])==4


def test_streak_counts_distinct_consecutive_days():
    events=[{"type":"task_checked","at":"2025-01-"+d} for d in ["04","04","03","02"]]
    data=summary([],events,date(2025,1,5))
    assert data["stats"]["Current streak"]==3 and "3-day streak" in data["achievements"]


def test_share_allowlist_and_revocation(client):
    p=plan_url(client)
    client.patch(p+"/weeks/1",json={"notes":"private note"})
    token=client.post(p+"/share").json()["token"]
    shared=client.get("/api/shared/"+token).json()
    assert set(shared)=={"title","weeks"} and set(shared["weeks"][0])=={"week","theme","topics","assignment"}
    assert "private note" not in str(shared)
    client.delete(p+"/share")
    assert client.get("/api/shared/"+token).status_code==404


def test_password_and_delete_account(client):
    p=plan_url(client)
    token=client.post(p+"/share").json()["token"]
    creds={"current_password":"incorrect","new_password":"replacement-pass"}
    assert client.post("/api/account/password",json=creds).status_code==403
    creds["current_password"]="practice123"
    assert client.post("/api/account/password",json=creds).status_code==200
    assert client.request("DELETE","/api/account",json={"current_password":"replacement-pass"}).status_code==200
    assert client.get("/api/auth/me").status_code==401
    assert client.get("/api/shared/"+token).status_code==404
    import main
    from database import get_db
    db=main.app.dependency_overrides[get_db]()
    for collection in ("users","sessions","plans","activity","shares"):
        assert db[collection].count_documents({})==0


def test_rate_limit_is_persistent_and_per_user(client,monkeypatch):
    monkeypatch.setenv("AI_CALLS_PER_HOUR","1")
    _create_plan(client)
    other=client.post("/api/plans",json={"topic":"Music","level":"easy","weeks":3})
    assert other.status_code==429 and int(other.headers["Retry-After"])>0
    client.post("/api/auth/register",json={"email":"music@example.test","password":"second-password"})
    _create_plan(client)


def test_bad_generation_retries_only_once(client,monkeypatch):
    import main
    original=main.call_llm
    calls=[]
    def flaky(prompt):
        calls.append(prompt)
        if len(calls)==1:
            return {"weeks":[]}
        return original(prompt)
    monkeypatch.setattr(main,"call_llm",flaky)
    _create_plan(client)
    assert len(calls)==2
    monkeypatch.setattr(main,"call_llm",lambda prompt: {})
    res=client.post("/api/plans",json={"topic":"Art","level":"easy","weeks":3})
    assert res.status_code==502


def test_seed_builds_two_plans_without_ai():
    import mongomock
    from seed_demo import sample_plans
    from database import ensure_indexes
    db=mongomock.MongoClient().demo
    ensure_indexes(db)
    sample_plans(db,"demo@example.com")
    assert db.plans.count_documents({})==2
    assert db.plans.count_documents({"weeks.status":"completed"})==1
    assert db.shares.index_information()["token_1"]["unique"]


def test_preview_is_private_and_only_accept_persists(client,monkeypatch):
    import main
    from test_api import _make_week
    p=plan_url(client)
    before=client.get(p).json()
    candidate=_make_week(1)
    candidate["theme"]="New direction"
    monkeypatch.setattr(main,"call_llm",lambda prompt: {"title":"Preview","weeks":[candidate]})
    route=p+"/weeks/1/regenerate"
    preview=client.post(route,json={"instruction":"More examples"}).json()
    assert preview["week"]["theme"]=="New direction"
    assert "answer" not in preview["week"]["quiz"][0]
    assert client.get(p).json()==before
    assert client.post(route+"/accept",json={"token":preview["token"]}).json()["weeks"][0]["theme"]=="New direction"
    assert client.post(route+"/accept",json={"token":preview["token"]}).status_code==409


@pytest.mark.parametrize("finish",["graded","completed"])
def test_preview_cannot_replace_finished_week(client,monkeypatch,finish):
    import main
    from test_api import _make_week
    p=plan_url(client)
    monkeypatch.setattr(main,"call_llm",lambda prompt:{"weeks":[_make_week(1)]})
    route=p+"/weeks/1/regenerate"
    token=client.post(route,json={}).json()["token"]
    if finish=="graded":
        client.post(p+"/weeks/1/quiz",json={"answers":[0]*5})
    else:
        client.patch(p+"/weeks/1",json={"status":"completed"})
    assert client.post(route+"/accept",json={"token":token}).status_code==409
    assert client.post(route,json={}).status_code==409


def test_adaptation_preserves_later_learner_work(client):
    p=plan_url(client)
    client.patch(p+"/weeks/2",json={"notes":"keep this"})
    res=client.post(p+"/adapt",json={"completed_week":1,"score":80,"feedback":"just_right"})
    assert res.status_code==409
    assert client.get(p).json()["weeks"][1]["notes"]=="keep this"


def test_migration_distinguishes_graded_and_completed_weeks():
    import mongomock
    from test_api import _make_week
    from database import ensure_indexes
    db=mongomock.MongoClient().legacy
    weeks=[_make_week(1),_make_week(2)]
    weeks[1]["quiz_result"]={"score":80}
    db.plans.insert_one({"owner":"reader","weeks":weeks,"history":[{"completed_week":1,"at":"2020-01-01"}]})
    ensure_indexes(db)
    updated=db.plans.find_one()
    assert updated["owner_id"]=="reader"
    assert [w["status"] for w in updated["weeks"]]==["completed","in_progress"]
