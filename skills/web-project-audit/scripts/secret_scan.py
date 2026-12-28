#!/usr/bin/env python3
"""Read-only search for credentials committed to a project. Standard library only.

Prints the TYPE and LOCATION of each match and never the value. It covers the
working tree, not git history. Matches are leads to verify, not confirmed leaks.
Exit status: 0 no match, 1 matches found, 2 usage error.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", "vendor", "__pycache__", ".venv", "venv", "target", ".cache"}
SKIP_EXT = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".ico", ".pdf", ".zip",
    ".gz", ".woff", ".woff2", ".ttf", ".otf", ".eot", ".mp4", ".webm", ".mp3", ".lockb",
}
SKIP_NAMES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "composer.lock", "poetry.lock", "uv.lock"}
JWT = "JWT"
CONNECTION = "connection string with password"
# Order matters: when two rules match the same text, the first one wins.
RULES = [
    ("private key block", re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----")),
    ("AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})")),
    ("GitLab token", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}")),
    ("npm token", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b")),
    ("Stripe live secret key", re.compile(r"\b[sr]k_live_[A-Za-z0-9]{16,}")),
    ("webhook signing secret (Stripe or Svix format)", re.compile(r"\bwhsec_[A-Za-z0-9+/=]{24,}")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("OpenAI-style API key", re.compile(r"\bsk-(?!ant-)(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}")),
    ("Hugging Face token", re.compile(r"\bhf_[A-Za-z0-9]{30,}\b")),
    ("Slack token", re.compile(r"\bxox[abeprs]-[A-Za-z0-9-]{10,}")),
    ("Slack or Discord webhook URL", re.compile(
        r"https://(?:hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/|discord(?:app)?\.com/api/webhooks/\d+/)[A-Za-z0-9_-]{16,}")),
    ("Telegram bot token", re.compile(r"\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b")),
    ("SendGrid key", re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}")),
    ("Shopify access token", re.compile(r"\bshp(?:at|ca|pa|ss)_[a-fA-F0-9]{32}\b")),
    ("Google OAuth client secret", re.compile(r"\bGOCSPX-[A-Za-z0-9_-]{20,}")),
    ("Supabase secret key", re.compile(r"\bsb_secret_[A-Za-z0-9_-]{16,}")),
    ("Supabase personal access token", re.compile(r"\bsbp_[a-f0-9]{40}\b")),
    ("Google API key (may be public by design; check restrictions)", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    (JWT, re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    (CONNECTION, re.compile(
        r"\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis|rediss|amqps?)://[^\s:/@'\"]{0,128}:(?![<$%{*])[^\s@'\"]{1,256}@[^\s/:'\"]{0,253}")),
    ("secret in a client-exposed variable name", re.compile(
        r"\b(?:NEXT_PUBLIC|VITE|REACT_APP|PUBLIC|NUXT_PUBLIC|EXPO_PUBLIC)_[A-Z0-9_]{0,60}?(?:SECRET|PRIVATE|PASSWORD|SERVICE_ROLE)[A-Z0-9_]{0,60}")),
    # The prefix is bounded so that long minified lines stay fast.
    ("hard-coded credential assignment", re.compile(
        r"(?i)\b[\w-]{0,40}(?:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|private[_-]?key)"
        r"['\"]?\s{0,8}(?:=>|[:=])\s{0,8}['\"]([^'\"\s]{8,512})['\"]")),
]
PLACEHOLDER = re.compile(
    r"(?i)(example|placeholder|change.?me|your[_-]|xxxx|dummy|\*{3}|<[^>]+>|\$\{|\{\{|process\.env|buraya|de[gğ]i[sş]tir"
    r"|^(password|secret|undefined|sifre|şifre)$)")
ENV_LINE = re.compile(r"^\s*(?:export\s+)?([A-Z0-9_]*(?:SECRET|PASSWORD|TOKEN|KEY)[A-Z0-9_]*)\s*=\s*['\"]?([^\s'\"#]{8,})")
PUBLIC_ENV = re.compile(r"^(?:NEXT_PUBLIC|VITE|REACT_APP|PUBLIC|NUXT_PUBLIC|EXPO_PUBLIC)_|PUBLISHABLE|ANON_KEY")
LOCAL_HOST = re.compile(r"@(?:localhost|127\.0\.0\.1|\[?::1|0\.0\.0\.0|host\.docker\.internal|db|postgres|mysql|redis|mongo)$")
TEST_OR_DOC = re.compile(r"(?i)(^|/)(tests?|__tests__|specs?|fixtures?|examples?|docs?|e2e)/|\.(md|mdx|rst)$|\.(test|spec)\.")


def decode(raw: bytes) -> str:
    """UTF-8, or UTF-16 when a byte order mark says so (PowerShell 5.1 writes that)."""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", "ignore")
    return raw.decode("utf-8-sig", "ignore")


def jwt_label(token: str) -> str:
    """Name the role inside a JWT. The token itself is never returned."""
    part = token.split(".")[1]
    try:
        data = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    except ValueError:
        return "JWT (payload unreadable)"
    role = data.get("role") if isinstance(data, dict) else None
    if role == "service_role":
        return "Supabase service_role JWT (bypasses row-level security)"
    if role == "anon":
        return "Supabase anon JWT (public by design; check row-level security)"
    return "JWT (no Supabase role; check what it grants and when it expires)"


def scan_line(line: str, is_env: bool) -> list[tuple[int, str]]:
    """Every distinct match on a line. Minified bundles hold many on one line."""
    hits: list[tuple[int, str]] = []
    taken: list[tuple[int, int]] = []
    for kind, rule in RULES:
        for match in rule.finditer(line):
            value = match.group(1) if match.groups() else match.group(0)
            if kind == CONNECTION:
                # Only the password decides: a host such as db.example.com proves nothing.
                value = value.split("://", 1)[1].rsplit("@", 1)[0].split(":", 1)[1]
            if PLACEHOLDER.search(value):
                continue
            start, end = match.span()
            if any(start < b and a < end for a, b in taken):
                continue
            taken.append((start, end))
            label = kind
            if kind == JWT:
                label = jwt_label(match.group(0))
            elif kind == CONNECTION and LOCAL_HOST.search(match.group(0)):
                label = CONNECTION + " (local host; usually a development default)"
            hits.append((start + 1, label))
    if is_env and not hits:
        match = ENV_LINE.match(line)
        if match and not PUBLIC_ENV.search(match.group(1)) and not PLACEHOLDER.search(match.group(2)):
            hits.append((1, "value set in env file (a leak only if tracked or deployed)"))
    return sorted(hits)


def files_under(root: Path):
    if root.is_file():
        yield root
        return
    for folder, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            yield Path(folder) / name


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="project folder, or one file such as a finished report")
    parser.add_argument("--max-bytes", type=int, default=5_000_000, help="skip files larger than this")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not root.exists():
        parser.error(f"Not found: {root}")
    base = root.parent if root.is_file() else root

    found, skipped, scanned = [], [], 0
    for path in files_under(root):
        if path.is_symlink() or path.suffix.lower() in SKIP_EXT or path.name in SKIP_NAMES:
            continue
        rel = path.relative_to(base).as_posix()
        try:
            if path.stat().st_size > args.max_bytes:
                skipped.append(rel)
                continue
            text = decode(path.read_bytes())
        except OSError:
            skipped.append(rel)
            continue
        scanned += 1
        for number, line in enumerate(text.splitlines(), 1):
            for column, kind in scan_line(line, path.name.startswith(".env")):
                hit = {"type": kind, "file": rel, "line": number, "column": column}
                if TEST_OR_DOC.search(rel):
                    hit["in_test_or_docs"] = True
                found.append(hit)

    print(json.dumps({
        "root": str(root), "files_scanned": scanned, "files_skipped": skipped[:100],
        "files_skipped_total": len(skipped), "matches": found,
        "notes": [
            "Values are withheld on purpose. Do not print them while verifying.",
            "Git history is not covered; an empty result does not prove there are no secrets.",
            "Build output is included because secrets often leak into client bundles.",
        ],
    }, indent=2, ensure_ascii=False))
    return 1 if found else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows pipes default to a legacy code page
    raise SystemExit(main())
