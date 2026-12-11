import { useEffect, useRef, useState } from "react";
import { Button, Card, Toast } from "./ui";
import { request } from "./api";
export default function Wizard() {
  const [data, set] = useState({
      topic: "",
      goal: "",
      level: "easy",
      weeks: 4,
      hours_per_week: 5,
      days_per_week: 5,
      start_date: "",
      language: "English"
    }),
    [step, go] = useState(1),
    [busy, start] = useState(false),
    [elapsed, tick] = useState(0),
    [error, fail] = useState("");
  const controller = useRef();
  useEffect(() => {
    if (!busy) return;
    const now = Date.now();
    const t = setInterval(() => tick(Math.floor((Date.now() - now) / 1000)), 500);
    return () => clearInterval(t);
  }, [busy]);
  function field(k) {
    return {
      id: k,
      value: data[k],
      onChange: e => set({
        ...data,
        [k]: e.target.type === "number" ? e.target.valueAsNumber : e.target.value
      })
    };
  }
  async function next(e) {
    e.preventDefault();
    if (step < 3) {
      go(step + 1);
      return;
    }
    controller.current = new AbortController();
    start(true);
    tick(0);
    fail("");
    try {
      const item = await request("/api/plans", {
        method: "POST",
        body: JSON.stringify({
          ...data,
          start_date: data.start_date || null
        }),
        signal: controller.current.signal
      });
      location.assign("/plans/" + item.id);
    } catch (err) {
      fail(err.name === "AbortError" ? "Stopped waiting for generation. Check your library before retrying." : err.message);
    } finally {
      start(false);
    }
  }
  return <>
    <p className="eyebrow">Step {step} of 3</p>
    <h1>Build a study plan</h1>
    <Card>
      <form onSubmit={next}>{step === 1 ? <>
        <h2>Choose your goal</h2>
        <label>Topic<input required maxLength={200} {...field("topic")} />
        </label>
        <div className="row">{["Python foundations", "Conversational Hindi", "Statistics"].map(x => <Button key={x} onClick={() => set({
              ...data,
              topic: x
            })}>{x}</Button>)}</div>
              <label>Learning goal<textarea maxLength={500} {...field("goal")} />
              </label>
              </> : step === 2 ? <>
              <h2>Set your pace</h2>
              <div className="grid">
                <label>Starting level<select {...field("level")}>{["easy", "medium", "hard"].map(x => <option key={x}>{x}</option>)}</select>
                </label>{[["weeks", "Weeks", 12], ["hours_per_week", "Hours per week", 40], ["days_per_week", "Days per week", 7]].map(([k, l, max]) => <label key={k}>{l}<input type="number" min="1" max={max} required {...field(k)} />
              </label>)}<label>Start date<input type="date" {...field("start_date")} />
              </label>
              <label>Curriculum language<select {...field("language")}>
                <option>English</option>
                <option>Hindi</option>
              </select>
              </label>
              </div>
              </> : <>
              <h2>Review your plan</h2>
              <h3>{data.topic}</h3>
              <p>{data.goal}</p>
              <p>{data.weeks} weeks · {data.level} · {data.language}</p>
              <p>{data.hours_per_week} hours over {data.days_per_week} days each week · {data.start_date || "Flexible start"}</p>
              </>}
<div className="row">{step > 1 && <Button disabled={busy} onClick={() => go(step - 1)}>Back</Button>}<Button type="submit" disabled={busy}>{step === 3 ? "Generate plan" : "Continue"}</Button>{busy && <Button onClick={() => controller.current.abort()}>Cancel</Button>}</div>
  <Toast message={busy ? ["Preparing curriculum", "Writing practice questions", "Preparing assignments"][Math.floor(elapsed / 4) % 3] + " · " + elapsed + "s" : error} />
  </form>
  </Card>
  </>;
}
