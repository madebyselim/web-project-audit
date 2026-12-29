"""Tests for the bundled scripts. Run: python -m unittest discover -s tests

Fake credentials are assembled at run time, so this file holds nothing that
looks like a real key to a secret scanner.
"""
from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "web-project-audit" / "scripts"
TOKEN = "A1b2C3d4E5f6G7h8I9j0"


def run(script: str, *args: str) -> tuple[int, dict, str]:
    # Without PYTHON* variables the child uses the system code page, as it does for users.
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    done = subprocess.run([sys.executable, str(SCRIPTS / script), *args], capture_output=True, env=env, timeout=60)
    out = done.stdout.decode("utf-8")
    return done.returncode, json.loads(out) if out.strip() else {}, done.stderr.decode("utf-8", "replace")


def jwt(payload: dict) -> str:
    def part(data: dict) -> str:
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")
    return f'{part({"alg": "HS256", "typ": "JWT"})}.{part(payload)}.{TOKEN}'


class Case(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def write(self, name: str, text: str, encoding: str = "utf-8") -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding=encoding)


class SecretScan(Case):
    def types(self) -> list[str]:
        code, data, error = run("secret_scan.py", "--root", str(self.root))
        self.assertIn(code, (0, 1), error)
        self.assertNotIn(TOKEN, json.dumps(data), "a value was printed")
        self.assertEqual(code, 1 if data["matches"] else 0)
        return [m["type"] for m in data["matches"]]

    def test_every_secret_on_one_minified_line(self):
        self.write("dist/a.js", f'x="AKIA{"ABCDEFGH12345678"}";y="sk_live_{TOKEN}";z="sk-ant-{TOKEN}{TOKEN}"')
        self.assertEqual(self.types(), ["AWS access key id", "Stripe live secret key", "Anthropic API key"])

    def test_placeholder_does_not_hide_a_real_value_after_it(self):
        self.write("a.js", f'a={{password:"your_password_here"}},b={{password:"{TOKEN}"}}')
        self.assertEqual(self.types(), ["hard-coded credential assignment"])

    def test_utf16_env_file(self):
        self.write(".env", f"STRIPE=sk_live_{TOKEN}\n", "utf-16")
        self.assertEqual(self.types(), ["Stripe live secret key"])

    def test_documentation_values_are_ignored(self):
        self.write("README.md", "AKIA" + "IOSFODNN7EXAMPLE\npostgres://user:${PASSWORD}@db.host/x\nsifre: 'buraya_yazin'")
        self.assertEqual(self.types(), [])

    def test_jwt_role_is_named(self):
        self.write("a.ts", f'a="{jwt({"role": "anon"})}"\nb="{jwt({"role": "service_role"})}"\nc="{jwt({"sub": "1"})}"')
        kinds = self.types()
        self.assertIn("anon", kinds[0])
        self.assertIn("service_role", kinds[1])
        self.assertIn("no Supabase role", kinds[2])

    def test_connection_strings(self):
        self.write("a.py", f'A="postgres://app:{TOKEN}@db.example.com/x"\nB="postgres://app:{TOKEN}@localhost:5432/x"')
        kinds = self.types()
        self.assertEqual(kinds[0], "connection string with password")
        self.assertIn("local host", kinds[1])

    def test_public_env_names_are_not_reported(self):
        self.write(".env", "NEXT_PUBLIC_SITE_KEY=abcdefghijkl\nSUPABASE_ANON_KEY=abcdefghijkl\nSESSION_SECRET=abcdefghijkl\n")
        self.assertEqual(self.types(), ["value set in env file (a leak only if tracked or deployed)"])

    def test_secret_in_public_variable_name(self):
        self.write("a.ts", "process.env.NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY")
        self.assertEqual(self.types(), ["secret in a client-exposed variable name"])

    def test_single_file_and_missing_path(self):
        self.write("report.md", f"sk_live_{TOKEN}")
        code, data, _ = run("secret_scan.py", "--root", str(self.root / "report.md"))
        self.assertEqual((code, data["matches"][0]["file"]), (1, "report.md"))
        self.assertEqual(run("secret_scan.py", "--root", str(self.root / "none"))[0], 2)

    def test_long_lines_stay_fast(self):
        self.write("big.js", "a-b_c1" * 300_000 + "\n" + "redis:" * 100_000 + "\n" + "eyJ" * 200_000)
        started = time.monotonic()
        self.types()
        self.assertLess(time.monotonic() - started, 30)


