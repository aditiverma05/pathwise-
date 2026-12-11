import { useEffect, useState } from "react";
import { Navigation, Button, Card, Skeleton, Toast } from "./ui";
import { request, listPlans, getPlan } from "./api";
import { Account, Public } from "./Public";
import Library from "./Library";
import Wizard from "./Wizard";
import Dashboard from "./Dashboard";
import Settings from "./Settings";
import Detail from "./Detail";
const path = location.pathname.replace(/\/$/, "") || "/";
const shared = path.match(/^\/shared\/([\w-]+)$/);
const detail = path.match(/^\/plans\/([a-f\d]{24})(\/print)?$/i);
const titles = {
  "/": "Adaptive study planner",
  "/how-it-works": "How it works",
  "/login": "Sign in",
  "/register": "Create account",
  "/home": "Today",
  "/library": "Library",
  "/new": "Plan builder",
  "/progress": "Learning analytics",
  "/settings": "Account settings",
  "/logout": "Sign out"
};
const links = [["Today", "/home"], ["Library", "/library"], ["New plan", "/new"], ["Progress", "/progress"], ["Settings", "/settings"], ["Sign out", "/logout"]];
document.title = (titles[path] || (detail ? detail[2] ? "Print plan" : "Study plan" : "Page unavailable")) + " | Pathwise";
export default function App() {
  const [user, setUser] = useState(null),
    [data, setData] = useState(null),
    [plan, setPlan] = useState(null),
    [error, fail] = useState("");
  async function load() {
    if (shared) {
      try {
        setPlan(await request("/api/shared/" + shared[1]));
        document.title = "Shared plan | Pathwise";
      } catch (e) {
        fail(e.message);
      }
      return;
    }
    if (!detail && !titles[path]) return;
    if (["/login", "/register", "/how-it-works"].includes(path)) return;
    try {
      const u = await request("/api/auth/me");
      if (path === "/") {
        location.replace("/home");
        return;
      }
      setUser(u);
      if (detail) {
        const p = await getPlan(detail[1]);
        setPlan(p);
        document.title = p.title + (detail[2] ? " · Print" : "") + " | Pathwise";
      } else if (path === "/library") setData(await listPlans());else if (["/home", "/progress"].includes(path)) setData(await request("/api/dashboard"));
    } catch (err) {
      if (err.status === 401) {
        if (path !== "/") location.replace("/login");
      } else fail(err.message);
    }
  }
  useEffect(() => {
    load();
  }, []);
  if (path === "/" || path === "/how-it-works") return <Public how={path !== "/"} />;
  if (path === "/login" || path === "/register") return <Account register={path === "/register"} />;
  if (shared) return <main>
      <p className="eyebrow">Shared study plan</p>{error ? <p role="alert">{error}</p> : plan ? <>
      <h1>{plan.title}</h1>{plan.weeks.map(w => <Card key={w.week}>
        <h2>Week {w.week} · {w.theme}</h2>
        <p>{w.topics.join(" · ")}</p>
        <h3>{w.assignment.title}</h3>
        <ol>{w.assignment.tasks.map(t => <li key={t}>{t}</li>)}</ol>
        <p>{w.assignment.rubric.join(" · ")}</p>
      </Card>)}</> : <Skeleton />}</main>;
  if (!titles[path] && !detail) return <main>
      <h1>Page unavailable</h1>
      <a href="/">Return home</a>
    </main>;
  return <>{!detail?.[2] && <Navigation links={links} />}<main className="workspace">{error && <p role="alert">{error}</p>}{!user ? !error && <Skeleton /> : detail ? plan ? <Detail plan={plan} setPlan={setPlan} print={!!detail[2]} /> : !error && <Skeleton /> : path === "/library" ? data ? <Library plans={data} reload={load} /> : !error && <Skeleton /> : path === "/new" ? <Wizard /> : path === "/settings" ? <Settings user={user} /> : path === "/logout" ? <Card>
      <h1>Sign out?</h1>
      <Button onClick={async () => {
          try {
            await request("/api/auth/logout", {
              method: "POST"
            });
            location.replace("/login");
          } catch (e) {
            fail(e.message);
          }
        }}>Sign out</Button>
          </Card> : data ? <Dashboard data={data} user={user} analytics={path === "/progress"} /> : !error && <Skeleton />}</main>
          </>;
}
