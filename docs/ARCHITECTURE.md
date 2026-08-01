# Architecture

## 1. Analysis summary

**Functional requirements** (from the JD): embedded chat UI trusted by an
already-authenticated host-platform session; natural-language querying over
customer-specific SQLite databases restricted to an allowed table/view
scope; multi-turn conversation continuity; conversation history, resume,
delete, bulk delete; PDF upload used as additional context; exportable
output (PDF/Word); central (non-business) storage for conversations, access
logs, and IP allow/block state.

**Non-functional requirements**: lightweight/self-hosted, low operational
overhead, no heavy deployment stack (no mandatory Docker/Node runtime on the
server), practical token/cost usage on large datasets, responsive UI across
desktop/tablet/mobile.

**Business goals**: let the host platform offer an AI reporting layer without owning
LLM integration complexity, while keeping data-access boundaries controlled
entirely by the host platform (not duplicated inside the AI layer).

**Technical requirements**: Python/FastAPI backend, ReactJS frontend,
LangChain/LlamaIndex for the AI/RAG layer, SQLite for both customer data and
lightweight control storage, deployable directly on the client's server.

**Critical assumptions made** (JD leaves these to implementation):

1. **Trust boundary mechanism.** The JD says the AI service should "accept
   the trusted runtime context passed from the host platform" but doesn't specify how
   the AI service verifies a request truly came from the host platform (vs. any client
   able to reach the service). We assume an HMAC-SHA256 request signature
   over the raw body, computed with a pre-shared secret configured at
   deployment (`QUERYMATE_SHARED_SECRET`), sent as `X-QueryMate-Signature`. This
   can be swapped for mTLS if the client prefers.
2. **SQL write protection.** Since the host platform owns data updates, the AI service
   is read-only. We enforce this in code (`sql_safety.py`): only single
   `SELECT` statements are accepted, table references are checked against
   the allowed scope, and a row cap is injected.
3. **Conversation/attachment/log storage location.** The JD says the central
   control DB is for "operational records" -- we store conversations,
   messages, and PDF attachment metadata there (not in customer DBs), since
   they are host-session artifacts, not customer business data.
4. **AI provider abstraction.** The JD says the host platform selects engine/model at
   runtime; we implement a small provider factory currently supporting
   OpenAI, Azure OpenAI, Anthropic, Google Gemini, and Groq behind a common
   LangChain interface -- easy to extend to whatever the client's final
   supported list is.
5. **PDF relevance retrieval.** Given the "lightweight" requirement, we use
   simple keyword-overlap chunk scoring rather than standing up a vector
   database. This is swappable for embeddings-based retrieval later without
   changing the service's public interface.

## 2. High-level architecture

```mermaid
flowchart LR
    subgraph HostPlatform["Host Platform (owns auth, keys, data updates)"]
        HostUI["Existing Host Web App"]
        HostSvc["Host Backend Services"]
    end

    subgraph AIService["QueryMate (this project)"]
        Widget["Embedded Chat Widget (React)"]
        API["FastAPI Backend"]
        RAG["AI Query & RAG Layer (LangChain)"]
        Control[("Central Control DB\n(SQLite)")]
        CustomerDBs[("Customer Databases\n(SQLite, one per customer)")]
    end

    LLM["AI Provider\n(OpenAI / Azure OpenAI / Anthropic / Gemini / Groq)"]

    HostUI -- "embeds" --> Widget
    Widget -- "REST + trusted headers" --> API
    HostSvc -- "runtime context headers\n(customer id, token, engine,\nmodel, api key, allowed tables)" --> API
    API --> RAG
    RAG -- "schema-scoped SQL" --> CustomerDBs
    RAG -- "prompts (schema + results only,\nnever raw dumps)" --> LLM
    API --> Control
    HostSvc -- "writes/updates business data" --> CustomerDBs
```

## 3. Low-level architecture (backend)

