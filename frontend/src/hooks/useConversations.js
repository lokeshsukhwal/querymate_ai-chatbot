import { useCallback, useEffect, useState } from "react";
import { useApiServices } from "./useApiServices.js";

export function useConversations() {
  const { conversationService } = useApiServices();
  const [conversations, setConversations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await conversationService.list();
      setConversations(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [conversationService]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const remove = useCallback(
    async (conversationId) => {
      await conversationService.remove(conversationId);
      setConversations((prev) => prev.filter((c) => c.id !== conversationId));
    },
    [conversationService]
  );

  const bulkRemove = useCallback(
    async (conversationIds) => {
      await conversationService.bulkRemove(conversationIds);
      setConversations((prev) => prev.filter((c) => !conversationIds.includes(c.id)));
    },
    [conversationService]
  );

  return { conversations, loading, error, refresh, remove, bulkRemove };
}
