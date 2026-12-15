# Diacid and Claude Code (MCP)

`tools/x0x_mcp.py` is an MCP server: it lets Claude Code build Diacid, run its tests and the simulator, write songs
and hear them, and, with your FM-1 plugged into your Mac, back it up, flash it and play on it. It uses only Python's
standard library and talks JSON-RPC over stdio. The repository registers it as `x0x`.

Only the `fm1_*` tools reach an FM-1, and Claude Code asks you before each one. Everything else works on files and on
the simulator, so you can use it without an FM-1.

## Set it up

Paste this in a terminal. It needs `git`, `python3` and [Claude Code](https://claude.com/claude-code):

```
git clone https://github.com/Besermenji/diacid-fm1.git diacid
cd diacid
printf '{"jsonrpc":"2.0","id":1,"method":"ping"}\n' | python3 tools/x0x_mcp.py
claude
```

The third line asks the server for a ping and should print `{"jsonrpc": "2.0", "id": 1, "result": {}}`. When `claude`
starts, it asks whether to use the project's MCP server `x0x`: approve it. Then type `/mcp`: `x0x` is listed, with its
tools. (Before you approve it, `claude mcp list` shows it as "Pending approval".)

The repository's `.mcp.json` is what registers it. It finds the server from any folder of the clone:

```json
{
  "mcpServers": {
    "x0x": {
      "command": "sh",
      "args": ["-c", "exec python3 \"$(git rev-parse --show-toplevel 2>/dev/null || echo .)/tools/x0x_mcp.py\""],
      "env": {"PYTHON": "${X0X_PYTHON:-python3}", "X0X_MIDI_PYTHON": "${X0X_MIDI_PYTHON:-python3}"}
    }
  }
}
```

To have it in every folder, not only in the clone, register it for yourself with the full path to the clone (change
`/path/to/diacid`, and the Python for the FM-1 tools, see [Environment](#environment)):

```
claude mcp add x0x --scope user -e X0X_MIDI_PYTHON=/path/to/python-with-mido -- python3 /path/to/diacid/tools/x0x_mcp.py
```

### Ask before the FM-1 tools

Put the `fm1_*` tools under `permissions.ask` in your **user** settings (`~/.claude/settings.json`), never under
`allow`, and never in a settings file you commit:

```json
"permissions": { "ask": ["mcp__x0x__fm1_identify", "mcp__x0x__fm1_backup", "mcp__x0x__fm1_restore",
                         "mcp__x0x__fm1_audition", "mcp__x0x__fm1_pattern", "mcp__x0x__fm1_cc", "mcp__x0x__fm1_panic",
                         "mcp__x0x__fm1_flash"] }
```

`list_packages` only reads files and needs no entry.

## Environment

Set these in your shell, or in the `env` block of your user `settings.json`, then reconnect the server with `/mcp`.

| variable | what for | default |
| --- | --- | --- |
| `X0X_PYTHON` | the Python `build_firmware` runs `./build.sh` with: it needs Pillow with raqm (see [BUILDING.md](../BUILDING.md)) | `python3` |
| `X0X_MIDI_PYTHON` | the Python the `fm1_*` tools run their MIDI scripts on: it needs `mido` and `python-rtmidi` (`pip3 install mido python-rtmidi`) | `python3` |
| `X0X_FIRMWARE_DIR` | the absolute path of a folder **outside `build/`** with release packages and their `SHA256SUMS`, for `list_packages` and `fm1_flash` | not set |
| `X0X_PLAYER` | the program `listen` plays a WAV with | `afplay` |

`fm1_identify` says which Python it asked through.

## The tools

In the tables, an argument in **bold** is required. A file is named relative to the repository, or by absolute path.

### Build and test

| tool | arguments | what it does |
| --- | --- | --- |
| `build_host` | none | builds the simulator (`host/build_host.sh`) |
| `build_firmware` | `release` | `./build.sh [--release X]`: the `image / RAM / pool` line, or the error tail. Needs Docker and the JieLi toolchain ([BUILDING.md](../BUILDING.md)) |
| `run_tests` | `only` | `tests/run_tests.sh`, optionally only the tests whose names match a glob (`only`, e.g. `scenario-stab*`): counts, and the tail of each failing log |

### The simulator

| tool | arguments | what it does |
| --- | --- | --- |
| `list_scenarios` | none | `tests/scenarios/*.x0x` with their first comment line |
| `run_script` | `script`, `path`, `scenario` | one simulator script (give exactly one of the three): stdout, `said:` lines, `midi_out.txt`, the last `shot` as an image, each WAV's peak and RMS |
| `compare_render` | **`reference_wav`**, `script`, `path` | renders a script with `load 0` put first (the overload guard reads this machine's own render time) and compares its first WAV with a reference: bit for bit, or the first differing sample |

### Songs and sound

Song files are described in [SONGS.md](SONGS.md). None of these tools needs an FM-1.

| tool | arguments | what it does |
| --- | --- | --- |
| `line_generate` | `root`, `scale`, `length`, `octaves`, `seed`, `density`, `accent`, `slide` | rolls a TB-3PO line with the firmware's own generator and returns its step chart, for `line_write`. The same seed and settings give the same line |
| `line_write` | **`song`**, **`pattern`**, **`part`**, **`chart`**, `rate`, `transpose` | sets a part's line in a pattern of a song file (made if it is not there), keeping its comments; a refused edit changes nothing |
| `sound_set` | **`song`**, **`part`**, **`name`**, **`value`** | sets a sound param (its screen name, e.g. `Cutoff`) in a song file |
| `fx_params` | `path`, `base` | every FX and master param of a song, a backup or the factory project, with its value, the screen's readout and what it takes |
| `fx_set` | **`song`**, **`section`**, **`name`**, **`value`** | sets an FX or master param (`section` is `fx` or `master`) in a song file; `name` as the screen shows it, or the end of only one name (`DECAY`) |
| `song_show` | **`path`**, `pattern`, `base` | a song or a backup: one `pattern` as a step grid, or the whole as song text and grids |
| `song_build` | **`song`**, **`out`**, `base`, `overwrite` | a song file built into a backup (`.x0b`) on a base project (`base`; the factory's without one) |
| `song_import` | **`x0b`**, **`out`**, `base`, `overwrite` | a backup written as a song file: what differs from the base |
| `render` | `song`, `x0b`, `base`, `patterns`, `rows`, `bars`, `tempo`, `parts`, `click`, `fx`, `master` | a song (or a backup, `x0b`) to a WAV with the firmware's own voices: `patterns` or the song's `rows`, with its peak and RMS. `fx` and `master` (`{"REVERB DECAY": 0}`) set params for that render only |
| `listen` | **`wav`** | plays a 16-bit WAV on this Mac (`afplay`, or `X0X_PLAYER`) and returns at once |
| `listen_stop` | none | stops it |

### The FM-1

These need the FM-1 on this Mac's USB (in the rig it sits on the DOREMiDi hub), except `list_packages`.

| tool | arguments | what it does |
| --- | --- | --- |
| `fm1_identify` | none | who the FM-1 is: its identity, mode and port, and whether songs built here restore on it. Writes nothing |
| `fm1_backup` | **`out`**, `overwrite` | the FM-1's whole project to a `.x0b`. `song_import` turns it into a song |
| `fm1_restore` | `song`, `x0b` | a song (or a backup, `x0b`: give one of the two) onto the FM-1: identifies it, checks the data format, backs it up to `build/backups/way-back-TIME.x0b`, builds the song onto that backup (so GLO, the PC map and motion stay), then restores. The FM-1 asks on its screen: SEL yes, HOME no |
| `list_packages` | none | each `diacid-*.fwsc` (and the earlier `vbrig-*.fwsc`) in `$X0X_FIRMWARE_DIR`: its version, FM-1 id, data format, and whether its sha256 matches the `SHA256SUMS` there. Reads files only |
| `fm1_flash` | **`package`**, **`confirm`** | a release package onto the FM-1: `package` is a file name from `list_packages`, `confirm` is the package's FM-1 id. Checks the sha256, identifies the FM-1, backs it up, runs `tools/fm1_install.py` |
| `fm1_audition` | **`part`**, **`chart`**, **`tempo`**, `loops`, `rate`, `transpose`, `channel` | plays a step chart on the FM-1 as MIDI notes on the part's channel (303A 2, 303B 3, STAB 4; `channel` overrides). The Mac keeps the time: use it when the TR-8S is stopped. Returns at once and plays on |
| `fm1_pattern` | **`n`**, `x0b`, `song`, `base`, `channel` | switches the FM-1 to pattern `n` (1-32): the program change, on channel 10, that the PC map ties to it. The map is read from `x0b` (a backup) or from a `song` (on `base`) |
| `fm1_cc` | **`part`**, **`name`**, `value`, `move`, `channel` | turns a knob of a part by CC on its channel: `value` 0-127, or `move` (`{"from", "to", "seconds"}`: a sweep in the background). The answer is in musical words |
| `fm1_panic` | `channels` | stops what `fm1_audition` and `fm1_cc` are playing, then sends all sound off, all notes off and a note-off for every note on each part channel (2-6) |

The simulator and song tools rebuild the simulator first when a source is newer than it; `run_tests` always rebuilds
it. A script run's and a render's files go to `build/mcp/<tool>-<time>/`; the song tools write only the file named.

## Four sessions

Each one is what you say, then the calls Claude makes (`→`) and what comes back (`←`, shortened). Song tool replies
are what the server printed, with the repository's folder left out of the paths. The FM-1 replies in sessions 1, 3 and
4 come from the simulated FM-1 of the tests (`tests/host/fake_fm1.py`), not from a real one: yours name your FM-1's id
and port, and the numbers are yours.

### "Write an acid line for 303A and play it"

```
→ line_generate {"root": "A1", "scale": "MIN", "length": 16, "seed": 303}
← seed 303: A2 . . . | . E2^ . . | . A1 F2 A2~ | B1 . . D3~

→ line_write {"song": "build/acid.x0s", "pattern": 1, "part": "303A", "chart": "A2 . . . | . E2^ . . | . A1 F2 A2~ | B1 . . D3~"}
← build/acid.x0s: pattern 1 303A: line added

→ render {"song": "build/acid.x0s", "patterns": [1], "bars": 2, "tempo": 128}
← wav build/mcp/render-20261215-075131-35930-901/render.wav: 5.79 s, peak -15.3 dBFS, RMS -29.9 dBFS

→ listen {"wav": "build/mcp/render-20261215-075131-35930-901/render.wav"}
← playing render.wav (5.8 s); listen_stop stops it
```

You hear the line on the computer, with the firmware's own voices: no FM-1 is needed. `line_generate` prints its seed:
the same seed and settings give the same line again, and another seed rolls a new one.

To hear it on your FM-1, stop the TR-8S and ask "play it on the FM-1 at 128":

```
→ fm1_audition {"part": "303A", "chart": "A2 . . . | . E2^ . . | . A1 F2 A2~ | B1 . . D3~", "tempo": 128, "loops": 2}
← playing 303A on channel 2 (GLO's default for this part: if you set another there, give channel), port Diacid FM-1: 16 steps, 128 BPM, 1/16, 2 loops, 3.8 s.
```

On the FM-1 you should hear the line twice, in 303A's sound as it is set on the FM-1 now. Nothing is written to the
FM-1. If you set another channel for 303A in GLO, say it: the Mac cannot read GLO.

### "Make the FX darker"

```
→ fx_params {"path": "build/acid.x0s"}
←        NAME             VALUE  SCREEN    TAKES
  fx     REVERB DECAY        73  73        0..127
  fx     REVERB TONE         57  57        0..127
  fx     DELAY TONE          51  51        0..127
  ...

→ render {"song": "build/acid.x0s", "patterns": [1], "bars": 2, "tempo": 128, "fx": {"REVERB TONE": 20, "DELAY TONE": 25}}
← wav build/mcp/render-20261215-075153-35998-757/render.wav: 5.79 s, peak -15.3 dBFS, RMS -29.9 dBFS
  for this render: fx REVERB TONE 20, fx DELAY TONE 25

→ fx_set {"song": "build/acid.x0s", "section": "fx", "name": "REVERB TONE", "value": 20}
← build/acid.x0s: fx REVERB TONE 20 (added)

→ fx_set {"song": "build/acid.x0s", "section": "fx", "name": "DELAY TONE", "value": 25}
← build/acid.x0s: fx DELAY TONE 25 (added)
```

Claude lists the params, tries a lower REVERB TONE and DELAY TONE for one render (the song file is not changed), you
`listen` to it, and only then `fx_set` writes them into the song. The peak and RMS barely move: tone is something to
listen for, not to read. Ask for a render of the same pattern before and after to hear the difference.

### "Back up my FM-1, then flash 1.7"

Stop the TR-8S first (its start and stop reach the FM-1), and set `X0X_FIRMWARE_DIR` to a folder with the release
packages and their `SHA256SUMS` (see [Environment](#environment)).

```
→ fm1_identify {}
← FM-1_8010600 [running] on port Diacid FM-1
  songs built here: Diacid 1.6, data format 2: a project in data format 2 restores on it

→ fm1_backup {"out": "build/my-fm1.x0b"}
← ...
  done: build/my-fm1.x0b  (3167 bytes: settings, sound, patterns, song and motion)
  data format 2: restores into Diacid 1.5 and later

→ list_packages {}
← diacid-1.6.fwsc: version 1.6, FM-1 id FM-1_8010600, data format 2 (1.5 and later); sha256 matches; sha256 89f7fcce...
  diacid-1.7.fwsc: version 1.7, FM-1 id FM-1_8010700, data format 2 (1.5 and later); sha256 matches; sha256 42e472f9...

→ fm1_flash {"package": "diacid-1.7.fwsc", "confirm": "FM-1_8010700"}
← flashed diacid-1.7.fwsc (sha256 42e472f9...) on Diacid FM-1
  old id FM-1_8010600 -> new id FM-1_8010700 [running] (the package is FM-1_8010700)
  the project's backup from before: build/backups/before-flash-FM-1_8010600-20261215-075314.x0b
  data format 2 stays: the project is kept; if it is not, fm1_restore x0b=build/backups/before-flash-FM-1_8010600-20261215-075314.x0b puts it back
  way back: fm1_flash package=diacid-1.6.fwsc confirm=FM-1_8010600
```

`fm1_flash` takes its own backup before it writes anything, so the `fm1_backup` is a copy of your own, named where you
want it. `confirm` is the package's FM-1 id: it is the one `list_packages` shows, and Claude has to read it from
there. If the flash says the data format changes, the reply says what that does to your project: read it before you
go on. After the flash, ask `fm1_identify` again: it should say the new id and `[running]`.

### "Jam with the TR-8S"

This one uses a second MCP server, [tr8s-mcp](https://github.com/Besermenji/tr8s-studio) (registered as `tr8s`), for
the TR-8S's side: its tool `audio.record` shows to Claude as `mcp__tr8s__audio_record`. It records the TR-8S's USB
mix, with the FM-1 coming in through its EXT IN, so the recording has the whole rig. Start the TR-8S yourself: the
FM-1 follows its clock, and nothing here can start or stop it.

First a backup, taken while everything is stopped, so the Mac knows your PC map (which program change picks which
pattern). Then, with the TR-8S running:

```
→ fm1_backup {"out": "build/my-fm1.x0b"}
← ...

→ fm1_pattern {"n": 7, "x0b": "build/my-fm1.x0b"}
← sent program change 4 on channel 10, port Diacid FM-1: pattern 7 by the PC map of my-fm1.x0b.
  The FM-1 plays the pattern at once when it is stopped, at the next bar when it plays; ...
  note: my-fm1.x0b says PC IN CH is OFF: the FM-1 ignores this until GLO > PC IN CH is 10

→ fm1_cc {"part": "303A", "name": "cutoff", "move": {"from": 30, "to": 110, "seconds": 8}}
← sweeping 303A CUTOFF from mostly closed (30) to mostly open (110) over 8 s: CC 16 on channel 2 (GLO's default for this part: if you set another there, give channel), port Diacid FM-1. fm1_panic stops it.

→ tr8s audio_record {"seconds": 16}
← {"path": "...", "seconds": 16, "device": "...", "format": "FLOAT_LE 96kHz stereo (the only format the TR-8S accepts)"}
```

The `audio_record` reply is the shape its code returns in tr8s-studio; the tool is not run here. `fm1_pattern` says what
to check on the FM-1: if the note says PC IN CH is OFF or another channel, set GLO > PC IN CH to the channel it names
(10), or the FM-1 ignores the program change. The new pattern starts at the next bar. The sweep goes on by itself for
8 seconds while the recording runs.

Don't use `fm1_audition` here: the Mac keeps its own time, so its notes would come in on top of what the TR-8S is
making the FM-1 play. If a note hangs, `fm1_panic` stops the sweep and lets go of every note on the part channels; it
never touches the TR-8S's clock or transport.

`listen` reads 16-bit WAV files only: on the TR-8S's recording it says `unknown format: 3`. Play the recording with
`afplay` in a terminal, or open it in any audio program.

## Flashing a release

Set `X0X_FIRMWARE_DIR` (in the `env` block of the user settings, then `/mcp`) to the absolute path of a folder **outside
`build/`** that holds the release packages, named `diacid-*.fwsc` (the earlier ones, shipped as `vbrig-*.fwsc`, are
listed too), and a `SHA256SUMS` for them (`sha256sum`'s lines: `<64 hex>  <file name>`). `list_packages` lists them with
their version, FM-1 id (`FM-1_8XXYYZZ`), data format and whether the sha256 matches. Both tools refuse when the
variable is unset, not absolute, or inside `build/`.

`fm1_flash(package, confirm)` is only for a package of `$X0X_FIRMWARE_DIR`: `package` is a bare file name (a path,
`../`, a link, or anything from `build/` is refused), its sha256 must be the one in `SHA256SUMS`, it must be one of
ours (the Felucca update loader inside, identity `FM-1_8XXYYZZ`, 1.4 or later, which can be backed up; X0X's own
`FM-1_9...`, dev builds and anything before 1.4 are not), and `confirm` must equal its FM-1 id. All of that is checked
before the FM-1 is asked. The refusal does not print the right `confirm`: it is the id `list_packages` shows. Then it
identifies the FM-1 (not found, the hub, X0X's own release, an update loader left behind), takes a backup to
`build/backups/before-flash-ID-TIME.x0b` (refused when the FM-1 has changes not saved: stop the TR-8S), and runs
`tools/fm1_install.py --yes --port NAME` on a copy of the bytes it hashed (never `--force`). The reply names the package
and its sha256, the old and the new id, the backup, and the **way-back package**: a package in the folder, with a
matching sha256, whose id is the old one (`fm1_flash` it with the old id as `confirm`).

When the data format changes, the reply says so: the backup does not restore across formats (`fm1_restore` refuses
it), the new firmware starts with the factory sounds and patterns (GLO settings and the PC map stay), and the song
file rebuilds the project (`fm1_restore song=`). The FM-1 keeps the old project until SAVE, and a backup of it is
refused ("press SAVE") until then, so a flash back right after a format change waits for SAVE.

**A flash that stops halfway.** Cut while the running firmware reads the package: nothing was written, run it again.
Cut while the loader writes (a pulled cable, a sleeping Mac, the 15 minute limit): the FM-1 stays in the Felucca update
loader (`fm1_identify` says `[update loader (update not finished)]`), and the reply prints the command that finishes it:
`$X0X_MIDI_PYTHON tools/fm1_install.py PACKAGE` (it sees the loader and only writes; replug the USB first if it is not
found). `fm1_flash` itself does not flash over a loader (a loader cannot take a backup). If the FM-1 does not start at all
and shows only as the chip's own update mode (USB `4C4A:8057`), `tools/fm1_rescue.sh` is the way back (see the
Troubleshooting section of [MANUAL.md](MANUAL.md)); it needs a terminal and sudo, so it is not a tool.

The tests (`tests/host/x0x_mcp_test.py`) run all of this on a simulated FM-1, packages and `SHA256SUMS` included;
nothing flashes a real FM-1 before a release.

## Playing on the FM-1

`fm1_audition`, `fm1_pattern`, `fm1_cc` and `fm1_panic` send MIDI notes, CCs and program changes, through
`tools/fm1_play.py` on `X0X_MIDI_PYTHON`: one subprocess a call, given the events as a JSON file (kept in
`build/mcp/fm1_*-TIME/events.json`, so what was sent is on record). **The Mac keeps the time**: it plays the notes
against its own clock, so use `fm1_audition` when the TR-8S is stopped. If it runs, its notes come in with these. Nothing
here can stop or start it: **clock, Start/Continue/Stop (`F8`-`FC`), SysEx and every other system byte are refused**,
before the port is opened. The FM-1 is found by its port name (Diacid, X0X, FM-1, Felucca...) and the reply names the
port; nothing is sent to ask who it is.

A line (`fm1_audition`) and a sweep (`fm1_cc` with `move`) go on in their own subprocess after the call returns. A new
audition stops the one before it (the old one lets go of its notes first), a new sweep the one before it; `fm1_panic`
stops both, then lets go of every note on every part channel. Stopping the server stops them too. `fm1_cc` does what a
hand on the knob does: the FM-1 keeps the value (it saves by itself when idle), a sweep is one undo step, and the value
before is not known to the Mac. On the STAB, CCs 16-19 and 27 mean other things on FM than on the Chord engine, which
the Mac cannot read: the reply says both. A program change is followed only when GLO > PC IN CH is its channel;
`fm1_pattern` reads that setting from a backup and says when it is OFF or elsewhere.

The CC numbers are the manual's (the MIDI CC table in [MANUAL.md](MANUAL.md)): 303A and 303B `cutoff` 16, `resonance`
17, `envmod` 18, `decay` 19, `accent` 20, `drive` 22; the STAB's are `cutoff`, `reso`, `envmod`, `fdecay`, `shape`,
`attack`, `decay`, `volume`, `sustn`, `rel`, `detune`, `drive`, and FM's `mod`, `fine`, `index`, `fdbk`, `ienv`,
`idecay`, `car`, `drift`.

## When it does not work

| you see | what to do |
| --- | --- |
| `/mcp` does not list `x0x` | start `claude` in the clone (or a folder of it) and approve the server; or register it with `claude mcp add` (above) |
| "FM-1 not found" | the FM-1 has to be plugged into this Mac with a data cable, and nothing else holding the port: the tool lists the MIDI ports it saw |
| "has no mido" or "cannot run python3" | set `X0X_MIDI_PYTHON` to a Python with `mido` and `python-rtmidi`, then `/mcp` |
| "the FM-1 is playing" | stop the TR-8S (its start/stop reaches the FM-1) and call it again; nothing was changed |
| "has changes it has not saved" | press SAVE on the FM-1 and check it saved ("MEMORY FULL" means the project is too big), then call it again |
| "X0X_FIRMWARE_DIR is not set" | see [Flashing a release](#flashing-a-release) |
