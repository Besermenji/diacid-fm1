# Diacid licensing

Diacid is free software under the GNU General Public License, version 3 only
(`GPL-3.0-only`, full text in `LICENSE`). It is based on [X0X](https://github.com/charlesvestal/fm1-x0x)
by Charles Vestal, itself a fork of Felucca, and modified by Besermenji from 2026-11-27 (on X0X 1.3).
It keeps the licence of both. If you distribute Diacid, or firmware derived from it, you must give your
recipients its complete corresponding source under the same licence: each release is a tag of this
repository, and the release notes link to it.

## Notices a release carries

- `LICENSE` (the GPL-3.0 text) and this file.
- The notice that Diacid is based on X0X by Charles Vestal and modified by Besermenji, with the dates
  (README.md, the manual's credits, the installer and site pages, the release notes).
- The SIL OFL 1.1 texts of the two fonts (`assets/fonts/Barlow-OFL.txt`, `Terminus-LICENSE.txt`): the
  firmware holds the fonts as bitmaps, and the OFL asks for the copyright and licence to go with every copy.
- The Apache-2.0 text (`LICENSES/Apache-2.0.txt`, the SDK's own `LICENSE`), which covers the JieLi AC79 SDK files that go
  into every package: `uboot.boot`, `cfg_tool.bin`, `eq_cfg_hw.bin`.
- The MPL-2.0 files keep their headers; their source is part of the source offer above.

Where the texts are: the release workflow attaches `LICENSE`, `LICENSING.md`, the Apache-2.0 text and the two OFL
texts to each GitHub release, beside the packages (the shared builder only attests the packages themselves).
`tools/make_pages.py` puts the same files in `firmware/notices/` on the site, beside the package it serves.


## Where the code comes from

| What | Origin | Licence |
| --- | --- | --- |
| Platform: `firmware/hal/`, `firmware/loader/`, `firmware/src/{libc,lcd,gfx,usb,storage,ota}.c`, `tools/` (build, package, install), `web/` (installer) | [Felucca](https://github.com/hugelton/Felucca), Copyright (C) 2026 Leo Kuroshita (@kurogedelic), Hügelton Instruments; `usb.c` and `storage.c` changed for X0X and Diacid | GPL-3.0-only |
| `firmware/src/app/{editor,panel,main_fm1}.c` | adapted from Felucca's `editor.c`, `panel.c`, `main.c` / `audio.c` | GPL-3.0-only |
| The reverb (`dsp/fxbus*`, ROOM) and the rework of the 303's drive (`dsp/bass303*`) | luchak, in X0X | GPL-3.0-only |
| The delay and drive (`dsp/fxbus*`), DSP building blocks (`dsp/x0x_dsp.h`) and the pot curves in `tools/gen_dsp_tables.py` | ported from [9W9](https://github.com/athousanddetails/schwung-9W9) (athousanddetails), itself after [ER-99](https://github.com/matthewcieplak/er-99) (Matthew Cieplak) | GPL-3.0 |
| 303 (`dsp/bass303*`) | ported from [schwung-303](https://github.com/charlesvestal/schwung-303): Open303 by Robin Schmidt (MIT), Devilfish extensions after jc303 (midilab), RAT drive after dm-Rat (Dave Mollen) | GPL-3.0 (Open303 parts MIT) |
| TB-3PO (`seq/tb3po*`) | ported from [schwung-tb3po](https://github.com/charlesvestal/schwung-tb3po), itself a port of the Phazerville Hemisphere Suite `TB_3PO` applet (djphazer and contributors) | GPL-3.0 |
| The second core's start-up and job hand-off (`firmware/hal/fm1_cpu1.*`) | X0X, after what [Melodee](https://github.com/keremimo/melodee) (keremimo)'s dual-core audio found, with [Jangada](https://github.com/zednaked/jangada) (zednaked)'s measurements and mailbox layout | GPL-3.0-only |
| Speed-ups of the 303's render (passes over sub-blocks, the shared coefficients; `dsp/bass303*`), the same samples bit for bit | after [Optimist](https://github.com/w0ts/optimist) (henri / hdavid), a fork of X0X | GPL-3.0-only |
| The idea of a browser emulator for FM-1 firmware (`web/emu/`) | [Groove OS](https://www.groove-os.com/) by Peter Gombos, whose site runs its firmware in the browser; no code from it | credit only |
| The screen reader's firmware side: `firmware/src/announce.c`, `tools/gen_words.py` | [fm1-base](https://github.com/charlesvestal/fm1-base) (`device/announce.c`, `tools/gen_words.py`), Copyright (C) 2026 Charles Vestal, copied by [fm1-reader](https://github.com/charlesvestal/fm1-reader)'s `tools/sync_announce.sh` | MPL-2.0 (compatible with the GPL: MPL-2.0 section 3.3) |
| The flash parts the storage may use: `firmware/hal/fm1_flash_ok.h`, `tests/host/flash_ok_test.c` | [fm1-base](https://github.com/charlesvestal/fm1-base) (`device/fm1_flash_ok.h`, `tests/flash_ok_test.c`, fm1-base#35), Copyright (C) 2026 Laurens (@profikid) | MPL-2.0 (compatible with the GPL: MPL-2.0 section 3.3) |
| The update handshake's tests: `tests/ota_hs_test.c`, `tests/host/installer_hs_test.mjs` | [felucca-bsp](https://github.com/hugelton/felucca-bsp)'s `tests/ota_test.c` and [fm1-base](https://github.com/charlesvestal/fm1-base)'s `tests/installer_hs_test.mjs`, Copyright (C) 2026 Charles Vestal | MPL-2.0 (compatible with the GPL: MPL-2.0 section 3.3) |
| Everything else in `firmware/src/{app,dsp,seq}`, `host/`, `tests/` | X0X (Charles Vestal) and Diacid (Besermenji) | GPL-3.0-only |

## Contributors to X0X whose work is in Diacid

Their copyright stays theirs, under the GPL-3.0-only: luchak (the reverb, the 303 drive's rework), Kerem
Kilic (Ellic Studio: scales and the white-key mapping, the host tests, the signed build workflow
`.github/workflows/release.yml`), Tom Peak Walcher (tap tempo), Filip Tomaszewski (long 303 notes from SEQ),
Nick Gregorich (Start and Continue queued after a MIDI Stop), qnosuke (the Japanese manual of an earlier
version, no longer in the tree).

## Felucca Assets

Felucca's non-GPL assets — the icon atlas, the panel photo and the Hügelton drum pack —
are **not** part of this fork and are not used by it, and Felucca's `.github/FUNDING.yml` (its sponsor and shop links) is removed. Felucca's section 7 additional
permission concerns those assets only, so it is not needed here.

## Third-party material

| What | Licence | Where |
| --- | --- | --- |
| Barlow Semi Condensed (The Barlow Project Authors), the default UI face | SIL OFL 1.1 | `assets/fonts/BarlowSemiCondensed-*.ttf`, `assets/fonts/Barlow-OFL.txt` |
| Terminus (Dimitar Toshkov Zhekov), the `terminus` font set | SIL OFL 1.1 | `assets/fonts/ter-u*.bdf`, `assets/fonts/Terminus-LICENSE.txt` |
| The emulator page's own voice ("This page's voice"), copied into `emu/reader/` of the site at build time by `web/emu/build.sh` from a checkout of [fm1-reader](https://github.com/charlesvestal/fm1-reader) beside this one (nothing of it is in this tree, except `web/emu/words.js`, a copy of its `web/words.js`): `tts.js`, `tts_worker.js`, `words.js`, Copyright (c) 2026 Charles Vestal | MIT | `web/emu/words.js`; the site's `emu/reader/` |
| The same voice's speech engine, `espeak/espeak.js` and `espeak.wasm`: [eSpeak NG](https://github.com/espeak-ng/espeak-ng) compiled to WebAssembly (English only) by fm1-reader, from espeak-ng commit `688cb60368d6e0998f3632af8d1c3c2ad4191fc2` plus fm1-reader's `tts_wrap.c`; its source and build script are in fm1-reader (`web/espeak/README.md`, `tools/build_espeak_web.sh`) | GPL-3.0-or-later (compatible with Diacid's GPL-3.0-only) | the site's `emu/reader/espeak/`, with fm1-reader's copy of the licence text |
| JieLi AC79 SDK: `uboot.boot`, `cfg_tool.bin`, `eq_cfg_hw.bin` are read from your SDK checkout at build time and placed in every package (the SDK has no NOTICE file); no SDK files are in this tree | Apache-2.0 (the licence text goes with the release) | <https://gitee.com/Jieli-Tech/fw-AC79_AIoT_SDK> |

## Trademarks

"Felucca" and "Hügelton Instruments" are names of Hügelton Instruments. "M-VAVE" and
"FM-1" are trademarks of their respective owners. TB-303 is a trademark of
Roland Corporation, used only to describe what the parts emulate. "X0X" is the name of Charles
Vestal's firmware; Diacid does not use it for itself. Diacid is independent firmware; it is not
affiliated with, endorsed by or supported by any of them, or by the authors of X0X.

## Radio

Diacid never enables the Bluetooth / Wi-Fi radio of the hardware.
