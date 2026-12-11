import ProgressDashboard from "./ProgressDashboard.jsx";
import WeekCard from "./WeekCard.jsx";

export default function PlanView({ plan, onAdapt, onSubmitQuiz }) {
  if (!plan) {
    return (
      <section className="card plan-empty">
        <p className="muted">
          Create a new study plan or select a saved plan to view weekly topics,
          assignments, and quizzes.
        </p>
      </section>
    );
  }

  return (
    <section className="plan-view">
      <div className="plan-header card">
        <div className="plan-header-top">
          <h2>{plan.title}</h2>
          <span className={`badge badge-${plan.level}`}>
            Current level: {plan.level}
          </span>
        </div>
        <p className="plan-meta">
          <strong>Topic:</strong> {plan.topic} · <strong>Goal:</strong>{" "}
          {plan.goal} · <strong>Duration:</strong> {plan.total_weeks} weeks
        </p>
      </div>

      <ProgressDashboard plan={plan} />

      <div className="weeks-grid">
        {plan.weeks.map((week) => (
          <WeekCard
            key={`${plan.id}-${week.week}`}
            week={week}
            planId={plan.id}
            totalWeeks={plan.total_weeks}
            onAdapt={onAdapt}
            onSubmitQuiz={onSubmitQuiz}
          />
        ))}
      </div>
    </section>
  );
}
