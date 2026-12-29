#!/usr/bin/env python3
"""Read-only inventory of a web project. Python standard library only.

Reads file names, package manifests (dependency and script names), lockfiles (the
versions really installed) and, in source files, the NAMES of environment
variables. Never opens .env files, never prints values, never writes anything.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "vendor", "dist", "build", "out",
    ".next", ".nuxt", ".output", ".svelte-kit", ".astro", ".vercel", ".netlify",
    ".cache", ".parcel-cache", "coverage", "playwright-report", "test-results",
    "__pycache__", ".venv", "venv", "target", ".turbo", ".expo", ".idea",
}
KEY_FILES = {
    "package.json", "pnpm-lock.yaml", "pnpm-workspace.yaml", "yarn.lock",
    "package-lock.json", "bun.lockb", "bun.lock", "turbo.json", "nx.json",
    "pyproject.toml", "requirements.txt", "pipfile", "poetry.lock", "uv.lock",
    "manage.py", "composer.json", "composer.lock", "artisan", "wp-config.php",
    "gemfile", "gemfile.lock", "go.mod", "cargo.toml", "pom.xml",
    "build.gradle", "build.gradle.kts", "dockerfile", "docker-compose.yml",
    "docker-compose.yaml", "compose.yml", "compose.yaml", "makefile",
    "procfile", "vercel.json", "netlify.toml", "fly.toml", "render.yaml",
    "wrangler.toml", "wrangler.jsonc", "firebase.json", "firestore.rules",
    "storage.rules", "angular.json", "tsconfig.json", "jsconfig.json", "tox.ini", "pytest.ini",
    "phpunit.xml", ".htaccess", "nginx.conf", "robots.txt", "sitemap.xml",
    ".gitignore", "readme.md",
}
# next.config.mjs, vite.config.ts, middleware.ts ...
KEY_PATTERN = re.compile(
    r"^(next|nuxt|vite|vitest|astro|svelte|remix|react-router|gatsby|webpack|"
    r"tailwind|eslint|jest|playwright|cypress|drizzle|prisma)\.config\."
    r"(js|cjs|mjs|ts|cts|mts)$|^(middleware|proxy)\.(js|ts)$|^schema\.prisma$|"
    r"^\.eslintrc(\..+)?$"
)
ROUTE_DIRS = {"pages", "app", "routes", "router", "routers", "api", "controllers", "views"}
CODE_EXT = {
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".mts", ".cts", ".vue",
    ".svelte", ".astro", ".py", ".php", ".rb", ".go", ".java", ".kt", ".cs", ".rs",
}
PAGE_EXT = CODE_EXT | {".html", ".htm", ".md", ".mdx", ".erb", ".twig"}
TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "e2e", "cypress", "playwright"}
TEST_NAME = re.compile(r"([._-](test|spec|cy|e2e)\.[a-z]+$)|(^test_.+\.py$)|(Test\.(php|java|kt)$)")
ENV_FILE = re.compile(r"^\.env(\..+)?$")
ENV_EXAMPLE = re.compile(r"(example|sample|template|dist)$", re.I)
ENV_NAME = re.compile(
    r"(?:process\.env\.|import\.meta\.env\.|Deno\.env\.get\(\s*['\"]|"
    r"process\.env\[\s*['\"]|os\.environ\[\s*['\"]|os\.environ\.get\(\s*['\"]|"
    r"os\.getenv\(\s*['\"]|\bgetenv\(\s*['\"]|\benv\(\s*['\"])([A-Z][A-Z0-9_]+)"
)
# const { DATABASE_URL, PORT = 3000 } = process.env   and   import { X } from "$env/static/private"
ENV_GROUP = re.compile(
    r"\{([^{}]{1,2000})\}\s*(?:=\s*(?:process|import\.meta)\.env\b|from\s*['\"]\$env/)")
ENV_MEMBER = re.compile(r"(?:^|,)\s*([A-Z][A-Z0-9_]+)\b")
LOCKS = {
    "pnpm-lock.yaml": "pnpm", "yarn.lock": "yarn", "package-lock.json": "npm",
    "bun.lockb": "bun", "bun.lock": "bun", "composer.lock": "composer",
    "poetry.lock": "poetry", "uv.lock": "uv", "Gemfile.lock": "bundler",
}
NOTABLE = (
    "next", "nuxt", "react", "react-dom", "vue", "svelte", "@sveltejs/kit",
    "astro", "@angular/core", "vite", "gatsby", "@remix-run/react",
    "react-router", "express", "express-session", "ejs", "fastify", "@nestjs/core", "hono", "koa",
    "@supabase/supabase-js", "firebase", "firebase-admin", "prisma",
    "@prisma/client", "drizzle-orm", "mongoose", "sequelize", "better-sqlite3", "sqlite3", "pg", "mysql2", "next-auth",
    "better-auth", "@clerk/nextjs", "passport", "jsonwebtoken", "stripe",
    "iyzipay", "openai", "@anthropic-ai/sdk", "ai", "graphql", "socket.io",
    "typescript", "eslint", "jest", "vitest", "@playwright/test", "cypress",
)
# Packages whose exact installed version decides whether an advisory applies.
WATCHED = (
    "next", "react", "react-dom", "react-server-dom-webpack", "react-server-dom-turbopack",
    "react-server-dom-parcel", "nuxt", "astro", "@sveltejs/kit", "vite", "express", "fastify",
    "@nestjs/core", "hono", "next-auth", "better-auth", "@clerk/nextjs", "jsonwebtoken",
    "@supabase/supabase-js", "@supabase/ssr", "axios",
)
CREATE_TABLE = re.compile(r"(?i)\bcreate\s+table\s+(?:if\s+not\s+exists\s+)?[\w\"`.]+\s*\(")
ALIAS_IMPORT = re.compile(r"(?:from\s*|require\(\s*|import\(\s*)['\"]@/")
NEXT_PAGE = re.compile(r"(^|/)(app/(.*/)?page|pages/(?!api/|_).+)\.(js|jsx|ts|tsx|mdx?)$")
PINNED = re.compile(r"(?m)^\s*([A-Za-z0-9][\w.-]*)(?:\[[^\]\n]*\])?\s*(?:==\s*([\w.!+-]+))?")
LIMIT = 250
MAX_READ = 512_000
MAX_LOCK = 40_000_000


def read_text(path: Path, limit: int = MAX_READ) -> str:
    try:
        if path.stat().st_size > limit:
            return ""
        raw = path.read_bytes()
    except OSError:
        return ""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):  # written by Windows PowerShell
        return raw.decode("utf-16", "ignore")
    return raw.decode("utf-8-sig", "ignore")


def env_names_in(text: str) -> set[str]:
    names = set(ENV_NAME.findall(text))
    for group in ENV_GROUP.findall(text):
        names.update(ENV_MEMBER.findall(group))
    return names


def locked_versions(name: str, text: str) -> dict[str, list[str]]:
    """Installed versions of WATCHED packages, from npm, pnpm, Yarn, or Bun text lockfiles."""
    found: dict[str, set[str]] = {}
    if name == "package-lock.json":
        try:
            data = json.loads(text or "{}")
        except ValueError:
            return {}
        packages = data.get("packages") if isinstance(data, dict) else None
        for key, item in (packages or {}).items():
            package = key.rpartition("node_modules/")[2]
            if package in WATCHED and isinstance(item, dict) and item.get("version"):
                found.setdefault(package, set()).add(str(item["version"]))
    else:
        for package in WATCHED:
            escaped = re.escape(package)
            pattern = {
                "pnpm-lock.yaml": rf"(?m)^\s+['\"]?/?{escaped}@(\d[\w.+-]*)",
                "yarn.lock": rf"(?m)^['\"]?{escaped}@[^\n]*:\r?\n\s+version:?\s+['\"]?(\d[\w.+-]*)",
                "bun.lock": rf"\[\s*['\"]{escaped}@(\d[\w.+-]*)['\"]",
            }.get(name)
            if pattern:
                found.setdefault(package, set()).update(re.findall(pattern, text))
    return {k: sorted(v) for k, v in sorted(found.items()) if v}


def split_agent_skills(root: Path, folder: str, dirs: list[str], skipped: list[str]) -> list[str]:
    """Leave out skills installed in a hidden folder such as .agents/skills. They are tooling, not
    the project, and this skill ships examples with deliberate defects."""
    here = Path(folder).relative_to(root)
    if not any(part.startswith(".") for part in here.parts):
        return dirs
    found = [d for d in dirs if (Path(folder) / d / "SKILL.md").is_file()]
    skipped += [(here / d).as_posix() for d in found]
    return [d for d in dirs if d not in found]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="project root (default: current directory)")
    parser.add_argument("--max-files", type=int, default=20000, help="maximum files to inspect")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not root.is_dir():
        parser.error(f"Not a directory: {root}")
    limit = max(args.max_files, 1)

    counts: Counter[str] = Counter()
    keys, routes, tests, env_files, ci, manifests = [], [], [], [], [], []
    managers: set[str] = set()
    env_names: set[str] = set()
    installed: list[dict] = []
    database, skipped_dirs = [], []
    agent_skills: list[str] = []
    total, truncated = 0, False
    alias_used = next_page = False

    for folder, dirs, files in os.walk(root, followlinks=False):
        for d in dirs:
            if d in {"vendor", "dist", "build", "out", "target"}:  # sometimes real source
                skipped_dirs.append((Path(folder) / d).relative_to(root).as_posix())
        dirs[:] = split_agent_skills(root, folder, sorted(d for d in dirs if d not in SKIP_DIRS), agent_skills)
        for name in sorted(files):
            path = Path(folder) / name
            if path.is_symlink() or not path.is_file():
                continue
            if total >= limit:
                truncated = True
                break
            total += 1
            rel = path.relative_to(root)
            posix = rel.as_posix()
            parents = {p.lower() for p in rel.parts[:-1]}
            suffix = path.suffix.lower()
            counts[suffix or "[no extension]"] += 1

            if ENV_FILE.match(name):
                env_files.append(posix)  # name only; content is never opened
                continue
            if name.lower() in KEY_FILES or KEY_PATTERN.match(name):
                keys.append(posix)
            if name in LOCKS:
                managers.add(LOCKS[name])
                versions = locked_versions(name, read_text(path, MAX_LOCK))
                if versions:
                    installed.append({"file": posix, "versions": versions})
            if name.lower().startswith("requirements") and suffix == ".txt":
                managers.add("pip")
                found = PINNED.findall(re.sub(r"(?m)^\s*(?:#|-).*$", "", read_text(path)))
                pinned = {k: [v] for k, v in found[:LIMIT] if v}
                manifests.append({"file": posix, "dependency_count": len(found),
                                  "unpinned": [k for k, v in found if not v][:LIMIT]})
                if pinned:
                    installed.append({"file": posix, "versions": pinned})
            if suffix in {".sql", ".prisma", ".rules"} or "migrations" in parents:
                database.append(posix)
            if posix.startswith((".github/workflows/", ".circleci/")) or name in {
                ".gitlab-ci.yml", "Jenkinsfile", "azure-pipelines.yml", "bitbucket-pipelines.yml"
            }:
                ci.append(posix)
            is_test = bool(TEST_NAME.search(name)) or (suffix in CODE_EXT and bool(parents & TEST_DIRS))
            if is_test:
                tests.append(posix)
            elif suffix in PAGE_EXT and (parents & ROUTE_DIRS or suffix in {".html", ".htm"}):
                routes.append(posix)
            next_page = next_page or bool(NEXT_PAGE.search(posix))
            if suffix in CODE_EXT:
                source = read_text(path)
                env_names.update(env_names_in(source))
                alias_used = alias_used or bool(ALIAS_IMPORT.search(source))
                if not is_test and posix not in database and CREATE_TABLE.search(source):
                    database.append(posix)
            if name == "package.json":
                try:
                    data = json.loads(read_text(path) or "{}")
                except ValueError:
                    manifests.append({"file": posix, "error": "invalid JSON"})
                    continue
                if not isinstance(data, dict):
                    continue
                deps: dict = {}
                for field in ("dependencies", "devDependencies"):
                    if isinstance(data.get(field), dict):
                        deps.update(data[field])
                scripts = data.get("scripts")
                manifests.append({
                    "file": posix,
                    "package_manager_field": data.get("packageManager"),
                    "engines": data.get("engines"),
                    "script_names": sorted(scripts) if isinstance(scripts, dict) else [],
                    "notable_dependencies": {k: deps[k] for k in NOTABLE if k in deps},
                    "dependency_count": len(deps),
                })
        if truncated:
            break

    real_env = [f for f in env_files if not ENV_EXAMPLE.search(f)]
    warnings = []
    node = managers & {"npm", "pnpm", "yarn", "bun"}
    if len(node) > 1:
        warnings.append("Several Node lockfiles found (%s): confirm which one is used." % ", ".join(sorted(node)))
    if any(m["file"].endswith("package.json") for m in manifests) and not node:
        warnings.append("package.json found without a lockfile: installs are not reproducible.")
    if real_env:
        warnings.append("Env files present. Check they are untracked (git ls-files). Do not print their contents.")
    names = {Path(k).name.lower() for k in keys}
    if any("next" in m.get("notable_dependencies", {}) for m in manifests) and not next_page:
        warnings.append("Next.js is a dependency but no page file was found: the copy may be incomplete.")
    if alias_used and not names & {"tsconfig.json", "jsconfig.json"} and not any(n.startswith("vite.config") for n in names):
        warnings.append("Code imports from '@/' but no tsconfig.json or jsconfig.json defines it: the copy may be incomplete.")
    if not tests:
        warnings.append("No test files recognised.")
    if not ci:
        warnings.append("No CI configuration recognised.")
    if truncated:
        warnings.append("File limit reached: this inventory is INCOMPLETE. Re-run with a higher --max-files.")

    print(json.dumps({
        "root": str(root),
        "files_seen": total,
        "truncated": truncated,
        "package_managers": sorted(managers),
        "manifests": manifests,
        "installed_versions": installed,
        "extension_counts": dict(sorted(counts.items(), key=lambda i: (-i[1], i[0]))),
        "key_files": sorted(keys)[:LIMIT],
        "ci_files": sorted(ci)[:LIMIT],
        "database_files_total": len(database),
        "database_files": sorted(database)[:LIMIT],
        "skipped_directories": sorted(skipped_dirs)[:LIMIT],
        "skipped_agent_skills": sorted(agent_skills)[:LIMIT],
        "route_candidates_total": len(routes),
        "route_candidates": sorted(routes)[:LIMIT],
        "test_files_total": len(tests),
        "test_files": sorted(tests)[:LIMIT],
        "env_files": sorted(env_files),
        "env_variable_names": sorted(env_names),
        "warnings": warnings,
        "notes": [
            "Candidates come from names and locations; confirm routes in the source.",
            "installed_versions comes from lockfiles and pinned requirements; compare it with the project's official advisories.",
            "Lists stop at %d entries; compare with the totals." % LIMIT,
        ],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows pipes default to a legacy code page
    raise SystemExit(main())
