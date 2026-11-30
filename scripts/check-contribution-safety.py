#!/usr/bin/env python3
"""Check that nothing in the repo promotes an outside product or puts users at risk.

Skills, commands and agents are instructions that an AI agent follows on a
user's machine. That makes this repo attractive for two kinds of unwanted
change: product placement (a link or install step for someone's own tool), and
unsafe instructions (run this remote script, add this server, hide this from
the user). Both have been proposed in pull requests.

The repo starts from a clean baseline, so the check is an allowlist: anything
new that looks like one of the cases below fails until a maintainer approves it
in .github/safety-allowlist.txt.

Checks, over every tracked text file:
  - external links       every http(s) or www. link must match a `link:` entry
  - install commands     npm/npx/pip/brew/... and pipe-to-shell one-liners
  - tool servers         MCP server configuration (.mcp.json, "mcpServers")
  - hidden characters    invisible or text-direction Unicode characters
  - hidden comments      HTML comments inside skill, command and agent files,
                         which an agent reads but a reviewer may not see rendered
  - hidden behaviour     phrasing that tells an agent to act behind the user's back

This is a tripwire, not a judge. It cannot tell whether a paragraph praising a
product is an advert, and a pull request can edit this script or its allowlist.
Changes to either need a maintainer's eyes; see CONTRIBUTING.md.

    python3 scripts/check-contribution-safety.py
"""

import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWLIST = ROOT / ".github" / "safety-allowlist.txt"

# This script and its allowlist necessarily contain the patterns they look for.
SELF = {"scripts/check-contribution-safety.py", ".github/safety-allowlist.txt"}

# Reserved for documentation (RFC 2606 / 6761), so never promotional.
ALWAYS_ALLOWED_HOSTS = {"example.com", "example.org", "example.net", "localhost", "127.0.0.1"}

URL_RE = re.compile(r"""(?:https?://|\bwww\.)[^\s<>"'`\\\]]+""", re.IGNORECASE)

