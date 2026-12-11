import { useEffect, useRef, useState } from "react";
import { Button, Toast } from "./ui";
import { request } from "./api";
export default function WeekWork({
  week,
  planId,
  setPlan
}) {
  const [notes, write] = useState(week.notes || ""),
    [msg, say] = useState(""),
    [busy, setBusy] = useState(false);
  const timer = useRef(),
    queue = useRef(Promise.resolve()),
    mounted = useRef(true),
    dirty = useRef(false);
  const path = "/api/plans/" + planId + "/weeks/" + week.week;
  function save(body) {
    queue.current = queue.current.then(async () => {
      try {
        const p = await request(path, {
          method: "PATCH",
          keepalive: true,
          body: JSON.stringify(body)
        });
        if (mounted.current) {
          setPlan(p);
          say("Saved");
        }
      } catch (e) {
        if (mounted.current) say(e.message);
      }
    });
    return queue.current;
  }
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);
  function edit(v) {
    write(v);
    say("Saving notes…");
    clearTimeout(timer.current);
    dirty.current = true;
    timer.current = setTimeout(() => {
      dirty.current = false;
      save({
        notes: v
      });
    }, 800);
  }
  function flush() {
    if (dirty.current) {
      clearTimeout(timer.current);
      dirty.current = false;
      save({
        notes
      });
    }
  }
  async function change(body) {
    setBusy(true);
    await save(body);
    setBusy(false);
  }
  return <section>
      <h4>Assignment checklist</h4>{week.assignment.tasks.map((t, i) => <label key={i}>
        <input type="checkbox" disabled={busy} checked={week.task_done[i]} onChange={e => change({
        task_done: week.task_done.map((v, j) => i === j ? e.target.checked : v)
      })} /> {t}</label>)}<label>Private notes<textarea value={notes} maxLength={5000} onBlur={flush} onChange={e => edit(e.target.value)} />
        </label>
        <Button disabled={busy || week.status === "completed"} onClick={() => change({
      status: "completed"
    })}>{week.status === "completed" ? "Completed" : "Mark week complete"}</Button>
      <Toast message={msg} />{week.resources?.length > 0 && <>
      <h4>Search for</h4>
      <div className="row">{week.resources.map(q => <a key={q} href={"https://www.google.com/search?q=" + encodeURIComponent(q)} target="_blank" rel="noopener noreferrer">{q}</a>)}</div>
      </>}</section>;
}
