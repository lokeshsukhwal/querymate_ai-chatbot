import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App.jsx";
import "./styles/index.css";

/**
 * Embed entrypoint.
 *
 * The host shell is expected to set `window.QueryMateEmbedConfig` before
 * this script loads, e.g.:
 *
 *   window.QueryMateEmbedConfig = {
 *     customerId: "acme-co",
 *     userId: "u_123",
 *     sessionToken: "…",       // trusted token, forwarded as a request header
 *     aiEngine: "openai",
 *     aiModel: "gpt-4o-mini",
 *     apiKey: "…",             // forwarded as a request header, never stored
 *     allowedTables: ["customers", "invoices"],
 *     apiBaseUrl: "/api/v1",   // optional override
 *   };
 *
 * This keeps the widget authentication-free: it trusts whatever config the
 * host page supplies, exactly as the JD specifies ("Ability for the service
 * to trust the authentication already handled by the host platform").
 */
const container = document.getElementById("querymate-root");
const config = window.QueryMateEmbedConfig || {};

ReactDOM.createRoot(container).render(
  <React.StrictMode>
    <App embedConfig={config} />
  </React.StrictMode>
);
