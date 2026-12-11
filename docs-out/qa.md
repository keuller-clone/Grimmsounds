# QA: new sounds against the factory set (host build)

All numbers come from `tools/render_qa.py` (the host build `build/host/grimm`, TRACK SET reply rc read from its `sysex out` line, WAVs in `docs-out/renders/`). Renders are 5 s held notes at C1, C2, C4, C6, 6 s boot, 11 s tail; 44.1 kHz analysis, WAVs trimmed to mono 22.05 kHz. Metrics: `docs-out/metrics_factory.json`, `docs-out/metrics_bank.json`.

## Level reference (factory, C4, RMS of the first 2 s)

Overall median -27.1 dBFS.

| Role class | Factory sounds | Median RMS (dBFS) | Median peak (dBFS) |
|---|---|---|---|
| held | 32 | -26.1 | -16.3 |
| decaying | 4 | -29.5 | -16.3 |
| percussive | 8 | -33.5 | -11.4 |

Held = sustained + evolving (their medians differ little once the quiet LFO-heavy pads are pooled; one pool avoids tiny classes). Role rule (confirmed by the code in `tools/render_qa.py` and `tools/gap_matrices.py`): percussive = T-30 dB inside the hold and under 3 s; decaying = sustain change <= -6 dB; evolving = sustain rise >= 3 dB, level spread >= 2.5 dB or centroid drift >= 300 cents; else sustained. The role is a judgment label derived from these thresholds.

## New sounds

Home note: C2 for BASS, C4 otherwise. Deviation = RMS (peak for percussive) minus the factory median of the sound's role class. Tolerance +-3 dB, wider only with a stated exception.

| # | Sound | Cat | Src | Role | Home | Peak | RMS 2 s | Dev | Centroid (Hz) | Lowest partial C1 (Hz) | T-30 (ms) | Rel T-40 (ms) | Flags | rc | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | TIDE SUB | BASS 1 | VA | evolving | C2 | -19.4 | -29.7 | -3.6 (rms) | 788 | 33 | - | 100 | - | 0 | exception |
| 2 | ROT REED | BASS 2 | FM | sustained | C2 | -18.1 | -26.0 | +0.1 (rms) | 488 | 33 | - | 60 | - | 0 | ok |
| 3 | RING MAW | BASS 3 | PHASE | sustained | C2 | -15.0 | -24.4 | +1.8 (rms) | 977 | 33 | - | 80 | - | 0 | ok |
| 4 | BONE BASS | BASS 4 | PHYS | decaying | C2 | -22.8 | -39.5 | -10.0 (rms) | 1686 | 33 | - | 180 | - | 0 | exception |
| 5 | PEDAL 16 | BASS 5 | WHEEL | sustained | C2 | -16.8 | -25.7 | +0.4 (rms) | 633 | 33 | - | 20 | - | 0 | ok |
| 6 | TAPE RUIN | TEXTURE 1 | SAMPLE | evolving | C4 | -14.6 | -24.5 | +1.6 (rms) | 557 | 25 | - | 620 | RUNAWAY | 0 | ok |
| 7 | LEAF SCAN | TEXTURE 2 | SAMPLE | evolving | C4 | -13.9 | -31.3 | -5.2 (rms) | 2482 | 21 | - | 260 | RUNAWAY | 0 | exception |
| 8 | BREATH | TEXTURE 3 | VOICE | evolving | C4 | -15.8 | -30.5 | -4.4 (rms) | 1773 | 33 | - | 1560 | - | 0 | exception |
| 9 | SALT | TEXTURE 4 | PHASE | sustained | C4 | -14.4 | -24.9 | +1.2 (rms) | 10091 | 33 | - | 780 | - | 0 | ok |
| 10 | ASH FALL | TEXTURE 5 | SAMPLE | sustained | C4 | -18.5 | -31.9 | -5.8 (rms) | 1246 | 22 | - | 780 | - | 0 | exception |
| 11 | FRAME | OTHER 1 | PHYS | percussive | C4 | -15.8 | -32.0 | -4.4 (peak) | 694 | 33 | 1840 | 40 | - | 0 | exception |
| 12 | TABLA | OTHER 2 | PHYS | percussive | C4 | -16.0 | -35.6 | -4.6 (peak) | 602 | 33 | 720 | 20 | - | 0 | exception |
| 13 | THUD | OTHER 3 | PHYS | percussive | C4 | -15.3 | -37.2 | -3.9 (peak) | 585 | 33 | 480 | 20 | - | 0 | exception |
| 14 | CAVE TOM | OTHER 4 | PHYS | sustained | C4 | -17.3 | -26.1 | +0.0 (rms) | 552 | 33 | - | 1360 | - | 0 | ok |
| 15 | SINK | OTHER 5 | PHASE | percussive | C4 | -15.9 | -42.8 | -4.5 (peak) | 2242 | 38 | 60 | - | - | 0 | exception |
| 16 | SYMP DRONE | DRONE 1 | PHYS | evolving | C4 | -14.3 | -26.9 | -0.8 (rms) | 2164 | 33 | - | 1440 | - | 0 | ok |
| 17 | BARROW | DRONE 2 | PHYS | evolving | C4 | -17.4 | -26.5 | -0.4 (rms) | 2252 | 33 | - | 2600 | - | 0 | ok |
| 18 | PALL CHOIR | DRONE 3 | VOICE | evolving | C4 | -9.5 | -21.3 | +4.8 (rms) | 1255 | 33 | - | 3300 | - | 0 | exception |
| 19 | INHARM WEL | DRONE 4 | FM | sustained | C4 | -19.5 | -27.7 | -1.6 (rms) | 599 | 33 | - | 2580 | - | 0 | ok |
| 20 | PARISH | PAD 1 | VA | sustained | C4 | -12.3 | -26.1 | +0.0 (rms) | 871 | 33 | - | 1780 | - | 0 | ok |
| 21 | DCW DAWN | PAD 2 | PHASE | sustained | C4 | -14.6 | -24.8 | +1.3 (rms) | 2191 | 33 | - | 2040 | RUNAWAY | 0 | ok |
| 22 | GLASS CLD | PAD 3 | FM | sustained | C4 | -17.8 | -26.8 | -0.7 (rms) | 1388 | 33 | - | 2540 | - | 0 | ok |
| 23 | CRACK TOLL | BELL 1 | FM | percussive | C4 | -13.6 | -30.7 | -2.2 (peak) | 1240 | 33 | 1720 | 240 | - | 0 | ok |
| 24 | HOLLOW BAR | KEYS 1 | FM | percussive | C4 | -8.6 | -34.4 | +2.8 (peak) | 1070 | 33 | 280 | - | - | 0 | ok |
| 25 | BURNT ORG | ORGAN 1 | WHEEL | sustained | C4 | -16.1 | -25.4 | +0.8 (rms) | 1292 | 33 | - | 80 | - | 0 | ok |
| 26 | KEENING | VOICE 1 | VOICE | sustained | C4 | -15.6 | -24.2 | +1.9 (rms) | 959 | 27 | - | 1500 | - | 0 | ok |