class StaticHtml(Case):
    HEAD = ('<html lang="tr"><head><title>{t}</title><meta name="description" content="d">'
            '<meta name="viewport" content="width=device-width"></head><body><h1>x</h1>{b}</body></html>')

    def page(self, name: str, body: str, title: str = "") -> None:
        self.write(name, self.HEAD.format(t=title or name, b=body))

    def rules(self) -> dict[str, list[str]]:
        code, data, error = run("static_html_check.py", "--root", str(self.root))
        self.assertIn(code, (0, 1), error)
        result: dict[str, list[str]] = {}
        for issue in data["site"] + [i for f in data["files"] for i in f["issues"]]:
            result.setdefault(issue["rule"], []).append(issue["detail"])
        self.assertEqual(code, 1 if result else 0)
        return result

    def test_clean_page_has_no_issue(self):
        self.write("robots.txt", "User-agent: *\nDisallow: /admin/\nSitemap: https://a.test/sitemap.xml")
        (self.root / "img").mkdir()
        (self.root / "img/a.png").write_bytes(b"\x89PNG\r\n\x1a\n0000")
        self.write("hakkimizda.html", self.HEAD.format(t="h", b='<h2 id="b">x</h2>'))
        self.page("index.html", '<a href="/hakkimizda#b">Hakkımızda</a><a href="?s=1">s</a><a href="tel:+90">t</a>'
                                '<img src="img/a.png" srcset="img/a.png 1x, /img/a.png 2x" alt="">'
                                '<a href="/"><svg><title>Ana sayfa</title></svg></a><a href="#/route">r</a>'
                                '<label>Ad <input name="ad"></label>'
                                '<script type="application/ld+json">{"@type":"Organization"}</script>'
                                '<script>var a = "lorem ipsum";</script>')
        self.assertEqual(self.rules(), {})

    def test_file_name_case(self):
        self.write("img/Logo.png", "x")
        self.page("a.html", '<img alt="l" src="img/logo.png">')
        self.assertIn("link-case-mismatch", self.rules())

    def test_base_href_and_parent_links(self):
        self.page("app/p.html", "")
        self.page("a.html", '<a href="p.html">p</a>')
        self.write("b.html", self.HEAD.format(t="b", b='<a href="p.html">p</a><a href="../../app/p.html">q</a>')
                   .replace("<head>", '<head><base href="/app/">'))
        self.assertEqual(self.rules(), {"broken-local-link": ["p.html"]})  # only a.html, which has no base

    def test_malformed_and_odd_links_do_not_crash(self):
        self.page("a.html", '<a href="http://[bad">x</a><a href="a%00b">y</a><a href="q|*<.html">z</a><a href="{{ url }}">t</a>')
        rules = self.rules()
        self.assertEqual(len(rules["malformed-url"]), 1)
        self.assertEqual(len(rules["broken-local-link"]), 2)

    def test_unicode_names_in_piped_output(self):
        self.page("日本-şğ.html", '<img src="yok-ı.png" alt="">')
        self.assertEqual(self.rules()["broken-local-link"], ["yok-ı.png"])

    def test_development_leftovers(self):
        self.page("a.html", '<a href="http://localhost:3000/x">l</a><p>Lorem ipsum dolor</p>'
                            '<img alt="" src="http://a.test/x.png"><a href="http://a.test/">h</a>')
        rules = self.rules()
        self.assertEqual(rules["localhost-url"], ["http://localhost:3000"])
        self.assertIn("placeholder-text", rules)
        self.assertEqual(len(rules["mixed-content"]), 1)
        self.assertEqual(len(rules["insecure-http-link"]), 1)

    def test_language_and_json_ld(self):
        text = "Sağlıklı yaşam için doğru ürünleri şimdi keşfedin, ışığı görün. " * 6
        self.write("a.html", self.HEAD.format(t="a", b=f"<p>{text}</p>").replace('lang="tr"', 'lang="en"'))
        self.page("b.html", f'<p>{text}</p><script type="application/ld+json">{{"a": 1,}}</script>')
        rules = self.rules()
        self.assertEqual(len(rules["lang-mismatch"]), 1)
        self.assertEqual(len(rules["invalid-json-ld"]), 1)

    def test_robots(self):
        self.page("index.html", "")
        self.write("robots.txt", "User-agent: BadBot\nDisallow: /\n\nUser-agent: *\nDisallow:\nSitemap: https://a.test/s.xml")
        self.assertEqual(self.rules(), {})
        self.write("robots.txt", "User-agent: *\nDisallow: /")
        self.assertIn("robots-blocks-everything", self.rules())

    def test_accessibility_rules(self):
        self.page("a.html", '<button><svg></svg></button><input name="q"><iframe src="https://a.test/"></iframe>'
                            '<h4>s</h4><i id="d"></i><i id="d"></i><a href="#none">n</a><b tabindex="3">b</b>')
        self.assertLessEqual({"control-without-name", "field-without-label", "iframe-without-title", "positive-tabindex",
                              "heading-level-skipped", "duplicate-id", "broken-anchor"}, set(self.rules()))

    def test_forms_consent_and_fake_images(self):
        self.write("img/k.jpg", "not a real image")
        (self.root / "img/ok.jpg").write_bytes(b"\x89PNG\r\n\x1a\n0000")  # wrong extension, but browsers show it
        self.write("views/a.ejs", "<p><%- q %></p>")
        self.page("a.html", '<form><label>Ad <input id="ad"></label><label><input type="checkbox" name="k" checked> izin</label></form>'
                            '<form action="/send"><label>E <input name="e"></label></form><label>Ara <input></label>'
                            '<img alt="" src="img/k.jpg"><img alt="" src="img/ok.jpg">')
        self.assertEqual(self.rules(), {
            "form-without-action": ["find the script that sends it, and check that it really does"],
            "field-without-name": ["ad"], "prechecked-box": ["not valid as consent; confirm what it is for"],
            "not-an-image": ["img/k.jpg"]})
        self.assertEqual(run("static_html_check.py", "--root", str(self.root))[1]["templates_not_checked"], ["views/a.ejs"])

    def test_form_that_posts_to_its_own_address(self):
        self.page("a.html", '{% if e %}x{% endif %}<form method="post"><label>A <input name="a"></label></form>')
        self.page("b.html", '<form method="post"><label>A <input name="a"></label></form>')
        self.assertEqual(len(self.rules()["form-without-action"]), 1)


