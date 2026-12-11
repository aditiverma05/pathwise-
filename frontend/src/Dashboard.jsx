import { Badge, Card, EmptyState, ProgressBar } from "./ui";
export default function Dashboard({
  data,
  user,
  analytics
}) {
  const {
    stats,
    recent,
    schedule,
    achievements,
    days,
    scores,
    levels,
    weak_topics
  } = data;
  return <>
    <h1>{analytics ? "Learning analytics" : "Hello, " + user.display_name}</h1>{!analytics && <Card className="hero">
      <h2>Continue studying</h2>{data.next ? <>
      <h3>{data.next.title}</h3>
      <a className="action" href={"/plans/" + data.next.id + "#week-" + data.next.week}>Continue week {data.next.week}</a>
    </> : <a href="/new">Build your next plan</a>}</Card>}
<div className="grid">{Object.entries(stats).map(([k, v]) => <Card key={k}>
    <small>{k}</small>
    <h2>{v ?? "—"}</h2>
  </Card>)}</div>
{analytics ? <>
  <Card>
    <h2>Quiz scores over time</h2>{scores.length ? <svg viewBox="0 0 500 125" role="img" aria-label={"Score trend: " + scores.join(", ")}>
      <polyline fill="none" stroke="var(--accent)" strokeWidth="3" points={scores.map((s, i) => 8 + i * 480 / Math.max(1, scores.length - 1) + "," + (110 - s)).join(" ")} />{scores.map((s, i) => <circle key={i} cx={8 + i * 480 / Math.max(1, scores.length - 1)} cy={110 - s} r="4" fill="var(--accent)">
        <title>{s}%</title>
      </circle>)}</svg> : <p>No graded quizzes yet.</p>}</Card>
      <div className="grid">
        <Card>
          <h2>Top weak topics</h2>
          <ol>{weak_topics.map(([t, n]) => <li key={t}>{t} · {n}</li>)}</ol>
        </Card>
        <Card>
          <h2>Level changes</h2>{levels.map((l, i) => <p key={i}>{l}</p>)}</Card>
        </div>
        <Card>
          <h2>Study activity · 12 weeks</h2>
          <div className="heatmap">{days.map(d => <span key={d.date} title={d.date + " · " + d.count + " events"} style={{
            background: d.count ? "var(--accent)" : "var(--soft)"
          }} />)}</div>
            </Card>
            </> : <div className="grid">
            <Card>
              <h2>This week’s schedule</h2>{schedule.length ? schedule.map(s => <p key={s.id + s.week}>
                <a href={"/plans/" + s.id + "#week-" + s.week}>{s.title} · Week {s.week}</a>
                <br />{s.start} – {s.end}</p>) : <p>No scheduled weeks.</p>}</Card>
                <Card>
                  <h2>Recent activity</h2>{recent.length ? recent.map((e, i) => <p key={i}>{e.type.replaceAll("_", " ")} · {e.at.slice(0, 10)}</p>) : <p>Your learning activity will appear here.</p>}</Card>
                </div>}
<Card>
    <h2>Achievements</h2>
    <div className="row">{achievements.length ? achievements.map(a => <Badge key={a}>{a}</Badge>) : <p>Create your first plan to earn an achievement.</p>}</div>
  </Card>
  </>;
}
