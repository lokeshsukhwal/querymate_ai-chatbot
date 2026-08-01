import { useCallback, useEffect, useState } from "react";
import { useApiServices } from "./useApiServices.js";

/**
 * Drives a single conversation's message list + send/upload flow. Keeping
 * this as one hook (rather than spreading fetch logic across components)
 * is what lets ChatWidget stay a thin composition layer.
 */
export function useChat(initialConversationId) {
  const { chatService, conversationService } = useApiServices();
  const [conversationId, setConversationId] = useState(initialConversationId || null);
  const [messages, setMessages] = useState([]);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState(null);
  const [pendingAttachments, setPendingAttachments] = useState([]);

  const loadConversation = useCallback(
    async (id) => {
      if (!id) {
        setConversationId(null);
        setMessages([]);
        return;
      }
      const conv = await conversationService.get(id);
      setConversationId(conv.id);
      setMessages(conv.messages);
    },
    [conversationService]
  );

  useEffect(() => {
    if (initialConversationId) {
      loadConversation(initialConversationId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialConversationId]);

  const startNewConversation = useCallback(() => {
    setConversationId(null);
    setMessages([]);
    setPendingAttachments([]);
    setError(null);
  }, []);

  const uploadAttachment = useCallback(
    async (file) => {
      const attachment = await chatService.uploadAttachment(file, conversationId);
      setPendingAttachments((prev) => [...prev, attachment]);
      return attachment;
    },
    [chatService, conversationId]
  );

  const sendMessage = useCallback(
    async (text) => {
      if (!text || !text.trim()) return;
      setSending(true);
      setError(null);

      const optimisticUserMessage = {
        id: `local-${Date.now()}`,
        role: "user",
        content: text,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, optimisticUserMessage]);

      try {
        const response = await chatService.sendMessage({
          conversationId,
          message: text,
          attachmentIds: pendingAttachments.map((a) => a.id),
        });
        setConversationId(response.conversation_id);
        setMessages((prev) => [
          ...prev,
          {
            id: response.message_id,
            role: "assistant",
            content: response.answer,
            sql_used: response.sql_used,
            created_at: new Date().toISOString(),
          },
        ]);
        setPendingAttachments([]);
      } catch (err) {
        setError(err.message);
      } finally {
        setSending(false);
      }
    },
    [chatService, conversationId, pendingAttachments]
  );

  return {
    conversationId,
    messages,
    sending,
    error,
    pendingAttachments,
    sendMessage,
    uploadAttachment,
    startNewConversation,
    loadConversation,
  };
}