```mermaid
flowchart TB
    Req["Incoming HTTP Request"] --> MW["RuntimeContextMiddleware\n(parses + validates headers,\nverifies HMAC signature)"]
    MW --> EP["API Endpoint\n(chat / conversations / attachments / export)"]
    EP --> ACS["AccessControlService\n(IP allow/block, logging)"]
    EP --> Orchestrator["ConversationOrchestrationService"]
    Orchestrator --> SchemaSvc["SchemaIntrospectionService"]
    Orchestrator --> SqlGen["SqlGenerationService\n(LangChain -> SQL)"]
    SqlGen --> SqlSafety["sql_safety.validate_and_cap_select\n(SELECT-only, table allowlist, LIMIT)"]
    SqlSafety --> QueryExec["QueryExecutionService"]
    QueryExec --> CustDB[("customer_dbs/<id>.db")]
    Orchestrator --> PdfSvc["PdfService\n(extract + relevance context)"]
    Orchestrator --> RagSvc["RagResponseService\n(final answer synthesis)"]
    RagSvc --> LLMProvider["llm_provider_factory\n(OpenAI/Azure/Anthropic/Gemini/Groq)"]
    Orchestrator --> Repos["ConversationRepository /\nMessageRepository /\nAttachmentRepository"]
    Repos --> ControlDB[("control.db")]
```

## 4. Sequence diagram: a chat turn

```mermaid
sequenceDiagram
    participant U as End User (Host UI)
    participant W as Chat Widget
    participant M as Host Backend
    participant API as AI Service (FastAPI)
    participant DB as Customer SQLite DB
    participant LLM as AI Provider

    U->>W: Opens embedded chat, types question
    M->>API: (already supplied) runtime context headers
    W->>API: POST /api/v1/chat {message, conversation_id}
    API->>API: RuntimeContextMiddleware validates headers + signature
    API->>API: AccessControlService checks IP allow/block
    API->>DB: Introspect allowed tables/views (schema only)
    API->>LLM: Generate SQL (schema + question + history)
    LLM-->>API: Candidate SQL
    API->>API: validate_and_cap_select() -- SELECT-only, scope-checked
    API->>DB: Execute validated SQL
    DB-->>API: Result rows (capped)
    API->>LLM: Generate final answer (results + PDF ctx + history)
    LLM-->>API: Natural-language answer
    API->>API: Persist user + assistant messages (control DB)
    API-->>W: ChatResponse {answer, sql_used, row_count}
    W-->>U: Renders answer in chat
```

## 5. Folder structure

```
querymate/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/     # HTTP routes (chat, conversations, attachments, export, health)
│   │   ├── core/                 # config, logging, security, exceptions
│   │   ├── db/                   # control DB + customer DB connection managers
│   │   ├── middleware/           # runtime-context trust-boundary middleware
│   │   ├── models/                # SQLAlchemy models (control DB only)
│   │   ├── repositories/         # Repository pattern over control DB models
│   │   ├── schemas/               # Pydantic request/response contracts
│   │   ├── services/              # business logic (schema introspection, SQL gen/safety,
│   │   │                          #   query execution, RAG answer, PDF, export, access control)
│   │   └── main.py
│   ├── scripts/                   # init_control_db.py, seed_demo_data.py, SQL template
│   ├── tests/                     # pytest unit + integration tests
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/ChatWidget/ # Sidebar, MessageList, MessageBubble, MessageInput, ExportMenu, EmptyState
│   │   ├── context/                # RuntimeConfigContext (reads embed config)
│   │   ├── hooks/                  # useConversations, useChat, useApiServices
│   │   ├── services/                # apiClient, chatService, conversationService
│   │   └── styles/
│   ├── package.json
│   └── Dockerfile
├── docs/                            # this file + API/DATABASE/SECURITY/DEPLOYMENT docs
├── docker-compose.yml
└── .github/workflows/ci.yml
```
