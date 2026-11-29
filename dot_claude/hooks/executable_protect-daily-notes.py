#!/usr/bin/env python3
"""PreToolUse hook: keep Claude out of the diary's daily notes.

Blocks (exit 2) any tool call that would read, search or change files inside
PROTECTED, including recursive searches rooted at one of its parent folders.
The rest of the vault (templates, summaries, tag notes, plugin folder) stays reachable.
"""
import json
import os
import re
import sys
import unicodedata

VAULT = os.path.expanduser("~/Documents/pessoal/obsidian/pixels")
PROTECTED = os.path.join(VAULT, "Journal", "Daily Notes")

MESSAGE = (
    "Blocked: the diary's daily notes (Journal/Daily Notes) are private and must not be read, "
    "searched or edited. Use the template in Journal/_template, the summaries, the tag notes or "
    "the invented vault in the plugin's tests instead. Recursive searches must start below the "
    "vault root and Journal (e.g. Categorias/ or Journal/Monthly/)."
)

# Commands that walk directories or expand to many files
RECURSIVE = re.compile(
    r"(\bgrep\b[^|;&]*\s-\w*[rR]|\brg\b|\bag\b|\back\b|\bfind\b|\bfd\b|\btree\b|\bdu\b|\btar\b|\bzip\b"
    r"|\brsync\b|\bcp\b[^|;&]*\s-\w*[rR]|\bls\b[^|;&]*\s-\w*R|\*\*|\bxargs\b|\bpython3?\b|\bnode\b)"
)
VAULT_TOKEN = re.compile(r"(?:~|/Users/kim)/Documents/pessoal/obsidian/pixels[^\s\"';|&)]*", re.IGNORECASE)


def norm(path):
    path = os.path.realpath(os.path.expanduser(path))
    return unicodedata.normalize("NFC", path).rstrip("/").lower()


P = norm(PROTECTED)


def inside(path):
    p = norm(path)
    return p == P or p.startswith(P + "/")


def ancestor(path):
    """The protected folder lies inside `path` (so a recursive search from it reaches it)."""
    return P.startswith(norm(path) + "/")


def block():
    print(MESSAGE, file=sys.stderr)
    sys.exit(2)


def check_bash(command, cwd):
    if re.search(r"daily.{0,3}notes", command, re.IGNORECASE):
        block()
    recursive = bool(RECURSIVE.search(command))
    for token in VAULT_TOKEN.findall(command):
        token = token.replace("\\ ", " ")
        if "*" in token or "?" in token or "[" in token:
            base = re.split(r"[*?\[]", token)[0]
            base = base if base.endswith("/") else os.path.dirname(base)
            if inside(base) or ancestor(base):
                block()
        if inside(token) or (recursive and ancestor(token)):
            block()
    if cwd and (inside(cwd) or (ancestor(cwd) and norm(cwd).startswith(norm(VAULT)) and recursive)):
        block()


def main():
    data = json.load(sys.stdin)
    tool = data.get("tool_name", "")
    args = data.get("tool_input", {}) or {}
    cwd = data.get("cwd") or os.getcwd()

    if tool == "Bash":
        check_bash(args.get("command", ""), cwd)
        return
    for key in ("file_path", "notebook_path"):
        if args.get(key) and inside(args[key]):
            block()
    if tool in ("Grep", "Glob"):
        root = args.get("path") or cwd
        if inside(root) or ancestor(root):
            block()
        pattern = args.get("pattern", "")
        if tool == "Glob" and re.search(r"daily.{0,3}notes", pattern, re.IGNORECASE):
            block()


if __name__ == "__main__":
    main()
