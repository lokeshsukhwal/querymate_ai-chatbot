export function createChatService(apiClient) {
  return {
    async sendMessage({ conversationId, message, attachmentIds }) {
      const { data } = await apiClient.post("/chat", {
        conversation_id: conversationId || null,
        message,
        attachment_ids: attachmentIds || [],
      });
      return data;
    },
    async uploadAttachment(file, conversationId) {
      const form = new FormData();
      form.append("file", file);
      const params = conversationId ? { conversation_id: conversationId } : {};
      const { data } = await apiClient.post("/attachments", form, {
        params,
        headers: { "Content-Type": "multipart/form-data" },
      });
      return data;
    },
  };
}