class Inventory(Case):
    def test_incomplete_copy_and_schema_in_code(self):
        def inventory() -> dict:
            return run("project_inventory.py", "--root", str(self.root))[1]

        self.write("package.json", '{"dependencies":{"next":"^16.0.0"}}')
        self.write("app/api/a/route.ts", 'import { db } from "@/lib/db"')
        self.write("scripts/setup.js", 'db.exec("CREATE TABLE orders (id INTEGER)")')
        warnings = " ".join(inventory()["warnings"])
        self.assertIn("no page file was found", warnings)
        self.assertIn("no tsconfig.json", warnings)
        self.assertEqual(inventory()["database_files"], ["scripts/setup.js"])
        self.write("app/(shop)/page.tsx", "")
        self.write("tsconfig.json", "{}")
        self.assertNotIn("copy may be incomplete", " ".join(inventory()["warnings"]))

    def test_python_requirements(self):
        self.write("requirements.txt", "# web\nFlask==3.1.0\nuvicorn[standard]==0.30.1 ; python_version > '3.8'\nrequests>=2\n-r dev.txt\n")
        data = run("project_inventory.py", "--root", str(self.root))[1]
        self.assertEqual(data["installed_versions"], [{"file": "requirements.txt", "versions": {"Flask": ["3.1.0"], "uvicorn": ["0.30.1"]}}])
        self.assertEqual((data["manifests"][0]["dependency_count"], data["manifests"][0]["unpinned"]), (3, ["requests"]))
        self.assertNotIn("lockfile", " ".join(data["warnings"]))

    def test_versions_env_names_and_database_files(self):
        self.write("package.json", '{"dependencies":{"next":"^15.0.0"},"scripts":{"build":"next build"}}')
        self.write("package-lock.json", json.dumps({"packages": {
            "": {}, "node_modules/next": {"version": "15.0.3"}, "node_modules/x/node_modules/next": {"version": "14.1.0"}}}))
        self.write("web/pnpm-lock.yaml", "packages:\n\n  next@15.1.2(react@19.0.0):\n    x: y\n  '@supabase/ssr@0.5.1':\n")
        self.write("old/yarn.lock", '"next@^13.0.0", next@13:\n  version "13.4.1"\n')
        self.write("supabase/migrations/1.sql", "create table a();")
        self.write("app/日本.ts", 'const { DATABASE_URL, PORT: p = 3000 } = process.env\nimport { API_KEY } from "$env/static/private"\nprocess.env.OTHER')
        self.write(".env.local", "HIDDEN_NAME=1")
        self.write("vendor/x.php", "")
        code, data, error = run("project_inventory.py", "--root", str(self.root))
        self.assertEqual(code, 0, error)
        versions = {i["file"]: i["versions"] for i in data["installed_versions"]}
        self.assertEqual(versions["package-lock.json"], {"next": ["14.1.0", "15.0.3"]})
        self.assertEqual(versions["web/pnpm-lock.yaml"], {"@supabase/ssr": ["0.5.1"], "next": ["15.1.2"]})
        self.assertEqual(versions["old/yarn.lock"], {"next": ["13.4.1"]})
        self.assertEqual(data["env_variable_names"], ["API_KEY", "DATABASE_URL", "OTHER", "PORT"])
        self.assertEqual(data["database_files"], ["supabase/migrations/1.sql"])
        self.assertEqual(data["skipped_directories"], ["vendor"])


