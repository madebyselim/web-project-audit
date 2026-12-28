# Security Review Playbook

## Principles

- Establish written authorization and scope before active testing of any non-local target.
- Prefer code review, dependency metadata, existing tests, and local/staging validation.
- Do not perform destructive exploitation, credential attacks, denial-of-service, broad crawling, or exfiltration.
- Do not use real customer data or real payment methods.
- Stop if testing could affect availability, integrity, privacy, or third parties.
- Authorization must come from the owner of the target. Third-party services used by the project (payment, authentication, hosting) are outside scope unless their own rules allow testing.
- Keep evidence minimal and redact secrets, tokens, personal information, and payloads that could be reused offensively.

## Review domains

### 1. Threat model

Identify assets, actors, trust boundaries, entry points, sensitive data, and high-impact actions. Consider anonymous visitors, normal users, privileged users, service accounts, external providers, and background workers. Prioritize account takeover, cross-user data access, privilege escalation, data disclosure, data loss, payment abuse, and service disruption.

### 2. Injection and output handling

Inspect database queries, shell/process invocation, template rendering, HTML output, URL redirects, LDAP/search queries, and serialization. Verify parameterization, contextual output encoding, allowlisted rich-text sanitization, and safe command APIs. Do not “test” injection on production data.

### 3. Access control

Trace authorization from route/controller to service and data query. Check object-level ownership, tenant scoping, role checks, function-level access, and background jobs. Hiding a button or route in the frontend is not authorization. Test cross-account access with controlled test fixtures.

### 4. Authentication and sessions

Review password hashing, reset flows, verification tokens, MFA, session rotation, expiry, cookies, logout invalidation, OAuth/OIDC state/nonce validation, and account recovery. Avoid collecting or printing credentials.

### 5. Request integrity and browser security

Review CSRF protections for cookie-authenticated state-changing operations, CORS allowlists, content security policy, frame restrictions, MIME sniffing, referrer policy, HSTS, secure cookies, and safe redirects. Do not add headers blindly without understanding application requirements.

### 6. File handling

Validate uploads on the server using size limits, content inspection, safe generated names, storage isolation, authorization, malware scanning where appropriate, and safe download headers. Prevent path traversal and executable upload behavior. Verify archive extraction limits and symlink handling if archives are accepted.

### 7. Secrets and sensitive data

Check repository history/configuration patterns for accidentally committed credentials without reproducing their values. Inspect `.gitignore`, build artifacts, source maps, client bundles, logs, error responses, analytics events, and API responses for exposure. Report only secret type and location, masked. If a real credential is discovered, do not use it; recommend rotation through the owner-approved process.

### 8. Dependencies and supply chain

Use the repository's existing package manager and audit tooling if available. Check lockfile integrity, abandoned packages, known advisories, dependency confusion risks, install scripts, and direct/transitive dependencies. Do not run untrusted install scripts or upgrade packages indiscriminately. Explain whether advisories are reachable in the deployed configuration.

Compare the **installed** version (`installed_versions` in the inventory), not the range in `package.json`, with the framework's own advisory page. Self-spreading npm malware campaigns ran repeatedly in 2025 and 2026, mostly through install scripts, and some infected packages carried valid provenance. So also check:
- the lockfile is committed, and CI installs from it (`npm ci` or the equivalent);
- a waiting period for new releases is set or left at its default (`minimumReleaseAge` in pnpm, `min-release-age` in npm);
- dependency install scripts are blocked or limited to an allowlist;
- CI tokens have the least access, and third-party actions are pinned to a commit.

If a known-compromised version is in the lockfile, treat every credential on machines that installed it as exposed, and say so at once.

### 9. Abuse controls

Review rate limits, quotas, bot controls, email/SMS costs, password reset abuse, expensive search/report endpoints, pagination limits, and idempotency. Avoid load testing unless explicitly authorized and isolated.

### 10. Logging, monitoring, and incident readiness

Verify events for authentication failures, privilege changes, sensitive administrative actions, payment state changes, and security-relevant exceptions. Ensure logs do not contain secrets or unnecessary personal data. Confirm retention, access controls, alert routing, and incident response ownership where evidence exists.

### 11. Server-side requests, parsing, and business logic

Check features that fetch a user-supplied URL, import files, parse XML or archives, or render PDFs, for access to internal addresses or local files. Check business rules for abuse without any "injection": skipped steps, reused coupons or invitations, negative amounts, races on limited stock or balance, and repeated trial signup.

### 11a. Failing closed

