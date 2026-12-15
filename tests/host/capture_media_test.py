#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""tools/capture_media.py --check: a stale image fails it, a measured AUDIO LOAD digit does not, and it writes
nothing. On images made here (not docs/img: whether the committed ones are stale is the release check's question,
not the tests'). Needs build/host/x0x_host (run after host-build)."""
import base64
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import capture_media as cm  # noqa: E402
from PIL import Image  # noqa: E402

bad = 0


def ok(cond, what):
    global bad
    print(f"{what:<78} {'ok' if cond else 'FAIL'}")
    bad += 0 if cond else 1


def tree_hash(d):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(d).iterdir())}


def check(d):
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "capture_media.py"), "--check", str(d)],
                       cwd=ROOT, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def flip_pixel(path, xy):
    """path saved again with the pixel at xy changed"""
    im = Image.open(path).convert("RGB")
    r, g, b = im.getpixel(xy)
    im.putpixel(xy, (r ^ 0xFF, g, b))
    im.save(path)


def stale_names(fresh, d):
    return [n for n, _ in cm.compare(fresh, d)]


readme_gif = hashlib.sha256(cm.README_GIF.read_bytes()).hexdigest() if cm.README_GIF.exists() else None
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    fresh = cm.render_committed(t / "render")
    good = t / "good"
    shutil.copytree(fresh, good)
    before = tree_hash(good)
    want = {"boot.gif", "fm1-panel.svg", "fm1-keys.svg"} | set(cm.SHOTS.values()) | set(cm.SONG_SHOTS.values())
    ok({p.name for p in fresh.iterdir()} == want, "it makes docs/img's 14 files: boot.gif, the 2 SVGs, 11 screens")

    code, out = check(good)
    ok(code == 0 and "stale" not in out, "--check on an up-to-date copy: exit 0, nothing stale")
    ok(tree_hash(good) == before, "--check writes nothing into the folder it checks")

    def case(name, change):
        d = t / name
        if d.exists():
            shutil.rmtree(d)
        shutil.copytree(good, d)
        change(d)
        return d

    # the one that fails on purpose: a byte changed in a copy of an image
    def byte(d):
        p = d / "screen-303.png"
        b = bytearray(p.read_bytes())
        b[len(b) // 2] ^= 0x01
        p.write_bytes(bytes(b))
    d = case("byte", byte)
    code, out = check(d)
    ok(code == 1 and "stale: " in out and "screen-303.png" in out, "a byte changed in screen-303.png: exit 1, named")
    ok(sum(line.startswith("stale: ") for line in out.splitlines()) == 1, "  ... and only that file is reported")

    d = case("pixel", lambda d: flip_pixel(d / "screen-home.png", (300, 300)))
    ok(stale_names(fresh, d) == ["screen-home.png"], "one pixel changed in screen-home.png: stale")
    d = case("recompressed", lambda d: Image.open(good / "screen-home.png").save(d / "screen-home.png",
                                                                                    compress_level=1))
    ok(d.joinpath("screen-home.png").read_bytes() != good.joinpath("screen-home.png").read_bytes()
       and not stale_names(fresh, d), "the same pixels in other bytes (another compression): not stale")

    (mx0, my0, mx1, my1), = cm.MASKS["screen-mix.png"]
    inside = ((mx0 + 4) * cm.SCALE, (my0 + 4) * cm.SCALE)
    d = case("mask-in", lambda d: flip_pixel(d / "screen-mix.png", inside))
    ok(not stale_names(fresh, d), "screen-mix.png changed inside AUDIO LOAD's digits: not stale")
    d = case("mask-out", lambda d: flip_pixel(d / "screen-mix.png", ((mx0 - 1) * cm.SCALE, my0 * cm.SCALE)))
    ok(stale_names(fresh, d) == ["screen-mix.png"], "screen-mix.png changed just left of the mask: stale")

    def gif(d):
        frames, loop = cm.gif_frames(d / "boot.gif")
        ims = [f for f, _ in frames]
        ims[3].putpixel((240, 240), (255, 0, 255))
        cm.boot_gif(ims, d / "boot.gif")
    d = case("gif", gif)
    ok(stale_names(fresh, d) == ["boot.gif"], "a pixel of boot.gif's frame 3 changed: stale")

    d = case("svg", lambda d: (d / "fm1-panel.svg").write_text(
        (d / "fm1-panel.svg").read_text().replace("Volume", "Volum")))
    ok(stale_names(fresh, d) == ["fm1-panel.svg"], "a word of fm1-panel.svg changed: stale")
    def svg_img(d):                                  # the panel's screen swapped for another screenshot
        p = d / "fm1-panel.svg"
        other = "data:image/png;base64," + base64.b64encode((fresh / "screen-home.png").read_bytes()).decode()
        p.write_text(cm.DATA_URI.sub(other, p.read_text()))
    d = case("svg-img", svg_img)
    ok(stale_names(fresh, d) == ["fm1-panel.svg"], "another screen inside fm1-panel.svg: stale")

    d = case("missing", lambda d: (d / "screen-song.png").unlink())
    code, out = check(d)
    ok(code == 1 and "screen-song.png (missing)" in out, "screen-song.png missing: exit 1, named")

ok(readme_gif is None or hashlib.sha256(cm.README_GIF.read_bytes()).hexdigest() == readme_gif,
   "docs/img/boot.gif is untouched")
print("capture_media --check tests " + ("passed" if not bad else f"FAILED ({bad})"))
sys.exit(1 if bad else 0)
