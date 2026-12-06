#!/usr/bin/env python3
"""Repository documentation checks (Milestone 00).

Standard library only, so it runs on the Mac and in any GitLab CI Python image.

Checks:
  1. Relative Markdown links point to files that exist, and #anchors to headings that exist.
  2. Every ADR has a status line (accepted / proposed / superseded / deprecated) and is
     listed in docs/adr/README.md.
  3. Every KPI id, engineering requirement id and data quality code mentioned anywhere is
     defined in its home document.
  4. Every ```mermaid block is non-empty and starts with a known diagram type.

Exit status 0 when everything passes, 1 otherwise.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
FENCE_RE = re.compile(r"^```")
MERMAID_TYPES = (
    "flowchart", "graph", "sequenceDiagram", "erDiagram", "classDiagram",
    "stateDiagram", "stateDiagram-v2", "gantt", "journey", "timeline", "mindmap",
)

KPI_RE = re.compile(r"\bKPI-(?:0[1-9]|P[1-9])\b")
ER_RE = re.compile(r"\bER-\d{2}\b")
DQ_RE = re.compile(r"\b(?:ERP|PLM|MES|ISS)-DQ-\d{2}\b")


def slugify(heading: str) -> str:
    """Approximate GitLab/GitHub heading anchors."""
    text = re.sub(r"`([^`]*)`", r"\1", heading)          # inline code
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links
    text = unicodedata.normalize("NFKD", text).lower()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"\s", "-", text.strip())


def markdown_files() -> list[Path]:
    skip = {".git", "node_modules", ".venv"}
    return sorted(p for p in ROOT.rglob("*.md") if not skip & set(p.relative_to(ROOT).parts))


def strip_code(lines: list[str]) -> list[tuple[int, str]]:
    """Lines outside fenced code blocks, with 1-based line numbers."""
    out, in_fence = [], False
    for n, line in enumerate(lines, 1):
        if FENCE_RE.match(line.strip()):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append((n, line))
    return out


def anchors(path: Path) -> set[str]:
    found: set[str] = set()
    for _, line in strip_code(path.read_text(encoding="utf-8").splitlines()):
        m = HEADING_RE.match(line)
        if m:
            found.add(slugify(m.group(2)))
    return found


def check_links(files: list[Path], errors: list[str]) -> None:
    cache: dict[Path, set[str]] = {}
    for f in files:
        for n, line in strip_code(f.read_text(encoding="utf-8").splitlines()):
            for target in LINK_RE.findall(line):
                if re.match(r"^[a-z]+:", target) or target.startswith("<"):
                    continue  # external (http:, https:, mailto:)
                path_part, _, anchor = target.partition("#")
                dest = (f.parent / path_part).resolve() if path_part else f
                where = f"{f.relative_to(ROOT)}:{n}"
                if not dest.exists():
                    errors.append(f"{where}: broken link -> {target}")
                    continue
                if anchor and dest.suffix == ".md":
                    cache.setdefault(dest, anchors(dest))
                    if anchor not in cache[dest]:
                        errors.append(f"{where}: missing anchor #{anchor} in {dest.relative_to(ROOT)}")


def check_adrs(errors: list[str]) -> None:
    adr_dir = DOCS / "adr"
    index = (adr_dir / "README.md").read_text(encoding="utf-8")
    for adr in sorted(adr_dir.glob("[0-9][0-9][0-9][0-9]-*.md")):
        text = adr.read_text(encoding="utf-8")
        if not re.search(r"^\*\*Status:\*\*\s+(accepted|proposed|superseded|deprecated)\b", text, re.M):
            errors.append(f"{adr.relative_to(ROOT)}: missing or invalid **Status:** line")
        for section in ("## Context", "## Decision", "## Consequences"):
            if section not in text:
                errors.append(f"{adr.relative_to(ROOT)}: missing section '{section}'")
        if f"({adr.name})" not in index:
            errors.append(f"docs/adr/README.md: {adr.name} is not listed")


def defined_ids(path: Path, pattern: re.Pattern[str]) -> set[str]:
    """Ids that appear as a heading or as the first cell of a table row."""
    ids: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("#") or s.startswith("|"):
            head = s.lstrip("#").strip() if s.startswith("#") else s.split("|")[1].strip()
            m = pattern.match(head)
            if m:
                ids.add(m.group(0))
    return ids


def check_references(files: list[Path], errors: list[str]) -> None:
    kpis = defined_ids(DOCS / "06-kpis.md", re.compile(r"KPI-(?:0[1-9]|P[1-9])"))
    reqs = defined_ids(DOCS / "05-engineering-requirements.md", re.compile(r"ER-\d{2}"))
    dqs: set[str] = set()
    for src in (DOCS / "03-source-systems").glob("*.md"):
        dqs |= defined_ids(src, re.compile(r"(?:ERP|PLM|MES|ISS)-DQ-\d{2}"))
    for name, pattern, known in (("KPI", KPI_RE, kpis), ("requirement", ER_RE, reqs), ("DQ code", DQ_RE, dqs)):
        if not known:
            errors.append(f"no {name} definitions found")
        for f in files:
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                for ref in pattern.findall(line):
                    if ref not in known:
                        errors.append(f"{f.relative_to(ROOT)}:{n}: undefined {name} {ref}")


def check_mermaid(files: list[Path], errors: list[str]) -> int:
    count = 0
    for f in files:
        lines = f.read_text(encoding="utf-8").splitlines()
        i = 0
        while i < len(lines):
            if lines[i].strip() == "```mermaid":
                start, body = i + 1, []
                i += 1
                while i < len(lines) and lines[i].strip() != "```":
                    body.append(lines[i])
                    i += 1
                count += 1
                first = next((b.strip() for b in body if b.strip()), "")
                if not first.split(" ")[0] in MERMAID_TYPES:
                    errors.append(f"{f.relative_to(ROOT)}:{start}: mermaid block has unknown or no diagram type")
            i += 1
    return count


def main() -> int:
    files = markdown_files()
    errors: list[str] = []
    check_links(files, errors)
    check_adrs(errors)
    check_references(files, errors)
    diagrams = check_mermaid(files, errors)
    if errors:
        print("\n".join(errors))
        print(f"\nFAILED: {len(errors)} problem(s) in {len(files)} Markdown files")
        return 1
    print(f"OK: {len(files)} Markdown files, {diagrams} Mermaid diagrams, links, ADRs and ids all valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