class RiskLeads(Case):
    def leads(self) -> dict[str, list[dict]]:
        code, data, error = run("risk_leads.py", "--root", str(self.root))
        self.assertIn(code, (0, 1), error)
        result: dict[str, list[dict]] = {}
        for lead in data["leads"]:
            result.setdefault(lead["id"], []).append(lead)
        return result

    def test_row_level_security_across_migrations(self):
        self.write("supabase/migrations/1.sql", '-- create table ghost ();\ncreate table orders (id int);\n'
                   'create table if not exists public."profiles" (id int);\ncreate table private.audit (id int);\ncreate table old (id int);')
        self.write("supabase/migrations/2.sql", "alter table public.profiles enable row level security;\ndrop table old;\n"
                   "create policy a on profiles for select using (true);\ncreate policy b on profiles for all using ( true );")
        leads = self.leads()
        self.assertEqual([(i["detail"], i["line"]) for i in leads["table-without-rls"]], [("orders", 2)])
        self.assertEqual(["writes" in i["question"] for i in leads["policy-always-true"]], [False, True])

    def test_functions_and_grants(self):
        self.write("a.sql", "create function f() returns int language sql security definer as $$ select 1 $$;\n"
                   "create function g() returns int language sql security definer set search_path = '' as $$ select 1 $$;\n"
                   "grant select on public.a to anon;\ngrant all on public.a to anon, authenticated;")
        leads = self.leads()
        self.assertEqual([i["line"] for i in leads["security-definer-function"]], [1])
        self.assertEqual([i["line"] for i in leads["anon-write-grant"]], [4])

    def test_endpoints(self):
        self.write("app/actions.ts", '"use server"\nexport async function del(id) { await db.delete(id) }')
        self.write("app/safe.ts", '"use server"\nexport async function del(id) { const s = await auth(); }')
        self.write("src/app/api/orders/route.ts", "export async function POST(r) {}\nexport async function GET(r) {}")
        self.write("app/api/hook/route.ts", "export async function POST(r) { stripe.webhooks.constructEvent() }")
        self.write("src/routes/api/+server.ts", "export async function DELETE() {}")
        leads = self.leads()
        self.assertEqual([i["file"] for i in leads["server-action-no-visible-auth"]], ["app/actions.ts"])
        self.assertEqual([(i["file"], i["detail"]) for i in leads["endpoint-no-visible-auth"]],
                         [("src/app/api/orders/route.ts", "POST"), ("src/app/api/orders/route.ts", "GET"),
                          ("src/routes/api/+server.ts", "DELETE")])

    def details(self, rule: str) -> list[str]:
        return [i["detail"] for i in self.leads().get(rule, [])]

    def test_words_that_only_look_like_a_check(self):
        self.write("app/api/a/route.ts", "export async function POST(r) { return fetch(u, {headers: {Authorization: `Bearer ${k}`}}) }")
        self.write("app/api/b/route.ts", "// TODO: auth()\nexport async function POST(r) { /* requireUser() */ }")
        self.write("app/api/c/route.ts", "export async function POST(r) { const m = 'auth() authorize' }")
        self.write("app/api/d/route.ts", "const h = async () => {}\nexport { h as GET, h as POST }")
        self.assertEqual(self.details("endpoint-no-visible-auth"), ["POST", "POST", "POST", "GET", "POST"])

    def test_each_action_is_judged_alone(self):
        self.write("app/act.ts", '"use server"\nasync function guard() { await auth() }\nexport async function a() { await auth() }\n'
                                 "export async function b() { await db.del() }\nexport async function c() { await guard() }")
        self.assertEqual(self.details("server-action-no-visible-auth"), ["b"])

    def test_inline_action(self):
        self.write("app/page.tsx", 'export default function P() {\n  async function s(f) { "use server"; await db.del(f) }\n'
                                   '  async function t(f) { "use server"; await requireUser() }\n}')
        self.assertEqual(self.details("server-action-no-visible-auth"), ["inline action"])

    def test_real_checks_stay_quiet(self):
        self.write("app/api/cron/route.ts", "export async function GET(r) { if (r.headers.get('authorization') !== x) return no }")
        self.write("app/api/own/route.ts", "export async function PUT(r) { const s = await getServerSession(); }")
        self.write("lib/client.ts", "export async function save() { return 1 }")
        self.assertEqual(self.leads(), {})

    def test_express_routes(self):
        self.write("a.js", "app.delete('/u/:id', async (req, res) => { del() })\napp.post('/ok', requireLogin, (req, res) => {})\n"
                           "app.post('/in', (req, res) => { if (!isAuthenticated(req)) return })")
        self.write("b.js", "app.use(passport.authenticate('jwt'))\napp.delete('/u/:id', async (req, res) => { del() })")
        self.assertEqual(self.details("endpoint-no-visible-auth"), ["DELETE /u/:id"])

    def test_disguised_open_policies(self):
        self.write("a.sql", "create policy a on t for all using (1=1);\ncreate policy b on t for all using ((true));\n"
                            "create policy c on t for all using (auth.uid() is not null);\ncreate policy d on t for all using (auth.uid() = user_id);")
        self.assertEqual({k: [i["line"] for i in v] for k, v in self.leads().items()},
                         {"policy-always-true": [1, 2], "policy-any-signed-in": [3]})

    def test_code_patterns(self):
        self.write("a.tsx", "<div dangerouslySetInnerHTML={{__html: x}} />\nif (el.innerHTML == '') {}\ntry {} catch (e) { return true }")
        self.write("q.ts", "await prisma.$queryRaw`select ${id}`\nawait prisma.$queryRawUnsafe(s)")
        self.write("a.test.ts", "it.skip('x')\nel.innerHTML = 1")
        self.write("s.py", 'cur.execute(f"select {x}")\ncur.execute("select %s", (x,))\nDEBUG = True')
        self.write("firestore.rules", "allow read, write: if true;\nallow read: if request.auth != null;")
        self.assertEqual({k: len(v) for k, v in self.leads().items()}, {
            "raw-html": 1, "fail-open": 1, "raw-sql": 2, "skipped-test": 1, "debug-on": 1,
            "open-firebase-rule": 1, "login-only-firebase-rule": 1})

    def test_mounted_guard_protects_the_router_file(self):
        for name in ("orders", "open", "late"):
            self.write(f"routes/{name}.js", "router.post('/', (req, res) => { save() })")
        self.write("server.js", 'const late = require("./routes/late")\napp.use(session({ secret: s }))\napp.use("/auth", x)\n'
                                'app.use("/orders", requireLogin, require("./routes/orders"))\napp.use("/open", express.json(), require("./routes/open"))\n'
                                "app.use('/late', ensureAuth, late)\napp.post('/raw', (req, res) => { save() })")
        self.assertEqual([i["file"] for i in self.leads()["endpoint-no-visible-auth"]], ["routes/open.js", "server.js"])

    def test_wrapper_is_named(self):
        self.write("app/api/a/route.ts", "export const GET = adminOnly(async () => {\n  return 1\n})\nexport const POST = async (r) => { save() }")
        self.assertEqual(self.details("endpoint-no-visible-auth"), ["GET, wrapped by adminOnly", "POST"])

    def test_lookup_by_request_id(self):
        self.write("a.js", "const a = await Invoice.findByPk(req.params.id);\nconst b = db.prepare('SELECT * FROM o WHERE id = ?').get(req.params.id);\n"
                           "const c = await o.findFirst({ where: { id: params.id, userId: s.id } });\n"
                           "const d = db.prepare('SELECT * FROM o WHERE id = ? AND user_id = ?').get(req.params.id, me);\nconst e = map.get(key);")
        self.assertEqual([i["line"] for i in self.leads()["lookup-by-request-id"]], [1, 2])

    def test_values_the_client_should_not_choose(self):
        self.write("a.ts", 'const t = Number(formData.get("total"));\nconst r = req.body.role;\nconst n = formData.get("name");\nconst q = req.body.quantity;')
        self.write("a.py", 'p = request.form["price"]\nq = request.json.get("qty")')
        self.write("a.php", '<?php $a = $request->input("amount"); $b = $_POST["name"];')
        self.assertEqual([(i["file"], i["line"]) for i in self.leads()["client-sent-value"]],
                         [("a.php", 1), ("a.py", 1), ("a.ts", 1), ("a.ts", 2)])

    def test_missing_secret_accepts_everyone(self):
        self.write("a.js", "if (!secret) return true;\nif (!process.env.HOOK_SECRET) { return next() }\nif (!secret) return false;\nif (!user) return true;")
        self.write("a.py", "if not webhook_secret:\n    return True")
        self.assertEqual([(i["file"], i["line"]) for i in self.leads()["fail-open"]], [("a.js", 1), ("a.js", 2), ("a.py", 1)])

    def test_raw_template_output(self):
        self.write("a.ejs", "<%- include('head') %>\n<%= q %>\n<%- q %>")
        self.write("a.hbs", "{{ q }}\n{{{ q }}}\n{{{body}}}")
        self.write("a.html", "{{ q|safe }}\n<script>el.innerHTML = q</script>")
        leads = self.leads()
        self.assertEqual([(i["file"], i["line"]) for i in leads["unescaped-output"]], [("a.ejs", 3), ("a.hbs", 2), ("a.html", 1)])
        self.assertEqual([(i["file"], i["line"]) for i in leads["raw-html"]], [("a.html", 2)])

    def test_package_scripts_that_wipe_data(self):
        self.write("scripts/reset.js", 'db.exec("DROP TABLE IF EXISTS orders")')
        self.write("scripts/ok.js", "run()")
        self.write("package.json", '{"scripts": {\n"test": "node scripts/reset.js && node --test",\n"build": "node scripts/ok.js",\n'
                                   '"pretest": "npm run wipe",\n"wipe": "prisma migrate reset -f",\n"start": "node ../out.js"}}')
        self.assertEqual(sorted(self.details("destructive-script")), ["pretest", "test"])

    def test_python_endpoints(self):
        self.write("api.py", '@router.post("/items")\nasync def add(item: Item):\n    return save(item)\n\n'
                             '@router.delete("/items/{id}")\nasync def drop(id: int, user=Depends(get_current_user)):\n    return remove(id)\n\n'
                             '@router.get("/items")\nasync def items():\n    return []\n')
        self.write("web.py", '@app.route("/hook", methods=["GET", "POST"])\ndef hook():\n    # login_required\n    return ""\n\n'
                             '@app.route("/belge/<int:i>")\n@login_required\ndef belge(i):\n    d = Document.query.get_or_404(i)\n    return d.body\n\n'
                             '@app.route("/benim/<int:i>")\n@login_required\ndef benim(i):\n    d = Document.query.filter_by(id=i, user_id=current_user.id).first()\n    return d.body\n')
        self.write("panel.py", '@panel.before_request\ndef guard():\n    check()\n\n@panel.post("/sil")\ndef sil():\n    return ""\n')
        leads = self.leads()
        self.assertEqual([(i["file"], i["detail"]) for i in leads["endpoint-no-visible-auth"]], [("api.py", "add"), ("web.py", "hook")])
        self.assertEqual([(i["line"], i["detail"]) for i in leads["lookup-by-request-id"]], [(9, "belge")])

    def test_secret_fallback_and_open_redirect(self):
        self.write("a.py", 'K = os.environ.get("SECRET_KEY", "dev")\nK = os.environ.get("SECRET_KEY")\nP = os.getenv("PORT", "80")\nreturn redirect(request.args.get("next"))')
        self.write("a.js", 'const s = process.env.JWT_SECRET || "abc";\nconst t = process.env.JWT_SECRET;\nres.redirect(req.query.next);\nres.redirect("/");')
        leads = self.leads()
        self.assertEqual([(i["file"], i["line"]) for i in leads["secret-with-fallback"]], [("a.js", 1), ("a.py", 1)])
        self.assertEqual([(i["file"], i["line"]) for i in leads["redirect-from-request"]], [("a.js", 3), ("a.py", 4)])

    def test_says_when_nothing_was_scanned(self):
        self.write("a.txt", "x")
        self.assertIn("NO FILE WAS SCANNED", json.dumps(run("risk_leads.py", "--root", str(self.root))[1]))

    def test_nothing_to_report(self):
        self.write("a.ts", "export const a = 1")
        self.assertEqual(run("risk_leads.py", "--root", str(self.root))[0], 0)


