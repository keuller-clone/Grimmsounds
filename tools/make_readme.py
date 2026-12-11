#!/usr/bin/env python3
"""bank/README.md from bank/manifest.json (the slot table, design notes and FX suggestions) and the fixed text below.
  python3 -I tools/make_readme.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
M = json.loads((ROOT / "bank/manifest.json").read_text())["sounds"]
rows = "\n".join(f"| {s['order']} | {s['name']} | {s['category']} {s['number']} | {s['source']} | {s['role']} | {s['fx']} |" for s in M)
gaps = "\n".join(f"- **{s['name']}** ({s['category']}): {s['gap']}." for s in M)
txt = f"""# GR!MM user sound bank: 26 dark ambient sounds

Twenty-six user sounds for the M-VAVE FM-1 running GR!MM 3.0, written to fill what the 44 factory sounds do not cover (the reasoning
and the evidence: `docs-out/gap_analysis.md`; the render check against the factory levels: `docs-out/qa.md`). Nothing in the firmware or in the
factory table was changed. The sounds are plain user sounds: they live in user slots, appear on PRESETS and SOUNDS after the factory
sounds of their category, and can be edited and re-saved like any other.

## What is in this folder

| File | What |
|---|---|
| `*.grimmsound` | one sound each, the editor page's export format (`{{"format": "grimm-sound", "version": 1, "name", "rec": [64 bytes]}}`) |
| `manifest.json` | the install order, category, number, gap, role, FX suggestion and the record in hex for each sound |
| `../tools/bank_spec.yaml` | the readable source of the bank; `python3 tools/build_bank.py tools/bank_spec.yaml --out bank` rebuilds everything (needs PyYAML, only for this) |
| `../tools/merge_bank.py` | puts the sounds into the empty user slots of a backup file (no FM-1 needed) |
| `../tools/load_bank.py` | puts them into the empty user slots of a connected FM-1 over USB MIDI |

## Three ways to load them

Needs: the FM-1 stopped and silent while it writes (no sequencer, no held or latched notes, DELAY and SPACE tails ended). Python 3 for the tools;
the FM-1 loader also needs `mido` and `python-rtmidi` (`python -m pip install mido python-rtmidi`), the same as `tools/fm1_editor_test.py`.

**1. Editor page, one sound at a time (no tools).** Open the editor page (`web/editor.html`): CONNECT tab, CONNECT FM-1 (USB); SOUNDS tab, READ ALL FROM FM-1; then select an empty user slot in the list, IMPORT the `.grimmsound` file, then SEND TO FM-1 (the page says "IMPORTED INTO SLOT n ... SEND TO FM-1 WRITES IT", web/editor.js).
Slow for 26 sounds, but it needs nothing else.

**2. A backup file, then RESTORE (recommended: nothing is written until you restore).**
1. Back up the FM-1: editor page, BACKUP tab, MAKE A BACKUP, or `python3 tools/fm1_editor_test.py --backup my_backup.json`.
2. `python3 tools/merge_bank.py my_backup.json -o my_backup_bank.json`. It writes each sound into the lowest EMPTY user slot still free, in the order of the
   table below, and changes nothing else (settings, slots A-D, your sounds, sample slots and every other key stay byte for byte). It stops and writes
   nothing if there are fewer empty slots than new sounds, and says how many to free. A sound already in the backup is not added again, so running it twice is safe.
   `--renumber` continues each category's number ("BASS 06", ...) after your own sounds; names are shown first anyway.
3. Restore `my_backup_bank.json` on the editor page (BACKUP tab, RESTORE FROM A FILE...; it first downloads a backup of what the FM-1 holds now, writes, then reads back to check) or with `python3 tools/fm1_editor_test.py --restore my_backup_bank.json`.
   Restoring writes *everything* in the file back (settings, slots, all 64 sounds), so make the backup right before and do not change the FM-1 in between.

**3. Straight over USB.**
```
python3 tools/load_bank.py --dry-run     # reads INFO and the 64 slots, prints where each sound would go, writes nothing
python3 tools/load_bank.py               # the same, then asks you to type YES, then writes
python3 tools/load_bank.py --from-backup my_backup.json     # no FM-1: the plan against a backup file
```
It reads INFO and all 64 user sounds, writes only into slots that are empty (BEGIN, DATA, COMMIT), waits and tries again when the FM-1 answers rc 3
("stop and let everything end", up to `--wait` seconds, 120 by default), reads each slot back and compares, and at the end reads all 64 again: the new ones as
written, every other one as it was. Only user sounds are touched: no settings, no slots A-D, no samples, not the playing project. If there are too few empty
slots it says so before writing anything.

## The sounds and where they go

On an FM-1 whose 64 user slots are all empty the sounds take slots 1 to 26 in this order; otherwise the next empty slots, in the same order. Their place on
PRESETS: per category the factory sounds first, then user sounds in slot order (`firmware/src/store.c` cat_item).

| # | Name | Category | Source | Role | FX suggestion (set on the track's FX pages) |
|---|---|---|---|---|---|
{rows}

**The FX are not stored in a sound.** A sound is 64 bytes (`docs/EDITOR_PROTOCOL.md`, "A sound"): source, knobs, ENV, LATCH, GLIDE, chord, LFO and
name. REV, GRAIN, DELAY and DRIVE sends and the FX pages' knobs belong to the track and the project, so the column above is a starting point to set by hand.
"send 70" means 70 of 0..127 on the track's send (the track's sends on the FX pages); SPACE is the reverb page (SIZE, DAMP, MIX, PRE-DELAY).

## Things to know

- **SAMPLE sounds (TAPE RUIN, LEAF SCAN, ASH FALL) play what is in the sample slots.** They were made and checked with the factory samples: slot 1 URCHIN,
  slot 2 LEAVE, slot 3 NIKOLAI, slot 4 M-SOFT. With other samples loaded they still play, but sound different: choose the slot (SOUND page, SLOT) and the START
  to taste. Check what the slots hold with `python3 tools/fm1_sample_upload.py --list`.
- **Send and filter LFOs need the target set.** SALT's LFO moves the REV SEND, so give the track a REV send of 64 or more; TAPE RUIN's moves the GRAIN SEND
  (GRAIN send 64 or more and the GRAIN page's MIX up). PARISH's moves TRK CUTOFF, which does nothing while the track's filter is wide open: pull that cutoff down a little.
  (`firmware/src/lfo.c`; measured in `docs-out/lfo_dest_check.md`.)
- **Chord mode on:** PALL CHOIR and PARISH play several voices per key (the FM-1 has 6 voices for all four tracks), so keep the other tracks light when you hold chords.
- **Latched sounds** (TAPE RUIN, LEAF SCAN, BREATH, SALT, ASH FALL, SYMP DRONE, BARROW, PALL CHOIR, INHARM WEL, PARISH, DCW DAWN, GLASS CLD): press a key to start, the same key again to stop.
- **Level:** matched to the factory median at C4 (bass sounds at C2) within 3 dB, except the sounds listed under "Exceptions" in `docs-out/qa.md`; BONE BASS is the quietest
  (the PHYS source has a fixed gain).
- **Names** are at most 10 characters, upper case, none equal to a factory name.

## Why each sound exists (the gap it fills)

{gaps}
"""
(ROOT / "bank/README.md").write_text(txt.replace("—", "-"))
print("bank/README.md")
