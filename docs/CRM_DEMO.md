# Demo CRM host

## What this is, and isn't

Per the JD, this project's chatbot service has **no login of its own** --
The host platform (whatever real system embeds this chatbot) owns end-user authentication
and hands the chatbot a trusted session via headers/embed config. Up to this
point, testing that meant either editing URL query params by hand or filling
in `SetupScreen` -- both are client-side and editable, which is fine for
quick checks but doesn't prove the embed contract works the way a *real*
host page would use it.

The demo CRM (`/crm/*` routes in the backend) fills that gap: a small,
genuinely-authenticated "pretend host platform" you can log into with a real
username and password. Once signed in, its dashboard sets
`window.QueryMateEmbedConfig` **server-side**, from your actual session --
never from anything the browser sent -- and mounts the built QueryMate
widget behind a floating chat-bubble launcher in the bottom-right corner
(the standard pattern real chat widgets like Intercom/Drift/Salesforce
Agentforce use), exactly as `frontend/src/main.jsx` expects. Click the
bubble to pop the chat panel open; click it again (it turns into a close
icon) to collapse it. This is the real integration path; the URL-param and
setup-screen paths documented in the main README's "Testing the
application" section are conveniences for when you don't want to stand up
a host page at all.

Each account also owns its **own AI provider configuration** (engine, model,
API key) via `/crm/settings` -- newly seeded accounts default to the
zero-cost Mock provider, exactly like before, but once you save a real
engine/model/key there, `/crm/dashboard` embeds the chatbot using YOUR
account's real provider, not a hardcoded value. This is what makes the demo
CRM a genuine test of "does my API key actually work", not just a login
wrapper around the same fixed mock response every account got before.

**Scope note:** this is a demo/testing feature, not a production auth
system. Password hashing is solid (PBKDF2-HMAC-SHA256, 260k iterations,
random per-user salt) and sessions are signed + expiring (itsdangerous), but
there's no rate limiting, no password reset, no account management UI, and
`CRM_SESSION_SECRET` defaults to a placeholder you must change before
exposing this anywhere but your own machine. Treat it the same way as the
Mock AI provider: great for proving the architecture works, not something to
expose on the open internet as-is. The same applies to the AI API key
stored via `/crm/settings`: it's kept in the same lightweight local
`control.db` as everything else in this demo, in plaintext, which is fine
for local testing but is **not** how a real deployment should store
end-user provider credentials -- see `docs/SECURITY.md`.

## Setup

1. Build the widget once (the CRM dashboard serves it as static assets):
   ```bash
   cd frontend
   npm install
   npm run build
   ```
2. Seed the demo business data and the demo CRM logins (from `backend/`,
   with your venv active):
   ```bash
   python -m scripts.seed_demo_data
   python -m scripts.seed_crm_users
   ```
3. Start the backend as usual: `uvicorn app.main:app --reload`
4. Open `http://localhost:8000/crm/login` (note: port **8000**, the backend
   -- not the Vite dev server on 5173. The CRM pages are server-rendered by
   the backend itself, they don't go through Vite).

If you see "Widget not built yet" on the dashboard, step 1 was skipped or
`frontend/dist` isn't where `FRONTEND_DIST_DIR` expects it (default:
`../frontend/dist`, i.e. a sibling of `backend/`).

## Demo accounts

| Username | Password | Tenant | End-user | Table access | What it demonstrates |
|---|---|---|---|---|---|
| `alice` | `alice-demo-pw` | demo-customer | alice | full | Normal full-access user |
| `bob` | `bob-demo-pw` | demo-customer | bob | full | Same company as Alice, different login -- log in as each in two browsers and confirm chatbot conversations never cross between them |
| `carol` | `carol-demo-pw` | demo-customer | carol | customers/invoices/invoice_line_items/products only | Data-scope restriction -- ask about deals/contacts as Carol and the chatbot should refuse (those tables are outside her session scope) |

Demo passwords only -- never reuse these anywhere real. All three default to
the Mock provider until you configure a real one via `/crm/settings` (see
below).

## Using a real AI provider (not just Mock)

By default every demo account -- and every account you seed yourself --
starts on the Mock provider, so the dashboard works out of the box with no
API key. To actually test your own key against a real model:

1. Log in (e.g. as `alice`).
2. Click **AI settings** in the dashboard header (or go straight to
   `http://localhost:8000/crm/settings`).
3. Pick a provider (`openai`, `anthropic`, `gemini`, `groq`, or `azure_openai`),
   enter the model name and your real API key, and click **Save**.
   - If the provider needs an extra package (Anthropic, Gemini, Groq -- see
     the main README's provider scenarios), install it and restart `uvicorn`
     *before* saving, so the very next chat request can actually use it.
4. Go back to the dashboard and open the chat bubble -- it now calls the
   real provider using this account's saved key, and the response will look
   like a normal model answer instead of the `[MOCK MODE]` banner.

The API key field is intentionally never redisplayed once saved (same
principle as a password field) -- leave it blank when changing just the
model or provider and your existing key is kept.

## What to actually test

- **Real provider, per account**: configure Alice's account with a real key
  via `/crm/settings` and confirm her chat responses stop showing
  `[MOCK MODE]`. Log in as Bob (or Carol) in a separate session and confirm
  *their* dashboard is still on Mock (or whatever they were set to) --
  provider selection is per-account, not global (see
  `test_crm_demo.py::test_settings_update_flows_into_dashboard_embed_config`).
- **Per-user isolation**: log in as Alice in one browser (or a private
  window) and Bob in another. Start a conversation as each. Neither should
  ever see the other's conversation history, even though they're on the
  same `customer_id` (backed by `backend/tests/test_per_user_isolation.py`
  and `test_crm_demo.py::test_two_crm_users_same_tenant_get_independent_sessions`).
- **Data-scope enforcement**: log in as Carol and ask "what deals are in the
  pipeline?" -- the SQL-safety layer should reject any query touching
  `deals` (see `docs/SECURITY.md` and `app/services/sql_safety.py`) and the
  chatbot should say it doesn't have access, not fabricate an answer.
- **Real embed contract**: open your browser's dev tools on the dashboard
  and inspect `window.QueryMateEmbedConfig` -- it's set once, server-side,
  before the widget script loads, with no URL params or localStorage
  involved at all.
- **Popup launcher**: click the round chat-bubble button (bottom-right) to
  open the widget, ask a question, then click it again to close the panel
  -- confirms the widget behaves correctly at a compact popup width, not
  just full-page.
- **Logout**: confirm `/crm/logout` clears your session and `/crm/dashboard`
  redirects back to `/crm/login` afterward.

## How it fits together

```
Browser --(username/password)--> /crm/login (this backend, Jinja2 templates)
                                       |
                          signed session cookie set
                                       |
                                       v
                              /crm/dashboard (this backend)
                 renders window.QueryMateEmbedConfig from the
                 session (aiEngine/aiModel/apiKey come from THIS
                 account's row, set via /crm/settings -- not a
                 hardcoded value), then loads
                 /crm/widget-assets/querymate-widget.js
                                       |
                                       v
                     QueryMate widget (frontend/src/main.jsx)
                  reads window.QueryMateEmbedConfig, calls /api/v1/*
                  with the matching X-QueryMate-* headers -- same
                  chatbot backend/pipeline as every other path.
```

`/crm/*` is exempted from `RuntimeContextMiddleware` (see
`app/middleware/runtime_context.py`) since it's a normal cookie-authenticated
browser surface, not a host-to-service API call -- the actual chatbot API
under `/api/v1/*` still enforces the full header contract exactly as before.
