# Changelog

## 1.2.0 (2026-12-29)

### Added
- Install and usage instructions for Codex, GitHub Copilot, Cursor, Gemini CLI, OpenCode, Junie, and Kiro.
- Guidance for agents without a shell, browser, or network.
- English request examples next to the Turkish ones.

### Changed
- The report uses the language of the request. Before, the skill assumed Turkish.

### Fixed
- When the skill was installed inside a project, `project_inventory.py`, `risk_leads.py`, and `static_html_check.py` listed its own example files, which have deliberate defects, as if they were part of the project. Installed skills are now left out and named in `skipped_agent_skills`.

## 1.1.0 (2026-12-28)

### Added
- `risk_leads.py`: tables without row-level security, open database rules, endpoints with no visible access check (JavaScript and Python), records fetched by a request ID, prices or roles sent by the client, raw template output, secrets with a fallback value, package scripts that can wipe a database, and disabled safety checks.
- `live_site_check.py`: passive check of one live page with about seven ordinary requests.
- `report_check.py`: finds wrong totals, dead file references, and decisions that contradict open findings.
- Installed versions from npm, pnpm, Yarn, and Bun lockfiles in the inventory.
- Guidance for AI-built apps, supply-chain attacks, fail-open checks, leaked credentials, and OWASP Top 10:2025.
- 2026 updates: Supabase grants and keys, Google Search changes, KVKK decision 2026/347, Distance Contracts Regulation, Circular 2025/10.
- `static_html_check.py` also reports forms with no target, pre-ticked boxes, fields without a name, and files that only claim to be images.
- `project_inventory.py` warns when a Next.js copy looks incomplete.
- Short paths for code snippets and small projects, and a compact report form.
- Turkish rules on promotion of health services (12 November 2025).
- Tests, four evaluation cases, and Windows instructions.

### Fixed
- `secret_scan.py` reported only one secret per line, so it missed most of them in minified bundles.
- `secret_scan.py` missed a real value that followed a placeholder on the same line, and files saved as UTF-16.
- `secret_scan.py` reported documentation keys as leaks. JWTs are now labeled by role.
- `project_inventory.py` and `static_html_check.py` crashed on Windows when a name contained characters outside the system code page.
- `static_html_check.py` crashed on malformed URLs, ignored `<base href>`, and did not notice wrong letter case in file names on Windows.

## 1.0.0

- First version.