Look at what happens when a check itself fails. An authorization, payment, or rate-limit check that throws, times out, or receives `null` must deny the action. Typical defects are `catch { return true }`, a missing environment variable that disables a check, and a webhook that skips signature verification when the secret is unset. Also look for inverted conditions, which let visitors in and keep members out.

### 12. Client bundle and public files

Search build output for keys, internal URLs, and source maps. Check that `.env`, `.git`, backups, database dumps, and logs are not deployed as public files. On a live site the user owns, a few requests for such named files is acceptable once they agree; wordlist scanning is not.

### 13. AI features

If the application calls a model, apply checklist section Q. Prompt injection matters in proportion to what the model can read and do.

## When a real credential is found

1. Do not use it or test whether it works. Record type, file, and line.
2. Tell the user at once if it is live or was ever pushed or deployed.
3. The order is: create a new key, switch the application to it, revoke the old one, then check the provider's logs for use. Removing the text from the code comes last and fixes nothing alone, because git history and old bundles keep it.
4. Rotating a legacy Supabase JWT secret also changes the anon key and ends sessions, so plan it with the user.

## OWASP Top 10:2025 cross-reference

Use it to check coverage, not as a scoring system. Name a category in a finding only when it fits.

| Category | Where in this skill |
|---|---|
| A01 Broken Access Control | 3, 11, checklist E |
| A02 Security Misconfiguration | 5, 12, stack-specific, checklist N |
| A03 Software Supply Chain Failures | 8 |
| A04 Cryptographic Failures | 4, 7 |
| A05 Injection | 2 |
| A06 Insecure Design | 1, 9, 11 |
| A07 Authentication Failures | 4, checklist D |
| A08 Software or Data Integrity Failures | 8, checklist F (webhooks) |
| A09 Security Logging and Alerting Failures | 10 |
| A10 Mishandling of Exceptional Conditions | 11a, checklist J |

## Commonly misreported

Confirm these before reporting, because they are often not vulnerabilities:

- Firebase web config, Supabase anon or publishable keys, Stripe publishable keys, and restricted Maps keys are public by design. The defect, if any, is in rules or restrictions.
- A missing security header alone is normally Low or Informational. State what it would actually prevent here.
- CSRF does not apply to APIs authenticated only by an `Authorization` header.
- Advisories in development-only dependencies, or in code that is never reached, rarely justify High.
- `Access-Control-Allow-Origin: *` on public data without credentials can be intentional.
- An ORM call that looks like raw SQL may be parameterized; read how values are passed.
- An endpoint without a visible check may be protected by a wrapper, middleware, or database policy. Trace it before reporting.
- A certificate error from a script can come from the auditor's computer. Confirm it in a browser or with another tool.
- A version inside an advisory's range is not enough: the affected feature must be used and reachable.

## Severity guide

The definitions in [scoring-and-severity.md](scoring-and-severity.md) apply. For security findings, typical placements are:

- **Critical:** plausible unauthenticated or broad compromise, remote code execution, major cross-tenant exposure, or catastrophic data integrity risk.
- **High:** account takeover path, privileged action bypass, sensitive data exposure, payment abuse, or meaningful authorization failure.
- **Medium:** limited exploitability/impact, defense-in-depth weakness, or constrained data disclosure.
- **Low:** hardening issue with limited direct impact.
- **Informational:** observation or recommendation without a demonstrated vulnerability.

Severity depends on exploitability, preconditions, reachable attack surface, affected data, and business impact. Do not assign severity based on a scanner label alone.

## Evidence format

Record affected component/route, trust boundary, attacker capability required, exact safe reproduction in test fixtures, observed result, expected result, impact, and remediation. Include a confidence label. Avoid publishing working exploit chains or live credentials in the user-facing report.

## External references

Use current primary standards and official project guidance when available. Useful starting points:
- OWASP Top 10 (2025 edition as of December 2026; check for a newer one): https://top10.owasp.org/
- OWASP API Security: https://owasp.org/www-project-api-security/
- OWASP Cheat Sheets: https://cheatsheetseries.owasp.org/
- OWASP ASVS (5.0.0 as of December 2026): https://asvs.owasp.org/
- OWASP Top 10 for LLM Applications (2026 edition) and for agentic applications: https://genai.owasp.org/
- GitHub Advisory Database: https://github.com/advisories
- OWASP Web Security Testing Guide: https://owasp.org/www-project-web-security-testing-guide/
- NIST Secure Software Development Framework: https://csrc.nist.gov/Projects/ssdf
