import { useEffect, useState } from "react";
import { getProgress } from "../api.js";

const LEVEL_COLORS = {
  easy: "#16a34a",
  medium: "#d97706",
  hard: "#dc2626",
};

function getLevelForWeek(levels, weekNum, fallbackLevel) {
  if (!Array.isArray(levels) || levels.length === 0) {
    return fallbackLevel || "easy";
  }
  let chosen = levels[0].level;
  for (const item of levels) {
    if (item.after_week < weekNum) {
      chosen = item.level;
    }
  }
  return chosen;
}

export default function ProgressDashboard({ plan }) {
  const [progress, setProgress] = useState(null);
  const [error, setError] = useState("");

  // Recompute scored weeks count so dashboard refreshes after quizzes or manual adaptations.
  const scoredWeeksCount = (() => {
    const scored = new Set();
    for (const w of plan.weeks || []) {
      if (w.quiz_result && typeof w.quiz_result.score === "number") {
        scored.add(w.week);
      }
    }
    for (const h of plan.history || []) {
      if (typeof h.score === "number") {
        scored.add(h.completed_week);
      }
    }
    return scored.size;
  })();

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        setError("");
        const data = await getProgress(plan.id);
        if (active) {
          setProgress(data);
        }
      } catch (err) {
        if (active) {
          setError(err.message || "Failed to load progress.");
        }
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [plan.id, plan.updated_at, scoredWeeksCount]);

  if (error) {
    return (
      <section className="card progress-dashboard">
        <p className="inline-error">{error}</p>
      </section>
    );
  }

  if (!progress) {
    return null;
  }

  const { scores, levels, summary, weak_topics: weakTopics } = progress;

  if (scores.length === 0) {
    return (
      <section className="card progress-dashboard progress-empty">
        <h3>Progress Dashboard</h3>
        <p className="muted">
          No scores yet. Take a weekly quiz or adapt a week to track your score
          trend, level changes, and weak topics.
        </p>
      </section>
    );
  }

  // Plain SVG line chart geometry
  const width = 560;
  const height = 210;
  const padLeft = 44;
  const padRight = 24;
  const padTop = 18;
  const padBottom = 34;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;
  const totalWeeks = Math.max(summary.total_weeks || 1, 1);

  function xForWeek(weekNum) {
    if (totalWeeks === 1) return padLeft + plotW / 2;
    return padLeft + ((weekNum - 1) / (totalWeeks - 1)) * plotW;
  }

  function yForScore(scoreVal) {
    return padTop + ((100 - scoreVal) / 100) * plotH;
  }

  const points = scores.map((item) => ({
    ...item,
    x: xForWeek(item.week),
    y: yForScore(item.score),
    level: getLevelForWeek(levels, item.week, summary.current_level),
  }));

  const polylinePoints = points.map((p) => `${p.x},${p.y}`).join(" ");
  const yTicks = [0, 25, 50, 75, 100];

  return (
    <section className="card progress-dashboard">
      <div className="dashboard-header">
        <h3>Progress Dashboard</h3>
        <div className="chart-legend">
          <span className="legend-item">
            <span className="legend-dot dot-easy" /> Easy
          </span>
          <span className="legend-item">
            <span className="legend-dot dot-medium" /> Medium
          </span>
          <span className="legend-item">
            <span className="legend-dot dot-hard" /> Hard
          </span>
        </div>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <span className="stat-label">Weeks Completed</span>
          <strong className="stat-value">
            {summary.weeks_completed} / {summary.total_weeks}
          </strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Average Score</span>
          <strong className="stat-value">
            {summary.average_score !== null ? `${summary.average_score}%` : "—"}
          </strong>
        </div>
        <div className="stat-card">
          <span className="stat-label">Current Level</span>
          <strong className="stat-value">
            <span className={`badge badge-${summary.current_level}`}>
              {summary.current_level}
            </span>
          </strong>
        </div>
      </div>

      <div className="dashboard-body">
        <div className="chart-wrapper">
          <h4>Score by Week</h4>
          <svg
            viewBox={`0 0 ${width} ${height}`}
            className="score-chart"
            role="img"
            aria-label="Weekly scores line chart"
          >
            {yTicks.map((tick) => {
              const y = yForScore(tick);
              return (
                <g key={tick}>
                  <line
                    x1={padLeft}
                    y1={y}
                    x2={width - padRight}
                    y2={y}
                    stroke="#e2e8f0"
                    strokeWidth="1"
                  />
                  <text
                    x={padLeft - 8}
                    y={y + 4}
                    textAnchor="end"
                    fontSize="11"
                    fill="#64748b"
                  >
                    {tick}
                  </text>
                </g>
              );
            })}

            {Array.from({ length: totalWeeks }, (_, i) => i + 1).map((wk) => (
              <text
                key={wk}
                x={xForWeek(wk)}
                y={height - 10}
                textAnchor="middle"
                fontSize="11"
                fill="#64748b"
              >
                W{wk}
              </text>
            ))}

            {points.length > 1 && (
              <polyline
                fill="none"
                stroke="#2563eb"
                strokeWidth="2.5"
                points={polylinePoints}
              />
            )}

            {points.map((pt) => (
              <circle
                key={pt.week}
                cx={pt.x}
                cy={pt.y}
                r="6"
                fill={LEVEL_COLORS[pt.level] || "#2563eb"}
                stroke="#ffffff"
                strokeWidth="2"
              >
                <title>
                  {`Week ${pt.week}: ${pt.score}% (${pt.source}, ${pt.level})`}
                </title>
              </circle>
            ))}
          </svg>
        </div>

        <div className="dashboard-side">
          <div className="timeline-box">
            <h4>Level Timeline</h4>
            <div className="timeline-badges">
              {levels.map((entry, idx) => (
                <span key={idx} className="timeline-step">
                  <span className="timeline-label">
                    {entry.after_week === 0
                      ? "Start"
                      : `After W${entry.after_week}`}
                  </span>
                  <span className={`badge badge-${entry.level}`}>
                    {entry.level}
                  </span>
                </span>
              ))}
            </div>
          </div>

          <div className="weak-topics-box">
            <h4>Weak Topics</h4>
            {weakTopics.length === 0 ? (
              <p className="muted">No weak topics recorded yet.</p>
            ) : (
              <ul className="weak-topics-list">
                {weakTopics.map((item, idx) => (
                  <li key={idx} className="weak-topic-row">
                    <span>{item.topic}</span>
                    <span className="topic-count">{item.count}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
