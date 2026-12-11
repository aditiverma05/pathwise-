import { useState } from "react";
import { Brand, Trail, Button, Card, Navigation, ThemeToggle } from "./ui";
import { request } from "./api";
const links = [["How it works", "/how-it-works"], ["Log in", "/login"]];
const steps = ["Set a goal", "Get a weekly plan", "Take the quiz and give feedback", "Adapt your next weeks"];
export function Public({
  how = false
}) {
  return <>
    <Navigation links={links} />
    <main>
      <section className="hero split">
        <div>
          <p className="eyebrow">Adaptive study planner</p>
          <h1>{how ? "How Pathwise works" : "A study plan that adapts to you."}</h1>
          <p>Choose a goal, work through weekly assignments, and adjust your next steps as you learn.</p>
          <div className="row">
            <a className="action" href="/register">Get started</a>
            <a href="/login">Log in</a>
          </div>
        </div>
        <Trail />
      </section>
      <h2>How it works</h2>
      <ol className="steps">{steps.map(x => <li key={x}>{x}</li>)}</ol>{how ? <Card>
        <h2>The adaptation rules</h2>
        <ol className="loop" aria-label="Adaptation sequence">{["Quiz score + feedback", "Python decides the level", "Groq writes the remaining weeks"].map(s => <li key={s}>{s}</li>)}</ol>
        <p>Python grades every quiz and decides the level. Groq writes the curriculum.</p>
        <table>
          <thead>
            <tr>
              <th>First matching rule</th>
              <th>Next weeks</th>
            </tr>
          </thead>
          <tbody>{[["Too hard, or score below 50", "Lower one level and revise"], ["Score at least 80", "Raise one level"], ["Otherwise", "Keep the level"]].map(r => <tr key={r[0]}>{r.map(c => <td key={c}>{c}</td>)}</tr>)}</tbody>
        </table>
        <p>Levels range from easy to hard. “Too hard” takes priority even with a perfect score. Flagged weak topics trigger revision at any level.</p>
      </Card> : <>
      <div className="grid">
        <Card>
          <h2>Practice with feedback</h2>
          <p>Review weekly quiz results and revisit the topics you found difficult.</p>
        </Card>
        <Card>
          <h2>Sample study plan</h2>
          <h3>Python foundations</h3>
          <p>Week 1 · Variables and expressions</p>
          <p>Assignment: build a simple expense calculator. Check your understanding with five questions.</p>
        </Card>
      </div>
      <h2>Common questions</h2>{[["Is it free?", "The app charges no learner fee. Generation uses the operator’s available Groq quota."], ["Who grades the quizzes?", "Python compares your choices with the stored answer key."], ["Is my data private?", "Your account owns your plans. Your topic and learning goal are sent to Groq to generate the curriculum."]].map(([q, a]) => <details key={q}>
        <summary>{q}</summary>
        <p>{a}</p>
      </details>)}</>}<footer>
      <Brand />
      <a href="/how-it-works">How it works</a>
    </footer>
    </main>
    </>;
}
export function Account({
  register
}) {
  const [visible, show] = useState(false),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await request("/api/auth/" + (register ? "register" : "login"), {
        method: "POST",
        body: JSON.stringify(Object.fromEntries(new FormData(e.currentTarget)))
      });
      location.replace("/home");
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }
  return <main className="account">
      <section className="cover">
        <Brand />
        <h1>A study plan that adapts to you.</h1>
        <Trail />
        <ThemeToggle />
      </section>
      <Card className="account-form">
        <h2>{register ? "Create an account" : "Welcome back"}</h2>
        <form onSubmit={submit}>
          <label>Email address<input name="email" type="email" required autoComplete="email" />
          </label>
          <label>Password<input name="password" type={visible ? "text" : "password"} minLength={8} maxLength={128} required autoComplete={register ? "new-password" : "current-password"} />
          </label>
          <small>Use at least 8 characters.</small> <Button onClick={() => show(!visible)}>{visible ? "Hide" : "Show"} password</Button>{error && <p role="alert">{error}</p>}<p>
            <Button type="submit" disabled={busy}>{register ? "Create account" : "Sign in"}</Button>
          </p>
        </form>
        <a href={register ? "/login" : "/register"}>{register ? "Already registered? Sign in" : "Create an account"}</a>
      </Card>
    </main>;
}
