#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""The DIACID screens and the boot animation, from the simulator (the firmware's own drawing, not a re-drawing):

  OUTDIR/screen-*.png   every screen of tests/scenarios/showcase_diacid.x0x, 480x480 (2x, nearest neighbour)
  OUTDIR/boot.gif       the boot screen: the host's `splash T` for T = 0, 30 .. 270 (the frames the device draws,
                        one every SPLASH_STEP_MS = 30 ms), 480x480, the last frame held so it reads
  docs/img/boot.gif     the same bytes: the README's hero (README_GIF; GitHub renders it only from the repository)

  tools/capture_media.py [OUTDIR] [--rebuild]       (OUTDIR default: build/media)
  tools/capture_media.py --check [DIR]              (DIR default: docs/img)

Builds build/host/x0x_host (host/build_host.sh) when it is missing or older than its sources, or with --rebuild.
Needs Pillow and a C compiler; no network. (A host build from a clean build/ makes the fonts: Pillow with raqm,
BUILDING.md's prerequisites.) Writes only into OUTDIR (its own screen-*.png and boot.gif are replaced) and README_GIF.
The same commit gives the same bytes, but for the AUDIO LOAD digits on screen-mix.png: the host measures them.

--check: are docs/img's images this commit's? It makes them again in a temporary folder (boot.gif as above;
the manual's figures as tools/gen_manual_figures.py makes them, from the tour and song scenarios, run there too),
compares each with DIR's and prints every stale one; exit 1 if any is stale (missing, unreadable or a different
picture). It compares pictures, not bytes (PNG and GIF bytes depend on the zlib and Pillow that wrote them): a
PNG's size and pixels, a GIF's frames, their pixels and durations and its loop, an SVG's text and the pixels of the
PNGs inside it. Not compared: MASKS, the pixels the host measures. It writes nothing into DIR, docs/img or OUTDIR."""
import argparse
import base64
import io
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

from gen_manual_figures import SHOTS, SONG_SHOTS, SRC, figures, nearest

HOST = SRC / "build" / "host" / "x0x_host"
SCENARIOS = SRC / "tests" / "scenarios"
SCENARIO = SCENARIOS / "showcase_diacid.x0x"
SPLASH_STEP_MS = 30                 # firmware/src/app/splash.c: one frame every 30 ms, frames 0..270 in SPLASH_ANIM_MS (300 ms);
                                    # the device then holds the last one on to SPLASH_MS
SPLASH_FRAMES = range(0, 300, SPLASH_STEP_MS)
HOLD_MS = 1500                      # the last frame stays this long before the loop restarts
SCALE = 2
README_GIF = SRC / "docs" / "img" / "boot.gif"      # the README's copy of boot.gif (its screens are the manual's figures)
# what --check leaves out, per file: (x0, y0, x1, y1) in the screen's 240x240 pixels (the file's are SCALE times).
# screen-mix.png: MIX's AUDIO LOAD row (firmware/src/app/ui.c, the MIX page: "NN%" at x 70, y 50 of the band, in
# FONT_XS, 15 high, and GUARD at x 100 while the overload guard acts), band 1 starting at screen row 92
MASKS = {"screen-mix.png": [(70, 142, 240, 157)]}
# what the host build reads: the simulator, the firmware and its tables' generators
SOURCES = ["host", "firmware/src", "firmware/hal", "firmware/words.tsv", "tools/gen_font.py",
           "tools/gen_dsp_tables.py", "tools/gen_words.py"]


def newest_source():
    t = 0.0
    for s in SOURCES:
        p = SRC / s
        for f in [p] if p.is_file() else p.rglob("*"):
            if f.is_file():
                t = max(t, f.stat().st_mtime)
    return t


def build_host(force):
    if not force and HOST.exists() and HOST.stat().st_mtime >= newest_source():
        return
    print("building the host simulator")
    subprocess.run(["sh", str(SRC / "host" / "build_host.sh")], cwd=SRC, check=True)


def run_scenario(scenario, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(HOST), str(scenario), str(outdir)], cwd=SRC, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{scenario.name} failed (exit {r.returncode}):\n{r.stdout}{r.stderr}")


def boot_gif(frames, path):
    """frames: PIL images, one palette for all of them and no dithering (the splash has few colours: when they
    fit in 256 the GIF is exact)"""
    sheet = Image.new("RGB", (frames[0].width, frames[0].height * len(frames)))
    for i, f in enumerate(frames):
        sheet.paste(f, (0, i * f.height))
    pal = sheet.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    ms = [SPLASH_STEP_MS] * (len(q) - 1) + [HOLD_MS]
    q[0].save(path, save_all=True, append_images=q[1:], duration=ms, loop=0, optimize=False)
    return len(sheet.getcolors(1 << 24))


def render_committed(tmp):
    """docs/img's generated files, made again into tmp/img (the scenarios' shots in tmp too); tmp/img"""
    img = tmp / "img"
    img.mkdir(parents=True)
    run_scenario(SCENARIO, tmp / "showcase")
    boot_gif([nearest(tmp / "showcase" / f"boot_{t:03d}.png", SCALE) for t in SPLASH_FRAMES], img / README_GIF.name)
    run_scenario(SCENARIOS / "tour.x0x", tmp / "tour")
    run_scenario(SCENARIOS / "song.x0x", tmp / "song")
    figures(tmp / "tour", img)
    return img


def differing(a, b, masks=()):
    """how many pixels of RGB images a and b differ, outside masks (screen rectangles, SCALE times)"""
    d = ImageChops.difference(a, b)
    for x0, y0, x1, y1 in masks:
        d.paste((0, 0, 0), (x0 * SCALE, y0 * SCALE, x1 * SCALE, y1 * SCALE))
    r, g, bl = d.split()
    return ImageChops.lighter(ImageChops.lighter(r, g), bl).point(lambda v: 255 if v else 0).histogram()[255]


def picture_diff(a, b, masks=()):
    """why RGB images a (committed) and b (fresh) are not the same picture, or None"""
    if a.size != b.size:
        return f"{a.width}x{a.height}, this commit's is {b.width}x{b.height}"
    n = differing(a, b, masks)
    return f"{n} pixel{'s' * (n != 1)} differ{'s' * (n == 1)}" if n else None


def gif_frames(path):
    with Image.open(path) as im:
        out = []
        for i in range(getattr(im, "n_frames", 1)):
            im.seek(i)
            out.append((im.convert("RGB"), im.info.get("duration")))
        return out, im.info.get("loop")


DATA_URI = re.compile(r"data:image/png;base64,([A-Za-z0-9+/=]+)")


def stale(committed, fresh, masks=()):
    """why the committed file is not what this commit makes (fresh), or None"""
    if not committed.exists():
        return "missing"
    try:
        if fresh.suffix == ".png":
            with Image.open(committed) as a, Image.open(fresh) as b:
                return picture_diff(a.convert("RGB"), b.convert("RGB"), masks)
        if fresh.suffix == ".gif":
            (fa, la), (fb, lb) = gif_frames(committed), gif_frames(fresh)
            if len(fa) != len(fb):
                return f"{len(fa)} frames, this commit's has {len(fb)}"
            if la != lb:
                return f"loop {la}, this commit's is {lb}"
            for i, ((a, da), (b, db)) in enumerate(zip(fa, fb)):
                why = picture_diff(a, b) or (da != db and f"{da} ms, this commit's is {db} ms")
                if why:
                    return f"frame {i}: {why}"
            return None
        if fresh.suffix == ".svg":
            ta, tb = committed.read_text(), fresh.read_text()
            if DATA_URI.sub("", ta) != DATA_URI.sub("", tb):
                return "the drawing differs"
            ia, ib = DATA_URI.findall(ta), DATA_URI.findall(tb)
            if len(ia) != len(ib):
                return f"{len(ia)} embedded images, this commit's has {len(ib)}"
            for i, (ua, ub) in enumerate(zip(ia, ib)):
                with Image.open(io.BytesIO(base64.b64decode(ua))) as a, \
                        Image.open(io.BytesIO(base64.b64decode(ub))) as b:
                    why = picture_diff(a.convert("RGB"), b.convert("RGB"))
                if why:
                    return f"embedded image {i}: {why}"
            return None
        return None if committed.read_bytes() == fresh.read_bytes() else "the bytes differ"
    except Exception as e:                                           # a damaged file: unreadable is stale too
        return f"unreadable: {type(e).__name__}: {e}"


def compare(fresh_dir, committed_dir):
    """[(name, why)] for every file of fresh_dir that committed_dir does not hold as it is"""
    out = []
    for f in sorted(fresh_dir.iterdir()):
        why = stale(committed_dir / f.name, f, MASKS.get(f.name, ()))
        if why:
            out.append((f.name, why))
    return out


def show(p):
    p = Path(p).resolve()
    return str(p.relative_to(SRC)) if p.is_relative_to(SRC) else str(p)


def check(committed_dir):
    committed_dir = Path(committed_dir)
    with tempfile.TemporaryDirectory() as tmp:
        fresh = render_committed(Path(tmp))
        names = sorted(p.name for p in fresh.iterdir())
        bad = compare(fresh, committed_dir)
    for name, why in bad:
        print(f"stale: {show(committed_dir / name)} ({why})")
    other = sorted(p.name for p in committed_dir.iterdir() if p.name not in names) if committed_dir.is_dir() else []
    if other:
        print(f"not made by these tools, not checked: {', '.join(other)}")
    masked = ", ".join(f"{n} (AUDIO LOAD)" for n in MASKS)
    if bad:
        print(f"{len(bad)} of {len(names)} images in {show(committed_dir)} are stale: run tests/run_tests.sh, "
              f"tools/gen_manual_figures.py and tools/capture_media.py (BUILDING.md, Publishing a release)")
        return 1
    print(f"{len(names)} images in {show(committed_dir)} are this commit's (not compared: {masked})")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("outdir", nargs="?", default=str(SRC / "build" / "media"))
    ap.add_argument("--rebuild", action="store_true", help="build the host simulator even if it looks up to date")
    ap.add_argument("--check", nargs="?", const=str(README_GIF.parent), metavar="DIR",
                    help="compare DIR (default docs/img) with this commit's images; exit 1 if any is stale")
    a = ap.parse_args()
    build_host(a.rebuild)
    if a.check:
        sys.exit(check(a.check))
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    for old in list(out.glob("screen-*.png")) + [out / "boot.gif"]:
        old.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        run_scenario(SCENARIO, tmp)
        want = set(SHOTS.values()) | set(SONG_SHOTS.values())      # the manual's figures: all of them, one for one
        got = {p.name for p in tmp.glob("screen-*.png")}
        if want - got:
            sys.exit(f"{SCENARIO.name} shot no {', '.join(sorted(want - got))}")
        written = []
        for name in sorted(got):
            nearest(tmp / name, SCALE).save(out / name, optimize=True)
            written.append(out / name)
        frames = [nearest(tmp / f"boot_{t:03d}.png", SCALE) for t in SPLASH_FRAMES]
        colours = boot_gif(frames, out / "boot.gif")
        written.append(out / "boot.gif")
        if README_GIF.resolve() != (out / "boot.gif").resolve():
            README_GIF.write_bytes((out / "boot.gif").read_bytes())
    total = sum(p.stat().st_size for p in written)
    print(f"{len(got)} screens and boot.gif ({len(frames)} frames, {colours} colours) in {out}: {total / 1024:.0f} KiB; "
          f"boot.gif also in {README_GIF.relative_to(SRC)}")


if __name__ == "__main__":
    main()
