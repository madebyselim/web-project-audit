#!/usr/bin/env python3
"""Read-only list of places worth reading first in a web project. Standard library only.

Looks for the patterns behind the most harmful common defects: tables without
row-level security, open database rules, server endpoints with no visible
authorization, records fetched by an ID from the request, values the client should
not choose, raw template output, and package scripts that can wipe a database. Every result is a LEAD. The check may
live elsewhere (middleware, wrapper, database policy), so read the code before
reporting anything. An empty list proves nothing.
Exit status: 0 no lead, 1 leads found, 2 usage error.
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
    ".git", ".hg", ".svn", "node_modules", "vendor", "dist", "build", "out", ".next", ".nuxt",
    ".output", ".svelte-kit", ".astro", ".vercel", ".netlify", ".cache", "coverage",
    "__pycache__", ".venv", "venv", "target", ".turbo", "playwright-report", "test-results",
}
JS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".mts", ".cts", ".vue", ".svelte", ".astro"}
PY, PHP, SQL = {".py"}, {".php"}, {".sql"}
RULES_FILES = {".rules"}
ANY = JS | PY | PHP
# Server templates and plain pages: raw output tags and inline scripts live here.
TEMPLATES = {".ejs", ".hbs", ".handlebars", ".mustache", ".njk", ".nunjucks", ".pug", ".jinja", ".jinja2", ".j2",
             ".twig", ".liquid", ".erb", ".html", ".htm"}
MAX_READ = 1_000_000
TEST_PATH = re.compile(r"(?i)(^|/)(tests?|__tests__|specs?|e2e|fixtures?|cypress|playwright|stories)/|\.(test|spec|stories)\.")

# id, file types, pattern, question to answer while reading the code
PATTERNS = [
    ("raw-html", JS | TEMPLATES, r"dangerouslySetInnerHTML|\bv-html\s*=|\{@html\b|\bset:html\s*=|\.innerHTML\s*\+?=(?!=)",
     "Can a user influence this HTML, and is it sanitized?"),
    ("unescaped-output", TEMPLATES, r"<%-(?!\s*(?:include|partial|body|contentFor)\b)|\{\{\{(?!\s*(?:body|yield)\b)|"
     r"\|\s*(?:safe|raw)\s*(?:\}\}|\|)|<%==|\braw\(|^\s*[\w.#-]*!=\s", "Can a user influence this value? The tag prints it without escaping."),
    ("secret-with-fallback", JS, r"process\.env\.(?!NEXT_PUBLIC_|VITE_)\w*(?:SECRET|PRIVATE|PASSWORD|TOKEN)\w*\s*(?:\|\||\?\?)\s*['\"][^'\"\n]+['\"]",
     "If the variable is missing, does the live site run with this known value?"),
    ("secret-with-fallback", PY, r"(?:environ\.get|getenv|config)\(\s*['\"]\w*(?:SECRET|PRIVATE|PASSWORD|TOKEN)\w*['\"]\s*,\s*(?:default\s*=\s*)?['\"][^'\"\n]+['\"]",
     "If the variable is missing, does the live site run with this known value?"),
    ("redirect-from-request", JS, r"\bredirect\([^;\n]*(?:\b(?:req|request)\.(?:query|body)\b|searchParams\.get\()",
     "Can a link send the visitor to another site after login? Allow local paths only."),
    ("redirect-from-request", PY, r"\b(?:redirect|RedirectResponse|HttpResponseRedirect)\([^\n]*\brequest\.(?:args|GET|POST|form|query_params)\b",
     "Can a link send the visitor to another site after login? Allow local paths only."),
    ("redirect-from-request", PHP, r"header\(\s*['\"]Location:[^;\n]*\$_(?:GET|POST|REQUEST)|\bredirect\([^;\n]*\$request->",
     "Can a link send the visitor to another site after login? Allow local paths only."),
    ("raw-sql", JS, r"\$queryRawUnsafe|\$executeRawUnsafe|\bsql\.raw\(|\bquery\(\s*`[^`]*\$\{",
     "Is any interpolated value user-controlled? Tagged templates are parameterized."),
    ("raw-sql", PY, r"\.(?:execute|raw)\(\s*(?:f['\"]|['\"][^'\"\n]*['\"]\s*(?:%|\.format|\+))",
     "Is any formatted value user-controlled?"),
    ("raw-sql", PHP, r"\b(?:DB::raw|whereRaw|selectRaw|orderByRaw)\(|(?:mysqli_query|->query)\([^;\n]*\$_(?:GET|POST|REQUEST)",
     "Does user input reach this query without binding?"),
    ("unescaped-output", PHP, r"\{!!|\becho\s+\$_(?:GET|POST|REQUEST)", "Is the value escaped or trusted?"),
    ("service-role-use", JS, r"SERVICE_ROLE|SUPABASE_SECRET_KEY|\bsb_secret_",
     "Does this code run only on the server, and does it check the caller first? This key bypasses row-level security."),
    ("jwt-not-verified", JS, r"\bjwt\.decode\(|\bjwtDecode\(|\bdecodeJwt\(",
     "Is a decoded but unverified token used for an access decision?"),
    ("jwt-not-verified", PY, r"verify_signature['\"]?\s*:\s*False", "Is an unverified token used for an access decision?"),
    ("tls-check-disabled", JS, r"rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED", "Does this reach production?"),
    ("tls-check-disabled", PY, r"\bverify\s*=\s*False", "Does this reach production?"),
    ("csrf-exempt", PY, r"@csrf_exempt", "Is this endpoint authenticated by cookies?"),
    ("unsafe-deserialization", PY, r"\bpickle\.loads?\(|\byaml\.load\((?![^)\n]*Safe)", "Can the input be untrusted?"),
    ("unsafe-deserialization", PHP, r"\bunserialize\(", "Can the input be untrusted?"),
    ("dynamic-code", ANY, r"\beval\(|\bnew Function\(", "Can the input be untrusted?"),
    ("shell-command", JS, r"\bexec(?:Sync)?\(\s*`[^`]*\$\{", "Is any interpolated value user-controlled?"),
    ("shell-command", PY, r"shell\s*=\s*True|\bos\.system\(", "Is any part of the command user-controlled?"),
    ("debug-on", PY, r"^\s*DEBUG\s*=\s*True|\bdebug\s*=\s*True", "Is this the production configuration?"),
    ("build-errors-hidden", JS, r"ignoreBuildErrors\s*:\s*true|ignoreDuringBuilds\s*:\s*true", "What do the hidden errors say?"),
    ("wildcard-image-host", JS, r"hostname\s*:\s*['\"]\*\*?['\"]", "Can anyone use this site as an image proxy?"),
    ("cors-any-origin", ANY, r"Access-Control-Allow-Origin['\"]?\s*[,:]\s*['\"]\*|\borigin\s*:\s*true\b|allow_origins\s*=\s*\[\s*['\"]\*",
     "Is the data public, and are credentials excluded?"),
    ("skipped-test", JS, r"\b(?:describe|it|test)\.(?:skip|only)\(", "Which behavior is not being tested?"),
    ("fail-open", JS, r"catch\s*(?:\([^)]*\))?\s*\{\s*return\s+(?:true|next\(\)|NextResponse\.next\(\))",
     "Does an error in this check let the request through?"),
    ("fail-open", JS, r"if\s*\(\s*!\s*(?:process\.env\.)?[\w.]*(?i:secret|signature|token|api_?key)\w*\s*\)\s*\{?\s*return\s+(?:true|next\(\))",
     "Is every request accepted when this value is missing?"),
    ("fail-open", PY, r"if\s+not\s+[\w.]*(?i:secret|signature|token|api_?key)\w*\s*:\s*\n?\s*return\s+True\b",
     "Is every request accepted when this value is missing?"),
    ("client-sent-value", JS, r"\b(?:formData|form|data|body)\.get\(\s*['\"](?:total|subtotal|amount|price|unit_?price|discount|role|is_?admin|paid)['\"]\s*\)|"
     r"\b(?:req|request)\.body\.(?:total|subtotal|amount|price|unit_?price|discount|role|is_?admin|paid)\b",
     "The client chooses this value. Is it recomputed or checked on the server?"),
    ("client-sent-value", PY, r"\brequest\.(?:form|json|POST|data)(?:\.get\(\s*|\[\s*)['\"](?:total|subtotal|amount|price|unit_?price|discount|role|is_?admin|paid)['\"]",
     "The client chooses this value. Is it recomputed or checked on the server?"),
    ("client-sent-value", PHP, r"(?:\$_POST\[\s*|\$request->(?:input|get|post)\(\s*)['\"](?:total|subtotal|amount|price|unit_?price|discount|role|is_?admin|paid)['\"]",
     "The client chooses this value. Is it recomputed or checked on the server?"),
    ("fail-open", PY, r"except[^\n]*:\s*\n\s*return True\b", "Does an error in this check let the request through?"),
    ("open-firebase-rule", RULES_FILES, r"allow\s+[\w,\s]+:\s*if\s+true", "Is this data meant to be public?"),
    ("login-only-firebase-rule", RULES_FILES, r"allow\s+[\w,\s]+:\s*if\s+request\.auth\s*!=\s*null\s*;",
     "Any signed-in user passes. Should ownership be checked?"),
]
COMPILED = [(i, ext, re.compile(p, re.M), q) for i, ext, p, q in PATTERNS]
SKIPPED_IN_TESTS = {"raw-html", "raw-sql", "service-role-use", "cors-any-origin", "tls-check-disabled",
                    "debug-on", "dynamic-code", "shell-command", "fail-open", "client-sent-value", "unescaped-output"}

# Calls that suggest an access check. Matched only after comments and strings are blanked, so that a
# "TODO: auth()" note or an outgoing Authorization header does not hide an open endpoint.
AUTH = re.compile(
    r"\bauth\(|\b(?:getUser|getClaims|getSession|getServerSession|getToken|currentUser|validateRequest|withAuth|"
    r"constructEvent|createHmac|timingSafeEqual|jwtVerify|protect|can)\(|\bCRON_SECRET\b|\bjwt\.verify\(|"
    r"\bsession\??\.user\b|\b(?:[iI]sAuthenticated|authorize\w*|authenticate\w*)\b|"
    r"\b(?:require|ensure|assert|check|verify|is|has)\w*(?:User|Auth|Session|Admin|Owner|Role|Permission|Access|Member|"
    r"Login|LoggedIn|Token|Signature)\w*\(")
AUTH_HEADER_READ = re.compile(
    r"(?i)headers(?:\(\)\)?)?\s*(?:\.get\(\s*['\"]authorization|\.authorization\b|\[\s*['\"]authorization)")
JS_NOISE = re.compile(r"(\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*')|//[^\n]*|/\*.*?\*/", re.S)
FILE_ACTION = re.compile(r"\A\s*(?:['\"]use strict['\"];?\s*)?['\"]use server['\"]")
INLINE_ACTION = re.compile(r"\{\s*['\"]use server['\"]")
DECLARATION = re.compile(
    r"(?m)^(export\s+)?(?:default\s+)?(?:async\s+)?(?:function\s*\*?\s*(\w+)|(?:const|let|var)\s+(\w+)\s*[=:]|class\s+(\w+))")
EXPORT_LIST = re.compile(r"\bexport\s*\{([^}]*)\}")
METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE"}
ROUTE_FILE = re.compile(r"(^|/)app/(?:.*/)?route\.(?:js|ts|mjs|mts)$")
PAGES_API = re.compile(r"(^|/)pages/api/.+\.(?:js|ts|mjs|mts)$")
KIT_SERVER = re.compile(r"(^|/)\+server\.(?:js|ts)$")
# app.delete("/x/:id", async (req, res) => ...): the handler follows the path, with no middleware between them.
BARE_ROUTE = re.compile(
    r"\b(?:app|router|api|server|fastify|\w+Router)\.(post|put|patch|delete)\(\s*(['\"`])([^'\"`\n]+)\2\s*,\s*"
    r"(?:async\s*)?(?:function\b|\([^()]*\)\s*(?::[^=]+)?=>|\w+\s*=>)")
ANY_ROUTE = re.compile(r"\b(?:app|router|api|server|fastify|\w+Router)\.(?:get|post|put|patch|delete|use|listen)\(")
# Not a guard: app.use(session(...)), which only loads a session, app.use("/auth", router), or a router by name.
GLOBAL_GUARD = re.compile(
    r"(?:\.use\(\s*(?!['\"`]|\w*[rR]oute)|\.addHook\()[^;\n]*"
    r"(?i:auth|jwt|login|protect|(?:require|check|verify|ensure)\w*session)")

# A record fetched by an ID from the request. Ownership words in the same statement clear it.
ID_LOOKUP = re.compile(
    r"\b(?:findByPk|findById\w*|findOne\w*|findUnique\w*|findFirst\w*|get|run|all|query|execute|eq|update\w*|delete\w*|destroy)"
    r"\([^;\n]{0,200}?(?:\b(?:req|request|ctx|c)\.(?:params|query|param)\b|\bparams\.\w*(?i:id)\b)")
OWNER_WORD = re.compile(r"(?i)user|owner|tenant|account|customer|member|author|session|\borg|team|company|workspace")
# app.use("/orders", requireLogin, require("./routes/orders")): the check protects the whole mounted file.
MOUNT = re.compile(r"\.(?:use|register|route)\(([^;\n]*)\)")
MOUNT_GUARD = re.compile(r"(?i)\b\w*(?:auth|login|loggedin|jwt|protect|admin)\w*\b")
REQUIRED = re.compile(r"\brequire\(\s*['\"](\.[^'\"]+)['\"]")
IMPORTED = re.compile(r"\b(?:import\s+(\w+)[^;\n]*?from\s*|(?:const|let|var)\s+(\w+)\s*=\s*require\(\s*)['\"](\.[^'\"]+)['\"]")
WRAPPED = re.compile(r"=\s*(?:await\s+)?([A-Za-z_]\w*)\s*\(")
DESTRUCTIVE = re.compile(
    r"(?i)\bdrop\s+(?:table|database|schema)\b|\btruncate\s+(?:table\s+)?\w|migrate\s+reset|--force-reset|\bdb:(?:drop|wipe|reset)|"
    r"migrate:(?:fresh|reset)|\bdropDatabase\(|sync\(\s*\{\s*force\s*:\s*true|\bdeleteMany\(\s*(?:\{\s*\})?\s*\)")
AUTOMATIC = re.compile(r"^(?:pre|post)?(?:test|build|start|dev|install|prepare|deploy)\b")
SCRIPT_FILE = re.compile(r"[\w./\\-]+\.(?:js|cjs|mjs|ts|mts|sql|sh|py)\b")

# Python: a decorated handler (Flask, FastAPI, Django REST) up to the next top-level statement.
PY_HANDLER = re.compile(r"(?m)^((?:@[^\n]*\n(?:[ \t)][^\n]*\n)*)+)(?:async )?def (\w+)\(")
PY_WRITES = re.compile(r"@[\w.]+\.(post|put|patch|delete)\(|\bmethods\s*=\s*[\[(][^\])]*['\"](POST|PUT|PATCH|DELETE)|@api_view\([^)]*['\"](POST|PUT|PATCH|DELETE)")
PY_AUTH = re.compile(
    r"(?i)login_required|jwt_required|permission|\brequire\w*|current_user|request\.user|get_current|is_authenticated|\bauth\w*|"
    r"compare_digest|\bhmac\b|construct_event|check_password|\bSecurity\(|user_passes_test|staff_member")
PY_FILE_GUARD = re.compile(r"\.before_request\b|\bdependencies\s*=\s*\[")
PY_LOOKUP = re.compile(
    r"\b(?:get_or_404|get_object_or_404|first_or_404)\(|\bsession\.get\(|\.objects\.get\(|\.filter(?:_by)?\([^\n]*\bid\s*=", re.I)
PY_OWNER = re.compile(r"(?i)current_user|request\.user|user_id|owner|tenant|customer|member|author|\bg\.user|account|company|abort\(403|HTTP_403|status_code\s*=\s*403")

NAME = r"((?:\"[^\"]+\"|\w+)(?:\s*\.\s*(?:\"[^\"]+\"|\w+))?)"
CREATE_TABLE = re.compile(rf"(?i)\bcreate\s+(?:unlogged\s+)?table\s+(?:if\s+not\s+exists\s+)?{NAME}")
DROP_TABLE = re.compile(rf"(?i)\bdrop\s+table\s+(?:if\s+exists\s+)?{NAME}")
RLS = re.compile(rf"(?i)\balter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?{NAME}\s+(enable|disable)\s+row\s+level\s+security")
POLICY = re.compile(r"(?is)\bcreate\s+policy\b[^;]*")
ALWAYS = re.compile(r"(?i)\b(?:using|with\s+check)\s*\((?:\s|\()*(?:true|1\s*=\s*1)(?:\s|\))*\)")
ANY_USER = re.compile(
    r"(?i)\b(?:using|with\s+check)\s*\((?:\s|\()*(?:auth\.role\(\)\s*=\s*'authenticated'|auth\.uid\(\)\s+is\s+not\s+null)(?:\s|\))*\)")
FOR_SELECT = re.compile(r"(?i)\bfor\s+select\b")
DEFINER = re.compile(r"(?i)\bsecurity\s+definer\b")
SEARCH_PATH = re.compile(r"(?i)\bset\s+search_path\b")
FUNCTION = re.compile(r"(?is)\bcreate\s+(?:or\s+replace\s+)?function\b.*?(?=\bcreate\s+(?:or\s+replace\s+)?function\b|\Z)")
GRANT_ANON = re.compile(r"(?i)\bgrant\s+(?:all|[^;]*\b(?:insert|update|delete)\b)[^;]*\bto\b[^;]*\banon\b")


def read(path: Path) -> str:
    try:
        if path.stat().st_size > MAX_READ:
            return ""
        raw = path.read_bytes()
    except OSError:
        return ""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", "ignore")
    return raw.decode("utf-8-sig", "ignore")


def line_of(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def blank_sql_comments(text: str) -> str:
    """Replace comments with spaces so that line numbers stay correct."""
    return re.sub(r"--[^\n]*|/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)


def table_name(raw: str) -> tuple[str, str]:
    parts = [p.strip().strip('"') for p in re.split(r"\s*\.\s*", raw)]
    parts = [p.lower() for p in parts]
    return (parts[0], parts[1]) if len(parts) == 2 else ("public", parts[0])


def sql_leads(files: list[tuple[str, str]], leads: list[dict]) -> None:
    """Follow tables through the migrations in file-name order, as they would run."""
    tables: dict[tuple[str, str], dict] = {}
    for rel, original in files:
        text = blank_sql_comments(original)
        events = [(m.start(), "create", m) for m in CREATE_TABLE.finditer(text)]
        events += [(m.start(), "drop", m) for m in DROP_TABLE.finditer(text)]
        events += [(m.start(), "rls", m) for m in RLS.finditer(text)]
        for position, kind, match in sorted(events, key=lambda e: e[0]):
            key = table_name(match.group(1))
            if kind == "create":
                tables.setdefault(key, {"file": rel, "line": line_of(text, position), "rls": False})
            elif kind == "drop":
                tables.pop(key, None)
            elif key in tables:
                tables[key]["rls"] = match.group(2).lower() == "enable"
        for match in POLICY.finditer(text):
            if ALWAYS.search(match.group(0)):
                reads = bool(FOR_SELECT.search(match.group(0)))
                leads.append({"id": "policy-always-true", "file": rel, "line": line_of(text, match.start()),
                              "question": "Is this data meant to be readable by everyone?" if reads
                              else "This policy allows writes with no condition. Who should be able to write?"})
            elif ANY_USER.search(match.group(0)):
                leads.append({"id": "policy-any-signed-in", "file": rel, "line": line_of(text, match.start()),
                              "question": "Anyone who creates an account passes. Should ownership be checked?"})
        for match in FUNCTION.finditer(text):
            if DEFINER.search(match.group(0)) and not SEARCH_PATH.search(match.group(0)):
                leads.append({"id": "security-definer-function", "file": rel, "line": line_of(text, match.start()),
                              "question": "It bypasses row-level security and sets no search_path. Who may execute it?"})
        for match in GRANT_ANON.finditer(text):
            leads.append({"id": "anon-write-grant", "file": rel, "line": line_of(text, match.start()),
                          "question": "Which row-level security policy limits what visitors can write?"})
    for (schema, table), info in sorted(tables.items()):
        if schema == "public" and not info["rls"]:
            leads.append({"id": "table-without-rls", "file": info["file"], "line": info["line"], "detail": table,
                          "question": "Row-level security is never enabled in these files. Is the table reachable "
                                      "through a public API, and is it enabled in the live database?"})


def blank_js(text: str, strings: bool) -> str:
    """Blank comments, and optionally quoted strings, keeping every position and line."""
    def replace(match: re.Match) -> str:
        if match.group(1) and not strings:
            return match.group(0)
        return re.sub(r"[^\n]", " ", match.group(0))
    return JS_NOISE.sub(replace, text)


def closing_brace(code: str, start: int) -> int:
    depth = 0
    for position in range(start, len(code)):
        depth += {"{": 1, "}": -1}.get(code[position], 0)
        if depth == 0:
            return position
    return len(code)


def guarded_files(sources: dict[str, str]) -> set[str]:
    """Router files that are mounted behind a login or role check in another file."""
    guarded = set()
    for rel, original in sources.items():
        text = blank_js(original, strings=False)
        names = {m.group(1) or m.group(2): m.group(3) for m in IMPORTED.finditer(text)}
        for match in MOUNT.finditer(text):
            parts = match.group(1).split(",")
            targets = REQUIRED.findall(parts[-1]) or [names[n] for n in re.findall(r"\w+", parts[-1]) if n in names]
            if not targets or not any(MOUNT_GUARD.search(re.sub(r"(['\"`]).*?\1", "", p)) for p in parts[:-1]):
                continue
            base = os.path.normpath(os.path.join(os.path.dirname(rel), targets[0])).replace(os.sep, "/")
            stem = re.sub(r"\.(?:js|ts|mjs|cjs|mts|cts)$", "", base)
            guarded.update(f for f in sources if re.sub(r"(?:/index)?\.\w+$", "", f) == stem)
    return guarded


def lookup_leads(rel: str, original: str, leads: list[dict]) -> None:
    code = blank_js(original, strings=False)
    seen = set()
    for match in ID_LOOKUP.finditer(code):
        start = max(code.rfind(";", 0, match.start()), code.rfind("{\n", 0, match.start())) + 1
        end = code.find(";", match.end())
        end = min(end if end >= 0 else len(code), match.end() + 400)
        line = line_of(code, match.start())
        if line not in seen and not OWNER_WORD.search(code, start, end):
            seen.add(line)
            leads.append({"id": "lookup-by-request-id", "file": rel, "line": line,
                          "question": "Can a signed-in user pass someone else's ID here? Fine for public records."})


def python_leads(rel: str, original: str, leads: list[dict]) -> None:
    # Blank comments, keeping lines. Strings stay, because routes and methods are strings.
    text = re.sub(r"(?m)(^|\s)#[^\n]*", lambda m: re.sub(r"[^\n]", " ", m.group(0)), original)
    file_guard = PY_FILE_GUARD.search(text)
    for match in PY_HANDLER.finditer(text):
        ending = re.compile(r"^(?=[^\s)#])", re.M).search(text, match.end())
        end = ending.start() if ending else len(text)
        head, body = match.group(1), text[match.start():end]
        writes = PY_WRITES.search(head)
        is_route = writes or re.search(r"@[\w.]+\.(?:route|get)\(|@api_view\(|@login_required", head)
        if writes and not file_guard and not PY_AUTH.search(body):
            leads.append({"id": "endpoint-no-visible-auth", "file": rel, "line": line_of(text, match.start()), "detail": match.group(2),
                          "question": "Is this endpoint meant to be public? If not, where is access checked? "
                                      "For a payment or webhook callback, where is the signature checked?"})
        if is_route and not file_guard and "login_required" in head + body and not PY_OWNER.search(body):
            lookup = PY_LOOKUP.search(body)
            if lookup:
                leads.append({"id": "lookup-by-request-id", "file": rel, "line": line_of(text, match.start() + lookup.start()),
                              "detail": match.group(2),
                              "question": "Can a signed-in user pass someone else's ID here? Fine for public records."})


def package_script_leads(folder: Path, rel: str, text: str, leads: list[dict]) -> None:
    """Scripts that run as part of ordinary commands and can wipe a database."""
    try:
        data = json.loads(text)
        scripts = data.get("scripts") if isinstance(data, dict) else None
    except ValueError:
        return
    if not isinstance(scripts, dict):
        return
    for name, command in scripts.items():
        if not (isinstance(command, str) and AUTOMATIC.match(name)):
            continue
        # Follow "npm run x" one step, then the script files that the command names.
        for other in re.findall(r"\b(?:npm|pnpm|yarn|bun)\s+(?:run\s+)?([\w:-]+)", command):
            command += " " + str(scripts.get(other, ""))
        found = bool(DESTRUCTIVE.search(command))
        for item in SCRIPT_FILE.findall(command):
            target = (folder / item).resolve()
            if folder in target.parents and target.is_file() and DESTRUCTIVE.search(read(target)):
                found = True
        if found:
            position = max(text.find(f'"{name}"'), 0)
            leads.append({"id": "destructive-script", "file": rel, "line": line_of(text, position), "detail": name,
                          "question": "Do not run it yet. It can delete data: which database does it point to?"})


def endpoint_leads(rel: str, original: str, leads: list[dict]) -> None:
    text = blank_js(original, strings=False)
    code = blank_js(original, strings=True)
    declared = []  # (start, end, name, exported)
    starts = list(DECLARATION.finditer(code))
    for index, match in enumerate(starts):
        end = starts[index + 1].start() if index + 1 < len(starts) else len(code)
        declared.append((match.start(), end, next(filter(None, match.groups()[1:]), ""), bool(match.group(1))))

    def direct(a: int, b: int) -> bool:
        return bool(AUTH.search(code, a, b) or AUTH_HEADER_READ.search(text, a, b))

    # A local helper that performs the check counts for the functions that call it.
    helpers = [name for a, b, name, _ in declared if name and direct(a, b)]
    by_helper = re.compile(r"\b(?:%s)\(" % "|".join(map(re.escape, helpers))) if helpers else None

    def checked(a: int, b: int) -> bool:
        return direct(a, b) or bool(by_helper and by_helper.search(code, a, b))

    def add(rule: str, position: int, detail: str, question: str) -> None:
        leads.append({"id": rule, "file": rel, "line": line_of(code, position), "detail": detail, "question": question})

    action = "Server Actions are public endpoints. Where are login, ownership, and input checked?"
    public = "Is this endpoint meant to be public? If not, where is access checked?"
    listed = {}  # exported name -> local name, from "export { handler as POST }"
    for match in EXPORT_LIST.finditer(code):
        for item in match.group(1).split(","):
            words = item.split()
            if words:
                listed[words[-1]] = words[0]
    exported = [(a, b, name) for a, b, name, is_exported in declared if is_exported]
    for name, local in listed.items():
        exported += [(a, b, name) for a, b, other, _ in declared if other == local]

    if FILE_ACTION.search(text):
        for a, b, name in exported:
            if not checked(a, b):
                add("server-action-no-visible-auth", a, name, action)
    else:
        for match in INLINE_ACTION.finditer(text):
            if not checked(match.start(), closing_brace(code, match.start())):
                add("server-action-no-visible-auth", match.start(), "inline action", action)
    if ROUTE_FILE.search(rel) or KIT_SERVER.search(rel):
        for a, b, name in exported:
            if name in METHODS and not checked(a, b):
                wrapper = WRAPPED.search(code[a:b].split("\n", 1)[0])
                if wrapper and wrapper.group(1) != "async":
                    add("endpoint-no-visible-auth", a, f"{name}, wrapped by {wrapper.group(1)}",
                        f"Does {wrapper.group(1)} check access? Read it before reporting.")
                else:
                    add("endpoint-no-visible-auth", a, name, public)
    elif PAGES_API.search(rel) and not checked(0, len(code)):
        add("endpoint-no-visible-auth", 0, "", public)
    if not GLOBAL_GUARD.search(text):
        for match in BARE_ROUTE.finditer(text):
            following = ANY_ROUTE.search(code, match.end())
            if not checked(match.start(), following.start() if following else len(code)):
                add("endpoint-no-visible-auth", match.start(), f"{match.group(1).upper()} {match.group(3)}", public)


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
    parser.add_argument("--per-rule", type=int, default=25, help="locations listed for each rule")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not root.is_dir():
        parser.error(f"Not a directory: {root}")

    leads: list[dict] = []
    sql: list[tuple[str, str]] = []
    sources: dict[str, str] = {}
    scanned = 0
    agent_skills: list[str] = []
    for folder, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = split_agent_skills(root, folder, sorted(d for d in dirs if d not in SKIP_DIRS), agent_skills)
        for name in sorted(files):
            path = Path(folder) / name
            suffix = path.suffix.lower()
            if name == "package.json" and not path.is_symlink():
                package_script_leads(Path(folder), path.relative_to(root).as_posix(), read(path), leads)
                continue
            if path.is_symlink() or suffix not in ANY | SQL | RULES_FILES | TEMPLATES or name.endswith((".min.js", ".d.ts")):
                continue
            text = read(path)
            if not text:
                continue
            scanned += 1
            rel = path.relative_to(root).as_posix()
            if suffix in SQL:
                sql.append((rel, text))
                continue
            in_test = bool(TEST_PATH.search(rel))
            for rule, extensions, pattern, question in COMPILED:
                if suffix not in extensions or (in_test and rule in SKIPPED_IN_TESTS):
                    continue
                for match in pattern.finditer(text):
                    leads.append({"id": rule, "file": rel, "line": line_of(text, match.start()), "question": question})
            if suffix in PY and not in_test:
                python_leads(rel, text, leads)
            if suffix in JS and not in_test:
                sources[rel] = text
    guarded = guarded_files(sources)
    for rel, text in sources.items():
        lookup_leads(rel, text, leads)
        if rel not in guarded:
            endpoint_leads(rel, text, leads)
    sql_leads(sorted(sql), leads)

    counts = Counter(lead["id"] for lead in leads)
    shown: Counter[str] = Counter()
    listed = []
    for lead in sorted(leads, key=lambda x: (x["id"], x["file"], x["line"])):
        shown[lead["id"]] += 1
        if shown[lead["id"]] <= args.per_rule:
            listed.append(lead)
    print(json.dumps({
        "root": str(root), "files_scanned": scanned, "lead_counts": dict(counts.most_common()),
        "leads": listed, "leads_not_listed": len(leads) - len(listed), "skipped_agent_skills": agent_skills[:50],
        "notes": [
            "Leads, not findings. Read the code and look for a check elsewhere before reporting.",
            "SQL files show what was written, not what the live database has.",
            "A visible check only hides the lead. It can still be the wrong check, for example login without ownership.",
            "An empty list does not mean the project is safe.",
        ] + ([] if scanned else ["NO FILE WAS SCANNED: no source type that this script knows was found."])
        + ([f"Mounted behind a login or role check elsewhere, so not listed as open: {', '.join(sorted(guarded))}"]
           if guarded else []),
    }, indent=2, ensure_ascii=False))
    return 1 if leads else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows pipes default to a legacy code page
    raise SystemExit(main())
