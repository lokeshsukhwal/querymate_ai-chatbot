import React, { useState } from "react";
import PropTypes from "prop-types";

const ENGINES = [
  { value: "mock", label: "Mock (no API key needed -- offline demo)" },
  { value: "openai", label: "OpenAI" },
  { value: "anthropic", label: "Anthropic (Claude)" },
  { value: "gemini", label: "Google Gemini" },
  { value: "groq", label: "Groq" },
  { value: "azure_openai", label: "Azure OpenAI" },
];

const DEFAULT_TABLES =
  "customers,invoices,invoice_line_items,products,contacts,deal_stages,deals,activities";

const MODEL_HINTS = {
  mock: "mock-model",
  openai: "gpt-4o-mini",
  anthropic: "claude-haiku-4-5-20251001",
  gemini: "gemini-flash-latest",
  groq: "openai/gpt-oss-20b",
  azure_openai: "your-deployment-name",
};

function randomUserId() {
  return `guest-${Math.random().toString(36).slice(2, 8)}`;
}

/**
 * Public-demo self-serve configuration screen.
 *
 * Only ever shown when there is no complete host embed config and no
 * saved local config (see RuntimeConfigContext). In the real JD
 * integration, the host platform supplies all of this via headers/embed config and
 * a visitor never sees this screen at all.
 */
export default function SetupScreen({ onSave }) {
  // Mock mode still needs *some* non-blank value here: the backend's
  // RuntimeContext requires api_key on every request regardless of engine
  // (it just never validates it against a real provider for aiEngine=mock).
  // The field is hidden for mock in the UI below, so we fill this in
  // automatically instead of relying on the visitor to type anything.
  const MOCK_PLACEHOLDER_KEY = "mock-key";

  const [form, setForm] = useState({
    customerId: "demo-customer",
    userId: randomUserId(),
    aiEngine: "mock",
    aiModel: MODEL_HINTS.mock,
    apiKey: MOCK_PLACEHOLDER_KEY,
    allowedTables: DEFAULT_TABLES,
  });
  const [error, setError] = useState(null);

  const update = (field) => (e) => {
    const value = e.target.value;
    setForm((prev) => {
      const next = { ...prev, [field]: value };
      if (field === "aiEngine") {
        next.aiModel = MODEL_HINTS[value] || "";
        if (value === "mock") {
          // Switching to mock: fill in the placeholder so submission never
          // sends a blank api_key.
          next.apiKey = MOCK_PLACEHOLDER_KEY;
        } else if (prev.aiEngine === "mock" && prev.apiKey === MOCK_PLACEHOLDER_KEY) {
          // Switching away from mock: clear the placeholder so the user is
          // forced to enter their own real key.
          next.apiKey = "";
        }
      }
      return next;
    });
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    setError(null);

    if (form.aiEngine !== "mock" && !form.apiKey.trim()) {
      setError("An API key is required unless you choose the Mock provider.");
      return;
    }

    onSave({
      customerId: form.customerId.trim(),
      userId: form.userId.trim(),
      aiEngine: form.aiEngine,
      aiModel: form.aiModel.trim(),
      // Safety net: never submit a blank key even if state got here somehow.
      apiKey: form.aiEngine === "mock" ? MOCK_PLACEHOLDER_KEY : form.apiKey.trim(),
      allowedTables: form.allowedTables
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean),
    });
  };

  return (
    <div className="querymate-setup-screen">
      <form className="querymate-setup-form" onSubmit={handleSubmit}>
        <h2>Connect to QueryMate</h2>
        <p className="querymate-muted">
          This is a standalone demo of an embedded chatbot. In production, the
          host platform supplies all of this automatically and the
          end-user never sees this screen. For this demo, enter your own
          details below -- your API key is saved only in this browser
          (localStorage) and sent directly to this app&apos;s backend; it is
          never stored server-side.
        </p>

        <label>
          Dataset
          <select value={form.customerId} onChange={update("customerId")}>
            <option value="demo-customer">demo-customer (seeded sample data)</option>
          </select>
        </label>

        <label>
          AI provider
          <select value={form.aiEngine} onChange={update("aiEngine")}>
            {ENGINES.map((e) => (
              <option key={e.value} value={e.value}>
                {e.label}
              </option>
            ))}
          </select>
        </label>

        <label>
          Model name
          <input value={form.aiModel} onChange={update("aiModel")} placeholder="e.g. gpt-4o-mini" />
        </label>

        {form.aiEngine !== "mock" && (
          <label>
            API key
            <input
              type="password"
              value={form.apiKey}
              onChange={update("apiKey")}
              placeholder="sk-..."
              autoComplete="off"
            />
          </label>
        )}

        <label>
          Allowed tables (comma separated)
          <input value={form.allowedTables} onChange={update("allowedTables")} />
        </label>

        {error && <p className="querymate-error-banner">{error}</p>}

        <button type="submit" className="querymate-btn-primary">
          Start chatting
        </button>
      </form>
    </div>
  );
}

SetupScreen.propTypes = {
  onSave: PropTypes.func.isRequired,
};
