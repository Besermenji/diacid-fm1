# Diacid for the M-VAVE FM-1

<p align="center"><img src="docs/img/boot.gif" width="240" alt="Diacid's boot animation, as the firmware draws it: DIACID over a dicarboxylic acid giving up its two H+, and 303 303 STAB SUB PAD under it"></p>

<p align="center"><strong>Firmware for the M-VAVE FM-1: two 303s, a chord STAB, a SUB and a PAD, made to play beside a drum machine.</strong></p>

<p align="center"><a href="https://besermenji.github.io/diacid-fm1/emu/">Try it in the browser</a> · <a href="https://besermenji.github.io/diacid-fm1/install/">Install</a></p>

> **Diacid is based on [X0X](https://github.com/charlesvestal/fm1-x0x) by Charles Vestal, and
> modified by Besermenji from 2026-11-27 (on X0X 1.3).** It plays two 303s, a chord STAB, a SUB and
> a PAD (the STAB and the PAD also as 2-operator FM), and follows another box's Program Changes.
> The USB name is "Diacid FM-1", and the firmware number starts with 8 instead of 9
> (`./build.sh --release 1.11` gives `FM-1_8011100`). Back the project up with `tools/x0x_backup.py`
> (docs/MANUAL.md, "Back up your project"): X0X's own backup page refuses that number. Projects
> saved by X0X 1.3 or earlier don't load. Bugs in Diacid go to
> [this repository](https://github.com/Besermenji/diacid-fm1/issues), not to X0X's.

Diacid turns the M-VAVE FM-1 into two **303s** with an acid line generator, a chord **STAB**, a **SUB**
and a **PAD**, made to play beside a drum machine. Each part can play its own pattern, you can
string patterns into a song, and you can record knob moves. Everything runs in stereo, with a shared
reverb and tape delay and a punchy master compressor. Over USB, the FM-1 is both a MIDI device and
an audio input, with no driver needed.

| The FM-1 | Its screen |
|:---:|:---:|
| <img src="docs/img/fm1-panel.svg" width="400" alt="A drawing of the FM-1's front panel running Diacid, each control labelled with what it does"> | <img src="docs/img/screen-home.png" width="288" alt="HOME at 125 BPM: a row of patterns, then a line of steps for each part, 303A, 303B, STAB, SUB and PAD"> |
| A drawing of the FM-1, with the firmware's own screen in it (the manual's figure) | HOME, from the simulator. The emulator in the browser is the same code, compiled to WebAssembly |

- **Read the manual**: [docs/MANUAL.md](docs/MANUAL.md)
- **Build and install it**: [BUILDING.md](BUILDING.md)
- **Use it with Claude Code**: [docs/MCP.md](docs/MCP.md)

> **Installing it is at your own risk,** though it's hard to get stuck: an FM-1 that keeps crashing
> starts in a safe mode, and the manual's Troubleshooting section covers the rest.

## What's inside

| Part or feature | What it is | Based on |
|---|---|---|
| 303 A and B | Open303 with Devilfish-style ranges, each with a TB-3PO line generator | [schwung-303](https://github.com/charlesvestal/schwung-303), [schwung-tb3po](https://github.com/charlesvestal/schwung-tb3po) |
| STAB and PAD | A chord voice (a saw per note, the 303's filter, an envelope and drive; the PAD wide and slow), or a 2-operator FM voice from four starts | X0X's own blocks (the FM voice is Diacid's) |
| SUB | A sine, a reese, or a blend of the two, under the 303s | X0X's own blocks |
| Effects and master | Reverb with FREEZE, tempo-synced delay, drive, compressor, filter and limiter | the delay and drive ported from [9W9](https://github.com/athousanddetails/schwung-9W9) (after ER-99); the reverb by luchak |
| Patterns | 32 patterns. A pattern holds each part's steps, length, rate and knob motion, and each part can play a different one: 303A pattern 3 while 303B plays pattern 7 | X0X |
| Song | Up to 192 bars, each saying which pattern each part plays, which pattern the bar plays, and which parts are muted | X0X |
| Knob motion, p-locks and probability | Record knob moves into a pattern, give one step a sound of its own, or give it a chance of playing (100% down to 5%) or a cycle (1:2 up to 8:8) | X0X |
| MIDI | Each part on its own channel (2 to 6 by default), MIDI CCs for the knobs, clock in and out, notes out, and Program Changes that choose patterns (PC IN CH and PC MAP) | X0X and Diacid |
| USB audio | The FM-1 shows up on the computer as a two-channel, 44.1 kHz audio input with what the headphones hear, with no driver to install | X0X |
| Screen reader | The [FM-1 Screen Reader](https://charlesvestal.github.io/fm1-reader/) page reads the screen out in Chrome or Edge, in its own voice or through your own screen reader | fm1-base (Charles Vestal, Laurens) |
| Backup | `tools/x0x_backup.py` saves the project to a file on your computer and loads it back | X0X |
| In the browser | The emulator (the whole app, with the screen reader), and the web installer for Chrome or Edge | the emulator X0X's, the installer Felucca's |
| Claude Code | `tools/x0x_mcp.py`, an MCP server: it builds Diacid, runs its tests and the simulator, writes songs and plays them back, and with your FM-1 plugged in, backs it up, flashes it and plays on it | Diacid |

Each part has its own step length (up to 64 steps) and rate, so they can drift against each
other and against the 16-step bar. Pattern changes wait for the end of the bar, and patterns can
be chained.

Diacid is based on X0X, which is a fork of [Felucca](https://github.com/hugelton/Felucca) by Leo
Kuroshita (Hügelton Instruments). It keeps Felucca's foundations (the hardware layer, USB, the update loader, the web
installer and the storage) and replaces the instrument on top.

## Quick start

### 1. Install from the browser

Open the [web installer](https://besermenji.github.io/diacid-fm1/install/) in Chrome or Edge, connect your FM-1 with a USB data cable, and follow
the page.

### 2. Build it and install it from a terminal

With the toolchain from [BUILDING.md](BUILDING.md) set up, and the FM-1 connected by USB:

```
./build.sh                                        # build/diacid.fwsc
pip3 install mido python-rtmidi
python3 tools/fm1_install.py build/diacid.fwsc
```

Don't unplug the FM-1 while it's writing. When it finishes, it restarts into Diacid. The manual's
[Install](docs/MANUAL.md#1-install) section says what an update keeps.

### 3. Use it with Claude Code

Paste this in a terminal. It needs `git`, `python3` and [Claude Code](https://claude.com/claude-code):

<!-- MCP-SETUP: docs/MCP.md's "Set it up" block, copied by tools/make_pages.py --readme -->
```
git clone https://github.com/Besermenji/diacid-fm1.git diacid
cd diacid
printf '{"jsonrpc":"2.0","id":1,"method":"ping"}\n' | python3 tools/x0x_mcp.py
claude
```

When `claude` starts, approve the project's MCP server `x0x`. Only the `fm1_*` tools reach an FM-1, and Claude Code
asks you before each one. [docs/MCP.md](docs/MCP.md) has every tool and four worked sessions.

## Built for the TR-8S

- **Pattern changes.** Diacid follows another box's Program Changes. Set GLO > PC IN CH to the TR-8S's channel,
  and in GLO > PC MAP choose which of Diacid's patterns each Program Change plays. The new pattern starts when the
  bar ends, or at once when it's stopped ([Program Change](docs/MANUAL.md#program-change)).
- **Breaks.** Mute the TR-8S's kick, and after four bars without one Diacid plays a break pattern of your own. The
  first kick back returns every part to its pattern, in step with the drums ([Break](docs/MANUAL.md#break)).
- **Clock.** Diacid follows an incoming MIDI clock by itself, so the TR-8S sets the tempo, and its Start, Stop and
  Continue start and stop the patterns. Half a second after the clock stops, Diacid goes back to its own tempo.
- **Channels.** The parts listen on channels 2 to 6 by default (303A, 303B, STAB, SUB, PAD), clear of channel 10,
  where the TR-8S's patterns are ([MIDI and USB audio](docs/MANUAL.md#14-midi-and-usb-audio)).
- **tr8s-mcp.** With [tr8s-mcp](https://github.com/Besermenji/tr8s-studio) as a second MCP server, Claude Code can
  record the TR-8S's USB mix while it changes the FM-1's pattern and sweeps a knob. The FM-1 comes in through the
  TR-8S's EXT IN, so the recording has the whole rig ([Jam with the TR-8S](docs/MCP.md#jam-with-the-tr-8s)).

## Building and testing

[BUILDING.md](BUILDING.md) explains the toolchain. In short:

```
tests/run_tests.sh      # the maths, the sequencer, every engine against its original, the app in a simulator
./build.sh              # build/diacid.fwsc
```

`host/x0x_host` runs the whole app on a computer from a script (`tests/scenarios/*.x0x`). Button
presses, keys, knob turns and MIDI go in; audio and screenshots come out. That's how most of
Diacid is tested before it reaches the FM-1.

## Licence and credits

Diacid is GPL-3.0-only, like X0X, Felucca, 9W9 and schwung-tb3po. Its source is this repository; each release is a tag of it. Open303 (by Robin Schmidt) is MIT. The
delay, the drive and some DSP building blocks are ported from 9W9, which is after ER-99 (Matthew
Cieplak, GPL-3.0). The reverb and the rework of the 303's drive are luchak's, in X0X; tap tempo,
long notes, scales and the Start and Continue queue are other contributors' (docs/MANUAL.md, section
17, and LICENSING.md list them). The fonts are Barlow Semi Condensed and Terminus (SIL OFL 1.1). The
JieLi AC79 SDK files in the package are Apache-2.0.

The second core follows what keremimo's [Melodee](https://github.com/keremimo/melodee) found on the
device (how to start it, the jobs done kept in a register), with zednaked's
[Jangada](https://github.com/zednaked/jangada) measurements and mailbox layout.

The 303's render in passes is after [Optimist](https://github.com/w0ts/optimist) (henri), a fork
of X0X: the same sound, bit for bit, for less of the CPU.

Felucca's own assets that aren't under its GPL (the icon set, the panel photo and the Hügelton
drum pack) aren't part of this fork.

M-VAVE and FM-1 are trademarks of their owners. TB-303 is a Roland trademark, used here only to
describe what the parts are modelled on. Diacid isn't affiliated with or endorsed by M-VAVE, Roland,
Hügelton Instruments or the authors of X0X.
