import React, { useEffect, useRef, useState } from "react";
export function Button({
  className = "",
  ...props
}) {
  return <button type="button" className={"btn " + className} {...props} />;
}
export function Card({
  className = "",
  ...props
}) {
  return <section className={"card " + className} {...props} />;
}
export function Badge({
  children
}) {
  return <span className="badge">{children}</span>;
}
export function ProgressRing({
  value = 0
}) {
  return <span className="ring" style={{
    "--progress": value + "%"
  }} aria-label={value + "% complete"}>
    <b>{value}%</b>
    </span>;
}
export function ProgressBar({
  value
}) {
  return <progress aria-label="Completed weeks" value={value} max="100" />;
}
export function Tabs({
  items,
  current,
  onChange
}) {
  return <nav className="tabs" aria-label="Plan sections">{items.map(t => <Button key={t} aria-pressed={current === t} onClick={() => onChange(t)}>{t}</Button>)}</nav>;
}
export function Modal({
  title,
  onClose,
  children
}) {
  const ref = useRef(null);
  useEffect(() => {
    const el = ref.current;
    el.showModal();
    return () => el.close();
  }, []);
  return <dialog ref={ref} aria-label={title} onCancel={e => {
    e.preventDefault();
    onClose();
  }}>
    <h2>{title}</h2>{children}<Button onClick={onClose}>Cancel</Button>
    </dialog>;
}
export function Toast({
  message
}) {
  return <div className={message ? "notice" : ""} role="status" aria-live="polite">{message}</div>;
}
export function Skeleton() {
  return <div className="skeleton" role="status">Loading…</div>;
}
export function EmptyState({
  title,
  children
}) {
  return <Card>
      <h2>{title}</h2>{children}</Card>;
}
export class ErrorBoundary extends React.Component {
  state = {
    failed: false
  };
  static getDerivedStateFromError() {
    return {
      failed: true
    };
  }
  render() {
    return this.state.failed ? <main>
        <h1>This page could not load</h1>
        <a href="/">Return home</a>
      </main> : this.props.children;
  }
}
export function setTheme(theme) {
  localStorage.setItem("pathwise-theme", theme);
  document.documentElement.dataset.theme = theme;
}
export function ThemeToggle() {
  const [theme, set] = useState(document.documentElement.dataset.theme);
  useEffect(() => {
    const sync = () => set(document.documentElement.dataset.theme);
    const observer = new MutationObserver(sync);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme"]
    });
    return () => observer.disconnect();
  }, []);
  return <Button aria-label="Switch color theme" onClick={() => {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    set(next);
  }}>{theme === "dark" ? "Light mode" : "Dark mode"}</Button>;
}
export function Navigation({
  links
}) {
  const [open, set] = useState(false);
  return <header className="mast">
      <Brand />
      <Button className="menu" aria-expanded={open} onClick={() => set(!open)}>Menu</Button>
      <nav className={open ? "open" : ""}>{links.map(([label, url]) => <a aria-current={location.pathname === url ? "page" : undefined} key={url} href={url}>{label}</a>)}<ThemeToggle />
      </nav>
    </header>;
}
export function Brand() {
  return <a className="brand" href="/">
      <img alt="" width="36" height="36" src="/assets/path.svg" />Pathwise</a>;
}
export function Trail() {
  return <svg className="trail" viewBox="0 0 460 200" role="img" aria-label="Stepping stones leading to a hilltop">
      <path fill="var(--hill)" d="M0 155Q95 35 180 110T460 38V200H0Z" />
      <path fill="none" stroke="var(--accent)" strokeWidth="3" strokeDasharray="5 8" d="M38 178Q190 137 154 110T288 83Q367 92 388 44" />{[[38, 178, 22], [122, 145, 16], [154, 110, 13], [230, 83, 10], [306, 81, 8], [388, 44, 6]].map(([x, y, r]) => <ellipse key={x} cx={x} cy={y} rx={r} ry={r * .52} fill="var(--accent)" />)}</svg>;
}
