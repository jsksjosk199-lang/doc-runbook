"""Check Markdown command snippets for copy-and-paste defects."""

import argparse
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import sys


VERSION = "0.1.0"
OPEN_FENCE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})([^\r\n]*)$")
CLOSE_FENCE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})[ \t]*$")
POSIX = {"bash", "sh", "shell", "zsh", "dash", "ksh", "posix"}
POWERSHELL = {"powershell", "pwsh", "ps1"}
TRANSCRIPT = {"console", "shell-session", "sh-session", "terminal", "powershell-session"}
POSIX_PROMPT = re.compile(r"^(?:[$%][ \t]+|[\w.-]+@[\w.-]+:[^$#]*[$#][ \t]+)")
PS_PROMPT = re.compile(r"^(?:PS(?: [^>]+)?>[ \t]+|>>[ \t]+)", re.IGNORECASE)
PLACEHOLDER = re.compile(r"(?<![\w<])<[A-Z][A-Z0-9_-]*>(?![\w>])")
SMART_DASH = re.compile(r"(?:^|[ \t])[–—]+(?=[\w-])")


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    language: str
    code: str
    message: str


def fences(lines):
    """Yield the marker line, language, body lines, and status of each fence."""
    marker = None
    for line_number, line in enumerate(lines, 1):
        if marker is None:
            match = OPEN_FENCE.fullmatch(line)
            if not match:
                continue
            candidate, info = match.groups()
            if candidate.startswith("\x60") and "\x60" in info:
                continue
            marker = candidate
            opening_line = line_number
            words = info.strip().split()
            language = words[0].lower() if words else ""
            body = []
            continue
        ending = CLOSE_FENCE.fullmatch(line)
        if ending and ending[1][0] == marker[0] and len(ending[1]) >= len(marker):
            yield opening_line, language, body, True
            marker = None
        else:
            body.append(line)
    if marker is not None:
        yield opening_line, language, body, False


def check_line(line, language, is_last, check_placeholders):
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return
    is_powershell = language in POWERSHELL
    prompt = PS_PROMPT if is_powershell else POSIX_PROMPT
    if prompt.match(stripped):
        yield "PROMPT", "Remove the shell prompt from commands readers should copy."

    if any(character in line for character in "\u00a0\u202f\u200b\u2028\u2029\ufeff"):
        yield "INVISIBLE", "Replace invisible Unicode spacing with ordinary spaces."
    if any(character in line for character in "“”‘’"):
        yield "SMART_QUOTE", "Check whether smart quotes should be plain shell quotes."
    if SMART_DASH.search(line):
        yield "SMART_DASH", "Check whether a typographic dash should be an ASCII option prefix."
    if check_placeholders and PLACEHOLDER.search(line):
        yield "PLACEHOLDER", "Explain or replace the angle-bracket placeholder before copying."

    character = "\x60" if is_powershell else "\\"
    trimmed = line.rstrip(" \t")
    final_characters = len(trimmed) - len(trimmed.rstrip(character))
    if final_characters % 2:
        if len(trimmed) < len(line):
            yield "CONTINUATION_SPACE", "Remove whitespace after the continuation marker."
        elif is_last:
            yield "CONTINUATION_END", "A continuation marker needs a following line."


def audit(path, text, *, check_placeholders=True, lint_transcripts=False):
    for opening_line, language, body, closed in fences(text.split("\n")):
        if language in TRANSCRIPT and lint_transcripts:
            yield Finding(path, opening_line, language, "TRANSCRIPT",
                          "Give copyable commands a separate bash or pwsh fence.")
        if language not in POSIX | POWERSHELL:
            continue
        if not closed:
            yield Finding(path, opening_line, language, "UNCLOSED_FENCE",
                          "Close the code fence using its opening marker.")
        last_nonblank = max((i for i, line in enumerate(body) if line.strip()), default=-1)
        for index, line in enumerate(body):
            for code, message in check_line(line, language, index == last_nonblank, check_placeholders):
                yield Finding(path, opening_line + index + 1, language, code, message)


def markdown_files(paths):
    files = set()
    for raw_path in paths:
        path = Path(raw_path)
        if path.is_file():
            files.add(path.resolve())
        elif path.is_dir():
            for directory, subdirs, filenames in os.walk(path):
                subdirs[:] = [name for name in subdirs if not name.startswith(".")]
                for filename in filenames:
                    candidate = Path(directory, filename)
                    if candidate.suffix.lower() in {".md", ".markdown", ".mdx"} and not candidate.is_symlink():
                        files.add(candidate.resolve())
        else:
            raise ValueError(f"Markdown input does not exist: {path}")
    return sorted(files)


def display_path(path):
    try:
        return Path(os.path.relpath(path)).as_posix()
    except ValueError:
        return path.as_posix()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="Markdown files or directories")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--allow-placeholders", action="store_true",
                        help="allow uppercase placeholders such as <PROJECT>")
    parser.add_argument("--lint-transcripts", action="store_true",
                        help="also report transcript fences such as console")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    args = parser.parse_args(argv)
    try:
        files = markdown_files(args.paths)
        findings = []
        for path in files:
            findings.extend(audit(display_path(path), path.read_text(encoding="utf-8-sig"),
                                  check_placeholders=not args.allow_placeholders,
                                  lint_transcripts=args.lint_transcripts))
    except (OSError, UnicodeError, ValueError) as error:
        print(f"doc-runbook: {error}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps({"format_version": 1, "files_checked": len(files),
                          "findings": [asdict(item) for item in findings]}, indent=2))
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        for item in findings:
            print(f"{item.path}:{item.line}: {item.code} {item.message}")
        print(f"{len(findings)} finding(s) in {len(files)} Markdown file(s).")
    return int(bool(findings))


if __name__ == "__main__":
    raise SystemExit(main())
