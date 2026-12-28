# Comprehensive Technical Audit Checklist

This checklist is a menu, not a claim that every item applies. Select checks based on the actual application. Mark each `PASS`, `FAIL`, `NOT TESTED`, `BLOCKED`, or `N/A` and preserve evidence.

Contents: A Responsive · B Routes · C Forms · D Authentication · E Authorization · F API · G Runtime · H Database · I Business workflows · J Resilience · K Code quality · L Browsers · M Privacy · N Deployment · O Email and notifications · P Real-time, jobs, and caching · Q AI features · R Localization, content, and PWA

Work through the domains by risk, not alphabetically: E, D, H, and I usually hold the most harmful defects.

## A. Responsive behavior and cross-device functionality (not visual aesthetics)

- Route loads at narrow, medium, and wide viewport sizes.
- No unintended horizontal page overflow or clipped critical controls.
- Navigation remains operable at supported widths.
- Forms, dialogs, tables, menus, and interactive controls remain usable on touch devices.
- Text/content does not become inaccessible due to overflow, fixed heights, or hidden containers.
- Orientation changes do not break essential flows.
- Touch targets and keyboard targets are operable; do not grade visual style.
- Browser zoom and text enlargement do not hide critical content.
- Sticky/fixed elements do not block form controls or navigation.
- Responsive images/media retain functional controls and do not cause layout overflow.
- Content reflows at a 320 CSS px width without two-way scrolling, except for data tables, maps, and similar.
- The on-screen keyboard does not cover the focused field or submit button; full-height layouts tolerate mobile browser bars.
- Hover-only actions have a touch and keyboard alternative.
- Check at least one small mobile viewport, tablet-like viewport, and desktop viewport where tooling allows. State exact viewport/device and browser.

## B. Routes, navigation, and application states

- Every documented route resolves to the intended page or deliberate redirect.
- Unknown routes return an intentional not-found state, not a blank page or misleading success.
- Direct navigation to nested routes works after refresh.
- Back/forward navigation behaves correctly.
- Query parameters, fragments, and pagination state are preserved where expected.
- Protected pages redirect or deny access appropriately.
- Empty, loading, success, error, and offline states are handled.
- No dead internal links, loops, or redirects to unsafe destinations.
- External links use appropriate safe navigation behavior.
- Deep links and shared URLs resolve correctly.
- After login, the user returns to the intended page, and the return URL cannot point to another site.
- After logout, the back button does not reveal protected content.

## C. Forms and user input

- Required fields, types, boundaries, formats, and cross-field constraints are validated.
- Validation exists on the server, not only in the browser.
- Invalid values produce actionable, non-sensitive error messages.
- Output is safely encoded; rich text is sanitized using a deliberate allowlist.
- Long strings, Unicode, emoji, whitespace, and boundary values are handled.
- Duplicate submission and double-clicks do not create duplicate operations.
- Idempotency is used for high-impact operations where appropriate.
- Failed requests preserve safe user input where expected.
- Inputs have appropriate autocomplete, input mode, and name semantics.
- File upload validates type, size, content, and authorization server-side.
- Uploads are stored outside executable paths or behind controlled access.
- Downloads enforce authorization and safe content disposition.
- Forms that reach a person (contact, quote, application) are delivered to a monitored destination; success is not shown when delivery fails.
- Leaving a long form with unsaved work does not lose it silently.
- Spreadsheet exports neutralize cells that start with `=`, `+`, `-`, or `@`.

## D. Authentication, sessions, and identity

- Signup, verification, login, logout, password reset/change, and account recovery work end-to-end.
- Passwords are never stored or logged in plaintext; use a modern password hashing function with appropriate parameters.
- Session identifiers are unpredictable and rotated on authentication/privilege changes.
- Cookie flags are appropriate: Secure, HttpOnly, and SameSite.
- Session expiration, renewal, invalidation, and logout are enforced server-side.
- Password reset tokens are random, single-use, short-lived, and stored safely.
- Account enumeration is considered in login/reset responses.
- Rate limiting and abuse controls protect sensitive auth endpoints.
- MFA is correctly enforced if supported.
- OAuth/OIDC callback validation, state, nonce, redirect URI, and token handling are correct if applicable.
- Changing email or password requires recent authentication and notifies the old address; a password change ends other sessions.
- Accounts from social login and password signup with the same email cannot be merged without verification.
- Password rules allow long passwords and password managers.
- Authentication failures do not disclose stack traces or sensitive details.

## E. Authorization and roles

