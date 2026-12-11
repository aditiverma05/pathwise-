import { useState } from "react";

export default function PlanForm({ onSubmit, isGenerating, onError }) {
  const [topic, setTopic] = useState("");
  const [goal, setGoal] = useState("");
  const [level, setLevel] = useState("easy");
  const [weeks, setWeeks] = useState(4);

  function handleSubmit(event) {
    event.preventDefault();

    const trimmedTopic = topic.trim();
    if (!trimmedTopic) {
      onError("Topic is required.");
      return;
    }

    const parsedWeeks = Number(weeks);
    if (!Number.isInteger(parsedWeeks) || parsedWeeks < 1 || parsedWeeks > 12) {
      onError("Weeks must be a whole number between 1 and 12.");
      return;
    }

    onSubmit({
      topic: trimmedTopic,
      goal: goal.trim() || "build a strong foundation",
      level,
      weeks: parsedWeeks,
    });
  }

  return (
    <form className="card plan-form" onSubmit={handleSubmit} noValidate>
      <h2>Create Study Plan</h2>

      <div className="form-group">
        <label htmlFor="topic">Topic</label>
        <input
          id="topic"
          type="text"
          maxLength={200}
          placeholder="e.g., SQL for interviews"
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
        />
      </div>

      <div className="form-group">
        <label htmlFor="goal">Learning Goal</label>
        <textarea
          id="goal"
          rows={3}
          maxLength={500}
          placeholder="e.g., build a strong foundation"
          value={goal}
          onChange={(e) => setGoal(e.target.value)}
        />
      </div>

      <div className="form-row">
        <div className="form-group">
          <label htmlFor="level">Starting Level</label>
          <select
            id="level"
            value={level}
            onChange={(e) => setLevel(e.target.value)}
          >
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="weeks">Weeks (1-12)</label>
          <input
            id="weeks"
            type="number"
            min={1}
            max={12}
            value={weeks}
            onChange={(e) => setWeeks(e.target.value)}
          />
        </div>
      </div>

      <button type="submit" className="btn btn-primary" disabled={isGenerating}>
        {isGenerating ? "Generating..." : "Generate Curriculum"}
      </button>
    </form>
  );
}
