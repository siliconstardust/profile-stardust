#!/usr/bin/env python3
"""Write <folder>/preview.html, a local copy of how the profile will look on GitHub.

Usage: python3 preview.py <folder> [--sample]
With GITHUB_TOKEN set, or the GitHub CLI signed in, real contributions are used.
Otherwise, or with --sample, the contribution panel shows made-up data.
"""
import html
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def token():
    key = os.environ.get("GITHUB_TOKEN", "")
    if not key and shutil.which("gh"):
        key = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()
    return key


def to_html(md):
    """Just enough Markdown for the README that build.py writes."""
    out = []
    for block in re.split(r"\n\s*\n", md):
        block = block.strip()
        if not block:
            continue
        block = re.sub(r"!\[(.*?)\]\((.*?)\)", lambda m: f'<img src="{m[2]}" alt="{html.escape(m[1])}">', block)
        block = re.sub(r"\[(.*?)\]\((.*?)\)", r'<a href="\2">\1</a>', block)
        block = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", block)
        block = re.sub(r"(?m)^- (.*)$", r"<li>\1</li>", block)
        out.append(block if block.startswith(("<p", "<!--")) else f"<p>{block}</p>")
    return "\n".join(out)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        raise SystemExit(__doc__)
    folder, key = Path(args[0]).resolve(), "" if "--sample" in sys.argv else token()
    command = [sys.executable, str(folder / "scripts" / "activity.py")] + ([] if key else ["--sample"])
    subprocess.run(command, check=True, env={**os.environ, "GITHUB_TOKEN": key})
    note = "" if key else "<p style='opacity:.7'>Preview note: the contribution panel shows sample data. GitHub fills in the real data after you push.</p>"
    page = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Profile preview</title>"
            "<style>body{background:#0d1117;color:#e6edf3;font:16px/1.5 system-ui,sans-serif;max-width:850px;margin:24px auto;padding:0 20px}a{color:#4493f8}img{max-width:100%;vertical-align:middle}</style>")
    (folder / "preview.html").write_text(page + note + to_html((folder / "README.md").read_text(encoding="utf-8")), encoding="utf-8")
    print(f"Open {folder / 'preview.html'}")


if __name__ == "__main__":
    main()
