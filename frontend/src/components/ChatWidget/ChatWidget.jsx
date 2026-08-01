import React, { useState } from "react";
import Sidebar from "./Sidebar.jsx";
import MessageList from "./MessageList.jsx";
import MessageInput from "./MessageInput.jsx";
import EmptyState from "./EmptyState.jsx";
import ExportMenu from "./ExportMenu.jsx";
import { useChat } from "../../hooks/useChat.js";
import { useConversations } from "../../hooks/useConversations.js";
import { useRuntimeConfig } from "../../context/RuntimeConfigContext.jsx";
import "../../styles/chatWidget.css";

/**
 * Root composition for the embedded chat experience. Deliberately a single
 * focused screen (per JD 2.1 "avoid unnecessary screens") -- sidebar for
 * history/new/delete, and a single conversation pane. No settings, no
 * profile, no standalone account management.
 */
export default function ChatWidget() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { isEmbedded, clearConfig, settingsUrl } = useRuntimeConfig();
  const {
    conversations,
    loading: conversationsLoading,
    remove,
    bulkRemove,
    refresh,
  } = useConversations();

  const {
    conversationId,
    messages,
    sending,
    error,
    pendingAttachments,
    sendMessage,
    uploadAttachment,
    startNewConversation,
    loadConversation,
  } = useChat(null);

  const handleSend = async (text) => {
    await sendMessage(text);
    refresh();
  };

  const handleSelectConversation = async (id) => {
    await loadConversation(id);
    setSidebarOpen(false);
  };

  const handleNewConversation = () => {
    startNewConversation();
    setSidebarOpen(false);
  };

  const handleDelete = async (id) => {
    await remove(id);
    if (id === conversationId) {
      startNewConversation();
    }
  };

  return (
    <div className="querymate-chat-widget">
      <button
        type="button"
        className="querymate-sidebar-toggle"
        onClick={() => setSidebarOpen((v) => !v)}
        aria-label="Toggle conversation history"
      >
        &#9776;
      </button>

      <Sidebar
        isOpen={sidebarOpen}
        conversations={conversations}
        loading={conversationsLoading}
        activeConversationId={conversationId}
        onSelect={handleSelectConversation}
        onNew={handleNewConversation}
        onDelete={handleDelete}
        onBulkDelete={bulkRemove}
      />

      <main className="querymate-chat-main">
        <header className="querymate-chat-header">
          <h1>QueryMate</h1>
          <div className="querymate-header-actions">
            {conversationId && <ExportMenu conversationId={conversationId} />}
            {isEmbedded && settingsUrl && (
              <a
                className="querymate-btn-secondary"
                href={settingsUrl}
                title="Change the AI provider / API key for this account"
              >
                AI settings
              </a>
            )}
            {!isEmbedded && (
              <button
                type="button"
                className="querymate-btn-secondary"
                onClick={clearConfig}
                title="Change AI provider / API key for this demo"
              >
                Change settings
              </button>
            )}
          </div>
        </header>

        {messages.length === 0 ? (
          <EmptyState onSuggestionClick={handleSend} />
        ) : (
          <MessageList messages={messages} sending={sending} />
        )}

        {error && <div className="querymate-error-banner">{error}</div>}

        <MessageInput
          onSend={handleSend}
          onUpload={uploadAttachment}
          pendingAttachments={pendingAttachments}
          disabled={sending}
        />
      </main>
    </div>
  );
}
