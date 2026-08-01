# QueryMate

A lightweight, self-hosted, embedded AI querying & reporting service. It
plugs into the existing host platform: the host platform owns end-user
authentication, AI engine/model/API-key selection, and the allowed
table/view scope for each session; this service turns natural-language
questions into schema-scoped SQL against customer SQLite databases and
returns a synthesized, conversational answer -- optionally combined with
uploaded PDF context.

Built from the JD in `AI Chatbot.pdf` (host-platform system integration layer).
See `docs/ARCHITECTURE.md` for the full requirements analysis, diagrams, and
documented assumptions.

## Contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Repository layout](#repository-layout)
- [Prerequisites](#prerequisites)
- [Quick start](#quick-start-local-development)
- [AI providers](#testing-the-application)
- [Automated tests](#automated-tests)
- [Troubleshooting](#troubleshooting)
- [Manual public GitHub publish](#push-to-github)
- [Detailed documentation](#documentation)

## Features

- Login-gated demo CRM that embeds the chatbot using server-generated session context.
- Per-account AI engine, model, and API-key configuration.
- OpenAI, Azure OpenAI, Anthropic, Gemini, Groq, and offline Mock engines.
- Natural-language-to-SQL over customer-specific SQLite databases.
- SELECT-only SQL validation, table allowlists, and configurable row limits.
- Per-tenant and per-user conversation isolation, history, resume, and deletion.
- PDF upload/context retrieval and PDF/Word conversation exports.
- Responsive floating chat widget that can also be embedded in another host application.
- Automated backend/frontend tests and GitHub Actions CI.

## Screenshots

The primary interfaces are:

1. `/crm/login` — the demo CRM sign-in page.
2. `/crm/dashboard` — scoped CRM data plus the floating chatbot launcher.
3. `/crm/settings` — per-account AI provider/model/key settings.
4. The QueryMate popup — conversation history, suggestions, attachments, chat, and export.

For public GitHub screenshots, place sanitized images in `docs/images/` and
reference them with repository-relative Markdown such as:

```markdown
![QueryMate CRM dashboard](docs/images/crm-dashboard.png)
![QueryMate chatbot](docs/images/chatbot.png)
```

Never publish screenshots containing API keys, session tokens, real customer
data, browser developer tools with request headers, or private URLs. The demo
credentials and generated sample data in this repository are safe for local
demonstrations, but real credentials are not.

## Architecture

```mermaid
flowchart LR
    User[CRM user] --> Host[Host platform / Demo CRM]
    Host -->|trusted runtime config| Widget[React chat widget]
    Widget -->|REST + scoped headers| API[FastAPI API]
    API --> Guard[Access control + SQL safety]
    Guard --> CustomerDB[(Customer SQLite DB)]
    API --> ControlDB[(Control SQLite DB)]
    API --> LLM[OpenAI / Azure / Anthropic / Gemini / Groq / Mock]
    API --> Files[PDF context + PDF/Word exports]
```

Each chat turn follows this flow:

1. The host supplies customer, user, session, provider, model, key, and allowed tables.
2. Middleware validates the runtime context and optional HMAC signature.
3. LangChain generates SQL using only the allowed schema.
4. `sqlglot` verifies one read-only SELECT and enforces scope/row limits.
5. SQLite executes the validated query.
6. The selected AI provider synthesizes an answer from query results, PDF context, and history.
7. Messages and operational metadata are stored in the control database.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md),
[docs/DATABASE.md](docs/DATABASE.md), and [docs/SECURITY.md](docs/SECURITY.md)
for the detailed diagrams, schemas, and trust-boundary design.

## Tech stack

| Module            | Technology                                  |
|--------------------|----------------------------------------------|
| Backend            | Python 3.11, FastAPI                          |
| AI / RAG layer     | LangChain (OpenAI / Azure OpenAI / Anthropic / Google Gemini / Groq) |
| Frontend           | ReactJS (Vite), embeddable single-page widget |
| Database           | SQLite (customer DBs + central control DB)    |
| SQL safety         | sqlglot (AST validation, SELECT-only)         |
| Export             | reportlab (PDF), python-docx (Word)           |
| Deployment         | Bare Python on the client's server (Docker optional) |

## Repository layout

```
backend/     FastAPI service, business logic, tests, scripts
frontend/    Embeddable React chat widget
docs/        Architecture, API, database, security, deployment docs
docker-compose.yml   optional local/staging convenience stack
.github/workflows/ci.yml   backend + frontend CI
```

## Prerequisites

- **Python 3.11 or 3.12** -- not 3.13+/3.14. The backend's dependencies
  (`pydantic-core`, built via PyO3) don't yet have prebuilt wheels for
  newer Python releases on most platforms, so a 3.14 (or 3.13) virtualenv
  will fail to install with a Rust/PyO3 compile error. If your system's
  default `python3` is too new, install an older one alongside it, e.g. on
  macOS: `brew install python@3.12`, then use `python3.12` in the commands
  below instead of `python3`.
- **Node.js 18+** and npm (for the frontend widget build).
- **git**, and a free [GitHub](https://github.com) account if you want to
  push this repo there (see "Push to GitHub" below).

### Dependency overview

Backend dependencies are pinned in `backend/requirements.txt`. Core packages
include FastAPI/Uvicorn, Pydantic, SQLAlchemy, LangChain, OpenAI, Groq,
`sqlglot`, `pypdf`, `python-docx`, ReportLab, HTTPX, Loguru, ItsDangerous,
Jinja2, pytest, and pytest-asyncio. Anthropic and Gemini adapters remain
optional because they add provider-specific SDK trees; their compatible pins
are documented in `backend/requirements.txt` and the provider scenarios below.

Frontend dependencies are locked by `frontend/package-lock.json`. Runtime
packages are React, ReactDOM, Axios, React Markdown, and PropTypes; development
packages include Vite, Vitest, jsdom, Testing Library, ESLint, and the React
Vite/ESLint plugins. Use `npm ci` for a reproducible clone/CI installation and
`npm install` only when intentionally updating dependencies.

## Quick start (local development)

Clone the repo, then run the backend and frontend in two separate
terminals:

```bash
# 0. Clone (skip this step if you already have the folder locally)
git clone https://github.com/YOUR_USERNAME/querymate-v12.git
cd querymate-v12

# 1. Backend setup
cd backend
python3.12 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python -m scripts.init_control_db
python -m scripts.seed_demo_data      # demo-customer: invoices + CRM data (contacts/deals/activities)
python -m scripts.seed_crm_users      # alice, bob, and carol demo logins
cd ..

# 2. Install, test, and build the embeddable frontend
cd frontend
npm ci
cp .env.example .env
npm run build                         # required by /crm/dashboard
cd ..

# 3. Start the backend (terminal 1)
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload

# 4. Optional standalone Vite dev server (terminal 2)
cd frontend
npm run dev
```

Leave both terminals running. The backend serves the API at
`http://localhost:8000`; the frontend dev server (for local testing of the
widget by itself) serves at `http://localhost:5173`.

### Open the app

For the recommended, fully integrated experience, open
**`http://localhost:8000/crm/login`** and sign in as Alice, Bob, or Carol.
The backend serves both the CRM and the built widget. The optional Vite server
at **`http://localhost:5173`** is only for standalone widget development.

Demo logins:

| User | Password | Scope |
|---|---|---|
| `alice` | `alice-demo-pw` | Full demo-customer access |
| `bob` | `bob-demo-pw` | Full access, isolated conversation identity |
| `carol` | `carol-demo-pw` | Restricted table access |

This project is an embeddable widget, not a standalone product, so opening
it with nothing configured doesn't drop you straight into the chatbot.
You'll land on a small **landing screen** with two paths:

- **Open the Demo CRM** (recommended) -- a real login-gated host page (see
  "Scenario 9" below and `docs/CRM_DEMO.md`) where you sign in as a demo
  account and each account has its own AI provider/API key settings. This is
  the realistic way to test every scenario -- with or without a real key,
  across OpenAI/Anthropic/Gemini/Groq/Azure -- end to end.
- **Configure manually for a quick test** -- one click away, this reveals
  the original **setup screen**: pick the dataset (`demo-customer`), an AI
  provider (choose **Mock** to try it with zero cost/no API key), and click
  "Start chatting". Your choice is saved to that browser's localStorage; use
  the **"Change settings"** link in the chat header to redo it later.

See "Testing the application" below for the full walkthrough of both paths,
including how to test with a real OpenAI/Anthropic/Gemini/Groq/Azure key instead
of Mock.

Full deployment instructions (bare-Python production setup, systemd unit,
per-customer DB initialization): `docs/DEPLOYMENT.md`.

## Testing the application

The widget resolves its runtime context in this order (see
`frontend/src/context/RuntimeConfigContext.jsx`):

1. `window.QueryMateEmbedConfig` -- the real integration path, set by the
   host page.
2. **URL query parameters** -- quick manual testing, used throughout this
   section.
3. **A one-time setup screen** -- if neither of the above is present (e.g.
   you just open the app with no query params), you'll land on a small form
   to enter a customer, AI provider, model, and API key. It's saved to your
   browser's localStorage only (never sent to any server except as a
   request header to this app's own backend) -- this is what makes the app
   usable by someone who isn't a developer pasting URLs together, and is
   what a public demo deployment should rely on (see `docs/DEPLOYMENT.md` --
   "Hosting a public demo"). A "Change settings" link in the chat header
   lets you redo it.

All the scenarios below use the URL-param path for repeatability, and
assume the backend is running (`uvicorn app.main:app --reload`) with
`demo-customer` seeded (`python -m scripts.seed_demo_data`), and the
frontend dev server is running (`npm run dev`, default `http://localhost:5173`).

The base URL shape is always:
```
http://localhost:5173/?customerId=demo-customer&userId=user-1&sessionToken=demo-session-token&aiEngine=<ENGINE>&aiModel=<MODEL>&apiKey=<KEY>&allowedTables=customers,invoices,invoice_line_items,products,contacts,deal_stages,deals,activities
```
Only `aiEngine`, `aiModel`, and `apiKey` change between scenarios below.

### Scenario 1: No API key / no LLM credits (mock provider)

Zero cost, fully offline. Exercises the real pipeline -- schema
introspection, dynamic SQL generation (status filters, `SUM`, `COUNT`),
execution against the real seeded data, conversation history/persistence --
with a canned final-answer step (clearly labeled `[MOCK MODE]`) standing in
for the LLM call.

```
http://localhost:5173/?customerId=demo-customer&userId=user-1&sessionToken=demo-session-token&aiEngine=mock&aiModel=mock-model&apiKey=mock-key&allowedTables=customers,invoices,invoice_line_items,products,contacts,deal_stages,deals,activities
```

Try asking: *"What are my top overdue invoices?"* (generates a `WHERE
status='overdue'` filter), *"what about the total invoice amount"*
(generates a `SUM()` aggregate), *"how many invoices do we have?"*
(generates `COUNT(*)`), *"what deals are open in the pipeline?"*, *"who are
the contacts at each customer?"*.

### Scenario 2: OpenAI

Requires no extra install (`openai` + `langchain-openai` are in
`requirements.txt` already). Get a key at `platform.openai.com/api-keys`
and make sure the account has a positive balance.

```
http://localhost:5173/?customerId=demo-customer&userId=user-1&sessionToken=demo-session-token&aiEngine=openai&aiModel=gpt-4o-mini&apiKey=YOUR_OPENAI_KEY&allowedTables=customers,invoices,invoice_line_items,products,contacts,deal_stages,deals,activities
```

`gpt-4o-mini` is a cheap, capable default. Check
`platform.openai.com/docs/models` for the current cheapest model on your
account (model names/pricing tiers change over time) -- any chat-completion
model works, just pass its id as `aiModel`.

### Scenario 3: Anthropic (Claude)

Needs one extra package, pinned to stay compatible with the rest of the
stack (see the comment in `requirements.txt`):
```bash
pip install langchain-anthropic==0.3.3
```
Restart `uvicorn` after installing (new packages aren't picked up by
`--reload`, only file edits are). Get a key at `console.anthropic.com` and
confirm the account has a positive credit balance.

```
http://localhost:5173/?customerId=demo-customer&userId=user-1&sessionToken=demo-session-token&aiEngine=anthropic&aiModel=claude-haiku-4-5-20251001&apiKey=YOUR_ANTHROPIC_KEY&allowedTables=customers,invoices,invoice_line_items,products,contacts,deal_stages,deals,activities
```

`claude-haiku-4-5-20251001` is currently Anthropic's cheapest, fastest
model -- good for iterative testing. Check `docs.claude.com` for the
current model list if this id has since been retired.

### Scenario 4: Google Gemini

Needs one extra package, pinned to stay compatible with the rest of the
stack (see the comment in `requirements.txt`):
```bash
pip install langchain-google-genai==2.0.4
```
Restart `uvicorn` after installing (new packages aren't picked up by
`--reload`, only file edits are). Get a free key at
`aistudio.google.com/apikey` -- Gemini's free tier is generous enough for
this kind of testing without a billing account.

```
http://localhost:5173/?customerId=demo-customer&userId=user-1&sessionToken=demo-session-token&aiEngine=gemini&aiModel=gemini-flash-latest&apiKey=YOUR_GEMINI_KEY&allowedTables=customers,invoices,invoice_line_items,products,contacts,deal_stages,deals,activities
```

`gemini-flash-latest` is a Google-maintained *alias* -- it always resolves
to whichever Flash-tier model is currently recommended, rather than a
dated id like `gemini-2.5-flash` that Google can (and does) retire for new
API keys with a `404 ... no longer available to new users` error. If you'd
rather pin an exact model, check `ai.google.dev/gemini-api/docs/models`
for the current stable list; any Gemini chat model id works, just pass it
as `aiModel`. (Installing `langchain-google-genai` currently prints a
harmless `FutureWarning` about the upstream `google-generativeai` SDK being
deprecated in favor of `google-genai` -- this doesn't affect behavior,
LangChain just hasn't finished migrating yet.)

### Scenario 5: Groq

Groq support is included in the normal `pip install -r requirements.txt`
through the pinned `langchain-groq==0.3.0` dependency. Get a key at
`console.groq.com/keys` -- Groq's free tier runs on very fast, low-cost
open-weight models, good for quick iterative testing.

```
http://localhost:5173/?customerId=demo-customer&userId=user-1&sessionToken=demo-session-token&aiEngine=groq&aiModel=openai/gpt-oss-20b&apiKey=YOUR_GROQ_KEY&allowedTables=customers,invoices,invoice_line_items,products,contacts,deal_stages,deals,activities
```

`openai/gpt-oss-20b` is Groq's fastest and cheapest current production
model -- good for iterative testing. Check `console.groq.com/docs/models`
for the current production model list if this id has since changed; any
Groq chat model id works, just pass it as `aiModel`.

### Scenario 6: Azure OpenAI

Azure needs two extra values that aren't part of the per-request header
contract in this implementation -- set them as backend environment
variables (in `backend/.env`) before starting `uvicorn`:
```
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/
OPENAI_API_VERSION=2024-08-01-preview
```
Then use your Azure **deployment name** (not the base model name) as
`aiModel`:
```
http://localhost:5173/?customerId=demo-customer&userId=user-1&sessionToken=demo-session-token&aiEngine=azure_openai&aiModel=YOUR_DEPLOYMENT_NAME&apiKey=YOUR_AZURE_KEY&allowedTables=customers,invoices,invoice_line_items,products,contacts,deal_stages,deals,activities
```

### Scenario 7: Data-scope restriction (security check)

Confirms the JD's "Data-Scope-Aware Response Handling" requirement: the
service must never answer using tables outside the session's allowed set.
Use any working engine above, but drop `deals`/`activities`/`contacts` from
`allowedTables`:
```
...&allowedTables=customers,invoices,invoice_line_items,products
```
Then ask *"what deals are in the pipeline?"* -- the SQL-safety layer
rejects any query touching `deals` (outside scope), so the assistant should
respond that it doesn't have access to that data rather than answering from
it. See `app/services/sql_safety.py` and `tests/test_sql_safety.py`.

### Scenario 8: Per-user isolation (two different end-users)

Confirms the JD's login model: the host platform passes a `customerId` (tenant) AND a
`userId` (the specific end-user), and this service must treat conversations
as belonging to one specific user, not to the whole tenant. Open two
browser windows (or one normal + one incognito) side by side, same
`customerId=demo-customer`, but a different `userId`:

```
Window 1: ...?customerId=demo-customer&userId=user-1&sessionToken=demo-session-token&aiEngine=mock&aiModel=mock-model&apiKey=mock-key&allowedTables=customers,invoices,invoice_line_items,products,contacts,deal_stages,deals,activities
Window 2: ...?customerId=demo-customer&userId=user-2&sessionToken=demo-session-token&aiEngine=mock&aiModel=mock-model&apiKey=mock-key&allowedTables=customers,invoices,invoice_line_items,products,contacts,deal_stages,deals,activities
```

Start a conversation in Window 1. It should never appear in Window 2's
sidebar, and copying its conversation id into Window 2's URL/API calls
should not surface it either -- Window 2 gets a `404` / a fresh new
conversation instead of Window 1's history. This is enforced in
`ConversationRepository` (scoped by `customer_id` AND `user_id`, not
`customer_id` alone) and covered by
`backend/tests/test_per_user_isolation.py`.

### Scenario 9: Demo CRM host -- real login (recommended)

Every scenario above configures the widget via URL params or the setup
screen, both editable by whoever's using the browser -- fine for quick
checks, but not what a real host platform looks like. `docs/CRM_DEMO.md`
covers a small, genuinely-authenticated "pretend host platform" built into
this backend: real username/password login, and once signed in, the
dashboard sets `window.QueryMateEmbedConfig` **server-side** from your actual
session, then mounts the widget behind a floating chat-bubble launcher in
the bottom-right corner -- click it to pop open the chat panel, the way a
standard third-party chat widget (Intercom/Drift/etc.) is normally embedded
on a real page, exactly what `frontend/src/main.jsx` expects. This is the
closest thing in this repo to the real integration path, and the best way
to prove per-user isolation and data-scope restriction against a real login
rather than by editing a `userId` in a URL.

```bash
cd frontend && npm install && npm run build   # build once, so the CRM can serve it
cd ../backend
python -m scripts.seed_demo_data
python -m scripts.seed_crm_users
uvicorn app.main:app --reload
```

Then open `http://localhost:8000/crm/login` (port 8000 -- the backend, not
the Vite dev server) and sign in as `alice` / `alice-demo-pw` (full access),
`bob` / `bob-demo-pw` (same company as Alice, separate login -- try both in
two browser windows), or `carol` / `carol-demo-pw` (restricted table scope).
Once signed in, click the round chat-bubble button in the bottom-right
corner to open the popup panel (click it again, or the X it turns into, to
close it).

Every account starts on the Mock provider, same as before -- but each
account now owns its **own** AI provider config, not a shared hardcoded
value. Click **AI settings** in the dashboard header to pick a real
provider (OpenAI/Anthropic/Gemini/Groq/Azure), enter your model and API key, and
save. The dashboard immediately starts embedding the chatbot with YOUR
account's real config, so you get an actual model response instead of the
`[MOCK MODE]` banner -- this is what makes the CRM demo an honest test of a
real API key, not just a login wrapper around the same fixed mock reply.
Full walkthrough, demo credentials table, and architecture diagram:
`docs/CRM_DEMO.md`.

### Scenario 10: Everything else in the UI

Not URL-dependent -- with any scenario above running, also check:
- **New conversation** / **conversation history** (sidebar) -- reopen an old thread and continue it (multi-turn continuity).
- **Select** -> checkbox multiple conversations -> **Delete selected** (bulk delete).
- **📎 attach a PDF** and ask a question referencing its content.
- **Export ▾** -> PDF and Word, from an open conversation.

### Scenario 11: Headless / backend-only (no browser needed)

Useful for quick sanity checks or CI-style verification -- see
`docs/API.md` for the full header contract:
```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -H "X-QueryMate-Customer-Id: demo-customer" \
  -H "X-QueryMate-Session-Token: demo-session-token" \
  -H "X-QueryMate-User-Id: user-1" \
  -H "X-QueryMate-AI-Engine: mock" \
  -H "X-QueryMate-AI-Model: mock-model" \
  -H "X-QueryMate-API-Key: mock-key" \
  -H 'X-QueryMate-Allowed-Tables: ["customers","invoices","deals","contacts"]' \
  -d '{"conversation_id": null, "message": "What deals are open?", "attachment_ids": []}'
```
Swap the last four `X-QueryMate-AI-*` headers to test a real provider the
same way, without the browser in the loop.

## Automated tests

```bash
cd backend
source .venv/bin/activate
python -m pytest -q                 # currently 53 passed; optional-provider tests may skip

cd ../frontend
npm ci
npm run lint
npm run test                        # currently 17 tests
npm run build
```

Run backend commands from `backend/`; its default development storage and
customer database template paths are intentionally relative to that directory.
CI uses Python 3.11 and Node 20 as defined in `.github/workflows/ci.yml`.

## Troubleshooting

**Mock responses stopped showing a "Database query results" block / SQL
stopped looking dynamic, even though nothing in your setup changed.**

This almost always means the request failed silently *before* it reached
the mock model -- most commonly because `backend/storage/` is left over
from an older copy of this project (re-extracted zip, renamed folder,
copied over an old checkout, etc.) and no longer matches the current code:

1. Stop `uvicorn`.
2. Delete the stale local state so everything regenerates fresh:
   ```bash
   cd backend
   rm -f storage/control.db storage/customer_dbs/demo-customer.db
   ```
3. Re-run `python -m scripts.init_control_db && python -m scripts.seed_demo_data` (and
   `python -m scripts.seed_crm_users` too if you also deleted `control.db` and use the
   demo CRM login from `docs/CRM_DEMO.md`).
4. Restart `uvicorn app.main:app --reload` and ask your question again in a
   **fresh conversation** (click "New conversation" -- old conversations in
   the sidebar keep whatever was recorded at the time, they don't re-run).
5. If it still happens, check the `uvicorn` terminal output (or
   `backend/storage/service.log`) right after asking the question --
   failures in the SQL generation/execution step are logged with the real
   Python exception now (previously this was silently swallowed; if you're
   on an older zip than this one, that's the fix that changed). Share that
   traceback if you need help diagnosing further.

Also worth a check if you've been reusing the same folder across several
downloads of this project: `frontend/.env` and `backend/.env` are only
created once (`cp .env.example .env` -- and if you used `cp -n`, an
*existing* `.env` is left untouched even if `.env.example` changed). Diff
them against the current `.env.example` files, or delete and recopy, if
you suspect stale config.

## Push to GitHub

The project deliberately excludes API keys, `.env` files, virtual
environments, dependencies, generated bundles, logs, uploads, exports, and
SQLite runtime/customer databases. Review `git status` before every public
push. If a real key has ever appeared in a screenshot, terminal transcript,
commit, or browser capture, rotate it before publishing; deleting the visible
text does not remove it from Git history.

### One-time setup (skip anything you've already done)

```bash
# Check git is installed
git --version

# Set your identity if you haven't already (once per machine)
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

### First push

Run these from the project's root folder (the one containing `backend/`,
`frontend/`, `docs/`, `README.md`):

```bash
git init                      # only if this folder isn't already a git repo
git add .
git status                    # sanity check -- confirm NONE of these appear:
                               #   .venv/  node_modules/  backend/.env  frontend/.env
                               #   frontend/dist/  __pycache__/  backend/storage/*.db
                               # (.gitignore already excludes all of these -- if one
                               # shows up anyway, stop and fix .gitignore before committing)
git commit -m "Initial public release of QueryMate"
```

Then create the actual GitHub repo and push to it -- pick **one** of these two options:

```bash
# Option A -- GitHub CLI (https://cli.github.com), simplest if you have it
gh auth login
gh repo create querymate-v12 --public --source=. --remote=origin --push
```

```bash
# Option B -- no CLI needed:
# 1. Go to https://github.com/new and create an empty PUBLIC repo named
#    "querymate-v12" (do not add a README, .gitignore, or license), then:
git remote add origin https://github.com/YOUR_USERNAME/querymate-v12.git
git branch -M main
git push -u origin main
```

Replace `YOUR_USERNAME` with your actual GitHub username. If prompted for
a password over HTTPS, GitHub no longer accepts your account password --
use a [personal access token](https://github.com/settings/tokens) instead,
or push over SSH (`git remote set-url origin git@github.com:YOUR_USERNAME/querymate-v12.git`)
if you have an SSH key set up.

### Anyone else cloning it afterward

```bash
git clone https://github.com/YOUR_USERNAME/querymate-v12.git
cd querymate-v12
```
Then follow "Quick start (local development)" above -- `.venv/`,
`node_modules/`, and `.env` files are never in the repo, so each clone
needs its own `pip install` / `npm install` / `cp .env.example .env` per
the prerequisites and quick-start steps.

### Pushing later changes

```bash
git add .
git status                    # same sanity check as above
git commit -m "Describe what changed"
git push
```

`.gitignore` already excludes `.venv/`, `node_modules/`, `.env`, `dist/`,
`__pycache__/`, and the SQLite files under `backend/storage/` -- double
check `git status` before every commit so no local secrets or generated DBs
get pushed. See `docs/DEPLOYMENT.md` -- "Hosting a public demo" for turning
the pushed repo into a live URL on Railway/Render + Vercel afterward.

## Documentation

- `docs/ARCHITECTURE.md` -- requirements analysis, assumptions, high/low-level architecture, sequence diagrams, folder structure
- `docs/API.md` -- endpoint reference, required headers, error shape
- `docs/DATABASE.md` -- ER diagrams for the control DB and customer DB template
- `docs/SECURITY.md` -- trust boundary, SQL safety, IP control, OWASP mapping
- `docs/DEPLOYMENT.md` -- bare-Python deployment, systemd, Docker (optional), go-live checklist, and hosting a public demo (Railway/Render + Vercel, persistent storage, GitHub push)
- `docs/CRM_DEMO.md` -- the demo CRM host: real username/password login that embeds the chatbot via the real `window.QueryMateEmbedConfig` integration path, demo accounts, and what to test
- `docs/JD_COMPLIANCE.md` -- section-by-section checklist mapping the original JD (`AI Chatbot.pdf`) to what's implemented, file by file

## Delivery phases

The scope in the JD was implemented as a single cohesive service, but if
staged for incremental delivery/review it breaks down as:

**Phase 1 -- Trust boundary & conversation core**
Runtime-context middleware, HMAC signing, control DB, conversation
CRUD/history/delete/bulk-delete endpoints, embeddable widget shell +
sidebar.

**Phase 2 -- Schema-aware querying**
Customer DB connection manager, schema introspection, LangChain SQL
generation, `sql_safety` validation layer, query execution, demo customer
DB + seed data.

**Phase 3 -- RAG response & PDF context**
Final-answer synthesis combining query results + conversation history + PDF
context; PDF upload/extraction endpoint.

**Phase 4 -- Access control & export**
IP allow/block logic, access logging, auto-block on repeated failures;
PDF/Word conversation export.

**Phase 5 -- Hardening & delivery**
Test suite, CI workflow, Docker (optional), deployment docs, security
review pass.

All five phases are implemented in this repository.