- Server-side authorization is enforced on every protected action and resource.
- Object-level authorization prevents IDOR/BOLA across accounts and tenants.
- Admin and moderator privileges are checked on the server, not merely hidden in the UI.
- Role changes and privilege elevation are restricted and audited.
- Multi-tenant boundaries are enforced in queries and background jobs.
- API methods enforce authorization consistently across GET/POST/PUT/PATCH/DELETE.
- Denied actions do not partially mutate data.
- When a check fails or errors, access is denied, not granted. Conditions are not inverted.
- Users cannot set privileged fields (role, price, owner, status) by adding them to a request.
- Related records, exports, search results, file URLs, and notifications follow the same access rules as the main record.
- Removed members and downgraded roles lose access promptly, including in existing sessions.

## F. API and integrations

- Request schemas and types are validated server-side.
- Responses have consistent status codes and error shapes.
- Authentication, authorization, CORS, and rate limits are correct.
- Pagination and filtering are bounded to prevent excessive resource use.
- Sensitive fields are excluded from responses by default.
- API versioning and backward compatibility are understood.
- Timeouts, retries, circuit breakers, and idempotency are appropriate for external calls.
- Webhook signatures, timestamps, replay protection, and event idempotency are verified.
- Third-party failures degrade gracefully.
- URLs supplied by users and fetched by the server are restricted (SSRF): no internal addresses, checked after redirects.
- GraphQL: depth, complexity, and introspection are controlled, and authorization runs per field or object.
- Webhooks compute the signature on the raw body and tolerate out-of-order events.
- Secrets are accessed through environment/secret management, never committed.
- Error responses and logs do not reveal tokens, SQL, internal paths, or personal data.

## G. Backend and application runtime

- Startup, shutdown, health/readiness checks, and graceful failure behavior work.
- Configuration differs safely between development, test, and production.
- Debug/development features are disabled in production.
- Background tasks have retry, deduplication, timeout, and dead-letter strategies as appropriate.
- Long-running work does not block request handling unnecessarily.
- File and network operations have safe timeouts and size limits.
- Logging is structured, useful, and redacts secrets/personal data.
- Error tracking captures useful context without sensitive payloads.
- Resource cleanup prevents connection leaks and memory leaks.
- Unhandled exceptions do not expose internal implementation details.

## H. Database and data integrity

- Schema constraints enforce important invariants.
- Foreign keys, uniqueness, nullability, and indexes are appropriate.
- Queries are parameterized or safely handled by a trusted ORM.
- Transactions protect multi-step state changes.
- Concurrency/race conditions are considered for inventory, balances, permissions, and unique actions.
- Pagination avoids unbounded result sets.
- N+1 queries and expensive scans are identified.
- Migrations are repeatable, reviewed, and have a rollback/recovery plan.
- Backups are configured; restore has been tested, not merely assumed.
- Deletion, retention, export, and anonymization behave according to requirements.
- Money uses decimal or integer minor units, never floating point; currency is stored.
- Timestamps have a clear time zone convention.
- Schema changes stay compatible with the version still running during a deploy.
- Production data is not copied into test fixtures without approved safeguards.

## I. Business-critical workflows

For each applicable workflow, test a successful path, rejected path, expired session, duplicate submission, dependency failure, and authorization boundary.

- Commerce: product availability, cart totals, tax/shipping calculation, checkout, payment authorization/capture, webhook handling, refunds, cancellations, inventory reconciliation, order state transitions.
- Subscription: plan changes, proration, renewal, cancellation, failed payment, entitlement updates.
- User-generated content: create/edit/delete, ownership, moderation, reporting, abuse controls.
- Messaging: sender/recipient authorization, privacy, delivery failure, retries, duplicate events.
- Booking/reservation: availability race conditions, hold expiry, cancellation, duplicate booking prevention.
- Admin: privileged actions, audit logs, least privilege, confirmation of destructive actions.

For commerce, also check that the server recomputes price, discount, and quantity instead of trusting the client; that negative or zero quantities and stacked coupons are rejected; and that an order is marked paid only by a verified provider response, not by the browser reaching a success page.

Never run real payments, refunds, email blasts, destructive admin actions, or live data mutations during an audit unless explicitly authorized and safely sandboxed.

## J. Error handling and resilience

- Network loss and API timeout states are understandable and recoverable.
- Dependency failure does not corrupt partial transactions.
- Empty responses and malformed upstream data are handled.
- Retry logic is bounded and avoids retry storms.
- Repeated requests do not duplicate non-idempotent operations.
- Rate-limit responses are handled by clients.
- Error boundaries or equivalent prevent one page failure from crashing the whole app.
- Error messages are useful but do not disclose internals.
- Recovery and retry paths are tested.

## K. Code quality and maintainability

