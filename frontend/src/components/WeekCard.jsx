import WeekPreview from "../WeekPreview";
import WeekWork from "../WeekWork";
import {request} from "../api";
import { useState } from "react";
import QuizPanel from "./QuizPanel.jsx";

export default function WeekCard({
  week,
  planId,
  totalWeeks,
  setPlan,
  onAdapt,
  onSubmitQuiz,
}) {
  const [score, setScore] = useState("");
  const [feedback, setFeedback] = useState("just_right");
  const [hardTopics, setHardTopics] = useState([]);
  const [statusMessage, setStatusMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [isAdapting, setIsAdapting] = useState(false);

  const difficulty = week.difficulty || "easy";
  const assignment = week.assignment || {};
  const topics = Array.isArray(week.topics) ? week.topics : [];
  const tasks = Array.isArray(assignment.tasks) ? assignment.tasks : [];
  const rubric = Array.isArray(assignment.rubric) ? assignment.rubric : [];
  const quizResult = week.quiz_result || null;

  function toggleHardTopic(topic) {
    setHardTopics((prev) =>
      prev.includes(topic) ? prev.filter((t) => t !== topic) : [...prev, topic]
    );
  }

  async function handleAdaptClick() {
    setErrorMessage("");
    setStatusMessage("");

    const payload = {
      completed_week: week.week,
      feedback,
      weak_topics: hardTopics,
    };

    if (!quizResult) {
      if (score === "" || score === null || score === undefined) {
        setErrorMessage("Take the quiz first or enter a score.");
        return;
      }
      const numericScore = Number(score);
      if (
        !Number.isFinite(numericScore) ||
        numericScore < 0 ||
        numericScore > 100
      ) {
        setErrorMessage("Score must be between 0 and 100.");
        return;
      }
      payload.score = Math.round(numericScore);
    }

    setIsAdapting(true);
    try {
      const result = await onAdapt(planId, payload);
      if (result && result.decision) {
        const history = result.plan?.history || [];
        const latest = history[history.length - 1];
        const usedTopics = latest?.weak_topics || [];
        let msg = `Level is now ${result.decision.level} (${result.decision.action}).`;
        if (result.decision.revise) {
          msg +=
            usedTopics.length > 0
              ? ` Next week revises: ${usedTopics.join(", ")}.`
              : " Next week starts with a revision.";
        }
        setStatusMessage(msg);
      }
    } catch (err) {
      setErrorMessage(err.message || "Failed to adapt plan.");
    } finally {
      setIsAdapting(false);
    }
  }

  return (
    <article className="card week-card">
      <div className="week-card-header">
        <span className={`badge badge-${difficulty}`}>{difficulty}</span>
      </div>

      <h3 className="week-title">
        Week {week.week}: {week.theme}
      </h3>

      <section className="week-section">
        <h4>Topics</h4>
        <ul>
          {topics.map((topic, idx) => (
            <li key={idx}>{topic}</li>
          ))}
        </ul>
      </section>

      <section className="week-section">
        <h4>Assignment: {assignment.title}</h4>
        <WeekWork week={week} planId={planId} setPlan={setPlan}/>
      </section>

      <section className="week-section">
        <h4>Rubric</h4>
        <ul>
          {rubric.map((point, idx) => (
            <li key={idx}>{point}</li>
          ))}
        </ul>
      </section>

      <WeekPreview week={week} planId={planId} setPlan={setPlan}/>
      <QuizPanel
        key={`${planId}-${week.week}`}
        planId={planId}
        week={week}
        onStart={async()=>{if(week.status==="not_started")setPlan(await request("/api/plans/"+planId+"/weeks/"+week.week,{method:"PATCH",body:JSON.stringify({status:"in_progress"})}));}}
        onSubmitQuiz={onSubmitQuiz}
      />

      <section className="adapt-panel">
        <h4>Adapt Next Weeks</h4>

        {quizResult ? (
          <p className="quiz-score-used">
            Score from quiz: <strong>{quizResult.score}</strong>
          </p>
        ) : (
          <div className="form-group">
            <label htmlFor={`score-${week.week}`}>
              Score (0-100){" "}
              <span className="hint-text">or take the quiz</span>
            </label>
            <input
              id={`score-${week.week}`}
              type="number"
              min={0}
              max={100}
              placeholder="0-100"
              value={score}
              onChange={(e) => setScore(e.target.value)}
            />
          </div>
        )}

        <div className="form-group">
          <label htmlFor={`feedback-${week.week}`}>Feedback</label>
          <select
            id={`feedback-${week.week}`}
            value={feedback}
            onChange={(e) => setFeedback(e.target.value)}
          >
            <option value="too_easy">Too easy</option>
            <option value="just_right">Just right</option>
            <option value="too_hard">Too hard</option>
          </select>
        </div>

        {topics.length > 0 && (
          <div className="hard-topics-group">
            <span className="hard-topics-label">
              Topics that felt hard (optional)
            </span>
            <div className="hard-topics-list">
              {topics.map((topic, idx) => (
                <label key={idx} className="checkbox-label">
                  <input
                    type="checkbox"
                    checked={hardTopics.includes(topic)}
                    onChange={() => toggleHardTopic(topic)}
                  />
                  <span>{topic}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        <button
          type="button"
          className="btn btn-secondary"
          onClick={handleAdaptClick}
          disabled={isAdapting || week.week >= totalWeeks}
          title={
            week.week >= totalWeeks
              ? "Final week has no remaining weeks to adapt"
              : undefined
          }
        >
          {isAdapting ? "Adapting..." : "Adapt next weeks"}
        </button>

        {errorMessage && <p className="inline-error">{errorMessage}</p>}
        {statusMessage && <p className="inline-success">{statusMessage}</p>}
      </section>
    </article>
  );
}
