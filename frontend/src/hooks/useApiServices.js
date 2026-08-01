import { useMemo } from "react";
import { useRuntimeConfig } from "../context/RuntimeConfigContext.jsx";
import { createApiClient } from "../services/apiClient.js";
import { createChatService } from "../services/chatService.js";
import { createConversationService } from "../services/conversationService.js";

export function useApiServices() {
  const runtimeConfig = useRuntimeConfig();

  return useMemo(() => {
    const apiClient = createApiClient(runtimeConfig);
    return {
      apiClient,
      chatService: createChatService(apiClient),
      conversationService: createConversationService(apiClient),
    };
  }, [runtimeConfig]);
}
