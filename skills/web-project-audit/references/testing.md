# Test Strategy and Execution Playbook

## 1. Select tests based on evidence

Discover existing scripts in package manifests, CI workflows, Makefiles, task runners, and project documentation. Prefer the project's established commands. Do not guess the package manager or install dependencies without approval.

Typical checks (examples only; confirm they exist before running):

| Check | Common examples | What it proves |
|---|---|---|
| Unit tests | `npm test`, `pnpm test`, `pytest`, `php artisan test`, `go test ./...` | Isolated logic covered by tests |
| Integration tests | project-specific integration command | Components/dependencies work together in configured test environment |
| E2E tests | `playwright test`, `cypress run` | Browser workflows exercised by test scripts |
| Lint | `npm run lint`, `ruff check`, `golangci-lint run` | Configured static style/rule checks |
| Type check | `tsc --noEmit`, `mypy`, framework checker | Type-level consistency within configured scope |
| Build | `npm run build`, `vite build`, `next build`, `mvn package` | Production compilation/bundling succeeds |
| Dependency audit | manager-native audit command | Known advisory metadata for resolved dependency tree |

Before running any command:
1. Read the script it calls, including `pre` and `post` hooks.
2. Confirm that tests use a test database and sandboxed email and payment services. If that cannot be confirmed, mark the check `BLOCKED`.
3. Prefer check-only variants: `prettier --check`, not `--write`; ESLint without `--fix`; no snapshot updates.
4. Use non-interactive, single-run forms (not watch mode) and a time limit.
5. Stop any server that you started when finished.

Builds and tests can create files. Compare `git status` before and after, and report what was created.

Capture exact command, time/environment as practical, exit status, and summary. A skipped command is not a pass.

## 2. Test pyramid

1. Unit tests for validators, calculations, authorization helpers, business rules, and state transitions.
2. Integration tests for routes, persistence, queues, email/payment adapters, and API contracts using controlled dependencies.
3. End-to-end tests for the most important user journeys.
4. Manual exploratory tests for ambiguous states and accessibility/browser behaviors.

Avoid a large number of brittle end-to-end tests where unit/integration tests can provide stronger, faster evidence.

## 3. Negative and boundary testing

For each input and workflow, consider:
- missing, null, empty, whitespace-only;
- minimum/maximum valid values and just-outside boundaries;
- wrong type, wrong format, malformed encoding;
- very long values and Unicode;
- duplicated requests and out-of-order responses;
- expired/invalid session;
- insufficient role or wrong resource owner;
- rate-limited response;
- slow, unavailable, or malformed dependency response.

Use controlled fixtures. Avoid payloads or operations that can damage real data.

## 4. API test matrix

For each important endpoint record method, path, authentication requirement, role/ownership rule, request schema, response schema, expected status codes, rate limits, idempotency, and side effects. Test:
- unauthenticated request;
- wrong role;
- different user's resource ID;
- malformed body/query/path values;
- missing/extra fields;
- duplicate submission;
- allowed and disallowed HTTP methods;
- upstream timeout/failure where safely mockable.

For cross-account tests, create two ordinary test users and swap identifiers in both directions. Test reading and writing separately; one is often protected while the other is not.

Test the API directly as well as through the interface, because the interface hides what the server allows. Repeat the important requests with no session, with the second user, and with one privileged field added. For Supabase or Firebase, that includes a direct read of each sensitive table with only the public key, on a local or staging project or with the owner's agreement.

## 5. Browser and device testing

When browser automation is available:
- run the app in local/staging;
- check route navigation and direct URL loads;
- inspect console errors and failed requests;
- test primary journeys and form validation;
- test responsive functionality at small, medium, and large viewports;
- test keyboard-only operation and focus sequence;
- test supported browsers from project requirements.

Record browser/version, viewport, OS/device, test data, and whether it was physical hardware, emulator, or browser emulation. Do not claim physical-device verification from viewport emulation.

When no browser tool is available, mark these checks `NOT TESTED`; code inspection is not equivalent.

Suggested viewports when the project defines none: 360×800, 768×1024, 1280×800, plus a 320 px wide reflow check. Prefer the project's stated browser support; otherwise try Chromium, Firefox, and WebKit engines. WebKit automation is not the same as Safari on an iPhone.

Use this short pass on each critical page: load it directly, refresh, complete the main task by mouse and then by keyboard only, submit invalid input, double-click submit, simulate a slow or failed request, then read the console and network panel.

### Flaky and inconclusive results

If a result differs between runs, repeat it at least three times and report the ratio ("failed 2 of 5"). Do not rerun until green and report `PASS`. A failure caused by your own environment is `BLOCKED`, not `FAIL`.

## 6. Regression strategy

After a fix:
- run the unit test covering the modified behavior;
- run integration tests for affected contracts;
- run the relevant E2E flow if configured;
- run type/lint/build checks affected by the change;
- review git diff and status;
- check for unintended file changes.

If test results were already failing before the change, record baseline and do not attribute the failure to the fix without evidence.

## 7. Test result vocabulary

- `PASS`: command/test executed and expected behavior verified.
- `FAIL`: executed and observed a defect or unexpected result.
- `NOT TESTED`: not executed (tool, environment, data, or time unavailable).
- `BLOCKED`: cannot run until an explicit dependency/permission/credential is provided.
- `N/A`: not relevant to this project; include reason.

Never convert `NOT TESTED` into `PASS` because code “looks correct.”
