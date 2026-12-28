# Stack-Specific Checks

Read only the sections for the detected stack. Framework defaults change between versions: check the installed version and its official documentation before reporting a default as a defect.

Contents: 1 Next.js · 2 React/Vue/Svelte SPA · 3 Node APIs · 4 Supabase · 5 Firebase · 6 Python · 7 PHP/Laravel · 8 WordPress · 9 Hosted builders (Wix, Shopify, etc.) · 10 Static HTML · 11 Hosting · 12 AI-built apps

## 1. Next.js

- Server Actions and route handlers are public endpoints. Each one must check authentication, ownership, and input itself; protection of the page that renders the form is not enough.
- Middleware (`middleware`, or `proxy` in newer versions) is not the only authorization layer. Confirm checks near the data, and check the installed version for known middleware-bypass advisories.
- Server Components do not pass whole database records to Client Components; every prop is visible in the page payload.
- Server-only modules are guarded, for example with `server-only`.
- `NEXT_PUBLIC_` variables contain nothing secret.
- Caching does not share user-specific data between users. Check static rendering, `fetch` caching, and revalidation for pages that depend on a session.
- `notFound()` gives a real 404, and `error`, `loading`, and `not-found` files exist for key segments.
- Image `remotePatterns` are not a wildcard for all hosts.
- Build settings do not hide errors (`ignoreBuildErrors`, `ignoreDuringBuilds`).
- No hydration mismatch warnings on key pages.
- **Installed version against advisories.** React Server Components had a critical remote-code-execution flaw in December 2025, and Next.js has published many security releases since, including middleware and proxy authorization bypasses. Read the exact version from the lockfile, then compare it with https://github.com/vercel/next.js/security/advisories. On 28 December 2026 the newest High advisories were fixed in 16.5.2 and 15.5.31, so treat older versions as a prompt to check, not as a finding by themselves.
- Self-hosted: image optimization limits, and `distDir` not inside a public folder.

## 2. React, Vue, or Svelte single-page apps

- Client-side guards are only for display. Test the API directly.
- `dangerouslySetInnerHTML`, `v-html`, or `{@html}` receives only sanitized content. `href` values from users cannot use `javascript:`.
- `VITE_`, `REACT_APP_`, and `PUBLIC_` variables contain nothing secret; they are readable in the bundle.
- Tokens in `localStorage` are readable by any injected script. Weigh this against the XSS exposure.
- The host rewrites deep links to the app, and unknown URLs do not index as soft 404s.
- Search-relevant content is present without running JavaScript, or this is accepted knowingly.
- Effects clean up listeners, timers, and subscriptions. Late responses do not overwrite newer ones.

## 3. Node APIs (Express, Fastify, Nest, Hono)

- **Ownership.** A record looked up by an ID from the request (`findByPk(req.params.id)`, `WHERE id = ?`) is also filtered by the session's user or tenant. A login check alone does not do this, and it is the most common serious defect here.
- Where the check sits: read the file that mounts the router. `app.use("/orders", requireLogin, orders)` protects every route in that router.
- Async errors reach the error handler. Express 5 passes a rejected promise on by itself; Express 4 does not, so the request hangs, and an unhandled rejection stops a current Node process by default.
- Checks fail closed. A webhook or token check that returns `true` when its secret is unset accepts everyone.
- Templates escape output. Read every raw output tag: `<%- %>` in EJS, `{{{ }}}` in Handlebars, `!=` in Pug, `| safe` in Nunjucks.
- Sessions use a persistent store in production; the default memory store of `express-session` is not meant for it.
- Numbers from the client are checked for type, sign, and range before any price is computed.
- Body size limits, security headers, and rate limits are set. `trust proxy` matches the real proxy chain.
- Request bodies are not passed straight into ORM create/update (mass assignment) or a MongoDB query (operator injection).
- CORS does not reflect any origin while allowing credentials.
- JWT verification pins the algorithm and checks expiry, issuer, and audience. `decode` is not used in place of `verify`.

## 4. Supabase

- Row-level security is enabled on every table in an exposed schema. The anon or publishable key is public by design, so RLS is the actual protection. This is the most common serious defect in AI-built apps.
- Policies cover select, insert, update, and delete, compare with `auth.uid()`, and use `with check` so a user cannot assign rows to someone else. Look for `using (true)`.
- The service-role or secret key is used only on the server, after the code has checked who is calling.
- Views, `security definer` functions, and RPC do not bypass RLS. RLS does not apply to functions, so `execute` is granted only to roles that need it. Storage buckets have policies.
- Server code validates the user with the auth server or a verified token, not an unverified cookie session.
- Roles come from data the user cannot edit; `user_metadata` is user-editable.
- Migrations show intent only. When the user can, ask them to run this read-only query in the SQL editor and paste the result: `select tablename, rowsecurity from pg_tables where schemaname = 'public';`

Changes in 2026, checked in December 2026; recheck at supabase.com/changelog:

- **Grants.** New tables in `public` no longer reach the Data API by default: from 30 May 2026 for new projects and from 30 October 2026 for existing ones. Tables that already existed keep their grants. A new table without a grant returns error `42501`. The right fix is a narrow `grant` for the role that needs it (`service_role` needs its own) **plus** RLS and a policy. Report a blanket `grant all ... to anon` added to silence that error.
- **Keys.** Legacy `anon` and `service_role` JWT keys are being replaced by `sb_publishable_` and `sb_secret_` keys. Supabase's documentation puts the end of the old keys in early 2027. Report remaining legacy keys as planned work with a date, not as a vulnerability.

## 5. Firebase

