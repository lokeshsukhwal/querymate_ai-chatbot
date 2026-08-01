import React from "react";
import PropTypes from "prop-types";

const CRM_LOGIN_URL = import.meta.env.VITE_CRM_LOGIN_URL || "http://localhost:8000/crm/login";

/**
 * First thing you see when opening this dev server directly with no embed
 * config and no URL params (see App.jsx) -- i.e. genuinely just running
 * `npm run dev` and browsing to it, rather than one of the README's
 * URL-param testing scenarios (those still bypass this entirely and open
 * straight into the chat, unchanged).
 *
 * This project is an embeddable widget, not a standalone product -- so
 * "the chatbot" opening by itself with no host around it was never the
 * realistic thing to demo. The demo CRM (docs/CRM_DEMO.md) is: a real
 * login, per-account AI provider settings, and the actual
 * window.QueryMateEmbedConfig integration path. That's the recommended way
 * to try every scenario (with or without a real API key, across every
 * supported provider) end to end. The manual setup screen is kept one
 * click away for people who just want to poke at the widget in isolation
 * without standing up the CRM at all.
 */
export default function Landing({ onManualSetup }) {
  return (
    <div className="querymate-setup-screen">
      <div className="querymate-setup-form querymate-landing">
        <h2>QueryMate</h2>
        <p className="querymate-muted">
          This is an embeddable AI chatbot widget, meant to be dropped into a
          host application that already knows who's signed in. To actually
          exercise it -- real login, per-user data scope, your own API key
          for OpenAI/Anthropic/Gemini/Groq/Azure, or just the free Mock provider
          -- use the demo CRM below.
        </p>

        <a className="querymate-btn-primary querymate-landing-cta" href={CRM_LOGIN_URL}>
          Open the Demo CRM &rarr;
        </a>
        <p className="querymate-muted querymate-landing-hint">
          Real username/password login, per-account AI settings, and the
          actual embed integration path. See <code>docs/CRM_DEMO.md</code>{" "}
          for demo accounts.
        </p>

        <div className="querymate-landing-divider">or</div>

        <button
          type="button"
          className="querymate-btn-secondary querymate-landing-manual"
          onClick={onManualSetup}
        >
          Configure manually for a quick test
        </button>
        <p className="querymate-muted querymate-landing-hint">
          Skips the CRM login -- pick a provider and paste an API key (or
          use Mock, no key needed) right here in the browser.
        </p>
      </div>
    </div>
  );
}

Landing.propTypes = {
  onManualSetup: PropTypes.func.isRequired,
};
