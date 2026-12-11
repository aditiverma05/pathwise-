import { useState } from "react";

export default function QuizPanel({ planId, week, onSubmitQuiz }) {
  const quiz = Array.isArray(week.quiz) ? week.quiz : [];
  const savedResult = week.quiz_result || null;

  const [answers, setAnswers] = useState(() => Array(quiz.length).fill(null));
  const [submitResult, setSubmitResult] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState("");

  if (quiz.length === 0) {
    return null;
  }

  const isLocked = Boolean(savedResult || submitResult);
  const allAnswered =
    answers.length === 5 && answers.every((val) => val !== null);

  function handleOptionChange(qIndex, optionIndex) {
    if (isLocked) return;
    setAnswers((prev) => {
      const next = [...prev];
      next[qIndex] = optionIndex;
      return next;
    });
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!allAnswered || isLocked) return;

    setError("");
    setIsSubmitting(true);
    try {
      const res = await onSubmitQuiz(planId, week.week, answers);
      if (res && res.result) {
        setSubmitResult(res.result);
      }
    } catch (err) {
      setError(err.message || "Failed to submit quiz.");
    } finally {
      setIsSubmitting(false);
    }
  }

  // After a page refresh, only quiz_result is present (no per-question review).
  if (savedResult && !submitResult) {
    const weakTopics = Array.isArray(savedResult.weak_topics)
      ? savedResult.weak_topics
      : [];

    return (
      <section className="quiz-panel">
        <h4>Weekly Quiz</h4>
        <p className="quiz-score-banner">
          Quiz score: {savedResult.correct}/{savedResult.total} ({savedResult.score}%)
        </p>
        {weakTopics.length > 0 && (
          <div className="tag-list">
            {weakTopics.map((topic, idx) => (
              <span key={idx} className="topic-tag">
                {topic}
              </span>
            ))}
          </div>
        )}
      </section>
    );
  }

  const review = submitResult ? submitResult.review : null;
  const activeResult = submitResult || savedResult;

  return (
    <section className="quiz-panel">
      <h4>Weekly Quiz (5 Questions)</h4>

      <form onSubmit={handleSubmit}>
        <div className="quiz-questions">
          {quiz.map((qItem, qIdx) => {
            const qReview = review ? review[qIdx] : null;
            const statusClass = qReview
              ? qReview.correct
                ? "quiz-question-correct"
                : "quiz-question-wrong"
              : "";

            return (
              <fieldset
                key={qIdx}
                className={`quiz-question ${statusClass}`}
                disabled={isLocked}
              >
                <legend className="quiz-prompt">
                  {qIdx + 1}. {qItem.question}
                </legend>

                <div className="quiz-options">
                  {(qItem.options || []).map((opt, optIdx) => {
                    const isCorrectOption =
                      qReview && qReview.correct_answer === optIdx;
                    return (
                      <label
                        key={optIdx}
                        className={`quiz-option ${
                          isCorrectOption ? "quiz-option-answer" : ""
                        }`}
                      >
                        <input
                          type="radio"
                          name={`week-${week.week}-q-${qIdx}`}
                          checked={answers[qIdx] === optIdx}
                          onChange={() => handleOptionChange(qIdx, optIdx)}
                          disabled={isLocked}
                        />
                        <span>{opt}</span>
                      </label>
                    );
                  })}
                </div>

                {qReview && (
                  <p
                    className={
                      qReview.correct ? "quiz-mark-correct" : "quiz-mark-wrong"
                    }
                  >
                    {qReview.correct
                      ? "Correct"
                      : `Wrong — correct answer: option ${qReview.correct_answer + 1}`}
                  </p>
                )}
              </fieldset>
            );
          })}
        </div>

        {!isLocked && (
          <button
            type="submit"
            className="btn btn-primary quiz-submit-btn"
            disabled={!allAnswered || isSubmitting}
          >
            {isSubmitting ? "Submitting..." : "Submit quiz"}
          </button>
        )}
      </form>

      {error && <p className="inline-error">{error}</p>}

      {activeResult && (
        <div className="quiz-result-box">
          <p className="quiz-score-banner">
            Quiz score: {activeResult.correct}/{activeResult.total} (
            {activeResult.score}%)
          </p>
          {Array.isArray(activeResult.weak_topics) &&
            activeResult.weak_topics.length > 0 && (
              <div className="tag-list">
                {activeResult.weak_topics.map((topic, idx) => (
                  <span key={idx} className="topic-tag">
                    {topic}
                  </span>
                ))}
              </div>
            )}
        </div>
      )}
    </section>
  );
}