class Handler(BaseHTTPRequestHandler):
    seen: list[str] = []

    def do_GET(self):
        Handler.seen.append(f"{self.command} {self.path}")
        pages = {
            "/": (302, {"Location": "/home?token=hidden"}, b""),
            "/home?token=hidden": (200, {"Content-Type": "text/html", "Set-Cookie": "sid=private-value; HttpOnly; Path=/"},
                                   '<html lang="tr"><title> Başlık </title><script src="https://cdn.test/a.js"></script><h1>a b</h1>'.encode()),
            "/robots.txt": (200, {"Content-Type": "text/plain"}, b"User-agent: *\nDisallow: /\n"),
            "/sitemap.xml": (200, {}, b"<urlset><url><loc>a</loc></url></urlset>"),
        }
        status, headers, body = pages.get(self.path, (200, {}, b"home"))
        self.send_response(status)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class LiveSite(unittest.TestCase):
    def test_local_server(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        code, data, error = run("live_site_check.py", "--url", f"http://127.0.0.1:{server.server_port}/")
        self.assertEqual(code, 0, error)
        text = json.dumps(data)
        self.assertNotIn("private-value", text)
        self.assertNotIn("hidden", text)
        self.assertEqual([s["status"] for s in data["redirect_chain"]], [302, 200])
        self.assertEqual(data["html"]["title"], "Başlık")
        self.assertEqual(data["html"]["third_party_hosts"], ["cdn.test"])
        self.assertEqual(data["page"]["cookies_on_first_visit"], [
            {"name": "sid", "secure": False, "http_only": True, "same_site": None, "persistent": False}])
        self.assertEqual(data["robots_txt"]["disallow_all_lines"], 1)
        self.assertEqual(data["sitemap"]["url_entries"], 1)
        self.assertTrue(data["missing_page"]["soft_404"])
        self.assertEqual(len(Handler.seen), 5)
        self.assertTrue(all(s.startswith("GET ") for s in Handler.seen))

    def test_unreachable_and_bad_input(self):
        code, data, _ = run("live_site_check.py", "--url", "http://127.0.0.1:9/", "--timeout", "3")
        self.assertEqual(code, 1)
        self.assertIn("error", data)
        self.assertEqual(run("live_site_check.py", "--url", "ftp://a.test")[0], 2)


class InstalledInsideProject(Case):
    """Many agents keep skills in the project. Their files must not appear as defects of the project."""

    def test_agent_skills_are_left_out_and_named(self):
        shutil.copytree(SCRIPTS.parent, self.root / ".agents/skills/web-project-audit")
        self.write(".claude/skills/team/other/SKILL.md", "---\nname: other\n---")
        self.write(".claude/skills/team/other/run.js", "app.get('/x', (q, r) => r.send(eval(q.query.a)))")
        self.write("index.html", "<!doctype html><html><body><a href='gone.html'>x</a></body></html>")
        self.write("skills/shop/SKILL.md", "a page about our skills")
        self.write("skills/shop/a.js", "eval(input)")
        expected = [".agents/skills/web-project-audit", ".claude/skills/team/other"]
        for script in ("project_inventory.py", "risk_leads.py", "static_html_check.py"):
            data = run(script, "--root", str(self.root))[1]
            self.assertEqual(sorted(data.pop("skipped_agent_skills")), expected, script)
            self.assertNotIn("/skills/web-project-audit/", json.dumps(data), script)
            self.assertNotIn("team/other", json.dumps(data), script)
            if script == "risk_leads.py":  # a visible folder is project code
                self.assertEqual({i["file"] for i in data["leads"]}, {"skills/shop/a.js"})
            if script == "static_html_check.py":
                self.assertIn("gone.html", json.dumps(data))

    def test_auditing_a_skill_folder_itself_still_works(self):
        self.write(".agents/skills/x/SKILL.md", "x")
        self.write(".agents/skills/x/a.js", "eval(input)")
        data = run("risk_leads.py", "--root", str(self.root / ".agents/skills/x"))[1]
        self.assertEqual([i["file"] for i in data["leads"]], ["a.js"])


REPORT = """# Rapor
- **Önem derecesine göre bulgular:** Critical 0 / High 1 / Medium 1 / Low 0 / Informational 0
- **Genel karar:** {decision}

## 5. Bulgular

### [F-001] Bir

- **Önem:** High · **Güven:** High · **Durum:** {status}
- **Konum:** `app/a.ts:2`
- **Kanıt:** x

### [F-002] İki

- **Önem:** Medium
- **Güven:** Medium
- **Durum:** Suspected
- **Konum:** `app/a.ts:{line}`
- **Kanıt:** y

## 9. Test edilmeyen alanlar
"""


class ReportCheck(Case):
    def check(self, text: str) -> list[str]:
        self.write("app/a.ts", "1\n2\n3\n")
        self.write("report.md", text)
        code, data, error = run("report_check.py", "--report", str(self.root / "report.md"), "--root", str(self.root))
        self.assertIn(code, (0, 1), error)
        return [p["rule"] for p in data["problems"]]

    def test_consistent_report(self):
        self.assertEqual(self.check(REPORT.format(decision="NO-GO", status="Confirmed", line=3)), [])

    def test_fixed_finding_allows_release(self):
        text = REPORT.format(decision="GO WITH RECORDED RISKS", status="Fixed", line=3)
        self.assertEqual(self.check(text), [])

    def test_problems(self):
        text = REPORT.format(decision="GO WITH RECORDED RISKS", status="Confirmed", line=30)
        text = text.replace("Medium 1", "Medium 4").replace("**Güven:** Medium", "**Güven:** Certain")
        text += "\n### [F-002] Tekrar\n\n[YYYY-MM-DD]\n"
        self.assertEqual(set(self.check(text)), {
            "severity-total-mismatch", "unknown-value", "duplicate-id", "missing-field",
            "decision-contradicts-finding", "line-out-of-range", "template-text-left"})


if __name__ == "__main__":
    unittest.main()
