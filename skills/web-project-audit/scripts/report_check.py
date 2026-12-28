#!/usr/bin/env python3
"""Consistency check for a finished audit report in Markdown. Standard library only.

Checks what a reader would trip over: severity totals that do not match the
findings, missing or invented field values, a decision that contradicts an open
finding, file and line references that do not exist, and leftover template text.
It cannot tell whether a finding is true. Understands English and Turkish field names.
Exit status: 0 consistent, 1 problems found, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

SEVERITIES = ("Critical", "High", "Medium", "Low", "Informational")
FIELDS = {
    "severity": (("Severity", "Önem"), SEVERITIES),
    "confidence": (("Confidence", "Güven"), ("High", "Medium", "Low")),
    "status": (("Status", "Durum"), ("Confirmed", "Suspected", "Not verified")),
    "location": (("Location", "Konum"), None),
    "evidence": (("Evidence", "Kanıt"), None),
}
REAUDIT = ("Fixed", "Partly fixed", "Still present", "Not rechecked")
DECISIONS = ("NO-GO", "CONDITIONAL GO", "GO WITH RECORDED RISKS", "INSUFFICIENT EVIDENCE")
HEADING = re.compile(r"(?m)^#{2,4}\s+\[?(F-\d+)\]?[^\n]*$")
DECISION_LINE = re.compile(r"(?im)^[-*\s]*\*\*(?:Overall decision|Decision|Karar|Genel karar|Nihai karar)\s*:?\*\*\s*:?\s*(.+)$")
REFERENCE = re.compile(r"`([^`\s]+\.[A-Za-z0-9]{1,8}):(\d+)(?:-(\d+))?`")
LEFTOVER = re.compile(
    r"\[(?:name|YYYY-MM-DD|items|Short finding title|action|n|2–5 sentences|specific remediation[^\]]*|"
    r"routes, roles[^\]]*|local / staging[^\]]*|Critical n[^\]]*)\]")


def field(block: str, names: tuple[str, ...]) -> str | None:
    """Value of **Name:** in a finding, up to the next bold label or line end."""
    for name in names:
        match = re.search(rf"\*\*{name}\s*:?\*\*\s*:?\s*(.*?)(?=\s*·\s*\*\*|\n|$)", block)
        if match:
            return match.group(1).strip()
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", required=True, help="the report, a Markdown file")
    parser.add_argument("--root", help="project root, to check file:line references")
    args = parser.parse_args()
    path = Path(args.report)
    if not path.is_file():
        parser.error(f"Not a file: {path}")
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    problems: list[dict] = []

    def add(rule: str, detail: str) -> None:
        problems.append({"rule": rule, "detail": detail})

    heads = list(HEADING.finditer(text))
    findings: list[dict] = []
    for index, head in enumerate(heads):
        end = heads[index + 1].start() if index + 1 < len(heads) else len(text)
        following = re.search(r"(?m)^#{1,2}\s", text[head.end():end])
        block = text[head.end(): head.end() + following.start() if following else end]
        item = {"id": head.group(1), "fixed": False}
        for key, (names, allowed) in FIELDS.items():
            value = field(block, names)
            if not value:
                add("missing-field", f"{item['id']}: {names[0]}")
                continue
            if allowed:
                choices = allowed + REAUDIT if key == "status" else allowed
                match = next((c for c in sorted(choices, key=len, reverse=True)
                              if value.lower().startswith(c.lower())), None)
                if match is None:
                    add("unknown-value", f"{item['id']}: {names[0]} = {value[:40]}")
                item[key] = match
        item["fixed"] = item.get("status") == "Fixed"
        if item.get("status") == "Suspected" and item.get("confidence") == "High":
            add("status-confidence-mismatch", f"{item['id']}: Suspected with High confidence")
        findings.append(item)
    for name, count in Counter(f["id"] for f in findings).items():
        if count > 1:
            add("duplicate-id", name)

    actual = Counter(f["severity"] for f in findings if f.get("severity"))
    stated = None
    for line in text.splitlines():
        numbers = {s: re.search(rf"\b{s}\b\W{{0,4}}(\d+)", line, re.I) for s in SEVERITIES}
        if numbers["Critical"] and numbers["High"] and numbers["Medium"]:
            stated = {s: int(m.group(1)) for s, m in numbers.items() if m}
            break
    if stated is None:
        if findings:
            add("no-severity-totals", "expected a line such as: Critical 0 / High 1 / Medium 2 / Low 0 / Informational 0")
    else:
        for severity in SEVERITIES:
            if stated.get(severity, 0) != actual.get(severity, 0):
                add("severity-total-mismatch",
                    f"{severity}: stated {stated.get(severity, 0)}, findings {actual.get(severity, 0)}")

    decision = None
    match = DECISION_LINE.search(text)
    if match:
        value = match.group(1).strip().strip("*` ")
        decision = next((d for d in DECISIONS if value.upper().startswith(d)), None)
        if decision is None:
            add("unknown-decision", value[:60])
    still_open = [f for f in findings if not f["fixed"]]
    if decision in {"GO WITH RECORDED RISKS", "CONDITIONAL GO"}:
        blocked = {"Critical", "High"} if decision.startswith("GO") else {"Critical"}
        for item in still_open:
            if item.get("severity") in blocked:
                add("decision-contradicts-finding", f"{decision} with open {item['severity']} {item['id']}")

    checked = 0
    if args.root:
        root = Path(args.root).resolve()
        for match in sorted(set(REFERENCE.findall(text))):
            name, first, last = match
            target = (root / name).resolve()
            if "://" in name or root not in target.parents:
                continue
            checked += 1
            if not target.is_file():
                add("file-not-found", name)
                continue
            lines = len(target.read_text(encoding="utf-8", errors="replace").splitlines())
            if int(last or first) > lines or int(first) < 1:
                add("line-out-of-range", f"{name}:{first} (file has {lines} lines)")
    for match in sorted({m.group(0) for m in LEFTOVER.finditer(text)}):
        add("template-text-left", match[:60])

    print(json.dumps({
        "report": path.name, "findings": len(findings), "severity": {s: actual.get(s, 0) for s in SEVERITIES},
        "decision": decision, "references_checked": checked, "problems": problems,
        "notes": ["This checks consistency only. It does not show that any finding is true."],
    }, indent=2, ensure_ascii=False))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows pipes default to a legacy code page
    raise SystemExit(main())
