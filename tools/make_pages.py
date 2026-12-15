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
  tools/make_pages.py --tokens IN.html OUT.html     one page with web/diacid.css in it (web/emu/build.sh)

Every page takes its colours from web/diacid.css: a page's <style> has a /*DIACID*/ comment where the sheet goes,
and defines no :root colours of its own (with_tokens refuses a page that does, or that lacks the marker).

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
</style></head>
<body>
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
.status { border: 1px solid var(--rule); background: var(--card); border-radius: 8px; padding: 12px 16px; margin: 0 0 2rem; }
.ways { display: grid; gap: 12px; margin: 0 0 2rem; }
.ways a { display: block; text-decoration: none; color: var(--ink); background: var(--card); border: 1px solid var(--rule);
          border-radius: 10px; padding: 14px 18px; }
.ways a:hover { border-color: var(--accent); }
.ways a:focus-visible { border-color: var(--accent); outline: 2px solid var(--focus); outline-offset: 2px; }
.ways .card { background: var(--card); border: 1px solid var(--rule); border-radius: 10px; padding: 14px 18px; }
.ways .card a { color: var(--link); text-decoration: none; border: 0; padding: 0; background: none; display: inline; }
.ways .card a:hover, .ways .card a:focus-visible { text-decoration: underline; }
.ways .card a:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
.ways strong { font: 600 1.25rem "Barlow Semi Condensed", "Barlow", sans-serif; color: var(--accent); display: block; }
.ways span { color: var(--muted); font-size: .95rem; }
p.small { color: var(--muted); font-size: .9rem; }
a { color: var(--link); }
a:focus-visible { outline: 2px solid var(--focus); outline-offset: 2px; }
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
  <div class="card"><strong><a href="install/">Install v__VERSION__</a></strong><span>Connect your FM-1 by USB and install from Chrome or Edge. There's nothing to install on your computer.</span></div>
  <a href="manual/"><strong>Manual</strong><span>Get started in ten steps, then read about everything else.</span></a>
  <a href="backup/"><strong>Back up your project</strong><span>Save your project to a file and load it back later. You can keep as many as you like.</span></a>
  <a href="https://charlesvestal.github.io/fm1-reader/"><strong>Screen reader</strong><span>Hear what the screen shows, in the page's own voice or through your own screen reader. FM-1 Screen Reader is Charles Vestal's.</span></a>
  <a href="firmware/__PKG__"><strong>Download __PKG__</strong><span>For the command-line installer: <code>python3 tools/fm1_install.py __PKG__</code></span></a>
  <a href="firmware/notices/"><strong>Licences</strong><span>GPL-3.0 for Diacid, Apache-2.0 for the JieLi SDK files in the package, SIL OFL for the fonts: the texts and what each covers.</span></a>
  <a href="__REPO__"><strong>Source</strong><span>On GitHub under GPL-3.0. Based on X0X by Charles Vestal, modified by Besermenji, and built on Felucca by Hügelton Instruments.</span></a>
</nav>
<p class="small">To go back to the official firmware, use M-VAVE's own updater, M-UPGRADE, from
<a href="https://www.m-vave.com/download">m-vave.com/download</a>. M-UPGRADE 3.11 finds v__VERSION__ but not older
versions. For those, use "Back to the stock firmware" in the installer. M-VAVE and FM-1 are trademarks of their owners.</p>
</main>
</body>
</html>
"""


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
    (out / "index.html").write_text(with_tokens(LANDING, "landing page").replace("__VERSION__", html.escape(version))
                                    .replace("__PKG__", name).replace("__REPO__", REPO), encoding="utf-8")
    emu = SRC / "build" / "emu"
    if not (emu / "x0x.wasm").exists():
        raise SystemExit("no build/emu/x0x.wasm: run web/emu/build.sh (needs Emscripten)")
    # the page, wasm and worklet are one build (web/emu/build.sh): a page that is not the source's, with its colours, means
    # a stale build/emu, and it would ship beside a wasm that may not match it
    want = with_tokens((SRC / "web" / "emu" / "index.html").read_text(encoding="utf-8"), "emu/index.html")
    if (emu / "index.html").read_text(encoding="utf-8") != want:
        raise SystemExit("build/emu is older than web/emu/ (index.html differs): run web/emu/build.sh again")
    shutil.copytree(emu, out / "emu")
    # the screen reader's words files (fm1-reader): every one ever made, for the devices that point at them
    shutil.copytree(SRC / "web" / "words", out / "words")
    (out / ".nojekyll").write_text("")
    print(f"site: {out}: index.html, install/ ({product}), manual/, backup/, firmware/{name} ({len(raw)} B)")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--tokens":
        Path(sys.argv[3]).write_text(with_tokens(Path(sys.argv[2]).read_text(encoding="utf-8"), sys.argv[2]), encoding="utf-8")
    elif len(sys.argv) != 4:
        sys.exit(__doc__)
    else:
        main(*sys.argv[1:4])