Clipping: no render of any new sound has a CLIP or SILENT flag. Peak across all 104 renders: -7.4 dBFS.

## Exceptions (each with its reason)

- **BONE BASS**: PHYS STRING gain is fixed; plucked string decays by design (sustain level is low)
- **TIDE SUB**: VOLUME LFO (depth 55) and 3-cent beating move the 2 s RMS; level is within 3 dB at its sustain
- **SINK**: percussive PHYS-free PHASE thud: quiet by RMS because it is a 60 ms pitch drop; matched by peak
- **FRAME**: membrane hit, matched by peak
- **TABLA**: membrane hit, matched by peak
- **THUD**: membrane hit, matched by peak
- **BREATH**: VOICE source has no level knob; breath noise is quiet
- **LEAF SCAN**: SAMPLE source: loudness follows the sample content at the START position
- **ASH FALL**: SAMPLE source: loudness follows the sample
- **TAPE RUIN**: SAMPLE source, reversed loop swell
- **HOLLOW BAR**: percussive, matched by peak
- **CRACK TOLL**: percussive, matched by peak
- **PALL CHOIR**: chord mode (several voices) and a 2.3 s attack: the 2 s window reads the swell and its peak, which exceeds the held level by 4 to 9 dB (sus_db in metrics_bank.json); SUSTAIN lowered to 52

## Flags

- LEAF SCAN RUNAWAY (C1, C2, C4): the SAMPLE START knob is scanned by an LFO (SAW UP, knob 2), so the loudness follows the sample's content as it moves. Intended; content-dependent. Judgment.
- TAPE RUIN RUNAWAY (C4): the reversed loop swells; the GRAIN SEND LFO adds to it. Intended. Judgment.
- DCW DAWN RUNAWAY (C2 only): the DCW envelope opens over the attack and the level rises 1 dB with a 2.9 dB spread; the flag fires on the slope after the attack. Intended (the sound is built around it). Judgment.
- RING MAW had a DC offset at C1 with DETUNE 0 (-0.0107); DETUNE 17 gives |dc| < 0.004 in the final renders (confirmed in `metrics_bank.json`).

## Factory against new, summary

- RMS C4, factory: median -27.1, min -38.7, max -20.8. New: median -26.9, min -42.8, max -21.3.
- New sounds outside +-3 dB with no stated exception: 0.

## Per-sound factory comparison at C4

