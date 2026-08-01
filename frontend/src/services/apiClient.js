import axios from "axios";

/**
 * Builds an axios instance that stamps every request with the host-platform
 * runtime-context headers the backend's RuntimeContextMiddleware expects.
 * This is the ONLY place in the frontend that knows about those headers.
 */
export function createApiClient(runtimeConfig) {
  const instance = axios.create({
    baseURL: runtimeConfig.apiBaseUrl,
    timeout: 60000,
  });

  instance.interceptors.request.use((requestConfig) => {
    requestConfig.headers["X-QueryMate-Customer-Id"] = runtimeConfig.customerId;
    requestConfig.headers["X-QueryMate-Session-Token"] = runtimeConfig.sessionToken;
    requestConfig.headers["X-QueryMate-User-Id"] = runtimeConfig.userId;
    requestConfig.headers["X-QueryMate-AI-Engine"] = runtimeConfig.aiEngine;
    requestConfig.headers["X-QueryMate-AI-Model"] = runtimeConfig.aiModel;
    requestConfig.headers["X-QueryMate-API-Key"] = runtimeConfig.apiKey;
    requestConfig.headers["X-QueryMate-Allowed-Tables"] = JSON.stringify(
      runtimeConfig.allowedTables || []
    );
    return requestConfig;
  });

  instance.interceptors.response.use(
    (response) => response,
    (error) => {
      const message =
        error?.response?.data?.error?.message ||
        error?.message ||
        "Something went wrong talking to the AI service.";
      return Promise.reject(new Error(message));
    }
  );

  return instance;
}
