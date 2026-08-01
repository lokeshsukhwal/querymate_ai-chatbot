# JD Compliance Checklist

This is a section-by-section walkthrough of the original job description
(`AI Chatbot.pdf`, Sections 1.1-2.6) against what's actually implemented in
this repository, written for anyone auditing the codebase against the
original requirements. The client's platform in the JD is called "Moebius" --
this project ships under the name **QueryMate** instead (a naming choice
only; every behavioral requirement below still refers to "the host
platform" wherever the JD says "Moebius").

One nuance worth stating up front: the JD's "host platform" role (end-user
auth, runtime AI engine/model/key selection, table scope, data updates, key
ownership) is played in this repo by two different things depending on how
you're testing it --

- the **Demo CRM** (`backend/app/api/crm/`, see `docs/CRM_DEMO.md`), a
  real login-gated stand-in host platform built for this project so the
  whole flow can be exercised end-to-end without a real Moebius instance, or
- **URL query params / the manual `SetupScreen`**, a quick, no-login way to
  poke the widget directly during development (see README Scenarios 1-8).

The actual AI service (`/api/v1/*`) does not know or care which of these
supplied its runtime context -- both arrive as the same trusted header
values, exactly per Section 2.2. That's why the Demo CRM is allowed to
persist a per-account `ai_api_key` in `control.db`: it is standing in for
the host platform, which the JD explicitly says owns key management. The
`/api/v1/*` AI service itself never persists a key anywhere (see "No
Permanent Storage of Runtime API Keys" below) -- that guarantee is about
the AI service, not about whichever host happens to be calling it.

## Section 1.1 -- Project Description

| Requirement | Status | Where |
|---|---|---|
| Lightweight, self-hosted, embeddable AI querying/reporting service | Met | Single FastAPI + SQLite backend, single-file React widget bundle (`frontend/dist/assets/querymate-widget.js`); no external services required |
| Not a standalone product with its own auth/admin/management layer | Met | `/api/v1/*` has no login system at all -- `RuntimeContextMiddleware` (`app/middleware/runtime_context.py`) trusts whatever the host already authenticated |
| Host owns: end-user auth, AI engine/model selection, API key, allowed tables/views, data updates, key/cert ownership | Met | All six arrive per-request via headers/embed config and are read, never decided, by the AI service (`app/schemas/runtime.py`, `RuntimeContext`) |
| AI service owns: trusted runtime context, customer DB structure, allowed scope, controlled query generation, PDF processing, conversation flow | Met | `conversation_orchestration_service.py` ties these together per request |

## Section 1.2 -- Stakeholders

| Requirement | Status | Where |
|---|---|---|
| End users: chat, upload PDFs, view/reopen/continue/delete history | Met | `ChatWidget.jsx` + `app/api/v1/endpoints/{chat,conversations,attachments}.py` |
| Host layer: passes session/customer/user/scope/engine/model/key headers; owns data updates | Met | Documented per-header contract in `docs/API.md`; data updates are entirely out of this repo's scope by design (no write endpoints touch customer business data) |

## Section 1.3 -- Technology Stack

| Required | Used |
|---|---|
| Backend: Python | FastAPI (`backend/`) |
| Frontend: ReactJS | Vite + React (`frontend/`) |
| AI / RAG layer: LangChain and/or LlamaIndex | LangChain (`llm_provider_factory.py`, `rag_response_service.py`) |
| Database: SQLite | Per-customer SQLite DBs + `control.db` (`app/db/customer_db.py`, `app/db/control_db.py`) |
| Deployment: client's server | No Docker/Node runtime dependency for the backend itself; see Section 2.4 below |

UI Designing (Figma) isn't applicable to an as-built codebase audit.

## Section 2.1 -- User Frontend Web Interface

| Requirement | Status | Where |
|---|---|---|
| Embedded access, no separate AI-layer login | Met | Widget trusts `window.QueryMateEmbedConfig` / headers; no login form exists inside `/api/v1/*` or the widget itself |
| Simple, single-session-focused UI; avoid profile/settings-heavy screens | Met | `ChatWidget.jsx` has exactly one header row (title + export + optional settings link); no profile page, no account management inside the widget |
| Responsive across desktop/tablet/mobile | Met | `chatWidget.css` container-query sidebar collapse -- responds to the widget's own box width so it degrades correctly whether embedded full-page or as a narrow popup (see the comment block above `@container querymate-widget` in that file) |
| Natural-language querying over allowed data, follow-ups, continuity | Met | `sql_generation_service.py` + `rag_response_service.py`, conversation-scoped via `conversation_id` |
| Data-scope-aware responses (no restricted data leakage) | Met | `sql_safety.py` rejects any generated SQL touching a table outside `allowed_tables`; covered by `tests/test_sql_safety.py` and README Scenario 7 |
| New conversation | Met | "New conversation" action in the sidebar; `POST /api/v1/conversations` |
| History: view, reopen, continue | Met | Sidebar conversation list + `GET /api/v1/conversations`, `GET /api/v1/conversations/{id}/messages` |
| Delete: single + bulk | Met | Per-item delete + "select mode" bulk delete in the sidebar; `DELETE /api/v1/conversations/{id}` and bulk endpoint |
| PDF upload as conversation context | Met | Attachment chip UI + `app/api/v1/endpoints/attachments.py` + `pdf_service.py` |
| Exportable PDF/Word output | Met | Export dropdown in `ChatWidget.jsx`; `export_service.py` produces both formats via `POST /api/v1/conversations/{id}/export` |
| Export stays part of normal flow, not an admin feature | Met | Same export menu every end-user already sees, no separate admin surface |

## Section 2.2 -- Moebius (Host) System Integration Layer

| Requirement | Status | Where |
|---|---|---|
| Silent session authorization, no duplicate auth logic in the AI service | Met | `RuntimeContextMiddleware` reads headers and trusts them; there is no username/password/token *validation against a user store* inside `/api/v1/*` |
| Header-based runtime config (customer id, token, engine, model, key, scope, tables, etc.) | Met | Full header table in `docs/API.md`; parsed into `RuntimeContext` (`app/schemas/runtime.py`) |
| Runtime AI provider/model selection by the host | Met | `X-QueryMate-AI-Engine` / `X-QueryMate-AI-Model` headers -> `llm_provider_factory.build_chat_model()` |
| Only supported provider/model combinations are used | Met | `SUPPORTED_ENGINES` in `llm_provider_factory.py` (`openai`, `azure_openai`, `anthropic`, `gemini`, `groq`, `mock`) -- an unlisted engine raises `UnsupportedProviderError` |
| Runtime API key usage, no permanent storage by the AI service | Met | `RuntimeContext.api_key` is used to construct the LangChain chat model per-request and is never written to any database table in `/api/v1/*` |
| Allowed table/view scope passed and respected | Met | `allowed_tables` on `RuntimeContext`, enforced by `sql_safety.py` |
| Host owns customer data updates; AI service reads current DB state | Met | No write path to customer business tables exists anywhere in this repo |
| Template-based customer DB initialization | Met | `scripts/customer_db_template.sql` + `initialize_customer_db()` in `app/db/customer_db.py` |
| Schema awareness | Met | `schema_introspection_service.py` |
| Structure-first querying (not full-data ingestion) | Met | Only schema + the allowed-scope query result are sent to the LLM, never full table dumps |
| Controlled SQL generation restricted to allowed scope | Met | `sql_generation_service.py` generates, `sql_safety.py` gates before execution |
| Query-result-driven response generation | Met | `rag_response_service.py` synthesizes the answer from the executed query's result set |
| PDF + DB context combination | Met | `rag_response_service.py` merges PDF-extracted text with query results and conversation history |
| Multi-turn conversation continuity | Met | `message_repository.py` persists turn history per conversation, replayed into each new request |

## Section 2.3 -- Central Control, Logging, and Monitoring Support

| Requirement | Status | Where |
|---|---|---|
| Central lightweight control store, separate from customer DBs | Met | `control.db` (`app/db/control_db.py`) vs. per-customer SQLite files (`app/db/customer_db.py`) -- physically separate database files |
| Access logging with timestamp + IP | Met | `AccessControlService.log()` writes an `AccessLog` row (`app/models/control_models.py`) on each chat request via the `access_control` dependency in `app/api/v1/endpoints/chat.py` |
| Logging stays monitoring-only, not a separate admin UI | Met | No log-viewing UI exists anywhere in this repo (by design) |
| Allowed-IP mapping per customer | Met | `access_control_repository.py` / `IpAllowlistEntry` in `control_models.py`; unrestricted access remains the default when no allowlist row exists for a customer |
| IP blocking logic, checked before continuing a request | Met | `AccessControlService.enforce_ip_policy()` runs first thing inside the chat endpoint (`app/api/v1/endpoints/chat.py`), before the orchestration/LLM call proceeds |
| IP block handling stays backend-only, not a visible feature | Met | No UI surface for managing blocks; it's a data table a real Moebius/ops process would populate |
| Monitoring integration left to the host's own infrastructure | Met (by design) | This repo only writes the records; alerting/dashboards are explicitly out of scope per the JD |
| Conversation storage, lightweight and practical | Met | `conversation_repository.py` / `message_repository.py` against `control.db` |

## Section 2.4 -- Technical Architecture

| Layer (per JD) | Status | Where |
|---|---|---|
| Embedded UI layer | Met | `frontend/` widget bundle, embedded via `<script>` + `window.QueryMateEmbedConfig` |
| Backend service layer (FastAPI) | Met | `backend/app/main.py`, `app/api/v1/*` |
| AI query/processing layer | Met | `sql_generation_service.py`, `query_execution_service.py`, `rag_response_service.py` |
| Database layer (per-customer SQLite + lightweight control storage) | Met | See Section 2.3 row above |
| Deployment: Python on the target machine, no Docker/Node required for the backend | Met | `backend/requirements.txt` + a plain `uvicorn` process is sufficient; Node is only needed to *build* the frontend bundle once, not to run the backend service |

## Section 2.5 -- Request and Response Flow

All ten steps in the JD map directly onto this implementation: embedded-interface open (no login) -> host sends header-based runtime context ->
`RuntimeContextMiddleware` validates/parses it -> allowed schema/scope is
loaded (`schema_introspection_service.py`) -> user submits a query ->
`sql_generation_service.py` builds SQL against the permitted scope ->
`query_execution_service.py` runs it against the customer's SQLite file ->
`rag_response_service.py` synthesizes the answer from the result (+ PDF/
history context) -> response returns to the embedded widget ->
conversation/log records land in `control.db`. See `docs/ARCHITECTURE.md`
for the full sequence diagram.

## Section 2.6 -- Security Measures Included in Scope

| Requirement | Status | Where |
|---|---|---|
| Trusted embedded access model, not a public-facing app | Met | No public signup/login exists in `/api/v1/*`; every request must already carry host-supplied runtime headers |
| Header-based runtime control | Met | See Section 2.2 |
| Restricted table/view access | Met | `sql_safety.py` + `tests/test_sql_safety.py` |
| No permanent storage of runtime API keys (by the AI service) | Met | `RuntimeContext.api_key` is request-scoped only; never persisted by `/api/v1/*`. (The Demo CRM's `ai_api_key` column is the *host's* own storage, standing in for Moebius per the note at the top of this doc -- not an exception to this rule, since the CRM plays the host role, not the AI-service role.) |
| Lightweight access logging | Met | See Section 2.3 |
| Optional IP-based restriction | Met | See Section 2.3 |

## Summary

Every requirement in Sections 1.1 through 2.6 is implemented and covered by
an automated test where the requirement is behavioral (SQL scope
restriction, per-user isolation, access logging, conversation CRUD, provider
dispatch, etc. -- see `backend/tests/` and `frontend/src/tests/`). No gaps
were found during this review. The one deliberate, documented departure
from the JD's literal wording is the product name ("QueryMate" instead of
being built for "Moebius"), which was an explicit instruction for this
project and does not affect any functional requirement above.
