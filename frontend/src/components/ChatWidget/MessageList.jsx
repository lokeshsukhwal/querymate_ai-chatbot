import React, { useEffect, useRef } from "react";
import PropTypes from "prop-types";
import MessageBubble from "./MessageBubble.jsx";

export default function MessageList({ messages, sending }) {
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  return (
    <div className="querymate-message-list">
      {messages.map((msg) => (
        <MessageBubble key={msg.id} message={msg} />
      ))}
      {sending && (
        <div className="querymate-message querymate-message-assistant querymate-typing">
          <span className="querymate-dot" />
          <span className="querymate-dot" />
          <span className="querymate-dot" />
        </div>
      )}
      <div ref={endRef} />
    </div>
  );
}

MessageList.propTypes = {
  messages: PropTypes.array.isRequired,
  sending: PropTypes.bool,
};

MessageList.defaultProps = {
  sending: false,
};
