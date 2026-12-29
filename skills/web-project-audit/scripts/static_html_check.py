#!/usr/bin/env python3
"""Read-only checks on .html files (static sites or build output). Standard library only.

Covers title, description, lang, viewport, headings, image alt, form labels,
forms with no target, pre-ticked boxes, files that only claim to be images,
empty links and buttons, duplicate ids, JSON-LD syntax, leftover development
content, robots.txt, and local links, including file-name case, which Windows
and macOS hide and Linux hosts do not.
It does not run JavaScript, so client-rendered pages need a real browser.
Exit status: 0 no issue, 1 issues found, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

SKIP_DIRS = {".git", "node_modules", "vendor", "coverage", "playwright-report", ".venv", "venv"}
LOCAL_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}
TEMPLATE = ("{{", "{%", "<?", "<%", "${")
LOREM = re.compile(r"lorem ipsum|dolor sit amet", re.I)
OTHER_TEMPLATES = {".ejs", ".hbs", ".handlebars", ".njk", ".pug", ".twig", ".erb", ".liquid", ".jinja", ".jinja2", ".j2"}
IMAGE_SIGNATURES = {
    ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",), ".png": (b"\x89PNG\r\n\x1a\n",),
    ".gif": (b"GIF87a", b"GIF89a"), ".webp": (b"RIFF",),
}
TURKISH = re.compile(r"[ğışİĞŞ]")  # letters that separate Turkish from English and German


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.issues: list[dict] = []
        self.ids: list[str] = []
        self.anchors: set[str] = set()
        self.links: list[tuple[int, str, str]] = []  # line, url, "resource" or "link"
        self.label_for: set[str] = set()
        self.fields: list[tuple[int, str, dict, bool]] = []
        self.headings: list[tuple[int, int]] = []
        self.meta: dict[str, str] = {}
        self.title = ""
        self.lang: str | None = None
        self.base = ""
        self.canonicals: list[tuple[int, str]] = []
        self.has_html = False
        self.in_title = False
        self.raw = ""  # "script", "style" or "json-ld" while inside one
        self.json_ld: list[str] = []
        self.json_line = 0
        self.turkish = self.text = 0
        self.svg = self.label = 0
        self.in_form = self.server_template = False
        self.open: list[list] = []  # [tag, line, has accessible name]

    def add(self, line: int, rule: str, detail: str = "") -> None:
        self.issues.append({"line": line, "rule": rule, "detail": detail[:120]})

    def handle_starttag(self, tag: str, attrs: list) -> None:
        a = {k: (v or "") for k, v in attrs}
        line = self.getpos()[0]
        if a.get("id"):
            self.ids.append(a["id"])
            self.anchors.add(a["id"])
        if tag == "a" and a.get("name"):
            self.anchors.add(a["name"])
        if tag == "svg":
            self.svg += 1
        if tag == "html":
            self.has_html, self.lang = True, a.get("lang")
        elif tag == "base" and a.get("href") and not self.base:
            self.base = a["href"]
        elif tag == "title" and not self.svg:
            self.in_title = True
        elif tag == "meta":
            key = (a.get("name") or a.get("property", "")).lower()
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "link" and "canonical" in a.get("rel", "").lower().split():
            self.canonicals.append((line, a.get("href", "")))
        elif tag == "style":
            self.raw = "style"
        elif tag == "script":
            self.raw = "json-ld" if a.get("type", "").lower() == "application/ld+json" else "script"
            self.json_ld, self.json_line = [], line
        elif len(tag) == 2 and tag[0] == "h" and tag[1] in "123456":
            self.headings.append((line, int(tag[1])))
        elif tag == "form":
            self.in_form = True
            # A server-rendered form with method="post" and no action posts to its own address.
            own_url = self.server_template and a.get("method", "").lower() == "post"
            if not a.get("action", "").strip() and not own_url:
                self.add(line, "form-without-action", "find the script that sends it, and check that it really does")
        elif tag == "label":
            self.label += 1
            if a.get("for"):
                self.label_for.add(a["for"])
        elif tag in {"input", "select", "textarea"}:
            if a.get("type", "").lower() not in {"hidden", "submit", "button", "reset", "image"}:
                self.fields.append((line, tag, a, self.label > 0))
                if self.in_form and not a.get("name"):
                    self.add(line, "field-without-name", a.get("id") or a.get("type") or tag)
            if a.get("type", "").lower() == "checkbox" and "checked" in a:
                self.add(line, "prechecked-box", "not valid as consent; confirm what it is for")
        if tag == "img" and "alt" not in a:
            self.add(line, "img-missing-alt", a.get("src", ""))
        if tag == "iframe" and not (a.get("title") or a.get("aria-label") or "hidden" in a):
            self.add(line, "iframe-without-title", a.get("src", ""))
        if a.get("tabindex", "").strip().isdigit() and int(a["tabindex"]) > 0:
            self.add(line, "positive-tabindex", a["tabindex"])
        named = bool(a.get("aria-label") or a.get("aria-labelledby") or a.get("title"))
        if tag in {"a", "button"}:
            if tag == "button" or "href" in a:
                self.open.append([tag, line, named])
        elif self.open and (a.get("alt") or named):
            self.open[-1][2] = True
        rel = set(a.get("rel", "").lower().split())
        resource = "link" if tag in {"a", "area", "form"} or (tag == "link" and rel & {
            "canonical", "alternate", "author", "license", "next", "prev"}) else "resource"
        for attr in ("href", "src", "poster"):
            if tag != "base" and a.get(attr):
                self.links.append((line, a[attr], resource))
        if tag in {"img", "source"}:
            # A URL may contain commas, so split only where a new candidate starts.
            for candidate in re.split(r",\s+", a.get("srcset", "")):
                if candidate.strip() and not candidate.strip().startswith("data:"):
                    self.links.append((line, candidate.split()[0], "resource"))
        if tag == "a" and a.get("href", "").strip() in {"#", "javascript:void(0)", "javascript:;"}:
            self.add(line, "placeholder-link", a["href"])

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        self.handle_starttag(tag, attrs)
        if tag == "svg":  # the only self-closing form that browsers honour here
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag == "svg":
            self.svg = max(self.svg - 1, 0)
        elif tag == "title":
            self.in_title = False
        elif tag in {"script", "style"}:
            if self.raw == "json-ld":
                text = "".join(self.json_ld)
                if not any(mark in text for mark in ("{%", "{{", "<?", "<%")):
                    try:
                        json.loads(text)
                    except ValueError as error:
                        self.add(self.json_line, "invalid-json-ld", str(error))
            self.raw = ""
        elif tag == "form":
            self.in_form = False
        elif tag == "label":
            self.label = max(self.label - 1, 0)
        elif tag in {"a", "button"} and self.open and self.open[-1][0] == tag:
            _, line, named = self.open.pop()
            if not named:
                self.add(line, "control-without-name", tag)

    def handle_data(self, data: str) -> None:
        if self.raw:
            if self.raw == "json-ld":
                self.json_ld.append(data)
            return
        if self.in_title:
            self.title += data
        if data.strip():
            if self.open:
                self.open[-1][2] = True
            self.turkish += len(TURKISH.findall(data))
            self.text += sum(c.isalpha() for c in data)
            if LOREM.search(data):
                self.add(self.getpos()[0], "placeholder-text", data.strip())


def parse(path: Path) -> Page:
    page = Page()
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    page.server_template = "{%" in text or "<?" in text or "<%" in text
    page.feed(text)
    page.close()
    return page


class Site:
    """Finds local link targets by exact name, on every operating system."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.cache: dict[str, dict[str, bool]] = {}

    def listing(self, folder: str) -> dict[str, bool]:
        if folder not in self.cache:
            try:
                with os.scandir(folder) as entries:
                    self.cache[folder] = {e.name: e.is_dir() for e in entries}
            except (OSError, ValueError):
                self.cache[folder] = {}
        return self.cache[folder]

    def find(self, parts: list[str]) -> tuple[Path | None, bool]:
        """(file, exact case). None when no file matches even with case ignored."""
        for option in (parts, parts + ["index.html"], parts[:-1] + [parts[-1] + ".html"] if parts else []):
            folder, exact, good = str(self.root), True, bool(option)
            for index, part in enumerate(option):
                names = self.listing(folder)
                if part not in names:
                    part = next((n for n in names if n.casefold() == part.casefold()), "")
                    exact = False
                last = index == len(option) - 1
                if not part or names[part] == last:  # a folder where a file is needed, or the reverse
                    good = False
                    break
                folder = os.path.join(folder, part)
            if good:
                return Path(folder), exact
        return None, True


