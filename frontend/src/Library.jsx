import { useState } from "react";
import { Badge, Button, Card, ProgressRing, EmptyState, Modal, Toast } from "./ui";
import { deletePlan } from "./api";
export default function Library({
  plans,
  reload
}) {
  const [q, search] = useState(""),
    [level, filter] = useState("all"),
    [sort, order] = useState("recent"),
    [list, toggle] = useState(false),
    [item, select] = useState(null),
    [msg, say] = useState("");
  const visible = plans.filter(p => (level === "all" || p.level === level) && (p.title + " " + p.topic).toLowerCase().includes(q.toLowerCase())).sort((a, b) => sort === "name" ? a.title.localeCompare(b.title) : sort === "progress" ? b.progress - a.progress : (b.updated_at || b.created_at).localeCompare(a.updated_at || a.created_at));
  async function remove() {
    try {
      await deletePlan(item.id);
      await reload();
      say("Plan deleted.");
    } catch (e) {
      say(e.message);
    }
    select(null);
  }
  return <>
    <div className="page-heading">
      <h1>Study library</h1>
      <a className="action" href="/new">+ New plan</a>
    </div>
    <div className="row">
      <label>Search<input type="search" value={q} onChange={e => search(e.target.value)} />
      </label>
      <label>Level<select value={level} onChange={e => filter(e.target.value)}>{["all", "easy", "medium", "hard"].map(x => <option key={x}>{x}</option>)}</select>
      </label>
      <label>Sort<select value={sort} onChange={e => order(e.target.value)}>{["recent", "name", "progress"].map(x => <option key={x}>{x}</option>)}</select>
      </label>
      <Button onClick={() => toggle(!list)}>{list ? "Grid view" : "List view"}</Button>
    </div>
    <div className={list ? "" : "library"}>{visible.map(p => <Card className="volume" key={p.id}>
      <div className="page-heading">
        <Badge>{p.level}</Badge>
        <ProgressRing value={p.progress || 0} />
      </div>
      <h2>
        <a href={"/plans/" + p.id}>{p.title}</a>
      </h2>
      <p>{p.topic} · {p.total_weeks} weeks</p>
      <Button onClick={() => select(p)}>Delete</Button>
    </Card>)}</div>{!visible.length && <EmptyState title={plans.length ? "No matching plans" : "Your next step starts here"}>
    <a href="/new">Create a plan</a>
    </EmptyState>}{item && <Modal title="Delete this plan?" onClose={() => select(null)}>
    <p>{item.title}</p>
    <Button onClick={remove}>Delete plan</Button>
    </Modal>}<Toast message={msg} />
    </>;
}
