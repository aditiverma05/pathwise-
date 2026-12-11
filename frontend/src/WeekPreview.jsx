import { useState } from "react";
import { Button, Card, Modal, Toast } from "./ui";
import { request } from "./api";
function Content({
  label,
  week
}) {
  return <Card>
      <h3>{label}</h3>
      <strong>{week.theme}</strong>
      <p>{week.topics.join(" · ")}</p>
      <h4>{week.assignment.title}</h4>
      <ul>{week.assignment.tasks.map((s, i) => <li key={i}>{s}</li>)}</ul>
      <p>{week.assignment.rubric.join(" · ")}</p>
    </Card>;
}
export default function WeekPreview({
  planId,
  week,
  setPlan
}) {
  const [instruction, set] = useState(""),
    [preview, show] = useState(null),
    [busy, wait] = useState(false),
    [msg, say] = useState("");
  const url = "/api/plans/" + planId + "/weeks/" + week.week + "/regenerate";
  async function act(accept) {
    wait(true);
    say("");
    try {
      const data = await request(url + (accept ? "/accept" : ""), {
        method: "POST",
        body: JSON.stringify(accept ? {
          token: preview.token
        } : {
          instruction
        })
      });
      if (accept) {
        setPlan(data);
        show(null);
        say("Replacement saved.");
      } else show(data);
    } catch (e) {
      say(e.message);
    } finally {
      wait(false);
    }
  }
  if (week.status === "completed" || week.quiz_result) return null;
  return <section>
      <h4>Regenerate this week</h4>
      <label>Optional instruction<input value={instruction} maxLength={300} onChange={e => set(e.target.value)} />
      </label>
      <Button disabled={busy} onClick={() => act(false)}>Preview replacement</Button>{preview && <Modal title="Review replacement" onClose={() => show(null)}>
        <div className="split">
          <Content label="Current week" week={week} />
          <Content label="Proposed week" week={preview.week} />
        </div>
        <p>Accepting replaces the tasks and quiz. Your notes are kept and the checklist restarts.</p>
        <div className="row">
          <Button disabled={busy} onClick={() => act(true)}>Accept</Button>
          <Button onClick={() => show(null)}>Discard</Button>
        </div>
        <Toast message={msg} />
      </Modal>}<Toast message={msg} />
    </section>;
}
