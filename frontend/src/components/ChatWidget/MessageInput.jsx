import React, { useRef, useState } from "react";
import PropTypes from "prop-types";

export default function MessageInput({ onSend, onUpload, pendingAttachments, disabled }) {
  const [text, setText] = useState("");
  const [uploading, setUploading] = useState(false);
  const fileInputRef = useRef(null);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!text.trim() || disabled) return;
    onSend(text.trim());
    setText("");
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.type !== "application/pdf") {
      alert("Only PDF files are supported.");
      return;
    }
    setUploading(true);
    try {
      await onUpload(file);
    } catch (err) {
      alert(`Upload failed: ${err.message}`);
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  return (
    <form className="querymate-message-input" onSubmit={handleSubmit}>
      {pendingAttachments.length > 0 && (
        <div className="querymate-pending-attachments">
          {pendingAttachments.map((a) => (
            <span key={a.id} className="querymate-attachment-chip">
              📎 {a.filename}
            </span>
          ))}
        </div>
      )}
      <div className="querymate-input-row">
        <button
          type="button"
          className="querymate-icon-btn"
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading || disabled}
          aria-label="Attach PDF"
          title="Attach PDF"
        >
          📎
        </button>
        <input
          ref={fileInputRef}
          type="file"
          accept="application/pdf"
          hidden
          onChange={handleFileChange}
        />
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about your business data…"
          rows={1}
          disabled={disabled}
        />
        <button type="submit" className="querymate-btn-primary" disabled={disabled || !text.trim()}>
          Send
        </button>
      </div>
      {uploading && <p className="querymate-muted">Uploading PDF…</p>}
    </form>
  );
}

MessageInput.propTypes = {
  onSend: PropTypes.func.isRequired,
  onUpload: PropTypes.func.isRequired,
  pendingAttachments: PropTypes.array,
  disabled: PropTypes.bool,
};

MessageInput.defaultProps = {
  pendingAttachments: [],
  disabled: false,
};
