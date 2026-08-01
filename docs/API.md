# API Reference

Base path: `/api/v1`. Interactive OpenAPI docs are auto-served at `/docs`
(Swagger UI) and `/redoc` once the service is running.

## Trust boundary: required headers

Every request except `/health`, `/`, `/docs`, `/redoc`, `/openapi.json`, and
`/crm/*` (the demo CRM host, see `docs/CRM_DEMO.md` -- a separate,
cookie-authenticated browser surface, not a host-to-service API call)
must include the following headers, set by the host backend (never by
the end user's browser directly):

| Header                        | Required | Description                                             |
|--------------------------------|----------|-----------------------------------------------------------|
| `X-QueryMate-Customer-Id`        | yes      | Tenant identifier; selects the customer SQLite DB          |
| `X-QueryMate-Session-Token`      | yes      | Opaque trusted session token (attribution/logging)         |
| `X-QueryMate-User-Id`            | yes      | End-user id (attribution/logging, not used for auth)       |
| `X-QueryMate-AI-Engine`          | yes      | `openai` \| `azure_openai` \| `anthropic` \| `gemini` \| `groq` \| `mock` |
| `X-QueryMate-AI-Model`           | yes      | Model / deployment name for the chosen engine              |
| `X-QueryMate-API-Key`            | yes      | Runtime API key; used per-request, never persisted         |
| `X-QueryMate-Allowed-Tables`     | no       | JSON array or CSV of permitted table/view names             |
| `X-QueryMate-User-Scope`         | no       | Data access scope label (default `read`)                    |
| `X-QueryMate-Request-Id`         | no       | Optional correlation id for tracing                          |
| `X-QueryMate-Signature`          | conditional | HMAC-SHA256(body, shared secret); required when `ENFORCE_REQUEST_SIGNATURE=true` |

Missing required headers -> `400 { "error": { "code": "missing_runtime_context" } }`.
Invalid/missing signature (when enforced) -> `401 { "error": { "code": "untrusted_request" } }`.

## Endpoints

### `POST /chat`
Send a message in a conversation (creates one if `conversation_id` is null).

Request:
```json
{ "conversation_id": null, "message": "What are my top overdue invoices?", "attachment_ids": [] }
```

Response `200`:
```json
{
  "conversation_id": "b7e1...",
  "message_id": "9c2a...",
  "answer": "You have 1 overdue invoice: INV-0002 for Acme Retail Group ($99.00).",
  "sql_used": "SELECT ... FROM invoices ... LIMIT 200",
  "row_count": 1,
  "used_attachments": []
}
```

### `POST /conversations`
Start a new conversation. Body: `{ "title": "optional" }`. Returns the created conversation.

### `GET /conversations`
List the current user's non-deleted conversations (most recently updated first).

### `GET /conversations/{id}`
Get a conversation with full message history.

### `DELETE /conversations/{id}`
Soft-delete a single conversation.

### `POST /conversations/bulk-delete`
Body: `{ "conversation_ids": ["...", "..."] }`. Soft-deletes all matching, customer-scoped ids.

### `POST /attachments`
`multipart/form-data` upload, field name `file` (PDF only, 15MB max). Optional
query param `conversation_id` to associate the attachment immediately.
Returns attachment metadata (id, filename, page_count).

### `GET /conversations/{id}/export?format=pdf|docx`
Streams a rendered export of the full conversation.

### `GET /health`
Liveness check, no runtime-context headers required.

## Error shape

All handled errors return:
```json
{ "error": { "code": "conversation_not_found", "message": "Conversation 'x' was not found." } }
```
