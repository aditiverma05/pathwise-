"""Week state, safe curriculum projection, Python grading and calendar exports."""
from datetime import datetime, timedelta, timezone
from workspace import dates


def now():
    return datetime.now(timezone.utc).isoformat()


def activity(db, owner, plan_id, kind):
    db.activity.insert_one({"user_id":owner,"plan_id":str(plan_id),"type":kind,"at":now()})


def prepare(weeks):
    """Allow only curriculum content from the provider. Learner state is server-owned."""
    prepared = []
    for w in weeks:
        a = w["assignment"]
        tasks = a["tasks"]
        prepared.append({**{k:w[k] for k in ("week","theme","difficulty","topics")},
                         "assignment":{k:a[k] for k in ("title","tasks","rubric")},
                         "quiz":[{k:q[k] for k in ("question","options","topic","answer","explanation") if k in q} for q in w["quiz"]],
                         "resources":w.get("resources",[])[:3],"task_done":[False]*len(tasks),
                         "notes":"","status":"not_started","completed_at":None})
    return prepared


def decorate(plan):
    for w in plan["weeks"]:
        w.setdefault("task_done",[False]*len(w["assignment"]["tasks"]))
        w.setdefault("status","in_progress" if w.get("quiz_result") else "not_started")
        w.setdefault("notes","")
        w.setdefault("completed_at",None)
        start,end = dates(plan,w["week"])
        w.update(start=start,end=end,overdue=bool(end and end<datetime.now(timezone.utc).date() and w["status"]!="completed"))
    plan["progress"] = round(100*sum(w["status"]=="completed" for w in plan["weeks"])/max(1,len(plan["weeks"])))
    return plan


def grade(week, answers):
    review, weak = [], []
    for q, chosen in zip(week["quiz"], answers):
        correct = chosen == q["answer"]
        review.append({"correct":correct,"correct_answer":q["answer"],"explanation":q.get("explanation","")})
        if not correct and q["topic"] not in weak:
            weak.append(q["topic"])
    hits = sum(r["correct"] for r in review)
    return {"correct":hits,"total":5,"score":hits*20,"weak_topics":weak,"review":review}


def calendar(plan):
    def escape(s):
        return s.replace("\\","\\\\").replace("\r\n","\n").replace("\r","\n").replace("\n","\\n").replace(",","\\,").replace(";","\\;")
    def fold(line):
        result = [""]
        for ch in line:
            if len((result[-1]+ch).encode()) > 75:
                result.append(" ")
            result[-1] += ch
        return "\r\n".join(result)
    lines=["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//Pathwise//Study schedule//EN","CALSCALE:GREGORIAN"]
    stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for w in plan["weeks"]:
        start,end=dates(plan,w["week"])
        lines.extend(["BEGIN:VEVENT",f'UID:{plan["_id"]}-{w["week"]}@pathwise',f"DTSTAMP:{stamp}",
                      "DTSTART;VALUE=DATE:"+start.strftime("%Y%m%d"),"DTEND;VALUE=DATE:"+(end+timedelta(days=1)).strftime("%Y%m%d"),
                      "SUMMARY:"+escape(f'Week {w["week"]}: {w["theme"]}'),
                      "DESCRIPTION:"+escape("\n".join(w["topics"]+w["assignment"]["tasks"])),"END:VEVENT"])
    return "\r\n".join(map(fold,lines+["END:VCALENDAR"]))+"\r\n"