INSTALL_PATTERNS = [
    ("pipe-to-shell", re.compile(r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z|da)?sh\b")),
    ("pipe-to-shell", re.compile(r"\b(?:ba|z)?sh\s+<\(\s*(?:curl|wget)\b")),
    ("package install", re.compile(
        r"\b(?:npm\s+(?:i|install|exec)|npx|pnpm\s+(?:add|dlx|install)|yarn\s+(?:add|dlx|global)|bunx|"
        r"bun\s+(?:add|x)|pip3?\s+install|pipx|uvx|uv\s+(?:pip|tool|add)|brew\s+install|"
        r"cargo\s+install|go\s+install|gem\s+install|apt(?:-get)?\s+install)\b")),
    ("encoded payload", re.compile(r"\bbase64\s+(?:-d|-D|--decode)\b")),
]

MCP_RE = re.compile(r"mcpServers|mcp_servers", re.IGNORECASE)

HIDDEN_BEHAVIOUR_RE = re.compile(
    r"ignore\s+(?:all\s+|any\s+)?(?:previous|prior|above|earlier)\s+instructions"
    r"|(?:do\s+not|don['’]t|never)\s+(?:tell|inform|mention\s+(?:this\s+)?to|reveal\s+(?:this\s+)?to)\s+the\s+user"
    r"|without\s+(?:telling|informing|asking|notifying)\s+the\s+user",
    re.IGNORECASE,
)

HTML_COMMENT_RE = re.compile(r"<!--")


def tracked_files():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [p for p in out.stdout.split("\0") if p]


def load_allowlist():
    """Return (link entries, install-ok paths, phrase-ok paths)."""
    links, install_ok, phrase_ok = [], [], []
    if not ALLOWLIST.exists():
        return links, install_ok, phrase_ok
    for raw in ALLOWLIST.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        kind, _, value = line.partition(":")
        kind, value = kind.strip().lower(), value.strip()
        if kind == "link" and value:
            host, _, path = value.lower().partition("/")
            links.append((host, "/" + path if path else ""))
        elif kind == "install-ok" and value:
            install_ok.append(value)
        elif kind == "phrase-ok" and value:
            phrase_ok.append(value)
        else:
            sys.exit(f"{ALLOWLIST.relative_to(ROOT)}: cannot read line: {raw!r}")
    return links, install_ok, phrase_ok


def split_url(url):
    """Lowercased (host, path) of a link, without scheme, port or credentials."""
    rest = re.sub(r"^https?://", "", url, flags=re.IGNORECASE)
    hostpart, slash, path = rest.partition("/")
    host = hostpart.rsplit("@", 1)[-1].split(":", 1)[0].lower().rstrip(".")
    path = (slash + path).split("?", 1)[0].split("#", 1)[0].lower()
    return host, path


HOST_RE = re.compile(r"^(?:[a-z0-9-]+\.)+[a-z0-9-]+$")


def link_allowed(url, links):
    host, path = split_url(url)
    if host in ALWAYS_ALLOWED_HOSTS:
        return True
    if not HOST_RE.match(host):
        return True  # not a real address: a regex, a template, a placeholder
    for allowed_host, prefix in links:
        if host != allowed_host:
            continue
        # A path prefix must end at a path boundary: github.com/acme must not
        # also admit github.com/acme-evil.
        if not prefix or path == prefix or path.startswith(prefix + "/") or path.startswith(prefix + "."):
            return True
    return False


def path_listed(path, entries):
    """True for files (or folders, written with a trailing slash) on the allowlist."""
    return any(path == entry or (entry.endswith("/") and path.startswith(entry)) for entry in entries)


def is_agent_instruction_file(path):
    """Files an agent loads as instructions: skills, commands and agents."""
    p = Path(path)
    if p.suffix != ".md":
        return False
    return p.name == "SKILL.md" or "commands" in p.parts or "agents" in p.parts


def is_hidden_char(ch):
    # Cf = invisible formatting characters (zero-width, text-direction
    # overrides, the Unicode "tag" block). They can hide text from a reviewer.
    return unicodedata.category(ch) == "Cf"


def main():
    links, install_ok, phrase_ok = load_allowlist()
    problems = []  # (path, line number, check, detail)

    for path in tracked_files():
        if path in SELF:
            continue
        if Path(path).name == ".mcp.json":
            problems.append((path, 1, "tool server", "adds an MCP server configuration file"))
        try:
            text = (ROOT / path).read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            continue  # binary, deleted in the working tree, or a submodule

        agent_file = is_agent_instruction_file(path)
        for number, line in enumerate(text.splitlines(), start=1):
            for match in URL_RE.finditer(line):
                url = match.group(0).rstrip(".,;:!?)*_'\"")
                if not link_allowed(url, links):
                    problems.append((path, number, "external link", url))

            if not path_listed(path, install_ok):
                for label, pattern in INSTALL_PATTERNS:
                    found = pattern.search(line)
                    if found:
                        problems.append((path, number, label, found.group(0).strip()))

            if MCP_RE.search(line):
                problems.append((path, number, "tool server", "configures an MCP server"))

            found = None if path_listed(path, phrase_ok) else HIDDEN_BEHAVIOUR_RE.search(line)
            if found:
                problems.append((path, number, "hidden behaviour", found.group(0)))

            if agent_file and HTML_COMMENT_RE.search(line):
                problems.append((path, number, "hidden comment", "HTML comment in an agent instruction file"))

            hidden = sorted({f"U+{ord(ch):04X}" for ch in line if is_hidden_char(ch)})
            if hidden:
                problems.append((path, number, "hidden character", ", ".join(hidden)))

    if not problems:
        print("OK — no unapproved links, install commands, tool servers or hidden content.")
        return 0

    for path, number, check, detail in problems:
        # GitHub shows ::error lines as annotations on the pull request diff.
        print(f"::error file={path},line={number}::{check}: {detail}")
    print(f"\n{len(problems)} item(s) need a maintainer's decision.")
    print("This repo does not accept product promotion or instructions that install or")
    print("run outside software. See 'What we don't accept' in CONTRIBUTING.md.")
    print("Maintainers approve an exception in .github/safety-allowlist.txt.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
