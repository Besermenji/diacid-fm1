#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Refuse a release or a site push from a repository that is not the one the firmware's links name.

A release bakes links to its own repository into what it ships: the screen reader's words URL
(firmware/words.tsv `# url:`, a GitHub Pages address), the rescue one-liner and the site's "Source" link.
GitHub serves a Pages site at /<repo-name>/ and does not redirect a new repository name to the old one, so a
release built or published from `origin` under another name would hand out links that answer 404 (the words
for the screen reader, the rescue command a bricked FM-1 needs).

    tools/repo_guard.py            exit 1, saying what to do, unless origin is the repository words.tsv names

Set X0X_ALLOW_REPO_MISMATCH=1 to build a throwaway release anyway (a local test build, never one to publish).
"""
import os
import re
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]


def words_repo(tsv_text):
    """(owner, repo), lower case, of the Pages address in the words file's `# url:` line, or None."""
    m = re.search(r"^# url:\s*https://([A-Za-z0-9-]+)\.github\.io/([A-Za-z0-9._-]+)/", tsv_text, re.M)
    return (m[1].lower(), m[2].lower()) if m else None


def origin_repo(url):
    """(owner, repo), lower case, of a GitHub remote URL (https or ssh), or None."""
    m = re.fullmatch(r"(?:git@github\.com:|https://(?:[^@/]+@)?github\.com/|ssh://git@github\.com/)"
                     r"([A-Za-z0-9-]+)/([A-Za-z0-9._-]+?)(?:\.git)?/?", url.strip())
    return (m[1].lower(), m[2].lower()) if m else None


def check(tsv_text, remote_url, env=None):
    """None when the release may go out, else the message to stop with."""
    env = os.environ if env is None else env
    want = words_repo(tsv_text)
    if want is None:
        return "firmware/words.tsv has no `# url:` line naming the repository's Pages site"
    got = origin_repo(remote_url or "")
    if got == want:
        return None
    if env.get("X0X_ALLOW_REPO_MISMATCH") == "1":
        return None
    return (f"origin is {remote_url.strip() or 'not set'}, but the firmware's links (firmware/words.tsv, "
            f"tools/fm1_rescue.sh, tools/make_pages.py) name {want[0]}/{want[1]}.\n"
            f"A release from here would link to addresses that answer 404. Rename the GitHub repository to "
            f"{want[1]} first (GitHub then serves Pages at /{want[1]}/), and update the remote:\n"
            f"  git remote set-url origin https://github.com/{want[0]}/{want[1]}.git\n"
            f"(X0X_ALLOW_REPO_MISMATCH=1 allows a throwaway local build, never one to publish.)")


def main():
    url = os.environ.get("GITHUB_REPOSITORY")          # in Actions the checkout's origin has a token in it
    if url:
        url = f"https://github.com/{url}"
    else:
        r = subprocess.run(["git", "-C", str(SRC), "remote", "get-url", "origin"], capture_output=True, text=True)
        url = r.stdout.strip() if r.returncode == 0 else ""
    msg = check((SRC / "firmware" / "words.tsv").read_text(encoding="utf-8"), url)
    if msg:
        print("repo guard: " + msg, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
