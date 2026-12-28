# web-project-audit

[Türkçe](README.tr.md)

An Agent Skill that makes Claude audit a website or web app the way a careful reviewer would: it looks before it judges, tries to disprove its own findings, and writes `NOT TESTED` where it did not test.

It covers functionality, security, access control, database rules, performance, SEO, accessibility, privacy, and release readiness. It does not judge visual design.

## What you get

- Findings with severity, confidence, evidence, location, a concrete fix, and a way to verify the fix.
- A list of what was **not** tested, and what is needed to test it.
- For release checks, a decision: `NO-GO`, `CONDITIONAL GO`, `GO WITH RECORDED RISKS`, or `INSUFFICIENT EVIDENCE`.
- Checks that generic lists miss: Supabase and Firebase rules, Next.js Server Actions, WordPress plugins, AI-built apps, and Turkish law and language (KVKK, İYS, `İ`/`ı` casing).

By default it changes nothing in your project. It edits files only when you ask for fixes.

## Install

**Claude Code**

```
/plugin marketplace add madebyselim/web-project-audit
/plugin install web-project-audit@web-project-audit
```

**Claude Code, without the plugin system:** copy `skills/web-project-audit` into `~/.claude/skills/`.

**Claude apps:** zip the `skills/web-project-audit` folder and upload it where you manage your skills.

## Use

Ask in your own words:

- "Audit this project. Don't change any files."
- "Is this app ready to launch?"
- "Check only the login and signup flow for security problems."
- "Audit it, make the safe fixes, and test again."
- "I built this with Lovable. Look at it before customers do."

## Helper scripts

The skill works without them. They need Python 3.9 or later and no packages, only read your files, and print JSON. Each result is a lead that Claude must confirm in the code.

| Script | Purpose | Network |
|---|---|---|
| `project_inventory.py` | Stack, installed versions, routes, tests, env variable names | no |
| `risk_leads.py` | Where to look first for access-control and database problems | no |
| `secret_scan.py` | Type and location of credentials, never the value | no |
| `static_html_check.py` | Links, head tags, labels, forms, consent boxes, leftovers in static HTML | no |
| `live_site_check.py` | One live page, about seven ordinary GET requests | yes |
| `report_check.py` | Consistency of the finished report | no |

## Limits

- On small projects, Claude finds most of the same defects without this skill. In our own trials (four small projects and one code snippet, one run each) the difference was in evidence, confidence levels, stated limits, and steps to verify a fix, at the cost of more time and tokens.
- The scripts know common patterns only. They miss defects that reading the code finds.
- It is not a penetration test, a formal WCAG evaluation, or legal advice.
- Results depend on access. With only a URL, the backend and database stay `NOT TESTED`.
- Audit only sites that you own or have permission to test.
- Facts about frameworks and laws carry the date they were checked. The skill tells Claude to look them up again.

## Development

```
python -m unittest discover -s tests
```

Evaluation cases are in `skills/web-project-audit/evals`. With Claude Code, run `claude plugin eval . --scaffold --allow-tools Write,Edit,Bash` in the skill folder. These are real model runs and are billed.

False positives are the most useful bug reports: please include the smallest input that shows the problem, and never a real secret.

## License

[MIT](LICENSE)
