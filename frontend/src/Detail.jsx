import { useState } from "react";
import { Button, Card, Tabs, ProgressBar, Modal, Toast, Badge } from "./ui";
import { request, adaptPlan, submitQuiz, deletePlan } from "./api";
import Glossary from "./Glossary";
import WeekCard from "./components/WeekCard";
import ProgressDashboard from "./components/ProgressDashboard";
export default function Detail({
  plan,
  setPlan,
  print = false
}) {
  const [tab, select] = useState(location.hash.startsWith("#week-") ? "Weeks" : "Overview"),
    [confirm, ask] = useState(false),
    [msg, say] = useState(""),
    [token, share] = useState("");
  const url = "/api/plans/" + plan.id;
  function update(fn) {
    return async (...args) => {
      const r = await fn(...args);
      setPlan(r.plan);
      return r;
    };
  }
  async function rename(e) {
    e.preventDefault();
    try {
      setPlan(await request(url, {
        method: "PATCH",
        body: JSON.stringify({
          title: new FormData(e.currentTarget).get("title")
        })
      }));
      say("Title updated.");
    } catch (err) {
      say(err.message);
    }
  }
  async function remove() {
    try {
      await deletePlan(plan.id);
      location.replace("/library");
    } catch (e) {
      say(e.message);
    }
    ask(false);
  }
  if (print) return <>
    <Button onClick={() => window.print()}>Print / Save as PDF</Button>
    <h1>{plan.title}</h1>
    <p>{plan.goal}</p>{plan.weeks.map(w => <Card key={w.week}>
      <h2>Week {w.week} · {w.theme}</h2>
      <p>{w.topics.join(" · ")}</p>
      <h3>{w.assignment.title}</h3>
      <ol>{w.assignment.tasks.map((t, i) => <li key={i}>{t}</li>)}</ol>
      <p>{w.assignment.rubric.join(" · ")}</p>
    </Card>)}</>;
  return <>
    <a href="/library">Study library</a>
    <h1>{plan.title}</h1>
    <Tabs items={["Overview", "Weeks", "Progress", "Glossary", "Settings"]} current={tab} onChange={select} />{tab === "Overview" ? <>
    <Card>
      <Badge>{plan.level}</Badge>
      <h2>{plan.goal}</h2>
      <p>{plan.total_weeks} weeks · {plan.language || "English"} · {plan.hours_per_week || 5} hours per week</p>
      {plan.pdf_sources && <section>
        <h3>Study sources</h3>
        <p>{plan.pdf_sources.sources.map(source => source.filename).join(", ")}</p>
        {plan.pdf_sources.truncated && <p>Only the first 24,000 characters were used.</p>}
        {plan.pdf_sources.skipped_files.map((file, i) => <p key={i}>{file.filename}: {file.reason}</p>)}
      </section>}
      <ProgressBar value={plan.progress || 0} />
      <p>{plan.progress || 0}% complete</p>
    </Card>
    <Card>
      <h2>Study schedule</h2>{plan.weeks.map(w => <p key={w.week}>Week {w.week} · {w.theme} · {w.start || "Flexible start"} {w.end && " – " + w.end} {w.overdue && <Badge>Overdue</Badge>}</p>)}</Card>
    </> : tab === "Weeks" ? plan.weeks.map(w => <details key={w.week} className="card" id={"week-" + w.week} open={location.hash === "#week-" + w.week || undefined}>
    <summary>Week {w.week} · {w.theme} <Badge>{(w.status || "not_started").replaceAll("_", " ")}</Badge>
    </summary>
    <WeekCard key={JSON.stringify([w.theme, w.assignment, w.quiz])} week={w} planId={plan.id} totalWeeks={plan.total_weeks} setPlan={setPlan} onAdapt={update(adaptPlan)} onSubmitQuiz={update(submitQuiz)} />
    </details>) : tab === "Progress" ? <ProgressDashboard plan={plan} /> : tab === "Glossary" ? <Glossary url={url + "/glossary"} /> : <Card>
    <h2>Plan settings</h2>
    <form onSubmit={rename}>
      <label>Plan title<input name="title" defaultValue={plan.title} required maxLength={200} />
      </label>
      <Button type="submit">Rename plan</Button>
    </form>
    <h3>Sharing</h3>
    <div className="row">
      <Button onClick={async () => {
          try {
            share((await request(url + "/share", {
              method: "POST"
            })).token);
          } catch (e) {
            say(e.message);
          }
        }}>Get share link</Button>
          <Button onClick={async () => {
          try {
            await request(url + "/share", {
              method: "DELETE"
            });
            share("");
            say("Sharing disabled.");
          } catch (e) {
            say(e.message);
          }
        }}>Disable sharing</Button>{token && <a href={"/shared/" + token}>Open read-only link</a>}</div>
          <h3>Export</h3>
          <div className="row">
            <a href={"/plans/" + plan.id + "/print"}>Print / Save as PDF</a>{plan.start_date ? <a href={url + "/calendar.ics"}>Download calendar</a> : <small>A start date is required for calendar export.</small>}<Button onClick={() => ask(true)}>Delete plan</Button>
          </div>
          </Card>}{confirm && <Modal title="Delete plan?" onClose={() => ask(false)}>
          <p>{plan.title}</p>
          <Button onClick={remove}>Delete plan</Button>
          </Modal>}<Toast message={msg} />
          </>;
}
