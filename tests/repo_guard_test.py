#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""tools/repo_guard.py: a release goes out only from the repository the firmware's links name."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import repo_guard as g  # noqa: E402

bad = 0


def ok(cond, what):
    global bad
    print(f"{what:<78} {'ok' if cond else 'FAIL'}")
    bad += 0 if cond else 1


TSV = "# a header\n# url: https://besermenji.github.io/diacid-fm1/words/\nDIACID\tdye acid\n"
ok(g.words_repo(TSV) == ("besermenji", "diacid-fm1"), "the Pages address names owner and repository")
ok(g.words_repo("# no url\n") is None, "a words file without the url line -> None")
for u in ("https://github.com/Besermenji/diacid-fm1.git", "https://github.com/Besermenji/diacid-fm1",
          "git@github.com:Besermenji/diacid-fm1.git", "https://x-access-token:abc@github.com/Besermenji/diacid-fm1",
          "ssh://git@github.com/besermenji/Diacid-FM1.git"):
    ok(g.origin_repo(u) == ("besermenji", "diacid-fm1"), f"remote form read: {u[:60]}")
ok(g.origin_repo("https://example.com/x/y.git") is None, "not a GitHub remote -> None")
ok(g.check(TSV, "https://github.com/Besermenji/diacid-fm1.git", {}) is None, "origin is the named repository -> allowed")
m = g.check(TSV, "https://github.com/Besermenji/fm1-x0x.git", {})
ok(m and "Besermenji/fm1-x0x" in m and "besermenji/diacid-fm1" in m and "set-url" in m,
   "origin under the old name -> refused, says what to do")
ok(g.check(TSV, "https://github.com/someone/diacid-fm1.git", {}) is not None, "another owner -> refused")
ok(g.check(TSV, "", {}) is not None, "no origin -> refused")
ok(g.check("# nothing\n", "https://github.com/Besermenji/diacid-fm1.git", {}) is not None, "no url line -> refused")
ok(g.check(TSV, "https://github.com/Besermenji/fm1-x0x.git", {"X0X_ALLOW_REPO_MISMATCH": "1"}) is None,
   "X0X_ALLOW_REPO_MISMATCH=1 lets a throwaway build through")
ok(g.check(TSV, "https://github.com/Besermenji/fm1-x0x.git", {"X0X_ALLOW_REPO_MISMATCH": "0"}) is not None,
   "any other value does not")
print("repo guard tests " + ("passed" if not bad else f"FAILED ({bad})"))
sys.exit(1 if bad else 0)
