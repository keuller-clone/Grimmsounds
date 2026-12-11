#!/usr/bin/env python3
"""docs-out/gap_analysis.md: the prose below plus the matrices of tools/gap_matrices.py (factory, and factory + bank).
  python3 -I tools/gap_report.py   (needs docs-out/metrics_factory.json, metrics_bank.json, bank/manifest.json)"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def matrices(which):
    out = subprocess.run([sys.executable, "-I", str(ROOT / "tools/gap_matrices.py"), which], capture_output=True, text=True, check=True).stdout
    parts = re.split(r"^### ", out, flags=re.M)
    return {p.split("\n", 1)[0].split(" (")[0]: p.split("\n", 1)[1].strip() for p in parts if p.strip()}


F, A = matrices("factory"), matrices("all")
man = json.loads((ROOT / "bank/manifest.json").read_text())["sounds"]
design = "\n".join(f"| {s['order']} | {s['name']} | {s['category']} {s['number']} | {s['source']} | {s['gap']} | {s['role']} |" for s in man)

TXT = f"""# GR!MM factory sounds: coverage audit and gap analysis

Every claim carries a label. **confirmed** means it follows from the code or from a render, and the evidence is cited (file:line, or the file in
`docs-out/` that holds the numbers). **judgment** means it is a choice about what suits dark ambient, drones, ritual and decay; no code or render settles it.
Where `docs/EDITOR_PROTOCOL.md` and the code disagree, the code wins and the difference is listed in section 6.

How it was measured: the factory table is parsed from `firmware/src/store.c` (SND_FACTORY, line 91, with SND_FNAME) by `tools/grimm_lib.py`;
the inventory is `docs-out/factory_inventory.md` and `.csv` (`tools/factory_inventory.py`). Register and role come from renders on the host build
(`build/host/grimm`, `tools/render_qa.py`; each sound at C1, C2, C4 and C6, 5 s held, metrics in `docs-out/metrics_factory.json`).

## 1. What the factory set is (confirmed)

- 44 sounds. `SND_NFACT` is `sizeof SND_FACTORY / sizeof SND_FACTORY[0]` (`firmware/src/store.c:163`); the editor protocol lists them as objects 80-123
  (`docs/EDITOR_PROTOCOL.md:65`).
- **Category x source** (parsed records):

{F['Category x source']}

- **BASS has no sound at all; TEXTURE has 1; ORGAN 2.** SAMPLE has none (the four sample slots are not used by any factory sound).
- **Features used** (parsed records; `0` = the factory set never uses it):

{F['Features used']}

- **LFO destinations and shapes** used by sounds with DEPTH above 0:

{F['LFO destinations and shapes']}

  PAN, REV SEND, GRAIN SEND and TRK CUTOFF are never a destination; SAW UP, SAW DOWN and SQUARE are never a shape (the destination and shape enums:
  `docs/EDITOR_PROTOCOL.md` "LFO", checked against `firmware/src/lfo.c`).
- **Settings used per source:**

{F['Settings used per source']}

  Unused: SAMPLE entirely, PHYS MEMBRANE, WHEEL PERC (always OFF), and in PHASE the LINE 2 WAVE, RING, NOISE and the two envelopes. FM plays only the four built-in patches
  (algorithms 5, 32, 5 and 1; `tools/gen_fm_patches.py`).
- **Correction to the pre-audit list:** PHASE line 2 is not wholly unused. `firmware/src/phase.c:159` turns line 2 on when `det != 0`, and LAST LIGHT, CATHEDRAL KEYS
  and CANDLE have DETUNE above 0, so they run a second, detuned line. What is unused is line 2 with its own WAVE or DCW, RING, NOISE, DCW ENV and PITCH ENV. (confirmed)

## 2. The two items that were marked unverified

### 2.1 Low register: is there bass in the factory set? (confirmed by renders; the conclusion about it is judgment)

Measured on `docs-out/metrics_factory.json` (the tables in section 3):

- Every source follows the key, so low notes give low energy: **39 of 44** sounds have a lowest strong partial under 45 Hz when C1 is played, and 23 of 44
  have more than half of their power under 150 Hz at C2. (confirmed)
