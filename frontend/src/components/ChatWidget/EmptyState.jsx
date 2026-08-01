import React from "react";
import PropTypes from "prop-types";

const SUGGESTIONS = [
  "What are my top overdue invoices?",
  "Summarize revenue by customer this quarter",
  "Which products are generating the most line-item revenue?",
];

export default function EmptyState({ onSuggestionClick }) {
  return (
    <div className="querymate-empty-state">
      <h2>Ask a question about your business data</h2>
      <p className="querymate-muted">
        Responses are generated using only the data you&apos;re permitted to access.
      </p>
      <div className="querymate-suggestions">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            type="button"
            className="querymate-suggestion-chip"
            onClick={() => onSuggestionClick(s)}
          >
            {s}
          </button>
        ))}
      </div>
    </div>
  );
}

EmptyState.propTypes = {
  onSuggestionClick: PropTypes.func.isRequired,
};