def local_parts(rel: str, page: Page, url: str) -> list[str]:
    """Path segments of a link, resolved the way a browser does (base, "..")."""
    base = urljoin("http://site.invalid/" + rel, page.base) if page.base else "http://site.invalid/" + rel
    path = urlsplit(urljoin(base, urlsplit(url)._replace(query="", fragment="").geturl())).path
    return [p for p in unquote(path).split("/") if p]


def is_broken_image(path: Path) -> bool:
    """True when the content is not what an image extension promises, for example a text placeholder."""
    # Browsers read the content, so a PNG named .jpg still shows. Accept any known image type.
    if path.suffix.lower() not in IMAGE_SIGNATURES:
        return False
    try:
        with path.open("rb") as file:
            head = file.read(16)
    except OSError:
        return False
    known = tuple(s for group in IMAGE_SIGNATURES.values() for s in group)
    return not (head.startswith(known) or head[4:8] == b"ftyp" or head.lstrip().startswith((b"<svg", b"<?xml")))


def check_link(site: Site, pages: dict, rel: str, page: Page, line: int, link: str, kind: str) -> None:
    link = link.strip()
    if any(mark in link for mark in TEMPLATE):
        return
    try:
        parts = urlsplit(link)
        host = parts.hostname
        if parts.scheme in {"http", "https"} and host in LOCAL_HOSTS:
            page.add(line, "localhost-url", f"{parts.scheme}://{parts.netloc}")
            return
        if parts.scheme == "http":
            page.add(line, "mixed-content" if kind == "resource" else "insecure-http-link", f"http://{host}")
        if parts.scheme or parts.netloc:
            return
        if not parts.path:
            target, exact = site.root / rel, True
        else:
            target, exact = site.find(local_parts(rel, page, link))
    except ValueError:
        page.add(line, "malformed-url", link)
        return
    if target is None:
        page.add(line, "broken-local-link", link)
        return
    if not exact:
        page.add(line, "link-case-mismatch", f"{link} (file: {target.name})")
    if kind == "resource" and is_broken_image(target):
        page.add(line, "not-an-image", link)
    fragment = unquote(parts.fragment)
    # "#/..." and "#!..." are client-side routes; ":~:" is a text highlight.
    if fragment and fragment.lower() != "top" and fragment[0] not in "/!:" and target in pages \
            and fragment not in pages[target].anchors:
        page.add(line, "broken-anchor", link)