- A "bass-usable" sound, defined as at least 50 % of the power under 150 Hz and a spectral centroid under 400 Hz at C2, exists in 14 factory sounds. Of these
  only 3 reach 90 % of their peak within 150 ms and are not latched: IRON BELL, DEAD HARPSICHORD and CATHEDRAL KEYS (a bell and two keys). The other 11 are slow latched pads
  and drones, or the soft GLASS HARP and HOLLOW HYMN (attack 280 ms and 2 s). (confirmed; the table is in section 3.4)
- So the BASS category is empty (confirmed, `store.c` table), and the *role* is not covered either: no sound is an articulated, gliding, growling or plucked bass, and
  GLIDE is 0 in every factory sound (confirmed). That a dark ambient set wants such a voice (a pedal under a drone, a sliding sub, a plucked string below a pad) is **judgment**.
  About five bass sounds with five different characters were designed (TIDE SUB glide, ROT REED growl, RING MAW ring-mod growl, BONE BASS pluck, PEDAL 16 organ pedal).

### 2.2 LFO depth 1 in eight factory sounds: a bug, a gap, or intent? (confirmed: intent)

`firmware/src/lfo.c:73` takes DEPTH 0..100 and for PITCH (`lfo.c:83`) converts the swing to 1/16 semitone steps as `a * 192 / 32767`, so DEPTH 100 is +-12 semitones
and **DEPTH 1 is +-12 cents** (confirmed by the code). All eight depth-1 sounds target PITCH. `tools/lfo_check.py` measured the pitch deviation with the LFO on and off
(`docs-out/lfo_depth1_check.md`): CHOIR OF GHOSTS, WRAITH and CELLO GRAVE show a modulation line at the LFO's rate (4.4, 5.7, 3.4 Hz) that is absent with the LFO off;
for the detuned VA, FM and PHASE sounds the beating of the oscillators masks it. MOSS is a 0.12 Hz drift. Conclusion (confirmed that it works as coded; the intent
is **judgment**): an intentional, barely audible vibrato or drift. It is not a gap, and it does not need a new sound; the bank uses depth 1 nowhere and uses PITCH only for KEENING (depth 14).

## 3. Coverage matrices from the renders

### 3.1 Register and role per factory sound

Role from the render (confirmed method, thresholds are judgment): percussive = T-30 dB inside the hold and under 3 s; decaying = sustain change at most -6 dB;
evolving = sustain rise of 3 dB or more, level spread of 2.5 dB or more, or centroid drift of 300 cents or more; otherwise sustained. Weight = share of power under 150 Hz at C2.
Colour = spectral centroid at C4.

{F['Register and role per sound']}

### 3.2 Register x role, factory

{F['Register x role']}

### 3.3 What the matrices show

- **Role.** Of 44 sounds, 25 are sustained, 7 evolving, 4 decaying and 8 percussive (confirmed from the table above). Percussive means keys, bells and plucks; no drum or
  skin, no noise or breath texture, and no sample. (confirmed)
- **Register.** At C2, 13 of 25 sustained sounds, 3 of 7 evolving, 2 of 4 decaying and 5 of 8 percussive sounds are bass-heavy (first factory table above). The "little bass" row
  holds no percussive sound. (confirmed, a count)
- **Colour.** No percussive sound is dark (centroid under 600 Hz): the 8 are 7 mid and 1 bright. The 11 dark sounds are 7 sustained, 3 evolving and 1 decaying. A dark,
  percussive, low sound (a drum, a thud) therefore does not exist in the factory set. (confirmed as a count; that it matters for ritual music is judgment)
- **Bright, evolving sounds** number 3, bright sustained 4 (the colour table above); a tonal sound carrying broadband noise (grain, salt, hiss) is not among the PHASE sounds
  because PHASE NOISE is unused (features table). (confirmed)

### 3.4 Bass-usable factory sounds at C2

{F['Bass-usable at C2']}

## 4. Gaps and the sounds that fill them

The brief: dark ambient, drones, ritual, decay. Each new sound has to add a source, technique, register or role that the factory set lacks (the inventory and matrices above
are the evidence for "lacks"; the choice of which gaps matter for the aesthetic is judgment). The gap text below comes from `tools/bank_spec.yaml`.

| # | Name | Category | Source | Gap (evidence: section 1) | Role (judgment) |
|---|---|---|---|---|---|
{design}

Summary of the gaps, by label:

