#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""The MCP snippets on the landing page and in the emulator (tools/make_pages.py) are docs/MCP.md's: the setup block
and the four sessions' titles, read here again by their own small parser, then found in the pages as the text of the
copy buttons' targets, and README.md's MCP quick start (make_pages.py --readme). A reworded or restructured MCP.md
that make_pages cannot read must stop it, not ship old text."""
import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import make_pages                                    # noqa: E402
fails = []


def check(ok, what):
    print(("  ok  " if ok else "  FAIL ") + what)
    if not ok:
        fails.append(what)


class Page(HTMLParser):
    """the text of every element with an id, which buttons name by data-copy, and the buttons and links"""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text, self.buttons, self.links, self.open = {}, [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "button" and "data-copy" in a:
            self.buttons.append(a["data-copy"])
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if "id" in a:
            self.text[a["id"]] = ""
            self.open.append((tag, a["id"]))

    def handle_data(self, d):
        for _, i in self.open:
            self.text[i] += d

    def handle_endtag(self, tag):
        if self.open and self.open[-1][0] == tag:
            self.open.pop()


def parse(page):
    p = Page()
    p.feed(page)
    return p


md = (ROOT / "docs" / "MCP.md").read_text(encoding="utf-8")

# MCP.md as a reader sees it, not as make_pages reads it: the fence after "Paste this in a terminal", and the quoted
# headings between "## Four sessions" and the next "## "
lines = md.splitlines()
at = next(i for i, ln in enumerate(lines) if ln.startswith("Paste this in a terminal"))
assert lines[at + 2] == "```", "MCP.md changed: the setup block no longer follows 'Paste this in a terminal'"
end = lines.index("```", at + 3)
want_setup = "\n".join(lines[at + 3:end])
start = lines.index("## Four sessions")
stop = next(i for i in range(start + 1, len(lines)) if lines[i].startswith("## "))
want_prompts = [m[1] for ln in lines[start:stop] if (m := re.fullmatch(r'### "(.+)"', ln))]

got = make_pages.mcp_snippets(md)
check(got["setup"] == want_setup and want_setup.startswith("git clone ") and want_setup.endswith("\nclaude"),
      "mcp_snippets: the setup block of MCP.md, from git clone to claude")
check(got["prompts"] == want_prompts and len(want_prompts) == 4, "mcp_snippets: the four sessions' titles")

# the pages
landing = make_pages.landing("0.0-test", "diacid-0.0-test.fwsc")
emu = make_pages.page_of((ROOT / "web" / "emu" / "index.html").read_text(encoding="utf-8"), "emu/index.html")
for name, page in (("landing page", landing), ("emulator page", emu)):
    check(not re.search(r"<!--MCP-|__MCP_|__VERSION__|__PKG__|__REPO__|/\*DIACID\*/", page), f"{name}: no marker left")
    check("docs/MCP.md" in page and make_pages.REPO + "/blob/main/docs/MCP.md" in parse(page).links, f"{name}: links to docs/MCP.md")
check(not re.search(r"\bfetch\(|XMLHttpRequest|WebSocket|sendBeacon|https?://", make_pages.COPY_JS), "the copy script touches no network")

L, E = parse(landing), parse(emu)
check(L.buttons == ["mcp-setup"] + [f"mcp-prompt-{i}" for i in range(1, 5)], "landing: a copy button for the setup and each prompt")
check([L.text[b] for b in L.buttons] == [want_setup] + want_prompts, "landing: what the buttons copy is MCP.md's setup and four prompts")
check(E.buttons == ["mcp-setup"] and E.text["mcp-setup"] == want_setup, "emulator: one copy button, for MCP.md's setup")
check("../#claude" in E.links and 'id="claude"' in landing, "emulator: links to the landing page's section, which is there")
check('<script type="module">' in emu and emu.count(make_pages.COPY_JS) == 1 and landing.count(make_pages.COPY_JS) == 1,
      "the copy script is in each page once (the emulator keeps its module script)")

# a page that is not MCP.md's must not build
def refuses(text, what):
    try:
        make_pages.mcp_snippets(text)
        check(False, f"mcp_snippets refuses {what}")
    except SystemExit as ex:
        check(True, f"mcp_snippets refuses {what}: {str(ex)[:60]}")


refuses(md.replace("## Set it up", "## Setup", 1), "a renamed '## Set it up'")
refuses(md.replace("```\ngit clone", "```sh\ngit clone", 1), "a setup block with a language (no plain fence)")
refuses(md.replace('### "Jam with the TR-8S"', "### Jam with the TR-8S", 1), "a session title without its quotes")
refuses(md.replace("## Flashing a release", '### "A fifth"\n\n## Flashing a release', 1), "a fifth session")
refuses(md.replace('### "Make the FX darker"\n', "", 1), "three sessions")
# a heading-looking line inside a fenced block is not a heading
fenced = md.replace("## Flashing a release", "```\n## build\n### not a session\n```\n\n## Flashing a release", 1)
check(make_pages.mcp_snippets(fenced) == got, "a '## ' or '### ' line inside a fence changes nothing")
fenced = md.replace('### "Make the FX darker"\n', '### "Make the FX darker"\n\n```\n## in an example\n### also\n```\n', 1)
check(make_pages.mcp_snippets(fenced) == got, "...not even inside a session")
# MCP.md's words are never read as the page's own markers or tokens
snip = make_pages.mcp_snippets(md.replace("claude\n```\n\nThe third line", "claude __REPO__ __VERSION__ <!--MCP-PROMPTS-->\n```\n\nThe third line", 1))
check(snip["setup"].endswith("claude __REPO__ __VERSION__ <!--MCP-PROMPTS-->"), "setup block with markers and tokens in it is read as it is")
real = make_pages.mcp_snippets
make_pages.mcp_snippets = lambda _md: snip
try:
    page = make_pages.landing("9.9", "diacid-9.9.fwsc")
    check("claude __REPO__ __VERSION__ &lt;!--MCP-PROMPTS--&gt;" in page and page.count('id="mcp-prompt-1"') == 1,
          "landing: MCP.md's __REPO__, __VERSION__ and marker text reach the page as text, not as ours")
finally:
    make_pages.mcp_snippets = real
for what, page in (("two prompt lists", "<!--MCP-SETUP--><!--MCP-PROMPTS--><!--MCP-PROMPTS--><!--MCP-COPY-->"),
                   ("two setups", "<!--MCP-SETUP--><!--MCP-SETUP--><!--MCP-COPY-->")):
    try:
        make_pages.with_mcp(page, "t")
        check(False, f"a page with {what} is refused")
    except SystemExit:
        check(True, f"a page with {what} is refused")
check(make_pages.mcp_snippets(md.replace("Make the FX darker", "Make the FX much darker", 1))["prompts"][1] == "Make the FX much darker",
      "a reworded session title reaches the page")
try:
    make_pages.with_mcp("<p>x</p><!--MCP-SETUP-->", "t")
    check(False, "a page with a marker but no copy script is refused")
except SystemExit:
    check(True, "a page with a marker but no copy script is refused")

# README.md's MCP quick start is the same block (tools/make_pages.py --readme), read here by its marker line
readme = (ROOT / "README.md").read_text(encoding="utf-8")
rl = readme.split("\n")
marks = [i for i, ln in enumerate(rl) if ln == make_pages.README_MCP]
check(len(marks) == 1 and rl[marks[0] + 1] == "```", "README.md: the MCP-SETUP line once, a plain fence after it")
if len(marks) == 1:
    rend = rl.index("```", marks[0] + 2)
    check("\n".join(rl[marks[0] + 2:rend]) == want_setup == got["setup"], "README.md: its MCP block is docs/MCP.md's setup block")
check(make_pages.readme_with_mcp(readme, md) == readme, "README.md is up to date (make_pages.py --readme changes nothing)")
moved = make_pages.readme_with_mcp(readme, md.replace("cd diacid\n", "cd diacid-fm1\n", 1))
check("\ncd diacid-fm1\n" in moved and moved.count("\n") == readme.count("\n"), "a changed MCP.md setup line reaches README.md")
for what, text in (("no MCP-SETUP line", readme.replace(make_pages.README_MCP + "\n", "", 1)),
                   ("two MCP-SETUP lines", readme.replace(make_pages.README_MCP, make_pages.README_MCP + "\n```\n```\n" + make_pages.README_MCP, 1)),
                   ("no fence after it", readme.replace(make_pages.README_MCP + "\n```", make_pages.README_MCP + "\n\n```", 1))):
    try:
        make_pages.readme_with_mcp(text, md)
        check(False, f"a README with {what} is refused")
    except SystemExit:
        check(True, f"a README with {what} is refused")

print("pages: all ok" if not fails else f"pages: {len(fails)} failed")
sys.exit(1 if fails else 0)
