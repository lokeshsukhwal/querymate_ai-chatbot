import React, { useState } from "react";
import PropTypes from "prop-types";

export default function Sidebar({
  isOpen,
  conversations,
  loading,
  activeConversationId,
  onSelect,
  onNew,
  onDelete,
  onBulkDelete,
}) {
  const [selectMode, setSelectMode] = useState(false);
  const [selectedIds, setSelectedIds] = useState([]);

  const toggleSelected = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    );
  };

  const handleBulkDeleteClick = async () => {
    if (selectedIds.length === 0) return;
    await onBulkDelete(selectedIds);
    setSelectedIds([]);
    setSelectMode(false);
  };

  return (
    <aside className={`querymate-sidebar ${isOpen ? "is-open" : ""}`}>
      <div className="querymate-sidebar-actions">
        <button type="button" className="querymate-btn-primary" onClick={onNew}>
          + New conversation
        </button>
        <button
          type="button"
          className="querymate-btn-secondary"
          onClick={() => {
            setSelectMode((v) => !v);
            setSelectedIds([]);
          }}
        >
          {selectMode ? "Cancel" : "Select"}
        </button>
      </div>

      {selectMode && (
        <button
          type="button"
          className="querymate-btn-danger querymate-bulk-delete"
          disabled={selectedIds.length === 0}
          onClick={handleBulkDeleteClick}
        >
          Delete selected ({selectedIds.length})
        </button>
      )}

      <div className="querymate-conversation-list">
        {loading && <p className="querymate-muted">Loading history…</p>}
        {!loading && conversations.length === 0 && (
          <p className="querymate-muted">No conversations yet.</p>
        )}
        {conversations.map((conv) => (
          <div
            key={conv.id}
            className={`querymate-conversation-item ${
              conv.id === activeConversationId ? "is-active" : ""
            }`}
          >
            {selectMode && (
              <input
                type="checkbox"
                checked={selectedIds.includes(conv.id)}
                onChange={() => toggleSelected(conv.id)}
                aria-label={`Select conversation ${conv.title}`}
              />
            )}
            <button
              type="button"
              className="querymate-conversation-title"
              onClick={() => onSelect(conv.id)}
              title={conv.title}
            >
              {conv.title}
              <span className="querymate-conversation-meta">{conv.message_count} msgs</span>
            </button>
            {!selectMode && (
              <button
                type="button"
                className="querymate-icon-btn"
                aria-label="Delete conversation"
                onClick={() => onDelete(conv.id)}
              >
                &times;
              </button>
            )}
          </div>
        ))}
      </div>
    </aside>
  );
}

Sidebar.propTypes = {
  isOpen: PropTypes.bool.isRequired,
  conversations: PropTypes.array.isRequired,
  loading: PropTypes.bool.isRequired,
  activeConversationId: PropTypes.string,
  onSelect: PropTypes.func.isRequired,
  onNew: PropTypes.func.isRequired,
  onDelete: PropTypes.func.isRequired,
  onBulkDelete: PropTypes.func.isRequired,
};

Sidebar.defaultProps = {
  activeConversationId: null,
};
