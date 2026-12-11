export default function SavedPlans({ plans, selectedId, onSelect, onDelete }) {
  return (
    <aside className="card saved-plans">
      <h2>Saved Plans</h2>
      {plans.length === 0 ? (
        <p className="muted">No saved plans yet.</p>
      ) : (
        <ul className="saved-plans-list">
          {plans.map((plan) => (
            <li
              key={plan.id}
              className={`saved-plan-item ${
                selectedId === plan.id ? "active" : ""
              }`}
              onClick={() => onSelect(plan.id)}
            >
              <div className="saved-plan-info">
                <strong className="saved-plan-title">{plan.title}</strong>
                <span className="saved-plan-meta">
                  {plan.topic} · {plan.total_weeks} wks ·{" "}
                  <span className={`badge badge-${plan.level}`}>
                    {plan.level}
                  </span>
                </span>
              </div>
              <button
                type="button"
                className="btn btn-danger"
                aria-label={`Delete ${plan.title}`}
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete(plan.id);
                }}
              >
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </aside>
  );
}
