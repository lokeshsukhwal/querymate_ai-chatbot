# Security

Maps directly to JD section 2.6 ("Security Measures Included in Scope").

## Trusted embedded access model
This service has no end-user login of its own. It is designed to be
reachable only from the host backend / the embedded widget running inside
an authenticated host-platform session -- never exposed as a standalone
public-facing app. Deploy it behind the same network boundary as the host platform
(private network / reverse proxy) and do not expose it directly to the
public internet.

## Header-based runtime control + request signing
`RuntimeContextMiddleware` (`app/middleware/runtime_context.py`) requires the
full set of runtime headers on every non-exempt request and rejects
incomplete requests with `400`. When `ENFORCE_REQUEST_SIGNATURE=true`, it
additionally verifies an HMAC-SHA256 signature over the raw request body
(`X-QueryMate-Signature`), computed with a secret shared out-of-band
(`QUERYMATE_SHARED_SECRET`). This stops a third party who merely knows the
header names from forging requests. **Set `ENFORCE_REQUEST_SIGNATURE=true`
and rotate `QUERYMATE_SHARED_SECRET` per environment in production.** For
higher assurance, put mTLS in front of this service instead of / in addition
to HMAC.

## Restricted table/view access
`sql_safety.validate_and_cap_select()` independently re-validates every
generated SQL statement regardless of what the LLM produced: SELECT-only,
every referenced table must be in the session's allowed set, and a row
LIMIT is enforced. This is defense-in-depth on top of prompting the model
to respect scope -- model output is never trusted directly.

## No permanent storage of runtime API keys
`RuntimeContext.api_key` is only ever held in request-scoped memory to
construct a LangChain chat model instance for that call; it is never
written to the control DB, customer DB, or logs. Verify this holds if you
extend logging -- do not log full request headers verbatim.

## Lightweight access logging
`AccessControlService.log()` records timestamp, IP, customer/user id, path,
method, status, and outcome to `access_logs` in the control DB for
host-side monitoring / audit -- intentionally with no bundled admin UI.

## IP allow/block support
`AccessControlService.enforce_ip_policy()`:
- If a customer has no `ip_allowlist` entries, all IPs are allowed (the
  on-prem default called out in the JD).
- If entries exist, only listed IPs/CIDRs pass.
- Repeated policy failures from an IP within `FAILED_ATTEMPT_WINDOW_MINUTES`
  auto-block it once `MAX_FAILED_ATTEMPTS_BEFORE_BLOCK` is reached
  (`ip_blocklist`), checked before every subsequent request.

## OWASP-aligned practices applied
- **Injection**: SQL is never string-interpolated from user input directly;
  it is LLM-generated then AST-validated (via `sqlglot`) before execution.
- **Broken access control**: every conversation repository query is scoped
  by BOTH `customer_id` (tenant) AND `user_id` (the individual
  end-user) -- not customer_id alone, so two end-users under the same
  customer cannot read, continue, delete, bulk-delete, or export each
  other's conversations. Cross-tenant/cross-user access returns `404`, not
  `403` (avoids confirming existence). See
  `backend/tests/test_per_user_isolation.py`.
- **Security misconfiguration**: CORS origins, signature enforcement, and
  storage paths are all externalized to environment variables, none
  hard-coded.
- **Vulnerable & outdated components**: dependencies pinned in
  `requirements.txt` / `package.json`; CI installs from pinned versions.
- **Insufficient logging**: see Access Logging above.
- **Server-side request forgery / file handling**: PDF uploads are
  size-capped (15MB), content-type checked, and written under a per-customer
  directory with a randomized filename (no path traversal from user input).
