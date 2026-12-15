#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Make the Diacid site for GitHub Pages (https://besermenji.github.io/diacid-fm1/):

  index.html                  what Diacid is, and the ways in: install, manual, source
  emu/                        Diacid in the browser (web/emu: build/emu, from web/emu/build.sh), with the screen reader
                              (words.js, words/ below, and fm1-reader's voice in emu/reader/)
  install/index.html          the web installer (web/x0x_installer.html, with fm1pkg.js, fm1ota.js
                              and the package's metadata inlined; Chrome or Edge, Web MIDI)
  backup/index.html           the project to a file and back (web/backup/index.html; Chrome or Edge, Web MIDI)
  manual/index.html, img/     the manual (tools/manual_html.py, from docs/MANUAL.md)
  firmware/diacid-VERSION.fwsc   the package the installer writes; also the download

  tools/make_pages.py build/diacid-0.1-beta.fwsc 0.1-beta OUT_DIR
  tools/make_pages.py --tokens IN.html OUT.html     one page with web/diacid.css and the MCP snippets in it (web/emu/build.sh)
  tools/make_pages.py --snippets                    the MCP snippets as JSON (docs/MCP.md's: tools/capture_pages.mjs checks the copy buttons with them)
  tools/make_pages.py --readme                      README.md's MCP quick start set to docs/MCP.md's setup block (readme_with_mcp)

Every page takes its colours from web/diacid.css: a page's <style> has a /*DIACID*/ comment where the sheet goes,
and defines no :root colours of its own (with_tokens refuses a page that does, or that lacks the marker).

The "Diacid and Claude Code" section of the landing page and the emulator's panel take their text from docs/MCP.md and
nowhere else (mcp_snippets): the setup block, and the four example prompts, which are the titles of its four sessions.
A page marks where they go with <!--MCP-SETUP-->, <!--MCP-PROMPTS-->, <!--MCP-COPY--> (the copy buttons' script) and
__MCP_DOC__ (the link to MCP.md). Static text and copy buttons: nothing on a page connects to MCP. README.md's MCP
quick start is the same setup block, after its README_MCP comment (--readme writes it, tests/host/pages_test.py checks it).

The package must be a release build (./build.sh --release X.Y-beta): its identity, FM-1_8XXYYZZ, is
what the installer checks the download against and what the FM-1 reports after the install."""
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC / "web"))
from make_site import product_of, strip_module  # noqa: E402  (Felucca's: the package format)

REPO = "https://github.com/Besermenji/diacid-fm1"

DIACID = SRC / "web" / "diacid.css"
MARK = "/*DIACID*/"


def with_tokens(page, name):
    """page with web/diacid.css where its /*DIACID*/ comment is. One marker, and no :root of the page's own: the
    colours are the sheet's."""
    if page.count(MARK) != 1:
        raise SystemExit(f"{name} must contain {MARK} once")
    css = re.sub(r"/\*.*?\*/", "", "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", page, re.S)), flags=re.S)
    if re.search(r":root\s*[{\[:,]", css):                 # a :root rule in a <style>; not a script or a comment
        raise SystemExit(f"{name} defines its own :root: its colours come from web/diacid.css")
    return page.replace(MARK, DIACID.read_text(encoding="utf-8").strip())


def mcp_snippets(md):
    """{"setup": the terminal block, "prompts": the four sessions' titles} of docs/MCP.md's text. Nothing else on the
    pages is copied from it: a reworded MCP.md that this cannot read stops the build instead of shipping old text.
    Headings count only outside a fenced block (a `## ` or `### ` line in an example is not one)."""
    section, fence = None, None                  # the "## " section we are in; the open fence: [info, lines] or None
    seen, first_fence, h3 = set(), None, []      # the sections seen; "Set it up"'s first fence; "Four sessions"' "### " lines
    for ln in md.splitlines():
        if ln.startswith("```"):
            if fence is None:
                fence = [ln[3:].strip(), []]
            else:
                if section == "Set it up" and first_fence is None:
                    first_fence = fence
                fence = None
        elif fence is not None:
            fence[1].append(ln)
        elif ln.startswith("## "):
            section = ln[3:].strip()
            seen.add(section)
        elif section == "Four sessions" and ln.startswith("### "):
            h3.append(ln)
    if not {"Set it up", "Four sessions"} <= seen or first_fence is None:
        raise SystemExit("docs/MCP.md needs '## Set it up' with a fenced block in it, and '## Four sessions'")
    info, body = first_fence[0], "\n".join(first_fence[1])
    if info or not body.startswith("git clone "):
        raise SystemExit("docs/MCP.md: the first fenced block under '## Set it up' must be the plain one that starts "
                         "with 'git clone'")
    prompts = [m[1] for m in (re.fullmatch(r'### "(.+)"', ln) for ln in h3) if m]
    if len(h3) != 4 or len(prompts) != 4:
        raise SystemExit(f"docs/MCP.md: '## Four sessions' needs four '### \"what you say\"' headings, found "
                         f"{len(h3)} headings, {len(prompts)} quoted")
    return {"setup": body, "prompts": prompts}


README_MCP = "<!-- MCP-SETUP: docs/MCP.md's \"Set it up\" block, copied by tools/make_pages.py --readme -->"


def readme_with_mcp(readme, md):
    """README.md's text with the fenced block right after its README_MCP line set to docs/MCP.md's setup block
    (mcp_snippets). The line must be there once, and the next line must open a plain fence that is closed."""
    lines = readme.split("\n")
    at = [i for i, ln in enumerate(lines) if ln.strip() == README_MCP]
    if len(at) != 1:
        raise SystemExit(f"README.md must contain the line {README_MCP} once, found {len(at)}")
    i = at[0] + 1
    if i >= len(lines) or lines[i] != "```":
        raise SystemExit("README.md: a plain ``` fence must follow the MCP-SETUP line")
    try:
        end = lines.index("```", i + 1)
    except ValueError:
        raise SystemExit("README.md: the MCP setup block's fence is not closed") from None
    return "\n".join(lines[:i + 1] + mcp_snippets(md)["setup"].split("\n") + lines[end:])


# One script for both pages: the text copied is the target's own textContent, so the clipboard holds what the page
# shows, from the one source. The clipboard API first; where it is missing or refuses (a page opened from file://
# in some browsers), a hidden textarea and execCommand; failing both, the text is selected for the reader to copy.
# Nothing here touches the network.
COPY_JS = """<script>
(function () {
  var say = document.getElementById("copy-status");
  function fallback(text) {
    var t = document.createElement("textarea");
    t.value = text;
    t.setAttribute("readonly", "");
    t.style.cssText = "position:fixed;top:0;left:0;opacity:0";
    document.body.appendChild(t);
    t.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(t);
    return ok;
  }
  function done(btn, ok, target) {
    var was = btn.getAttribute("data-label") || btn.textContent;
    btn.setAttribute("data-label", was);
    if (!ok) {
      var r = document.createRange();
      r.selectNodeContents(target);
      var s = getSelection();
      s.removeAllRanges();
      s.addRange(r);
    }
    btn.textContent = ok ? "Copied" : "Select and copy";
    btn.classList.toggle("done", ok);
    if (say) say.textContent = ok ? "Copied to the clipboard." : "Could not copy: the text is selected, press Ctrl+C or Cmd+C.";
    clearTimeout(btn.timer);
    btn.timer = setTimeout(function () { btn.textContent = was; btn.classList.remove("done"); if (say) say.textContent = ""; }, 1500);
  }
  Array.prototype.forEach.call(document.querySelectorAll("button.copy"), function (btn) {
    btn.addEventListener("click", function () {
      var target = document.getElementById(btn.getAttribute("data-copy")), text = target.textContent;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { done(btn, true, target); },
                                                 function () { done(btn, fallback(text), target); });
      } else {
        done(btn, fallback(text), target);
      }
    });
  });
})();
</script>"""


def with_mcp(page, name):
    """page with docs/MCP.md's snippets where its markers are, all in one pass (what MCP.md says is never read as a
    marker). A page that has any marker needs <!--MCP-COPY--> and <!--MCP-SETUP--> once; <!--MCP-PROMPTS--> at most
    once (the ids of its buttons' targets); __MCP_DOC__ is filled wherever it is."""
    marks = ("<!--MCP-SETUP-->", "<!--MCP-PROMPTS-->", "<!--MCP-COPY-->", "__MCP_DOC__")
    if not any(m in page for m in marks):
        return page
    for m, least in (("<!--MCP-SETUP-->", 1), ("<!--MCP-COPY-->", 1), ("<!--MCP-PROMPTS-->", 0)):
        if not least <= page.count(m) <= 1:
            raise SystemExit(f"{name} must contain {m} " + ("once" if least else "at most once"))
    snip = mcp_snippets((SRC / "docs" / "MCP.md").read_text(encoding="utf-8"))
    parts = {
        "<!--MCP-SETUP-->": '<div class="snippet"><pre tabindex="0"><code id="mcp-setup">' + html.escape(snip["setup"], quote=False) +
        '</code></pre><button type="button" class="copy" data-copy="mcp-setup" aria-label="Copy the setup commands">Copy</button></div>',
        "<!--MCP-PROMPTS-->": '<ul class="prompts">' + "".join(
            f'<li><code id="mcp-prompt-{i}">{html.escape(t, quote=False)}</code> '
            f'<button type="button" class="copy" data-copy="mcp-prompt-{i}" aria-label="Copy: {html.escape(t)}">Copy</button></li>'
            for i, t in enumerate(snip["prompts"], 1)) + "</ul>",
        "<!--MCP-COPY-->": '<p class="sr" id="copy-status" role="status"></p>\n' + COPY_JS,
        "__MCP_DOC__": REPO + "/blob/main/docs/MCP.md",
    }
    return re.sub("|".join(re.escape(m) for m in parts), lambda m: parts[m[0]], page)


def page_of(page, name):
    """a page as it is served: web/diacid.css (its colours) and docs/MCP.md's snippets in it"""
    return with_mcp(with_tokens(page, name), name)


# The licence texts a package travels with (LICENSING.md, "Notices a release carries"): the GPL and the
# Apache-2.0 text for the JieLi SDK files inside every package, the two fonts' OFL texts, the licensing
# notes. release.yml attaches the same files to the GitHub release.
NOTICES = ("LICENSE", "LICENSING.md", "LICENSES/Apache-2.0.txt",
           "assets/fonts/Barlow-OFL.txt", "assets/fonts/Terminus-LICENSE.txt")

NOTICES_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Diacid: licences</title>
<style>
/*DIACID*/
body { background: var(--ground); color: var(--ink); font: 16px/1.5 system-ui, sans-serif; max-width: 40rem; margin: 2rem auto; padding: 0 1rem; }
a { color: var(--link); }
a:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
.home { display: inline-block; font-weight: 700; letter-spacing: .03em; color: var(--muted); text-decoration: none; }
.home:hover { color: var(--accent); }
code { background: var(--card); padding: .08em .35em; border-radius: 4px; }
</style></head>
<body>
<a class="home" href="../../">Diacid</a>
<h1>Licences that go with the Diacid package</h1>
<ul>
<li><a href="LICENSE">LICENSE</a>: GPL-3.0, the licence of Diacid.</li>
<li><a href="LICENSING.md">LICENSING.md</a>: where each part comes from and under which licence.</li>
<li><a href="Apache-2.0.txt">Apache-2.0.txt</a>: covers the JieLi AC79 SDK files in every package
(<code>uboot.boot</code>, <code>cfg_tool.bin</code>, <code>eq_cfg_hw.bin</code>).</li>
<li><a href="Barlow-OFL.txt">Barlow-OFL.txt</a> and <a href="Terminus-LICENSE.txt">Terminus-LICENSE.txt</a>:
SIL OFL 1.1, the two fonts the screen is drawn with.</li>
</ul></body></html>
"""

LANDING = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Diacid for the FM-1</title>
<meta name="description" content="Diacid is firmware for the M-VAVE FM-1, with two 303s, a chord STAB and TB-3PO.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;600&family=Barlow+Semi+Condensed:wght@600;700&display=swap">
<style>
/*DIACID*/
body { background: var(--ground); color: var(--ink); margin: 0; padding-inline: 16px; padding-block: 48px 64px;
       font: 400 17px/1.6 "Barlow", "Helvetica Neue", Arial, sans-serif; }
main { max-width: 40rem; margin: 0 auto; }
h1 { font: 700 2.6rem/1.1 "Barlow Semi Condensed", "Barlow", sans-serif; margin: 0 0 .4rem; }
.lede { color: var(--muted); margin: 0 0 1.6rem; max-width: 34rem; }
.status { border-left: 3px solid var(--accent); background: var(--card); border-radius: 0 8px 8px 0; padding: 12px 16px; margin: 0 0 2rem; }
.ways { display: grid; gap: 12px; margin: 0 0 2rem; }
.ways a { display: block; text-decoration: none; color: var(--ink); background: var(--card); border: 1px solid var(--rule);
          border-radius: 10px; padding: 14px 18px; }
.ways a:hover { border-color: var(--accent); }
.ways a:focus-visible { border-color: var(--accent); outline: 2px solid var(--focus); outline-offset: 2px; }
.ways strong { font: 600 1.25rem "Barlow Semi Condensed", "Barlow", sans-serif; color: var(--accent); display: block; }
.ways span { color: var(--muted); font-size: .95rem; }
p.small { color: var(--muted); font-size: .9rem; }
a { color: var(--link); }
a:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
#claude { margin: 0 0 2rem; padding-top: 1.2rem; border-top: 1px solid var(--rule); }
#claude h2 { font: 600 1.45rem "Barlow Semi Condensed", "Barlow", sans-serif; margin: 0 0 .5rem; }
#claude p { margin: 0 0 .9rem; }
.snippet { margin: 0 0 1rem; }
pre { background: var(--card); border: 1px solid var(--rule); border-radius: 8px; padding: 12px 16px; margin: 0 0 .5rem; overflow-x: auto; line-height: 1.45; }
pre:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
code { font-family: "IBM Plex Mono", ui-monospace, Menlo, Consolas, monospace; font-size: .88em; }
.prompts { list-style: none; padding: 0; margin: 0 0 1rem; display: grid; gap: .5rem; }
.prompts li { display: flex; flex-wrap: wrap; gap: .3rem .8rem; align-items: center; }
.copy { font: inherit; font-size: .92rem; color: var(--ink); background: var(--card); border: 1px solid var(--edge);
        border-radius: 8px; padding: .3em .8em; cursor: pointer; }
.copy.done { border-color: var(--accent); }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); clip-path: inset(50%); white-space: nowrap; }
</style>
</head>
<body>
<main>
<h1>Diacid</h1>
<p class="lede">Diacid is firmware for the M-VAVE FM-1. It plays two 303s and a chord STAB, and TB-3PO writes their
lines for you. Write patterns, arrange them into a song and record your knob moves.</p>
<div class="status">Diacid installs and uninstalls the way Felucca does, and the installer can put M-VAVE's own firmware back. You
install it at your own risk.</div>
<nav class="ways" aria-label="Get Diacid">
  <a href="emu/"><strong>Try it in the browser</strong><span>Listen right here, and play it with a mouse, a touch screen or the keyboard. It runs the same code as the FM-1, so you don't need one.</span></a>
  <a href="install/"><strong>Install v__VERSION__</strong><span>Connect your FM-1 by USB and install from Chrome or Edge. There's nothing to install on your computer.</span></a>
  <a href="manual/"><strong>Manual</strong><span>Get started in ten steps, then read about everything else.</span></a>
  <a href="backup/"><strong>Back up your project</strong><span>Save your project to a file and load it back later. You can keep as many as you like.</span></a>
  <a href="https://charlesvestal.github.io/fm1-reader/"><strong>Screen reader</strong><span>Hear what the screen shows, in the page's own voice or through your own screen reader. FM-1 Screen Reader is Charles Vestal's.</span></a>
  <a href="firmware/__PKG__"><strong>Download __PKG__</strong><span>For the command-line installer: <code>python3 tools/fm1_install.py __PKG__</code></span></a>
  <a href="firmware/notices/"><strong>Licences</strong><span>GPL-3.0 for Diacid, Apache-2.0 for the JieLi SDK files in the package, SIL OFL for the fonts: the texts and what each covers.</span></a>
  <a href="__REPO__"><strong>Source</strong><span>On GitHub under GPL-3.0. Based on X0X by Charles Vestal, modified by Besermenji, and built on Felucca by Hügelton Instruments.</span></a>
</nav>
<section id="claude" aria-labelledby="claude-h">
<h2 id="claude-h">Diacid and Claude Code</h2>
<p>The repository has an MCP server, <code>x0x</code>, for <a href="https://claude.com/claude-code">Claude Code</a>. With it,
Claude Code builds Diacid, runs it in the simulator, writes songs and plays them to you, and you don't need an FM-1 for any of
that. With your FM-1 plugged into your Mac it also backs it up, flashes it and plays on it, and it asks you before each of those.</p>
<p>Paste this in a terminal. It needs <code>git</code>, <code>python3</code> and Claude Code:</p>
<!--MCP-SETUP-->
<p>When <code>claude</code> starts, approve the server <code>x0x</code>. Then ask, for example:</p>
<!--MCP-PROMPTS-->
<p><a href="__MCP_DOC__">docs/MCP.md</a> has every tool, the setup for all your folders, and these four sessions call by call.</p>
</section>
<p class="small">To go back to the official firmware, use M-VAVE's own updater, M-UPGRADE, from
<a href="https://www.m-vave.com/download">m-vave.com/download</a>. M-UPGRADE 3.11 finds v__VERSION__ but not older
versions. For those, use "Back to the stock firmware" in the installer. M-VAVE and FM-1 are trademarks of their owners.</p>
</main>
<!--MCP-COPY-->
</body>
</html>
"""


def landing(version, pkg):
    """the landing page of release VERSION, whose package is the file PKG. The page's own tokens first, then
    docs/MCP.md's text (so a token in it is MCP.md's, not ours)"""
    page = with_tokens(LANDING, "landing page").replace("__VERSION__", html.escape(version)) \
        .replace("__PKG__", pkg).replace("__REPO__", REPO)
    return with_mcp(page, "landing page")


def main(pkg, version, out):
    pkg, out = Path(pkg), Path(out)
    raw = pkg.read_bytes()
    product = product_of(raw)
    if not re.fullmatch(r"FM-1_8(\d\d|\d{6})", product) or product == "FM-1_800":
        raise SystemExit(f"{pkg}: identity {product!r}: make a release build (./build.sh --release X.Y-beta)")
    if b"FELUCCA-LOADER-1" not in raw:
        raise SystemExit(f"{pkg}: no update loader in it")
    name = f"diacid-{re.sub(r'[^A-Za-z0-9.-]', '-', version)}.fwsc"
    if out.exists():
        shutil.rmtree(out)
    for d in ("install", "manual", "firmware", "backup"):
        (out / d).mkdir(parents=True)
    shutil.copy(pkg, out / "firmware" / name)
    (out / "firmware" / "notices").mkdir()
    for n in NOTICES:
        shutil.copy(SRC / n, out / "firmware" / "notices" / Path(n).name)
    (out / "firmware" / "notices" / "index.html").write_text(with_tokens(NOTICES_PAGE, "notices page"), encoding="utf-8")
    # the installer
    page = (SRC / "web" / "x0x_installer.html").read_text(encoding="utf-8")
    lib = strip_module((SRC / "web" / "fm1pkg.js").read_text(encoding="utf-8")) + "\n" + \
        strip_module((SRC / "web" / "fm1ota.js").read_text(encoding="utf-8"))
    meta = json.dumps({"version": version, "product": product, "pkg": "../firmware/" + name})
    for mark in ("/*LIB*/", "/*META*/"):
        if page.count(mark) != 1:
            raise SystemExit(f"x0x_installer.html must contain {mark} once")
    page = with_tokens(page, "x0x_installer.html")
    (out / "install" / "index.html").write_text(page.replace("/*LIB*/", lib).replace("/*META*/", meta), encoding="utf-8")
    # the backup page (self-contained, but for the colours)
    (out / "backup" / "index.html").write_text(
        with_tokens((SRC / "web" / "backup" / "index.html").read_text(encoding="utf-8"), "backup/index.html"), encoding="utf-8")
    # the manual (a complete page; its images beside it)
    subprocess.run([sys.executable, str(SRC / "tools" / "manual_html.py"), str(SRC / "docs" / "MANUAL.md"),
                    str(out / "manual" / "index.html")], check=True, capture_output=True)
    shutil.copytree(SRC / "docs" / "img", out / "manual" / "img")
    # the landing page
    (out / "index.html").write_text(landing(version, name), encoding="utf-8")
    emu = SRC / "build" / "emu"
    if not (emu / "x0x.wasm").exists():
        raise SystemExit("no build/emu/x0x.wasm: run web/emu/build.sh (needs Emscripten)")
    # the page, wasm and worklet are one build (web/emu/build.sh): a page that is not the source's, with its colours, means
    # a stale build/emu, and it would ship beside a wasm that may not match it
    want = page_of((SRC / "web" / "emu" / "index.html").read_text(encoding="utf-8"), "emu/index.html")
    if (emu / "index.html").read_text(encoding="utf-8") != want:
        raise SystemExit("build/emu/index.html is not what web/emu/index.html, web/diacid.css and docs/MCP.md make "
                         "(one of them changed since the build): run web/emu/build.sh again")
    shutil.copytree(emu, out / "emu")
    # the screen reader's words files (fm1-reader): every one ever made, for the devices that point at them
    shutil.copytree(SRC / "web" / "words", out / "words")
    (out / ".nojekyll").write_text("")
    print(f"site: {out}: index.html, install/ ({product}), manual/, backup/, firmware/{name} ({len(raw)} B)")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--tokens":
        Path(sys.argv[3]).write_text(page_of(Path(sys.argv[2]).read_text(encoding="utf-8"), sys.argv[2]), encoding="utf-8")
    elif len(sys.argv) == 2 and sys.argv[1] == "--snippets":
        print(json.dumps(mcp_snippets((SRC / "docs" / "MCP.md").read_text(encoding="utf-8")), indent=1))
    elif len(sys.argv) == 2 and sys.argv[1] == "--readme":
        readme = SRC / "README.md"
        was = readme.read_text(encoding="utf-8")
        now = readme_with_mcp(was, (SRC / "docs" / "MCP.md").read_text(encoding="utf-8"))
        if now != was:
            readme.write_text(now, encoding="utf-8")
        print("README.md: MCP setup block " + ("updated from docs/MCP.md" if now != was else "already docs/MCP.md's"))
    elif len(sys.argv) != 4:
        sys.exit(__doc__)
    else:
        main(*sys.argv[1:4])