| Gap | Label | Evidence | Filled by |
|---|---|---|---|
| BASS category empty | confirmed | store.c table, section 1 | TIDE SUB, ROT REED, RING MAW, BONE BASS, PEDAL 16 |
| No articulated, gliding or growling low sound | confirmed (GLIDE 0 everywhere; section 3.4); the wish for it is judgment | `docs-out/metrics_factory.json`, features table | TIDE SUB, RING MAW, ROT REED |
| SAMPLE source unused | confirmed | features table | TAPE RUIN, LEAF SCAN, ASH FALL |
| PHYS MEMBRANE unused, no drum | confirmed | settings table | FRAME, TABLA, THUD, CAVE TOM |
| TEXTURE has one sound; no noise or breath texture | confirmed | category matrix | BREATH, SALT, TAPE RUIN, LEAF SCAN, ASH FALL |
| Chord mode never on | confirmed | features table (chord byte bit 7) | PALL CHOIR, PARISH |
| No custom FM patch | confirmed | features table | ROT REED, INHARM WEL, GLASS CLD, CRACK TOLL, HOLLOW BAR |
| PHASE line 2, RING, NOISE, DCW ENV, PITCH ENV unused | confirmed | features table | RING MAW, SALT, DCW DAWN, SINK |
| LFO to PAN, REV SEND, GRAIN SEND, TRK CUTOFF unused | confirmed | LFO table | ASH FALL, SALT, TAPE RUIN, PARISH |
| LFO shapes SAW UP, SAW DOWN, SQUARE unused | confirmed | LFO table | LEAF SCAN, TIDE SUB, SALT, BURNT ORG |
| WHEEL PERC always OFF; WHEEL BASS register unused | confirmed | settings table | BURNT ORG, PEDAL 16 |
| SYMPATH used once (LUTE) | confirmed | features table | SYMP DRONE, BARROW |
| No inharmonic bar or marimba | confirmed (no bar-ratio FM in the built-ins) | `tools/gen_fm_patches.py` | HOLLOW BAR |
| Dark percussion for ritual use | judgment | none; a count only shows there is none | FRAME, TABLA, THUD, CAVE TOM, SINK |

Not filled, on purpose (judgment): sounds that duplicate a factory role (more choirs, more bell pads), and sequence or arp patterns, which are not sounds.

## 5. After the bank (factory + 26 new)

### 5.1 Category x source

{A['Category x source']}

### 5.2 Features used

The counts include the factory sounds; compare with section 1.

{A['Features used']}

### 5.3 LFO destinations and shapes

{A['LFO destinations and shapes']}

### 5.4 Register x role

{A['Register x role']}

The render check of the new sounds against the factory levels, with the exceptions, is in `docs-out/qa.md`; the LFO destination check is `docs-out/lfo_dest_check.md`.

## 6. Where the documentation and the code disagree (the code wins)

- `docs/EDITOR_PROTOCOL.md:48` (INFO, "factory sounds (40)") and the comment at `firmware/src/store.c:8` say 40 factory sounds; the table in `store.c` has 44 and the same document
  lists objects 80-123 (44) at line 65. The code (`SND_NFACT`, `editor.c:203` sends it in INFO) is 44. (confirmed)
- FM ALGO is stored 0 to 31 in the record (byte 18 = 0x80 | (ALGO - 1)) and shown as 1 to 32 on screen; the spec file uses the shown numbers and the generator converts. (confirmed,
  `docs/EDITOR_PROTOCOL.md` "An FM patch" and `web/editor_core.js` parseSound)
- `tools/host_load_test.py`: the host reads a script line into 256 characters (`firmware/src/host.c:358`), so a 64 byte DATA frame (270 characters) loses its last byte there; the
  real USB path is not limited (frames up to 640 bytes, `docs/EDITOR_PROTOCOL.md:18`). The test sends two DATA frames of 32 bytes. (confirmed)

## 7. Limits of this audit

- The renders use the host build of the firmware (`build/host/grimm`), not an FM-1: the sound is the same engine code, but nothing was heard on hardware and no real FM-1 was written to.
- The VirtualFM1 (wasm) build of the editor could not be built here (no emscripten); `web/editor_core.js` was used directly under Node instead (`tools/validate_bank.mjs`,
  `tools/test_bank_tools.py`), and the firmware's own PUT/GET path was exercised on the host build (`tools/host_load_test.py`).
- Role, colour and weight classes are thresholds on a few metrics; they are good for counting, not a substitute for listening. (judgment)
"""
(ROOT / "docs-out/gap_analysis.md").write_text(TXT.replace("—", "-"))
print("docs-out/gap_analysis.md", len(TXT.splitlines()), "lines")
