#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check every link and image in a Markdown file (default README.md), in two groups:

  must resolve now          relative links (the file is in the repository, and an #anchor is one of the target's
                            headings, by GitHub's slugs) and every other web address (HTTP status below 400)
  resolve only after #27    the addresses of the renamed repository and its Pages site (AFTER_27 below), which do not
                            exist until #27 renames Besermenji/fm1-x0x: listed with their status, a failure expected

  tools/check_links.py [FILE.md] [--offline]        exit 1 when a link in the first group fails

Reads Markdown links and images, <...> autolinks and href/src in raw HTML, outside code. Only the file's own web
addresses are requested (HEAD, then GET when HEAD is refused), nothing else is sent. --offline checks the relative
links only. Standard library only."""
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
AFTER_27 = ("https://github.com/besermenji/diacid-fm1", "https://besermenji.github.io/diacid-fm1")
UA = "diacid-check-links/1"


def strip_code(md):
    """md without fenced blocks and `inline code` (a link in an example is not one)"""
    md = re.sub(r"^```.*?^```", "", md, flags=re.M | re.S)
    return re.sub(r"`[^`\n]*`", "", md)


def links(md):
    """[(kind, target)] in order of appearance"""
    md = strip_code(md)
    out = []
    for m in re.finditer(r"(!?)\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)"
                         r"|<(https?://[^>\s]+)>"
                         r"|\b(href|src)=\"([^\"]+)\"", md):
        if m[2]:
            out.append(("image" if m[1] else "link", m[2]))
        elif m[3]:
            out.append(("link", m[3]))
        else:
            out.append(("image" if m[4] == "src" else "link", m[5]))
    return out


def slug(heading):
    """GitHub's anchor for a heading: lower case, punctuation dropped (but - and _), spaces to -"""
    h = re.sub(r"<[^>]+>", "", heading).strip().lower()
    h = re.sub(r"[^\w\- ]", "", h)
    return h.replace(" ", "-")


def anchors(path):
    """the anchors of a Markdown file's headings (outside code), GitHub's way: a repeat gets -1, -2, ..."""
    seen, out = {}, set()
    for ln in re.sub(r"^```.*?^```", "", path.read_text(encoding="utf-8"), flags=re.M | re.S).splitlines():
        m = re.match(r"#{1,6}\s+(.*?)\s*#*\s*$", ln)
        if m:
            s = slug(m[1])
            n = seen.get(s, 0)
            seen[s] = n + 1
            out.add(s if n == 0 else f"{s}-{n}")
    return out


def check_relative(base, target):
    """None when target (relative to the file base) resolves, else why not"""
    part, _, frag = target.partition("#")
    f = (base.parent / part).resolve() if part else base
    if not f.is_relative_to(SRC):
        return "outside the repository"
    if not f.exists():
        return "no such file"
    if frag:
        if f.suffix.lower() != ".md":
            return f"#{frag} in a file that is not Markdown"
        if frag not in anchors(f):
            return f"no heading #{frag} in {f.relative_to(SRC)}"
    return None


def status(url):
    """(HTTP status or None, what to print)"""
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, str(r.status)
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (403, 405, 429, 501):
                continue
            return e.code, str(e.code)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            return None, f"error: {getattr(e, 'reason', e)}"
    return None, "no answer"


def main(argv):
    offline = "--offline" in argv
    args = [a for a in argv if a != "--offline"]
    md = Path(args[0]).resolve() if args else SRC / "README.md"
    found = links(md.read_text(encoding="utf-8"))
    now, later, bad = [], [], 0
    for kind, t in dict.fromkeys(found):
        if re.match(r"[a-z][a-z0-9+.-]*:", t, re.I):
            if not t.lower().startswith(("http://", "https://")):
                now.append(("??", kind, t, "not a web address"))
                bad += 1
                continue
            group = later if t.lower().startswith(AFTER_27) else now
            if offline:
                group.append(("--", kind, t, "not requested (--offline)"))
                continue
            code, said = status(t)
            ok = code is not None and code < 400
            group.append(("ok" if ok else ("expected" if group is later else "FAIL"), kind, t, said))
            bad += group is now and not ok
        else:
            why = check_relative(md, t)
            now.append(("ok" if why is None else "FAIL", kind, t, why or "in the repository"))
            bad += why is not None
    print(f"{md.relative_to(SRC) if md.is_relative_to(SRC) else md}: {len(found)} links and images, "
          f"{len(now) + len(later)} different")
    for title, rows in (("must resolve now", now), ("resolve only after #27 (the rename to Besermenji/diacid-fm1)", later)):
        print(f"\n{title}: {len(rows)}")
        for mark, kind, t, said in rows:
            print(f"  {mark:8} {kind:5} {t}  ({said})")
    print(f"\n{'all links that must resolve now resolve' if not bad else f'{bad} that must resolve now do not'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
