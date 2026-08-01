import React, { createContext, useCallback, useContext, useState } from "react";
import PropTypes from "prop-types";

const RuntimeConfigContext = createContext(null);
const STORAGE_KEY = "querymate_demo_runtime_config";

function readStoredConfig() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function readQueryConfig() {
  const params = new URLSearchParams(window.location.search);
  if ([...params.keys()].length === 0) return null;
  const allowedTablesRaw = params.get("allowedTables");
  return {
    customerId: params.get("customerId") || "",
    userId: params.get("userId") || "",
    sessionToken: params.get("sessionToken") || "",
    aiEngine: params.get("aiEngine") || "",
    aiModel: params.get("aiModel") || "",
    apiKey: params.get("apiKey") || "",
    allowedTables: allowedTablesRaw
      ? allowedTablesRaw.split(",").map((t) => t.trim()).filter(Boolean)
      : [],
  };
}

function isComplete(cfg) {
  if (!cfg) return false;
  const hasKey = cfg.aiEngine === "mock" || Boolean(cfg.apiKey);
  return Boolean(cfg.customerId && cfg.userId && cfg.aiEngine && cfg.aiModel && hasKey);
}

/**
 * Resolves runtime config with this priority:
 *
 *   1. `window.QueryMateEmbedConfig` -- the real integration path (JD 2.2):
 *      the host page supplies the trusted session context. When
 *      present and complete, this always wins and the setup screen never
 *      appears.
 *   2. URL query params -- quick manual testing, see README "Testing the
 *      application" (e.g. local dev with a known demo customer).
 *   3. A config saved in this browser's localStorage -- the public-demo
 *      self-serve path. A visitor fills in `SetupScreen` once; it's
 *      remembered only in *their own browser*. The API key they enter is
 *      never sent anywhere except as a request header straight to this
 *      app's own backend, and is never persisted server-side (see
 *      docs/SECURITY.md).
 *
 * If none of the above yields a complete config, `isConfigured` is false
 * and the caller should render `SetupScreen`.
 */
export function RuntimeConfigProvider({ config: embedConfig, children }) {
  const isEmbedded = isComplete(embedConfig);

  const [localConfig, setLocalConfig] = useState(() => {
    if (isEmbedded) return null;
    const fromQuery = readQueryConfig();
    if (isComplete(fromQuery)) return fromQuery;
    return readStoredConfig();
  });

  const saveConfig = useCallback((newConfig) => {
    const sessionToken =
      newConfig.sessionToken || `demo-session-${Math.random().toString(36).slice(2, 10)}`;
    const full = { ...newConfig, sessionToken };
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(full));
    } catch {
      // localStorage may be unavailable (private browsing, etc.) -- config
      // still works for the current page load via component state.
    }
    setLocalConfig(full);
  }, []);

  const clearConfig = useCallback(() => {
    try {
      window.localStorage.removeItem(STORAGE_KEY);
    } catch {
      // ignore
    }
    setLocalConfig(null);
  }, []);

  const active = isEmbedded ? embedConfig : localConfig;
  const configured = isEmbedded || isComplete(active);

  const value = {
    customerId: active?.customerId || "",
    userId: active?.userId || "",
    sessionToken: active?.sessionToken || "",
    aiEngine: active?.aiEngine || "mock",
    aiModel: active?.aiModel || "mock-model",
    apiKey: active?.apiKey || "",
    allowedTables: active?.allowedTables || [],
    apiBaseUrl: active?.apiBaseUrl || import.meta.env.VITE_API_BASE_URL || "/api/v1",
    // Optional: a host can supply a URL for "manage my own AI provider
    // settings" (the CRM demo passes /crm/settings). Purely opt-in --
    // absent for any host that doesn't supply it, which is the correct
    // default for a real integration (the JD's model is that the HOST owns
    // provider/key selection, not the embedded widget). See ChatWidget.jsx.
    settingsUrl: active?.settingsUrl || null,
    isEmbedded,
    isConfigured: configured,
    saveConfig,
    clearConfig,
  };

  return (
    <RuntimeConfigContext.Provider value={value}>{children}</RuntimeConfigContext.Provider>
  );
}

RuntimeConfigProvider.propTypes = {
  config: PropTypes.object,
  children: PropTypes.node.isRequired,
};

RuntimeConfigProvider.defaultProps = {
  config: null,
};

export function useRuntimeConfig() {
  const ctx = useContext(RuntimeConfigContext);
  if (!ctx) {
    throw new Error("useRuntimeConfig must be used within a RuntimeConfigProvider");
  }
  return ctx;
}