- Build succeeds using the project's declared toolchain.
- Lint, formatter checks, and static type checks are run when available.
- No unresolved compile/runtime errors are ignored.
- Dead code, duplicated logic, and abandoned feature flags are identified where material.
- Dependency versions and lockfiles are consistent.
- Known vulnerable dependencies are evaluated; do not blindly upgrade major versions.
- Secrets and sensitive files are excluded from version control.
- Tests cover critical business logic and negative authorization cases.
- Configuration and architecture are documented sufficiently for maintenance.
- CI executes the expected quality gates.
- CI installs from the lockfile, limits dependency install scripts, and gives its tokens the least access.
- Quality gates are not silently disabled (skipped tests, blanket ignores, suppressed type errors).
- Licenses of dependencies, fonts, and images permit the intended use; flag doubts for review.
- A README lets a new developer run the project.

## L. Browser compatibility

- Critical user flows are tested in supported browsers.
- Browser console errors and failed network requests are inspected.
- Storage, cookies, redirects, downloads, and file inputs behave as expected.
- Feature detection/fallbacks are used where required.
- Do not claim physical device testing based only on emulation.

## M. Legal, privacy, and consent implementation

Use [privacy-and-turkey.md](privacy-and-turkey.md) for test steps and for projects serving Turkey.

- Privacy notice and terms exist where required by the product and jurisdiction.
- Data collection has a stated purpose and is limited to what is needed.
- Consent is obtained where required before optional tracking/cookies.
- Reject/withdraw choices work as well as accept choices where required.
- Data access, correction, export, deletion, and retention workflows are considered where applicable.
- Third-party analytics and processors are documented appropriately.
- Cookie behavior matches the actual consent choice.
- Legal conclusions are not inferred from technical checks; flag for qualified legal review when needed.

## N. Deployment and operations

- Production build and startup commands are known and reproducible.
- Environment variables are documented by name and purpose, without exposing values.
- HTTPS, DNS, redirects, and trusted proxy settings are correct.
- Secrets are supplied by a managed secret store or secure environment configuration.
- Database migrations and rollback plan are prepared.
- Health checks and monitoring are configured.
- Error alerts and log retention are appropriate.
- Backups and restore procedures are verified.
- Static assets/CDN/cache invalidation behave correctly.
- Deployment is repeatable and rollback is possible.
- Domain and TLS certificate renewal have an owner and are not about to expire.
- Uptime monitoring exists for the critical journey, not only the home page.
- Usage-billed services have limits or alerts.
- The accounts for domain, hosting, and payment belong to the business, not to one individual or a former contractor.
- Debug endpoints, sample accounts, test credentials, and fixtures are not exposed in production.
- No deployment or infrastructure changes occur without explicit authorization.

## O. Email and notifications

- Transactional messages are sent, arrive, and contain correct links for the environment.
- The sending domain has SPF, DKIM, and DMARC; bounces and complaints are handled.
- User content cannot inject headers, extra recipients, or unescaped HTML.
- Failures are retried without sending duplicates, and do not roll back or block the main action.
- Marketing messages have consent and a working unsubscribe.
- Test and staging environments cannot message real customers.

## P. Real-time, scheduled jobs, and caching

- WebSocket and event-stream connections authenticate, authorize each channel, and recheck after session expiry.
- Clients reconnect with backoff and recover missed messages.
- Scheduled jobs do not overlap, are safe to rerun, use the intended time zone, and alert on failure. Public cron endpoints require a secret.
- Personalized responses are not stored in a shared or CDN cache.
- Cache keys include everything that changes the response (user, tenant, language), and data changes invalidate them.

## Q. AI features (only if the product calls a language or image model)

- API keys stay on the server, and the endpoint has authentication, per-user limits, and a spending cap.
- Hidden context (system prompt, retrieved text, other users' data) holds nothing that would do harm if shown, because it can be extracted.
- User text, retrieved documents, and web content are treated as untrusted; a prompt is not an access control.
- Tools and data available to the model are limited to what the current user may do. High-impact actions need confirmation.
- Model output is escaped before rendering, and validated before being used in queries, code, or commands.
- Timeouts, refusals, malformed output, and provider outages have a usable state.
- Personal data sent to the provider is minimized and disclosed. Users can tell that content is AI-generated where it matters.

## R. Localization, content readiness, and PWA

- `lang` is correct per page; switching language keeps the user's place; missing translations have a fallback.
- Dates, numbers, currency, plurals, sorting, and casing follow the locale. See the Turkish section in [privacy-and-turkey.md](privacy-and-turkey.md).
- Long translations do not clip controls.
- No placeholder text, demo data, test products, `localhost` links, or outdated contact details remain.
- PWA, if present: a new release reaches returning users, the service worker does not cache private or stale responses, and offline behavior is intentional.
