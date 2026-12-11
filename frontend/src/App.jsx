import {Brand,Trail,Navigation,Modal,Button,ProgressRing,Skeleton,Toast} from "./ui.jsx";
import { useEffect, useState } from "react";
import { request, createPlan, listPlans, deletePlan, getPlan, adaptPlan, submitQuiz } from "./api.js";
import PlanForm from "./components/PlanForm.jsx";
import PlanView from "./components/PlanView.jsx";

const path = location.pathname.replace(/\/$/, "") || "/";
const routeTitles={"/":"Library","/new":"New plan","/register":"Create account","/login":"Sign in","/logout":"Sign out"};
document.title=(routeTitles[path] || (path.startsWith("/plans/")?"Study plan":"Page unavailable"))+" | Pathwise";
const isAuth = ["/login", "/register"].includes(path);
const planId = path.match(/^\/plans\/([a-f\d]{24})$/i)?.[1];

function Account({ register }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event) {
    event.preventDefault();
    const body = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    setError("");
    try {
      await request("/api/auth" + path, {method: "POST", body: JSON.stringify(body)});
      location.replace("/");
    } catch (err) { setError(err.message); setBusy(false); }
  }
  return <main className="account">
    <section className="cover"><Brand/><div className="cover-copy"><p className="eyebrow">Personal study planner</p>
      <h1>A study plan<br/>of your own.</h1><p>Turn a topic into weekly assignments and quizzes. Shape the next week around what you learn.</p></div>
      <Trail/></section>
    <section className="account-form"><h2>{register ? "Create an account" : "Welcome back"}</h2>
      <p>{register ? "Start your personal study library." : "Sign in to your study library."}</p>
      <form onSubmit={submit}><label>Email address<input type="email" autoComplete="email" name="email" maxLength={254} required/></label>
      <label>Password<input type="password" autoComplete={register ? "new-password" : "current-password"} name="password" required minLength={register ? 8 : undefined} maxLength={128}/></label>
      {register && <small>Use at least 8 characters.</small>}
      {error && <p role="alert" className="inline-error">{error}</p>}
      <button className="action" disabled={busy}>{busy ? "Please wait…" : register ? "Create account" : "Sign in"}</button></form>
      <a href={register ? "/login" : "/register"}>{register ? "Already have an account? Sign in" : "New to Pathwise? Create an account"}</a>
    </section></main>;
}

export default function App() {
  const [user, setUser] = useState(null);
  const [plans, setPlans] = useState(null);
  const [plan, setPlan] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      if (!routeTitles[path] && !planId) return <main><h1>Page unavailable</h1><a href="/">Return home</a></main>;
  if (isAuth) return;
      try {
        const account = await request("/api/auth/me");
        if (!active) return;
        setUser(account);
        if (path === "/") {
          const items = await listPlans();
          if (active) setPlans(items);
        } else if (planId) {
          const item = await getPlan(planId);
          if (active) setPlan(item);
        }
      } catch (err) {
        if (!active) return;
        if (err.status === 401) location.replace("/login");
        else setError(err.message);
      }
    }
    load();
    return () => {active = false;};
  }, []);

  async function generate(payload) {
    setError(""); setBusy(true);
    try { const item = await createPlan(payload); location.assign("/plans/" + item.id); }
    catch (err) { setError(err.message); setBusy(false); }
  }

  const [pending,setPending]=useState(null);
  async function remove(item) {
    setPending(null);

    try { await deletePlan(item.id); setPlans(prev => prev.filter(p => p.id !== item.id)); }
    catch (err) { setError(err.message); }
  }

  async function logout() {
    setBusy(true);
    try { await request("/api/auth/logout", {method:"POST"}); location.replace("/login"); }
    catch (err) { setError(err.message); setBusy(false); }
  }

  function update(action) {
    return async (...args) => {
      const result = await action(...args);
      setPlan(result.plan);
      return result;
    };
  }

  if (!routeTitles[path] && !planId) return <main><h1>Page unavailable</h1><a href="/">Return home</a></main>;
  if (isAuth) return <Account register={path === "/register"}/>;
  return <><Navigation links={[['Library','/'],['New plan','/new'],['Sign out','/logout']]}/>{pending && <Modal title="Delete plan?" onClose={()=>setPending(null)}><p>{pending.title}</p><Button onClick={()=>remove(pending)}>Delete plan</Button></Modal>}
    <main className="workspace">
      {error && <p role="alert" className="alert alert-error">{error}</p>}
      {!user ? (!error && <p role="status">Opening your workspace…</p>) :
      path === "/" ? <><div className="page-heading"><div><p className="eyebrow">Study library</p><h1>My study plans</h1></div>
        <a className="action" href="/new">+ New plan</a></div>
        {plans === null ? !error && <p role="status">Loading plans…</p> : !plans.length ?
        <section className="empty"><Trail/><div><h2>Your library starts here.</h2>
        <p>Choose a topic, a goal, and how many weeks you want to study.</p><a href="/new">Create your first plan →</a></div></section> :
        <div className="library">{plans.map(item => <article className="volume" key={item.id}><span className={"badge badge-"+item.level}>{item.level}</span>
          <ProgressRing value={item.progress || 0}/><h2><a href={"/plans/"+item.id}>{item.title}</a></h2><p>{item.topic}</p><footer><span>{item.total_weeks} weeks</span>
          <button onClick={()=>setPending(item)} aria-label={"Delete "+item.title}>Delete</button></footer></article>)}</div>}</> :
      path === "/new" ? <><div className="page-heading"><div><p className="eyebrow">Plan builder</p><h1>Design your curriculum</h1></div></div>
      <PlanForm onSubmit={generate} onError={setError} isGenerating={busy}/></> :
      planId ? <><a href="/">← Study library</a>{plan ? <PlanView plan={plan} onAdapt={update(adaptPlan)} onSubmitQuiz={update(submitQuiz)}/> : !error && <p>Loading plan…</p>}</> :
      path === "/logout" ? <section className="sheet"><h1>Sign out?</h1><p>You’re signed in as {user.email}.</p><button className="action" disabled={busy} onClick={logout}>Sign out</button> <a href="/">Back to library</a></section> :
      <section><h1>Page unavailable</h1><a href="/">Back to library</a></section>}
    </main></>;
}