- Firestore, Realtime Database, and Storage rules are not open (`if true`) and are not expired test-mode rules.
- Rules check ownership and field values, not only `request.auth != null`.
- The web config is public by design and is not a leak by itself; the rules are what matter. Admin credentials stay on the server.
- Callable and HTTP functions check authentication. App Check and budget alerts are considered.

## 6. Python (Django, Flask, FastAPI)

- Debug is off in production, `SECRET_KEY` comes from the environment, and `ALLOWED_HOSTS` is specific.
- Django: run `manage.py check --deploy`; review `mark_safe`, `|safe`, `csrf_exempt`, raw SQL, and serializers using `__all__`.
- Flask: no template rendering of user-built strings; CSRF protection exists for form posts (Flask has none by itself); session cookies are `Secure` and `SameSite`; something creates the tables; a login redirect does not lead back to a POST-only route.
- FastAPI: response models exclude private fields; dependencies enforce ownership and not only login; docs exposure is intentional.
- `pickle` or unsafe YAML loading never receives untrusted input.
- A record fetched by an ID from the route is filtered by the current user, not only behind `login_required`.
- `SECRET_KEY` has no default value in code; a known fallback lets anyone forge a session if the variable is missing.
- The `next` parameter after login accepts local paths only. Payment callbacks verify the signature and the amount.
- `| safe` never receives user text.

## 7. PHP and Laravel

- `APP_DEBUG=false`, the web root is `public/`, and `.env`, `.git`, `storage`, and debug tools are not reachable.
- Models define `$fillable` or guarded fields. Policies or gates run on every resource action.
- `{!! !!}`, `DB::raw`, `whereRaw`, and `unserialize` do not receive user input.
- Plain PHP uses prepared statements, `htmlspecialchars`, `password_hash`, CSRF tokens, and session ID regeneration at login.

## 8. WordPress

- Core, theme, and plugins are supported and updated; unused ones are removed. No pirated ("nulled") themes or plugins.
- Custom code uses nonces **and** `current_user_can`, `$wpdb->prepare`, and escaping. A nonce alone is not authorization.
- REST and `admin-ajax` `nopriv` handlers are safe for anonymous use.
- `WP_DEBUG_DISPLAY` is off, file editing is disabled, and backups and logs are not publicly downloadable.
- Administrator accounts are few, use MFA, and `xmlrpc.php` and user enumeration are considered.

## 9. Hosted builders (Wix, Shopify, Squarespace, Webflow)

The platform owns the server, TLS, and patching. Mark those checks `N/A (platform-managed)` and focus on what the owner controls.

- Custom domain, HTTPS, redirects from old URLs, titles, descriptions, and indexing settings.
- Forms arrive at a monitored inbox, have spam protection, and show success and failure.
- Contact links work: phone, email, map, and WhatsApp in international number format.
- Collection and app permissions: who can read, create, update, and delete. Wix: check Velo backend web-method permissions and collection permissions, and keep keys in Secrets Manager.
- Third-party apps and scripts: necessity, performance cost, and data access.
- The mobile version has no hidden or overlapping content. Leftover template text, demo products, and sample pages are gone.
- Staff accounts, ownership of domain and billing, and a content backup or export plan.

## 10. Static HTML/CSS/JS

- Run `static_html_check.py`, then verify each result.
- File name case matches links exactly; Windows hides this error and Linux hosts do not.
- Forms have a real endpoint. Read the submit handler: a script that shows "sent" without a request loses every message. "Call us" has a phone number next to it.
- Image files are real images, and every page can be left again through a link.
- Nothing secret is in client JavaScript, and "admin" pages are not protected only by a script.
- CDN scripts are pinned to a version, with Subresource Integrity where possible.
- A custom 404 page, favicon, and sitemap exist. Images are sized and compressed.

## 11. Hosting (Vercel, Netlify, Cloudflare, VPS)

- Preview deployments do not use production data and are not indexed or publicly sensitive.
- Environment variables are scoped to the right environment, and production has the ones it needs.
- Function time, memory, and body limits fit the workload. Database connections are pooled for serverless.
- Spending limits or alerts exist for usage-billed services.
- VPS: firewall, SSH keys, automatic security updates, a process manager, TLS renewal, and databases not open to the internet.

## 12. AI-built apps (Lovable, Bolt, v0, Replit, Cursor, and similar)

Such apps usually look finished and handle the happy path. Published scans in 2026 disagree on rates but agree on the pattern: access control is the leading problem, and database rules that let anyone read are the leading case. Check in this order:

1. **Database rules.** RLS or Firebase rules on every table, tested with two ordinary accounts and with no account.
2. **Checks only in the interface.** Hidden buttons and client-side redirects with an open API behind them. Look for inverted conditions too.
3. **Privileged keys in the browser.** Service-role, payment, or AI provider keys in the bundle or in a public-prefixed variable.
4. **Trusted client values.** Price, role, user ID, or "paid" status taken from the request.
5. **Unprotected paid endpoints.** Email, SMS, and AI calls with no login, limit, or spending cap.
6. **Things that only look real.** Mock data, a success message without a request, empty `catch` blocks, buttons with no action, a payment step in test mode, webhooks that are never verified.
7. **Duplicated logic.** Several versions of the same helper, with a check fixed in one and missing in another. Search for siblings of every defect you find.
8. **Invented or abandoned packages.** Confirm that unfamiliar dependencies are the intended ones.
9. **Missing parts.** Pages, a login flow, or build settings that the code refers to but the folder does not contain. Ask whether the copy is complete before calling the app broken.

The owner may not be a developer. Explain each defect by what a stranger could do with it, and say which fixes need a person who understands the database.
