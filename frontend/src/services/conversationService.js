export function createConversationService(apiClient) {
  return {
    async list() {
      const { data } = await apiClient.get("/conversations");
      return data;
    },
    async get(conversationId) {
      const { data } = await apiClient.get(`/conversations/${conversationId}`);
      return data;
    },
    async create(title) {
      const { data } = await apiClient.post("/conversations", { title });
      return data;
    },
    async remove(conversationId) {
      const { data } = await apiClient.delete(`/conversations/${conversationId}`);
      return data;
    },
    async bulkRemove(conversationIds) {
      const { data } = await apiClient.post("/conversations/bulk-delete", {
        conversation_ids: conversationIds,
      });
      return data;
    },
    exportUrl(conversationId, format) {
      const base = apiClient.defaults.baseURL || "";
      return `${base}/conversations/${conversationId}/export?format=${format}`;
    },
  };
}
