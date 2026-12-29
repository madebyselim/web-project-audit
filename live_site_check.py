#!/usr/bin/env python3
"""Passive check of one live site, as an ordinary visitor. Standard library only.

Makes about seven plain GET requests, one at a time: the page, its http and
www/non-www variants, robots.txt, the sitemap, and one address that should not
exist. It sends no forms, cookies, or payloads and does not crawl. Cookie values
and query strings are never printed.
Exit status: 0 page fetched, 1 page could not be fetched, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
import uuid
import zlib
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

AGENT = "Mozilla/5.0 (compatible; web-project-audit; passive check)"
MAX_BODY = 3_000_000
SECURITY_HEADERS = (
    "strict-transport-security", "content-security-policy", "content-security-policy-report-only",
    "x-content-type-options", "x-frame-options", "referrer-policy", "permissions-policy",
)
OTHER_HEADERS = ("content-type", "content-encoding", "cache-control", "server", "x-powered-by", "x-robots-tag")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # redirects are followed by hand, to record them
        return None


OPENER = urllib.request.build_opener(NoRedirect)
UNKNOWN_ISSUER = {20, 21}  # OpenSSL: issuer not found locally, or chain incomplete
ISSUER_NOTE = (
    "Unknown issuer: either the server does not send its intermediate certificate, or this computer's Python "
    "does not know the root (common on Windows). Not a finding until another tool confirms it. "
    "Use --allow-unverified-tls to read the page anyway."
)


def shown(url: str) -> str:
    """A URL without its query, which can carry tokens."""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc.rpartition('@')[2]}{parts.path}" + ("?..." if parts.query else "")


def reason(error: Exception) -> str:
    inner = getattr(error, "reason", error)
    inner = inner if isinstance(inner, Exception) else error
    return f"{type(inner).__name__}: {inner}"[:200]


def get(url: str, timeout: float) -> dict:
    """One GET, no redirect following."""
    request = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept-Encoding": "gzip", "Accept": "*/*"})
    started = time.monotonic()
    try:
        response = OPENER.open(request, timeout=timeout)
    except urllib.error.HTTPError as error:  # 3xx, 4xx and 5xx arrive here
        response = error
    except (OSError, ValueError) as error:
        return {"url": url, "error": reason(error)}
    except Exception as error:  # http.client errors such as a malformed status line
        return {"url": url, "error": reason(error)}
    first_byte = time.monotonic() - started
    try:
        body = response.read(MAX_BODY)
    except Exception:
        body = b""
    finally:
        response.close()
    size = len(body)
    if response.headers.get("Content-Encoding", "").lower() == "gzip":
        try:
            body = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(body, MAX_BODY)
        except zlib.error:
            pass
    return {"url": url, "status": response.status if hasattr(response, "status") else response.code,
            "headers": response.headers, "body": body, "transfer_bytes": size, "seconds": round(first_byte, 2)}


def follow(url: str, timeout: float) -> tuple[dict, list[dict]]:
    chain = []
    for _ in range(8):
        time.sleep(0.3)
        result = get(url, timeout)
        chain.append({"url": shown(url), "status": result.get("status"), **({"error": result["error"]} if "error" in result else {})})
        location = result["headers"].get("Location") if "headers" in result else None
        if result.get("status") in {301, 302, 303, 307, 308} and location:
            target = urljoin(url, location)
            if urlsplit(target).scheme not in {"http", "https"}:
                return result, chain
            url = target
            continue
        return result, chain
    return {"url": url, "error": "too many redirects"}, chain


class Head(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.data: dict = {"title": "", "lang": None, "canonical": None, "h1_count": 0}
        self.meta: dict[str, str] = {}
        self.hosts: set[str] = set()
        self.in_title = self.seen_title = False
        self.words = 0
        self.raw = False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        a = {k: (v or "") for k, v in attrs}
        self.raw = tag in {"script", "style"}
        if tag == "html":
            self.data["lang"] = a.get("lang")
        elif tag == "title" and not self.seen_title:
            self.in_title = self.seen_title = True
        elif tag == "h1":
            self.data["h1_count"] += 1
        elif tag == "meta":
            self.meta[(a.get("name") or a.get("property", "")).lower()] = a.get("content", "")
        elif tag == "link" and "canonical" in a.get("rel", "").lower().split():
            self.data["canonical"] = shown(a["href"]) if "//" in a.get("href", "") else a.get("href")
        if tag in {"script", "iframe", "img"} and a.get("src"):
            try:
                host = urlsplit(a["src"]).hostname
            except ValueError:
                host = None
            if host:
                self.hosts.add(host)

    def handle_endtag(self, tag: str) -> None:
        self.raw = False
        if tag == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.data["title"] += data
        elif not self.raw:
            self.words += len(data.split())


def cookies(headers) -> list[dict]:
    result = []
    for raw in headers.get_all("Set-Cookie") or []:
        first, *rest = raw.split(";")
        flags = {r.strip().split("=")[0].lower(): r.partition("=")[2].strip() for r in rest}
        result.append({"name": first.split("=")[0].strip(), "secure": "secure" in flags,
                       "http_only": "httponly" in flags, "same_site": flags.get("samesite") or None,
                       "persistent": "max-age" in flags or "expires" in flags})
    return result


def certificate(host: str, port: int, timeout: float) -> dict:
    try:
        with socket.create_connection((host, port), timeout=timeout) as plain:
            with ssl.create_default_context().wrap_socket(plain, server_hostname=host) as secure:
                end = ssl.cert_time_to_seconds(secure.getpeercert()["notAfter"])
                return {"valid": True, "protocol": secure.version(),
                        "expires": datetime.fromtimestamp(end, timezone.utc).date().isoformat(),
                        "days_left": int((end - time.time()) // 86400)}
    except ssl.SSLCertVerificationError as error:
        if error.verify_code in UNKNOWN_ISSUER:
            return {"valid": None, "error": reason(error), "note": ISSUER_NOTE}
        return {"valid": False, "error": reason(error)}  # expired, wrong host, self-signed
    except (OSError, KeyError, ValueError) as error:
        return {"valid": None, "error": reason(error)}


def text_of(result: dict) -> str:
    return result.get("body", b"").decode("utf-8", "replace")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True, help="page to check, for example https://example.com/")
    parser.add_argument("--timeout", type=float, default=10, help="seconds for each request (default 10)")
    parser.add_argument("--allow-unverified-tls", action="store_true",
                        help="read the page even if the certificate cannot be verified; the result says so")
    args = parser.parse_args()
    url = args.url if "://" in args.url else "https://" + args.url
    try:
        parts = urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError as error:
        parser.error(str(error))
    if parts.scheme not in {"http", "https"} or not host:
        parser.error("Give an http or https address.")

    if args.allow_unverified_tls:
        global OPENER
        OPENER = urllib.request.build_opener(
            NoRedirect, urllib.request.HTTPSHandler(context=ssl._create_unverified_context()))
    page, chain = follow(url, args.timeout)
    out: dict = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "requested": shown(url), "redirect_chain": chain}
    if "error" in page:
        out["error"] = page["error"]
        failed = urlsplit(page["url"])
        if failed.scheme == "https" and "CERTIFICATE" in page["error"]:
            out["tls"] = certificate(failed.hostname, failed.port or 443, args.timeout)
        out["notes"] = ["Nothing was checked. A network or TLS problem here is BLOCKED until you know its cause. "
                        "Many agent sandboxes have no network, so this alone does not show that the site is down."]
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 1

    final = urlsplit(page["url"])
    origin = f"{final.scheme}://{final.netloc}"
    headers = page["headers"]
    challenge = page["status"] in {401, 403, 429, 503}
    out["page"] = {
        "final_url": shown(page["url"]), "status": page["status"], "first_byte_seconds": page["seconds"],
        "transfer_bytes": page["transfer_bytes"],
        "headers": {h: headers[h] for h in OTHER_HEADERS if headers.get(h)},
        "security_headers": {h: headers[h][:300] for h in SECURITY_HEADERS if headers.get(h)},
        "security_headers_absent": [h for h in SECURITY_HEADERS if not headers.get(h) and not h.endswith("report-only")],
        "cookies_on_first_visit": cookies(headers),
    }
    if "html" in headers.get("Content-Type", "").lower():
        head = Head()
        head.feed(text_of(page))
        head.data["title"] = head.data["title"].strip()
        out["html"] = {
            **head.data, "description": head.meta.get("description"), "robots": head.meta.get("robots"),
            "viewport": head.meta.get("viewport"), "og_title": head.meta.get("og:title"),
            "og_image_present": bool(head.meta.get("og:image")), "generator": head.meta.get("generator"),
            "words_without_javascript": head.words,
            "third_party_hosts": sorted(h for h in head.hosts if h != final.hostname),
        }
    if final.scheme == "https":
        out["tls"] = certificate(final.hostname, final.port or 443, args.timeout)

    variants = []
    is_name = not re.fullmatch(r"[\d.]+|.*:.*", host) and "." in host
    if is_name and not port:  # skipped for localhost, IP addresses, and custom ports
        other = host[4:] if host.startswith("www.") else "www." + host
        for address in (f"http://{host}/", f"https://{other}/"):
            _, steps = follow(address, args.timeout)
            variants.append({"address": address, "steps": steps})
    out["address_variants"] = variants

    robots, _ = follow(origin + "/robots.txt", args.timeout)
    body = text_of(robots) if robots.get("status") == 200 else ""
    is_html = body.lstrip()[:1] == "<"
    named = [] if is_html else re.findall(r"(?im)^\s*sitemap\s*:\s*(\S+)", body)
    out["robots_txt"] = {"status": robots.get("status"), "looks_like_html": is_html,
                         "disallow_all_lines": 0 if is_html else len(re.findall(r"(?im)^\s*disallow\s*:\s*/\s*$", body)),
                         "sitemaps": [shown(s) for s in named][:10]}
    sitemap_url = urljoin(origin + "/", named[0] if named else "/sitemap.xml")
    if urlsplit(sitemap_url).scheme in {"http", "https"}:
        sitemap, _ = follow(sitemap_url, args.timeout)
        data = sitemap.get("body", b"")
        if data[:2] == b"\x1f\x8b":
            try:
                data = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(data, MAX_BODY)
            except zlib.error:
                data = b""
        out["sitemap"] = {"url": shown(sitemap_url), "status": sitemap.get("status"),
                          "url_entries": len(re.findall(rb"<loc>", data)),
                          "is_index": b"<sitemapindex" in data}
    missing, _ = follow(f"{origin}/{uuid.uuid4().hex}", args.timeout)
    out["missing_page"] = {"status": missing.get("status"),
                           "soft_404": missing.get("status") == 200}
    out["notes"] = [
        "One request from one place: timings are not Core Web Vitals and are not field data.",
        "Cookies set by JavaScript are not visible here; check consent behavior in a browser.",
        "An absent header is not a finding by itself. Say what it would prevent on this site.",
    ]
    if args.allow_unverified_tls:
        out["notes"].insert(0, "Certificates were not verified for the page requests; see tls for the real check.")
    if challenge:
        out["notes"].insert(0, "The site refused or challenged this request. Treat page results as BLOCKED, not FAIL.")
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows pipes default to a legacy code page
    raise SystemExit(main())
