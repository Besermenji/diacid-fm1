#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""The DIACID screens and the boot animation, from the simulator (the firmware's own drawing, not a re-drawing):

  OUTDIR/screen-*.png   every screen of tests/scenarios/showcase_diacid.x0x, 480x480 (2x, nearest neighbour)
  OUTDIR/boot.gif       the boot screen: the host's `splash T` for T = 0, 30 .. 270 (the frames the device draws,
                        one every SPLASH_STEP_MS = 30 ms), 480x480, the last frame held so it reads
  docs/img/boot.gif     the same bytes: the README's hero (README_GIF; GitHub renders it only from the repository)

  tools/capture_media.py [OUTDIR] [--rebuild]       (OUTDIR default: build/media)

Builds build/host/x0x_host (host/build_host.sh) when it is missing or older than its sources, or with --rebuild.
Needs Pillow and a C compiler; no network. (A host build from a clean build/ makes the fonts: Pillow with raqm,
BUILDING.md's prerequisites.) Writes only into OUTDIR (its own screen-*.png and boot.gif are replaced) and README_GIF.
The same commit gives the same bytes, but for the AUDIO LOAD digits on screen-mix.png: the host measures them."""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

from gen_manual_figures import SHOTS, SONG_SHOTS, SRC, nearest

HOST = SRC / "build" / "host" / "x0x_host"
SCENARIO = SRC / "tests" / "scenarios" / "showcase_diacid.x0x"
SPLASH_STEP_MS = 30                 # firmware/src/app/splash.c: one frame every 30 ms, frames 0..270 in the 300 ms
SPLASH_FRAMES = range(0, 300, SPLASH_STEP_MS)
HOLD_MS = 1500                      # the last frame stays this long before the loop restarts
SCALE = 2
README_GIF = SRC / "docs" / "img" / "boot.gif"      # the README's copy of boot.gif (its screens are the manual's figures)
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


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("outdir", nargs="?", default=str(SRC / "build" / "media"))
    ap.add_argument("--rebuild", action="store_true", help="build the host simulator even if it looks up to date")
    a = ap.parse_args()
    out = Path(a.outdir)
    build_host(a.rebuild)
    out.mkdir(parents=True, exist_ok=True)
    for old in list(out.glob("screen-*.png")) + [out / "boot.gif"]:
        old.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        r = subprocess.run([str(HOST), str(SCENARIO), str(tmp)], cwd=SRC, capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"the scenario failed (exit {r.returncode}):\n{r.stdout}{r.stderr}")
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