def check_head(page: Page, titles: Counter) -> None:
    title = page.title.strip()
    if not title:
        page.add(1, "missing-title")
    elif titles[title] > 1:
        page.add(1, "duplicate-title", title)
    if not page.meta.get("description", "").strip():
        page.add(1, "missing-meta-description")
    if not page.lang:
        page.add(1, "missing-html-lang")
    elif not page.lang.lower().startswith(("tr", "az", "{")) and page.text >= 200 and page.turkish / page.text > 0.03:
        page.add(1, "lang-mismatch", f'lang="{page.lang}" but the text looks Turkish')
    viewport = page.meta.get("viewport")
    if viewport is None:
        page.add(1, "missing-viewport")
    elif re.search(r"user-scalable=(no|0)|maximum-scale=1(\.0*)?(,|$)", viewport.replace(" ", "").lower()):
        page.add(1, "zoom-disabled", viewport)
    if "noindex" in page.meta.get("robots", "").lower():
        page.add(1, "noindex-present", "confirm this is intended")
    if not any(level == 1 for _, level in page.headings):
        page.add(1, "missing-h1")
    if len(page.canonicals) > 1:
        page.add(page.canonicals[1][0], "multiple-canonicals")


def check_robots(root: Path) -> list[dict]:
    """Site-level facts, only when the folder looks like a site root."""
    if not (root / "index.html").is_file():
        return []
    robots = root / "robots.txt"
    if not robots.is_file():
        return [{"rule": "robots-txt-missing", "detail": "informational; a server may generate it"}]
    issues, agents, in_rules, sitemap = [], [], False, False
    for number, raw in enumerate(robots.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
        field, _, value = raw.split("#")[0].partition(":")
        field, value = field.strip().lower(), value.strip()
        if field == "user-agent":
            agents = [value] if in_rules else agents + [value]
            in_rules = False
        elif field in {"allow", "disallow"}:
            in_rules = True
            if field == "disallow" and value == "/" and "*" in agents:
                issues.append({"rule": "robots-blocks-everything", "detail": f"robots.txt:{number}"})
        elif field == "sitemap":
            sitemap = True
    if not sitemap and not (root / "sitemap.xml").is_file():
        issues.append({"rule": "sitemap-not-found", "detail": "no Sitemap line and no sitemap.xml"})
    return issues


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
    parser.add_argument("--root", default=".", help="folder served as the site root")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not root.is_dir():
        parser.error(f"Not a directory: {root}")
    paths, templates = [], []
    agent_skills: list[str] = []
    for folder, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = split_agent_skills(root, folder, sorted(d for d in dirs if d not in SKIP_DIRS), agent_skills)
        paths += [Path(folder) / f for f in sorted(files) if f.lower().endswith((".html", ".htm"))]
        templates += [(Path(folder) / f).relative_to(root).as_posix() for f in sorted(files)
                      if Path(f).suffix.lower() in OTHER_TEMPLATES]
    pages = {p: parse(p) for p in paths}
    site = Site(root)

    titles = Counter(p.title.strip() for p in pages.values() if p.has_html and p.title.strip())
    report, rules = [], Counter()
    for path, page in pages.items():
        rel = path.relative_to(root).as_posix()
        if page.has_html:  # fragments and partials have no document head
            check_head(page, titles)
        for (_, before), (line, after) in zip(page.headings, page.headings[1:]):
            if after > before + 1:
                page.add(line, "heading-level-skipped", f"h{before} to h{after}")
        for value, count in Counter(page.ids).items():
            if count > 1:
                page.add(1, "duplicate-id", value)
        for line, tag, a, wrapped in page.fields:
            if not (wrapped or a.get("id") in page.label_for or a.get("aria-label")
                    or a.get("aria-labelledby") or a.get("title")):
                page.add(line, "field-without-label", a.get("name") or a.get("id") or tag)
        for line, link, kind in page.links:
            check_link(site, pages, rel, page, line, link, kind)
        if page.issues:
            rules.update(i["rule"] for i in page.issues)
            report.append({"file": rel, "issues": sorted(page.issues, key=lambda i: i["line"])})
    site_issues = check_robots(root)
    rules.update(i["rule"] for i in site_issues)

    print(json.dumps({
        "root": str(root), "html_files": len(pages), "issue_counts": dict(rules.most_common()),
        "site": site_issues, "files": report,
        "templates_not_checked_total": len(templates), "templates_not_checked": templates[:50],
        "skipped_agent_skills": agent_skills[:50],
        "notes": [
            "Static parse only: no JavaScript, CSS, contrast, or keyboard checks.",
            "Files in templates_not_checked need reading by hand, or check the rendered page.",
            "Links handled by a server or client router may be reported as broken; verify them.",
            "Use the folder that is served as the site root, or absolute links will look broken.",
        ],
    }, indent=2, ensure_ascii=False))
    return 1 if rules else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows pipes default to a legacy code page
    raise SystemExit(main())
