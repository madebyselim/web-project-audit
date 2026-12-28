# Audit Workflow — Detailed Procedure

## 1. Establish boundaries

Record the audit target, requested mode, permitted environments, user roles, critical workflows, and exclusions. If only a URL is available, browse as an ordinary visitor: page loads, links, public forms without submitting, console, network, headers, `robots.txt`, and the sitemap. Do not submit forms that reach real people without agreement. `live_site_check.py` covers the header, redirect, and crawl basics with about seven requests; use a browser for everything that needs JavaScript.

For an external URL, confirm that the user owns or is authorized to test it before active scanning. A public URL alone is not authorization for intrusive testing.

Classify the environment:
- Local development
- Test/staging
- Production/live
- Unknown

Default to local or staging. Against production, restrict work to passive inspection and ordinary user-level flows explicitly authorized by the owner. Do not enumerate hidden resources, stress endpoints, brute-force credentials, submit destructive forms, or alter real records.

## 2. Discover without changing state

Start with a read-only inventory:

1. Print current directory and list top-level files.
2. Check version-control status and current branch where applicable.
3. Read dependency manifests and lockfiles, without exposing credentials.
4. Inspect framework/runtime configuration.
5. Find route definitions, page components, API handlers, middleware, schema and migrations.
6. Identify test commands from package scripts, Makefiles, CI, pyproject, composer scripts, Maven/Gradle files, or equivalent.
7. Locate deployment and infrastructure manifests.
8. Inspect documentation and existing known issues.

Useful read-only commands, when git is present:

```bash
git status --short
git log --oneline -10
git ls-files | grep -Ei '(^|/)\.env|\.(pem|key|p12|sql|bak)$'   # tracked files that should not be
```

In Windows PowerShell, `grep` does not exist; use `git ls-files | Select-String '(^|/)\.env|\.(pem|key|p12|sql|bak)$'`.

The scripts do not read git history. If the project has history and a dedicated scanner such as `gitleaks` is already installed, run it with redaction on. Otherwise mark history `NOT TESTED`.

### Order of reading

`risk_leads.py` lists places, not defects. For each lead, answer its question from the code, in this order: database rules, endpoints that change data, use of privileged keys, then the rest. Record what cleared a lead ("checked in `middleware.ts:12`"), so that nobody has to repeat the work. The script stays quiet when it sees any access check, even the wrong one: login without ownership is the usual case. It also knows common patterns only, and `files_scanned` tells you how much it looked at. So read the endpoints that touch money or personal data even without a lead, and follow one important request from route to database by hand.

For monorepos, list the packages and state which are in scope. For an unfamiliar language or framework, follow one request from route to database before judging anything.

Do not assume `npm`, `pnpm`, `yarn`, `bun`, Python, PHP, Java, or another runtime is installed. Use the project's declared package manager. Do not install packages simply to begin the audit.

## 3. Build a test inventory

Create a route/feature matrix. Minimum columns:

| Area | Route/component/API | Role | Happy path | Invalid input | Failure state | Evidence |
|---|---|---|---|---|---|---|

List relevant roles such as anonymous user, standard user, moderator, administrator, and service account only if the application supports them. Include ownership boundaries: a user must not access another user's resources by guessing IDs.

Map core journeys, for example:
- first visit and navigation;
- signup, verification, login, logout, password reset;
- profile and account settings;
- search, filters, pagination;
- create/read/update/delete operations;
- file upload/download;
- comments or messaging;
- checkout, payment, refunds, and order state if present;
- admin workflows;
- consent, privacy, and account deletion where applicable.

For each workflow test success, validation errors, authorization boundaries, duplicate submission, refresh/back navigation, and dependency failure where safe.

## 4. Baseline checks

Run the least risky existing commands first:
- dependency/configuration inspection;
- formatter/linter check;
- static type check;
- unit tests;
- integration tests;
- production build;
- existing end-to-end tests.

Use scripts from the repository's own manifest and CI. Do not invent commands or claim a command succeeded if it was not executed. Capture command, working directory, exit code, and concise relevant output. Avoid dumping huge logs or secrets.

## 5. Manual and runtime verification

When browser tooling is available, run the app in a local/test environment and verify routes and user flows. When browser tooling is not available, inspect code and tests, then mark browser-only checks `NOT TESTED`.

Do not confuse viewport emulation with testing on a physical device. State whether each test used a real device, emulator, browser responsive mode, or static source inspection.

## 6. Finding quality

A useful finding is reproducible and actionable. Include the smallest exact location and evidence. For example:

- Weak: “Authentication is insecure.”
- Strong: “The `GET /api/users/:id` handler returns the requested user's record without checking ownership or admin role. Confirmed by route middleware inspection and an integration test using two user fixtures. Impact: cross-account personal data disclosure. Fix: enforce object-level authorization in the server handler and add a negative test.”

When evidence is incomplete, use `suspected` or `not verified`, and explain what is needed to confirm it.

Before reporting, check each finding:
- Is the code reachable in the deployed configuration?
- Is it handled elsewhere (middleware, framework default, database policy, proxy)?
- Does the cited line still say what the finding claims?
- Would the fix break an intended behavior?

If any answer is unknown, lower the confidence and say which one.

### Re-audit

Keep the original finding IDs. For each, record `Fixed`, `Partly fixed`, `Still present`, or `Not rechecked`, with new evidence. Give new findings new IDs, and say whether a fix caused them.

## 7. Repair loop

Use this loop only in audit-and-fix mode:

1. Select one finding or tightly related group.
2. Confirm root cause and expected behavior.
3. Record the baseline test result.
4. Make the smallest change.
5. Run focused tests.
6. Run relevant broader checks.
7. Inspect the diff for unrelated changes, secret exposure, and regression risk.
8. Update finding status with post-fix evidence.

Do not batch unrelated risky changes. If a fix changes schema, API contracts, auth rules, or production configuration, explain migration and rollback implications and request approval before applying it.

## 8. Completion

Check that the report contains:
- scope, mode, environment, and assumptions;
- project/stack summary;
- test matrix and results;
- confirmed and suspected findings;
- untested and blocked checks;
- repairs and post-fix evidence, if any;
- severity totals and release decision;
- next steps ranked by risk.
