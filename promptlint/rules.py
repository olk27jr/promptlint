"""Pure lint rules for prompt markdown files.

The module keeps parsing and rule functions free of argument handling so the
CLI and the tests can call them directly.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*$")
DEFAULT_MAX_LINE = 200
DEFAULT_MAX_TOKENS = 800


@dataclass(frozen=True)
class Finding:
    """One rule violation tied to a file and a 1-based line number."""

    path: str
    line: int
    rule: str
    message: str

    def as_dict(self) -> dict:
        return {
            "path": self.path,
            "line": self.line,
            "rule": self.rule,
            "message": self.message,
        }


@dataclass
class Section:
    """A heading plus the raw lines that follow it until the next heading."""

    heading: str
    level: int
    line: int
    body: list = field(default_factory=list)


def estimate_tokens(text: str) -> int:
    """Approximate a token count at four characters per token."""
    stripped = text.strip()
    if not stripped:
        return 0
    return (len(stripped) + 3) // 4


def parse_sections(text: str) -> list:
    """Split text into sections, ignoring any preamble before the first heading."""
    sections = []
    current = None
    for number, raw in enumerate(text.splitlines(), start=1):
        match = HEADING_RE.match(raw)
        if match:
            current = Section(match.group(2).strip(), len(match.group(1)), number)
            sections.append(current)
        elif current is not None:
            current.body.append(raw)
    return sections


def normalise_heading(heading: str) -> str:
    return " ".join(heading.casefold().split())


def check_empty_sections(sections, path):
    findings = []
    for section in sections:
        if not any(line.strip() for line in section.body):
            findings.append(
                Finding(path, section.line, "empty-section", f"section '{section.heading}' has no body")
            )
    return findings


def check_duplicate_headings(sections, path):
    first_seen = {}
    findings = []
    for section in sections:
        key = normalise_heading(section.heading)
        if key in first_seen:
            findings.append(
                Finding(
                    path,
                    section.line,
                    "duplicate-heading",
                    f"heading '{section.heading}' repeats line {first_seen[key]}",
                )
            )
        else:
            first_seen[key] = section.line
    return findings


def check_long_lines(text, path, max_line):
    findings = []
    for number, raw in enumerate(text.splitlines(), start=1):
        if len(raw) > max_line:
            findings.append(
                Finding(path, number, "long-line", f"line is {len(raw)} chars, limit {max_line}")
            )
    return findings


def check_token_budget(text, path, max_tokens):
    total = estimate_tokens(text)
    if total <= max_tokens:
        return []
    return [Finding(path, 1, "token-budget", f"estimated {total} tokens, limit {max_tokens}")]


def lint_text(text, path="<text>", max_line=DEFAULT_MAX_LINE, max_tokens=DEFAULT_MAX_TOKENS):
    """Run every rule over one prompt document."""
    sections = parse_sections(text)
    findings = []
    if not sections:
        findings.append(Finding(path, 1, "no-headings", "no markdown headings found"))
    findings.extend(check_empty_sections(sections, path))
    findings.extend(check_duplicate_headings(sections, path))
    findings.extend(check_long_lines(text, path, max_line))
    findings.extend(check_token_budget(text, path, max_tokens))
    return findings
