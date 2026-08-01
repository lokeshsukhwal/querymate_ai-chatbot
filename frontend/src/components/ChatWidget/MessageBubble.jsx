import React from "react";
import PropTypes from "prop-types";
import ReactMarkdown from "react-markdown";

export default function MessageBubble({ message }) {
  const isUser = message.role === "user";
  return (
    <div className={`querymate-message ${isUser ? "querymate-message-user" : "querymate-message-assistant"}`}>
      <div className="querymate-message-content">
        <ReactMarkdown>{message.content}</ReactMarkdown>
      </div>
      {message.sql_used && (
        <details className="querymate-sql-details">
          <summary>View query used</summary>
          <pre>{message.sql_used}</pre>
        </details>
      )}
    </div>
  );
}

MessageBubble.propTypes = {
  message: PropTypes.shape({
    role: PropTypes.string.isRequired,
    content: PropTypes.string.isRequired,
    sql_used: PropTypes.string,
  }).isRequired,
};
