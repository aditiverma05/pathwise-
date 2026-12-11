"""Create a local demonstration account and two deterministic study plans."""
import argparse
import secrets
import os
from datetime import date,timedelta

from dotenv import load_dotenv
from pathlib import Path
from pymongo.errors import DuplicateKeyError
from auth import password_hash
from database import get_db, ensure_indexes
from learning import now, prepare, activity


def example_week(i,theme,topics):
    tasks=[f"Explain {topics[0]} with an example.",f"Compare two approaches to {topics[1]}.",f"Apply {topics[2]} in a short exercise."]
    quiz=[]
    for j,question in enumerate(["Which is a current topic?","Which skill is practiced this week?","Which subject belongs to this assignment?","What will you compare?","What will you apply?"]):
        topic=topics[j%3]
        options=["Ancient poetry","Stellar evolution","Tectonic drift"]
        options.insert(j%4,topic)
        quiz.append({"question":question,"options":options,"answer":j%4,"topic":topic,"explanation":f"{topic} is covered in {theme} and practiced in the assignment."})
    return {"week":i,"theme":theme,"topics":topics,"difficulty":"easy","assignment":{"title":theme+" field exercise","tasks":tasks,"rubric":["Clear reasoning","Accurate examples"]},"quiz":quiz,"resources":[t+" tutorial" for t in topics]}


def sample_plans(db,email):
    stamp=now()
    for index,(title,themes) in enumerate([
        ("Statistics in practice",[("Reading distributions",["Median","Spread","Outliers"]),("Comparing samples",["Sampling","Variation","Bias"]),("Making predictions",["Regression","Residuals","Forecasts"])]),
        ("Python foundations",[("Working with values",["Numbers","Strings","Variables"]),("Making decisions",["Conditions","Loops","Boolean logic"])])]):
        weeks=prepare([example_week(i+1,t,topics) for i,(t,topics) in enumerate(themes)])
        history=[]
        if index==0:
            weeks[0].update(status="completed",completed_at=stamp,task_done=[True]*3,quiz_result={"score":80,"correct":4,"total":5,"weak_topics":["Spread"],"at":stamp})
            history=[{"completed_week":1,"score":80,"source":"quiz","feedback":"just_right","weak_topics":["Spread"],"old_level":"easy","new_level":"medium","action":"challenge","at":stamp}]
            for w in weeks[1:]:
                w["difficulty"]="medium"
        p={"owner":email,"owner_id":email,"title":title,"topic":title,"goal":"Apply the concepts to a real example.","start_level":"easy","level":"easy" if index else "medium","total_weeks":len(weeks),"weeks":weeks,"history":history,"created_at":stamp,"updated_at":stamp,"start_date":(date.today()-timedelta(days=7 if not index else 0)).isoformat(),"language":"English","hours_per_week":5,"days_per_week":5}
        oid=db.plans.insert_one(p).inserted_id
        activity(db,email,oid,"plan_created")
        if not index:
            for kind in ("quiz_submitted","week_completed","plan_adapted"):
                activity(db,email,oid,kind)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--local",action="store_true",help="Use run_local.py's loopback database")
    opts=parser.parse_args()
    load_dotenv(Path(__file__).with_name(".env"))
    if opts.local:
        os.environ["MONGODB_URI"]="mongodb://127.0.0.1:27137"
    db=get_db()
    ensure_indexes(db)
    email="demo@example.com"
    password=secrets.token_urlsafe(18)
    salt=secrets.token_bytes(16)
    try:
        db.users.insert_one({"_id":email,"email":email,"display_name":"Alex","salt":salt,"hash":password_hash(password,salt)})
    except DuplicateKeyError:
        raise SystemExit("Demo account already exists. Its password and plans were preserved.")
    sample_plans(db,email)
    print(f"Demo sign-in: {email}\nPassword: {password}")


if __name__=="__main__":
    main()