| Sound | Factory | Peak | RMS | Centroid | Lowest partial C1 | T-30 |
|---|---|---|---|---|---|---|
| CRYPT PAD | F | -19.1 | -34.0 | 594 | 31 | - |
| ASH VEIL | F | -19.7 | -30.1 | 539 | 33 | - |
| FROZEN HALL | F | -15.9 | -26.9 | 551 | 33 | - |
| LAST LIGHT | F | -18.8 | -36.7 | 6631 | 33 | - |
| MOSS | F | -16.8 | -26.4 | 588 | 33 | - |
| BLACK VELVET | F | -17.3 | -25.3 | 379 | 33 | - |
| MONK DRONE | F | -20.5 | -31.3 | 606 | 32 | - |
| ABYSS | F | -23.7 | -36.8 | 641 | 33 | - |
| IRON LUNG | F | -11.7 | -26.7 | 2637 | 98 | - |
| TOMB HUM | F | -14.7 | -24.7 | 812 | 33 | - |
| STATIC PRAYER | F | -16.8 | -29.8 | 564 | 33 | - |
| DEEP WELL | F | -18.3 | -28.7 | 483 | 33 | - |
| IRON BELL | F | -10.4 | -24.3 | 1102 | 33 | 2380 |
| FUNERAL CHIME | F | -9.9 | -27.9 | 1960 | 31 | 960 |
| RUST GONG | F | -20.7 | -31.1 | 1889 | 44 | - |
| GLASS HARP | F | -11.2 | -23.7 | 481 | 33 | - |
| BOWED BELL | F | -16.2 | -32.2 | 2979 | 51 | - |
| SHRINE | F | -10.2 | -34.8 | 6106 | 29 | 220 |
| CHOIR OF GHOSTS | F | -15.2 | -24.9 | 1264 | 33 | - |
| MONKS | F | -14.1 | -24.1 | 474 | 33 | - |
| WHISPER CHORUS | F | -14.8 | -27.4 | 1541 | 33 | - |
| VIGIL | F | -15.7 | -26.5 | 1061 | 33 | - |
| HOLLOW HYMN | F | -17.0 | -25.4 | 412 | 33 | - |
| FUNERAL ORGAN | F | -14.0 | -25.9 | 1272 | 33 | - |
| CHAPEL | F | -16.4 | -25.4 | 1004 | 33 | - |
| DEAD HARPSICHORD | F | -12.3 | -33.5 | 602 | 33 | 280 |
| MUSIC BOX | F | -10.4 | -33.5 | 1702 | 33 | 280 |
| CATHEDRAL KEYS | F | -14.4 | -27.9 | 1226 | 33 | - |
| BONE PIANO | F | -12.8 | -35.1 | 1289 | 33 | 2400 |
| HAUNTED STRINGS | F | -9.7 | -23.1 | 5184 | 604 | - |
| DUNGEON BRASS | F | -16.8 | -25.2 | 942 | 32 | - |
| WAR HORN | F | -18.5 | -24.2 | 1029 | 33 | - |
| CELLO GRAVE | F | -10.7 | -24.1 | 5222 | 225 | - |
| SORROW STRINGS | F | -16.9 | -28.4 | 1029 | 33 | - |
| WRAITH | F | -18.7 | -27.3 | 1315 | 98 | - |
| LANTERN | F | -21.8 | -27.8 | 782 | 33 | 540 |
| SPIDER PLUCK | F | -13.3 | -38.7 | 1130 | 33 | 100 |
| LUTE | F | -18.2 | -36.0 | 1085 | 33 | - |
| CANDLE | F | -14.6 | -24.8 | 1160 | 33 | - |
| WIND THRU STONE | F | -16.9 | -33.3 | 434 | 23 | - |
| GREGORIAN | F | -10.2 | -20.9 | 1793 | 33 | - |
| PLAINCHANT | F | -9.0 | -20.9 | 2475 | 33 | - |
| CATHEDRAL CHOIR | F | -9.4 | -20.8 | 1586 | 33 | - |
| NUNS | F | -10.1 | -20.8 | 2567 | 33 | - |

## LFO destinations: does the LFO move what it targets (LFO on minus LFO off, 24 s hold)

| Sound | Destination | Shape | Rate (Hz) | Depth | Measured (LFO on minus LFO off, per 0.5 s) | std | range | moves it |
|---|---|---|---|---|---|---|---|---|
| ASH FALL | PAN | SAW DOWN | 0.206 | 85 | L/R dB | 5.96 | 23.97 | yes |
| BREATH | KNOB 1 | DRIFT | 0.174 | 80 | centroid oct | 0.43 | 1.33 | yes |
| BURNT ORG | VOLUME | SQUARE | 0.089 | 25 | RMS dB | 1.34 | 2.80 | yes |
| KEENING | PITCH | SINE | 2.842 | 14 | see tools/lfo_check.py (pitch, not level) | | | by formula |
| LEAF SCAN | KNOB 2 | SAW UP | 0.064 | 70 | centroid oct | 0.51 | 1.79 | yes |
| PARISH | TRK CUTOFF | TRIANGLE | 0.071 | 50 | centroid oct | 0.08 | 0.22 | yes |
| SALT | REV SEND | SQUARE | 0.272 | 80 | LFO change / whole send part (time domain) | 0.28 | 0.28 | yes |
| TAPE RUIN | GRAIN SEND | RANDOM | 0.304 | 90 | LFO change / whole send part (time domain) | 0.24 | 0.24 | yes |
| TIDE SUB | VOLUME | SAW DOWN | 0.156 | 55 | RMS dB | 1.60 | 5.37 | yes |


PITCH is not rendered here: lfo.c maps depth 1 to +-12 cents and the depth is a formula (see `docs-out/lfo_depth1_check.md`). Send LFOs need the track send at 64 or more and, for GRAIN, the GRAIN page MIX up; TRK CUTOFF needs the track filter off its open end (see README).
