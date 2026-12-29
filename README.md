# web-project-audit

[Türkçe](README.tr.md)

An Agent Skill that makes Claude, Codex, Copilot, Cursor, Gemini CLI, and other AI agents audit a website or web app the way a careful reviewer would: it looks before it judges, tries to disprove its own findings, and writes `NOT TESTED` where it did not test.

It covers functionality, security, access control, database rules, performance, SEO, accessibility, privacy, and release readiness. It does not judge visual design.

## What you get

- Findings with severity, confidence, evidence, location, a concrete fix, and a way to verify the fix.
- A list of what was **not** tested, and what is needed to test it.
- For release checks, a decision: `NO-GO`, `CONDITIONAL GO`, `GO WITH RECORDED RISKS`, or `INSUFFICIENT EVIDENCE`.
- Checks that generic lists miss: Supabase and Firebase rules, Next.js Server Actions, WordPress plugins, AI-built apps, and Turkish law and language (KVKK, İYS, `İ`/`ı` casing).

By default it changes nothing in your project. It edits files only when you ask for fixes.

## Works with

The skill uses the open [Agent Skills](https://agentskills.io) format, so one folder works in many agents. We have tested it **with Claude only**. In the others it should load, because they read the same format, but the quality of an audit depends on the model and on the tools the agent has.

| Agent | In one project | In all your projects | Call it by name |
|---|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | `~/.claude/skills/` | `/web-project-audit` |
| [Codex](https://learn.chatgpt.com/docs/build-skills) (OpenAI) | `.agents/skills/` | `~/.agents/skills/` | `$web-project-audit` |
| [GitHub Copilot](https://docs.github.com/en/copilot/concepts/customizations/agent-skills) | `.agents/skills/` or `.github/skills/` | `~/.agents/skills/` or `~/.copilot/skills/` | ask in your own words |
| [Cursor](https://cursor.com/docs/context/skills) | `.agents/skills/` or `.cursor/skills/` | `~/.agents/skills/` or `~/.cursor/skills/` | `/web-project-audit` |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.agents/skills/` or `.gemini/skills/` | `~/.agents/skills/` or `~/.gemini/skills/` | ask in your own words |
| [OpenCode](https://opencode.ai/docs/skills/) | `.agents/skills/` or `.opencode/skills/` | `~/.agents/skills/` or `~/.config/opencode/skills/` | ask in your own words |
| [Junie](https://junie.jetbrains.com/docs/agent-skills.html) (JetBrains) | `.junie/skills/` | `~/.junie/skills/` | `/web-project-audit` |
| [Kiro](https://kiro.dev/docs/skills/) | `.kiro/skills/` | `~/.kiro/skills/` | ask in your own words |

Folders checked in each product's documentation on 29 December 2026. More agents are in the [official list](https://agentskills.io/clients).

## Install

**Claude Code**, as a plugin:

```
/plugin marketplace add madebyselim/web-project-audit
/plugin install web-project-audit@web-project-audit
```

**Claude apps:** zip the `skills/web-project-audit` folder and upload it where you manage your skills. Code execution must be on ([help page](https://support.claude.com/en/articles/12512180-use-skills-in-claude)).

**Any other agent, by hand:**

1. On this page, choose **Code → Download ZIP** and unpack it.
2. Copy the whole `skills/web-project-audit` folder into the folder from the table. `SKILL.md` must end up at, for example, `.agents/skills/web-project-audit/SKILL.md`.
3. Start a new session and ask for an audit.

**Any other agent, with the [GitHub CLI](https://cli.github.com/manual/gh_skill_install):** change `codex` to `cursor`, `github-copilot`, `gemini-cli`, `opencode`, `junie`, `kiro-cli`, or another supported name.

```
gh skill install madebyselim/web-project-audit web-project-audit --agent codex --scope user
```

**Gemini CLI:**

```
gemini skills install https://github.com/madebyselim/web-project-audit.git --path skills/web-project-audit
```

ChatGPT on the web and on mobile runs skills only when they are part of a plugin, so use Codex or the ChatGPT desktop app. In a chat without skill support you can paste `SKILL.md`, but the references and scripts will be missing.

## Use

1. **Open the project folder** in your agent. A URL alone works too, but then only the public side can be checked.
2. **Ask in your own words,** in any language. The report comes in the language you use.
3. **Read the report first.** Then ask for the fixes you want.

| You want | Say |
|---|---|
| A full audit | "Audit this project. Don't change any files." |
| A launch decision | "Is this app ready to launch?" |
| One area | "Check only the login and signup flow for security problems." |
| Fixes too | "Audit it, make the safe fixes, and test again." |
| A check of an AI-built app | "I built this with Lovable. Look at it before customers do." |
| A second look | "I fixed the items in the last report. Check again." |

If the agent does not pick the skill by itself, name it: "Use the web-project-audit skill."

A finding looks like this (shortened, invented example):

> **[F-001] Any signed-in user can read other people's orders**  
> **Severity:** High · **Confidence:** High · **Status:** Confirmed  
> **Location:** `app/api/orders/[id]/route.ts:14`  
> **Evidence:** the query filters by `id` only; no check of the owner in the route, middleware, or database.  
> **Impact:** names, addresses, and orders of all customers are exposed.  
> **Fix:** add the signed-in user's ID to the query.  
> **Verify:** the same request as a second user must return `404`.

What the agent can do limits what it can check:

| The agent has | Then |
|---|---|
| Files only | Code is reviewed. Runtime checks are `NOT TESTED`. |
| Files and a shell | Helper scripts, tests, and builds can run too. |
| A browser as well | Pages, forms, and mobile layout can be tested. |

## Helper scripts

The skill works without them. They need Python 3.9 or later and no packages, only read your files, and print JSON. Each result is a lead that the agent must confirm in the code.

If the skill is installed inside your project, the scripts leave installed skills out of the audit. Only `secret_scan.py` reads them, because a real key can sit anywhere.

| Script | Purpose | Network |
|---|---|---|
| `project_inventory.py` | Stack, installed versions, routes, tests, env variable names | no |
| `risk_leads.py` | Where to look first for access-control and database problems | no |
| `secret_scan.py` | Type and location of credentials, never the value | no |
| `static_html_check.py` | Links, head tags, labels, forms, consent boxes, leftovers in static HTML | no |
| `live_site_check.py` | One live page, about seven ordinary GET requests | yes |
| `report_check.py` | Consistency of the finished report | no |

## Limits

- Tested with Claude only. Reports from other agents are welcome as issues.
- On small projects, Claude finds most of the same defects without this skill. In our own trials (four small projects and one code snippet, one run each) the difference was in evidence, confidence levels, stated limits, and steps to verify a fix, at the cost of more time and tokens.
- The scripts know common patterns only. They miss defects that reading the code finds.
- It is not a penetration test, a formal WCAG evaluation, or legal advice.
- Results depend on access. With only a URL, the backend and database stay `NOT TESTED`.
- Audit only sites that you own or have permission to test.
- Facts about frameworks and laws carry the date they were checked. The skill tells the agent to look them up again.

## Development

```
python -m unittest discover -s tests
```

Evaluation cases are in `skills/web-project-audit/evals`. With Claude Code, run `claude plugin eval . --scaffold --allow-tools Write,Edit,Bash` in the skill folder. These are real model runs and are billed.

False positives are the most useful bug reports: please include the smallest input that shows the problem, and never a real secret.

## License

[MIT](LICENSE)
