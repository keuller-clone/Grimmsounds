# GR!MM factory sounds: coverage audit and gap analysis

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

| Category | VA | FM | SAMPLE | VOICE | WHEEL | PHYS | PHASE | Total |
|---|---|---|---|---|---|---|---|---|
| DRONE | 2 | 1 | . | 1 | 1 | 1 | . | 6 |
| PAD | 3 | 2 | . | . | . | . | 1 | 6 |
| BELL | . | 4 | . | . | . | 2 | . | 6 |
| ORGAN | . | . | . | . | 2 | . | . | 2 |
| KEYS | 1 | 3 | . | . | . | 2 | 3 | 9 |
| BASS | . | . | . | . | . | . | . | 0 |
| TEXTURE | . | . | . | 1 | . | . | . | 1 |
| VOICE | . | 1 | . | 8 | . | . | . | 9 |
| OTHER | 2 | 1 | . | . | . | 2 | . | 5 |
| Total | 8 | 12 | 0 | 10 | 3 | 7 | 4 | 44 |

- **BASS has no sound at all; TEXTURE has 1; ORGAN 2.** SAMPLE has none (the four sample slots are not used by any factory sound).
- **Features used** (parsed records; `0` = the factory set never uses it):

| Feature | Sounds | Which |
|---|---|---|
| GLIDE > 0 | 0 | none |
| chord mode ON (bit 7) | 0 | none |
| LATCH | 13 | CRYPT PAD, ASH VEIL, FROZEN HALL, LAST LIGHT, MOSS, BLACK VELVET ... |
| FM custom patch (byte 18 bit 7) | 0 | none |
| PHASE LINE 2 WAVE/DCW set | 0 | none |
| PHASE RING | 0 | none |
| PHASE NOISE | 0 | none |
| PHASE DCW ENV | 0 | none |
| PHASE PITCH ENV | 0 | none |
| PHASE DETUNE > 0 (line 2 tuned apart) | 3 | LAST LIGHT, CATHEDRAL KEYS, CANDLE |
| SAMPLE source | 0 | none |
| PHYS MEMBRANE | 0 | none |
| PHYS SYMPATH | 1 | LUTE |
| VOICE TYPE != SOLO | 4 | GREGORIAN, PLAINCHANT, CATHEDRAL CHOIR, NUNS |
| LFO depth > 1 | 11 | CRYPT PAD, ASH VEIL, FROZEN HALL, LAST LIGHT, MONK DRONE, ABYSS ... |

- **LFO destinations and shapes** used by sounds with DEPTH above 0:

| Destination | Sounds |
|---|---|
| PITCH | 8 |
| VOLUME | 2 |
| PAN | 0 (unused) |
| KNOB 1 | 2 |
| KNOB 2 | 2 |
| KNOB 3 | 4 |
| KNOB 4 | 1 |
| REV SEND | 0 (unused) |
| GRAIN SEND | 0 (unused) |
| TRK CUTOFF | 0 (unused) |

| Shape | Sounds |
|---|---|
| SINE | 13 |
| TRIANGLE | 1 |
| SAW UP | 0 (unused) |
| SAW DOWN | 0 (unused) |
| SQUARE | 0 (unused) |
| RANDOM | 2 |
| DRIFT | 3 |

  PAN, REV SEND, GRAIN SEND and TRK CUTOFF are never a destination; SAW UP, SAW DOWN and SQUARE are never a shape (the destination and shape enums:
  `docs/EDITOR_PROTOCOL.md` "LFO", checked against `firmware/src/lfo.c`).
- **Settings used per source:**

| Source | Knob | Values used (count) |
|---|---|---|
| VA | WAVE | SAWx4, SQUAREx2, SUPERSAWx2 |
| FM | PATCH | BELLx7, ORGANx1, SOFT PADx3, REEDx1 |
| PHYS | MODEL | MODALx4, STRINGx2, SYMPATHx1 |
| WHEEL | DRAWBARS | FLUTEx1, CHAPLx1, FULLx1 |
| WHEEL | PERC | OFFx3 |
| PHASE | WAVE | DSINx2, RSAWx1, RTRIx1 |
| VOICE | TYPE (byte 18) | SOLOx6, GREGORIANx2, NUNSx1, CATHEDRALx1 |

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

|  | Sound | Cat | Src | Role (C4) | Reach (C1) | Weight (C2) | Colour (C4) | Lowest partial C1 (Hz) | <150 Hz share C2 | RMS 2 s C4 | Peak C4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F | CRYPT PAD | PAD | VA | evolving | sub (<45 Hz) | bass-heavy (>50 %) | dark (<600 Hz) | 31 | 88% | -34.0 | -19.1 |
| F | ASH VEIL | PAD | VA | sustained | sub (<45 Hz) | bass-heavy (>50 %) | dark (<600 Hz) | 33 | 96% | -30.1 | -19.7 |
| F | FROZEN HALL | PAD | FM | evolving | sub (<45 Hz) | bass-heavy (>50 %) | dark (<600 Hz) | 33 | 90% | -26.9 | -15.9 |
| F | LAST LIGHT | PAD | PHASE | evolving | sub (<45 Hz) | little bass (<10 %) | bright (>2 kHz) | 33 | 4% | -36.7 | -18.8 |
| F | MOSS | PAD | VA | sustained | sub (<45 Hz) | bass-heavy (>50 %) | dark (<600 Hz) | 33 | 84% | -26.4 | -16.8 |
| F | BLACK VELVET | PAD | FM | sustained | sub (<45 Hz) | bass-heavy (>50 %) | dark (<600 Hz) | 33 | 100% | -25.3 | -17.3 |
| F | MONK DRONE | DRONE | VA | sustained | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 32 | 91% | -31.3 | -20.5 |
| F | ABYSS | DRONE | VA | sustained | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 33 | 89% | -36.8 | -23.7 |
| F | IRON LUNG | DRONE | PHYS | evolving | mid+ | little bass (<10 %) | bright (>2 kHz) | 98 | 4% | -26.7 | -11.7 |
| F | TOMB HUM | DRONE | WHEEL | evolving | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 33 | 100% | -24.7 | -14.7 |
| F | STATIC PRAYER | DRONE | VOICE | sustained | sub (<45 Hz) | some bass (10-50 %) | dark (<600 Hz) | 33 | 17% | -29.8 | -16.8 |
| F | DEEP WELL | DRONE | FM | sustained | sub (<45 Hz) | bass-heavy (>50 %) | dark (<600 Hz) | 33 | 96% | -28.7 | -18.3 |
| F | IRON BELL | BELL | FM | percussive | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 33 | 52% | -24.3 | -10.4 |
| F | FUNERAL CHIME | BELL | FM | percussive | sub (<45 Hz) | some bass (10-50 %) | mid (600-2000) | 31 | 21% | -27.9 | -9.9 |
| F | RUST GONG | BELL | PHYS | decaying | sub (<45 Hz) | little bass (<10 %) | mid (600-2000) | 44 | 3% | -31.1 | -20.7 |
| F | GLASS HARP | BELL | FM | decaying | sub (<45 Hz) | bass-heavy (>50 %) | dark (<600 Hz) | 33 | 99% | -23.7 | -11.2 |
| F | BOWED BELL | BELL | PHYS | evolving | low (45-80 Hz) | little bass (<10 %) | bright (>2 kHz) | 51 | 2% | -32.2 | -16.2 |
| F | SHRINE | BELL | FM | percussive | sub (<45 Hz) | some bass (10-50 %) | bright (>2 kHz) | 29 | 23% | -34.8 | -10.2 |
| F | CHOIR OF GHOSTS | VOICE | VOICE | sustained | sub (<45 Hz) | some bass (10-50 %) | mid (600-2000) | 33 | 36% | -24.9 | -15.2 |
| F | MONKS | VOICE | VOICE | sustained | sub (<45 Hz) | some bass (10-50 %) | dark (<600 Hz) | 33 | 48% | -24.1 | -14.1 |
| F | WHISPER CHORUS | VOICE | VOICE | sustained | sub (<45 Hz) | little bass (<10 %) | mid (600-2000) | 33 | 7% | -27.4 | -14.8 |
| F | VIGIL | VOICE | VOICE | sustained | sub (<45 Hz) | some bass (10-50 %) | mid (600-2000) | 33 | 37% | -26.5 | -15.7 |
| F | HOLLOW HYMN | VOICE | FM | sustained | sub (<45 Hz) | bass-heavy (>50 %) | dark (<600 Hz) | 33 | 99% | -25.4 | -17.0 |
| F | FUNERAL ORGAN | ORGAN | WHEEL | sustained | sub (<45 Hz) | some bass (10-50 %) | mid (600-2000) | 33 | 43% | -25.9 | -14.0 |
| F | CHAPEL | ORGAN | WHEEL | sustained | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 33 | 73% | -25.4 | -16.4 |
| F | DEAD HARPSICHORD | KEYS | FM | percussive | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 33 | 100% | -33.5 | -12.3 |
| F | MUSIC BOX | KEYS | FM | percussive | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 33 | 67% | -33.5 | -10.4 |
| F | CATHEDRAL KEYS | KEYS | PHASE | decaying | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 33 | 82% | -27.9 | -14.4 |
| F | BONE PIANO | KEYS | PHYS | percussive | sub (<45 Hz) | some bass (10-50 %) | mid (600-2000) | 33 | 25% | -35.1 | -12.8 |
| F | HAUNTED STRINGS | OTHER | PHYS | sustained | mid+ | little bass (<10 %) | bright (>2 kHz) | 604 | 1% | -23.1 | -9.7 |
| F | DUNGEON BRASS | OTHER | VA | sustained | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 32 | 88% | -25.2 | -16.8 |
| F | WAR HORN | OTHER | FM | sustained | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 33 | 56% | -24.2 | -18.5 |
| F | CELLO GRAVE | OTHER | PHYS | sustained | mid+ | little bass (<10 %) | bright (>2 kHz) | 225 | 0% | -24.1 | -10.7 |
| F | SORROW STRINGS | OTHER | VA | sustained | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 33 | 77% | -28.4 | -16.9 |
| F | WRAITH | KEYS | PHASE | sustained | mid+ | little bass (<10 %) | mid (600-2000) | 98 | 0% | -27.3 | -18.7 |
| F | LANTERN | KEYS | VA | percussive | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 33 | 59% | -27.8 | -21.8 |
| F | SPIDER PLUCK | KEYS | FM | percussive | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 33 | 100% | -38.7 | -13.3 |
| F | LUTE | KEYS | PHYS | decaying | sub (<45 Hz) | some bass (10-50 %) | mid (600-2000) | 33 | 46% | -36.0 | -18.2 |
| F | CANDLE | KEYS | PHASE | sustained | sub (<45 Hz) | bass-heavy (>50 %) | mid (600-2000) | 33 | 91% | -24.8 | -14.6 |
| F | WIND THRU STONE | TEXTURE | VOICE | evolving | sub (<45 Hz) | little bass (<10 %) | dark (<600 Hz) | 23 | 7% | -33.3 | -16.9 |
| F | GREGORIAN | VOICE | VOICE | sustained | sub (<45 Hz) | some bass (10-50 %) | mid (600-2000) | 33 | 18% | -20.9 | -10.2 |
| F | PLAINCHANT | VOICE | VOICE | sustained | sub (<45 Hz) | some bass (10-50 %) | bright (>2 kHz) | 33 | 18% | -20.9 | -9.0 |
| F | CATHEDRAL CHOIR | VOICE | VOICE | sustained | sub (<45 Hz) | some bass (10-50 %) | mid (600-2000) | 33 | 23% | -20.8 | -9.4 |
| F | NUNS | VOICE | VOICE | sustained | sub (<45 Hz) | bass-heavy (>50 %) | bright (>2 kHz) | 33 | 84% | -20.8 | -10.1 |

### 3.2 Register x role, factory

factory:

| Weight at C2 | sustained | evolving | decaying | percussive |
|---|---|---|---|---|
| bass-heavy (>50 %) | 13 | 3 | 2 | 5 |
| some bass (10-50 %) | 8 | . | 1 | 3 |
| little bass (<10 %) | 4 | 4 | 1 | . |

| Colour at C4 | sustained | evolving | decaying | percussive |
|---|---|---|---|---|
| dark (<600 Hz) | 7 | 3 | 1 | . |
| mid (600-2000) | 14 | 1 | 3 | 7 |
| bright (>2 kHz) | 4 | 3 | . | 1 |

sub-capable (lowest strong partial < 45 Hz at C1): 39 of 44

Factory level at C4: RMS (first 2 s) median -27.1 dBFS (min -38.7, max -20.8); peak median -15.4 (min -23.7, max -9.0)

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

|  | Sound | Cat | Src | Role (C4) | Time to 90% peak at C2 (ms) | Latch | Centroid C2 (Hz) | <150 Hz share | Lowest strong partial C2 (Hz) | Glide |
|---|---|---|---|---|---|---|---|---|---|---|
| F | CRYPT PAD | PAD | VA | evolving | 2760 | LATCH | 325 | 88% | 61 | 0 |
| F | ASH VEIL | PAD | VA | sustained | 760 | LATCH | 236 | 96% | 66 | 0 |
| F | FROZEN HALL | PAD | FM | evolving | 1400 | LATCH | 321 | 90% | 65 | 0 |
| F | MOSS | PAD | VA | sustained | 1000 | LATCH | 316 | 84% | 65 | 0 |
| F | BLACK VELVET | PAD | FM | sustained | 2140 | LATCH | 217 | 100% | 65 | 0 |
| F | MONK DRONE | DRONE | VA | sustained | 1280 | LATCH | 314 | 91% | 66 | 0 |
| F | DEEP WELL | DRONE | FM | sustained | 900 | LATCH | 181 | 96% | 33 | 0 |
| F | IRON BELL | BELL | FM | percussive | 0 | - | 319 | 52% | 33 | 0 |
| F | GLASS HARP | BELL | FM | decaying | 280 | - | 166 | 99% | 33 | 0 |
| F | HOLLOW HYMN | VOICE | FM | sustained | 2080 | - | 219 | 99% | 65 | 0 |
| F | DEAD HARPSICHORD | KEYS | FM | percussive | 0 | - | 359 | 100% | 33 | 0 |
| F | CATHEDRAL KEYS | KEYS | PHASE | decaying | 0 | - | 378 | 82% | 66 | 0 |
| F | WAR HORN | OTHER | FM | sustained | 200 | - | 280 | 56% | 65 | 0 |
| F | CANDLE | KEYS | PHASE | sustained | 280 | - | 286 | 91% | 66 | 0 |

Of 14 factory sounds that are bass-usable at C2, 3 start within 150 ms and are not latched: IRON BELL (BELL, FM), DEAD HARPSICHORD (KEYS, FM), CATHEDRAL KEYS (KEYS, PHASE)

## 4. Gaps and the sounds that fill them

The brief: dark ambient, drones, ritual, decay. Each new sound has to add a source, technique, register or role that the factory set lacks (the inventory and matrices above
are the evidence for "lacks"; the choice of which gaps matter for the aesthetic is judgment). The gap text below comes from `tools/bank_spec.yaml`.

| # | Name | Category | Source | Gap (evidence: section 1) | Role (judgment) |
|---|---|---|---|---|---|
| 1 | TIDE SUB | BASS 1 | VA | no BASS sound; no GLIDE and no SAW DOWN LFO in the factory set | mono-style sliding sub bass; the slow saw-down swell breathes like a tide |
| 2 | ROT REED | BASS 2 | FM | no custom operator patch in the factory set; no low reed | growling low reed with a sub-octave carrier (algorithm 22, shared feedback modulator) |
| 3 | RING MAW | BASS 3 | PHASE | PHASE LINE 2, RING, DCW ENV and PITCH ENV unused in the factory set; no growl | ring-modulated growl; a pitch scoop and a closing DCW on each note |
| 4 | BONE BASS | BASS 4 | PHYS | no plucked low string; factory PHYS STRING sounds are bowed | plucked double-bass-like string with a long decay |
| 5 | PEDAL 16 | BASS 5 | WHEEL | WHEEL BASS register and PERC are unused in the factory set (DRIVE at most 20); no pedal tone | organ pedal tone with a percussive 2nd and mild overdrive |
| 6 | TAPE RUIN | TEXTURE 1 | SAMPLE | SAMPLE source unused; no GRAIN SEND LFO | reversed loop of sample slot 1, the grain send wandering |
| 7 | LEAF SCAN | TEXTURE 2 | SAMPLE | SAMPLE source unused; no SAW UP LFO | a short loop of sample slot 2 whose START scans through the sample |
| 8 | BREATH | TEXTURE 3 | VOICE | no breath or whisper texture (WHISPER CHORUS is pitched) | whispered vowel drifting |
| 9 | SALT | TEXTURE 4 | PHASE | PHASE NOISE unused; no REV SEND LFO; no SQUARE LFO | grainy noisy tone, gated into the reverb |
| 10 | ASH FALL | TEXTURE 5 | SAMPLE | SAMPLE source unused; no PAN LFO | sample slot 4 circling the stereo field |
| 11 | FRAME | OTHER 1 | PHYS | PHYS MEMBRANE unused; no drum | frame drum |
| 12 | TABLA | OTHER 2 | PHYS | PHYS MEMBRANE unused; no pitched hand drum | tight pitched hand drum with a falling head (tabla-like) |
| 13 | THUD | OTHER 3 | PHYS | no low percussive hit | pitched thud with a strong BEND, a kick at low notes |
| 14 | CAVE TOM | OTHER 4 | PHYS | PHYS MEMBRANE unused; no long-ringing drum | large ritual tom ringing into the room |
| 15 | SINK | OTHER 5 | PHASE | PHASE PITCH ENV unused; no synthetic percussion | sine-ish drop, a synthetic tom |
| 16 | SYMP DRONE | DRONE 1 | PHYS | SYMPATH used once (LUTE, plucked); no sympathetic drone | a string ringing on with three sympathetic strings, suspended chord |
| 17 | BARROW | DRONE 2 | PHYS | no octave-stacked low drone | octave-stacked sympathetic drone for low notes |
| 18 | PALL CHOIR | DRONE 3 | VOICE | chord mode is never on; no choir in stacked open fifths | latched choir drone in open fifths |
| 19 | INHARM WEL | DRONE 4 | FM | no custom FM; no inharmonic drone | six carriers at bell-bar ratios, the partials fading in one after another |
| 20 | PARISH | PAD 1 | VA | chord mode is never on; no TRK CUTOFF LFO | three-voice suspended pad from single keys |
| 21 | DCW DAWN | PAD 2 | PHASE | DCW ENV unused; the factory PHASE pad is static | each note opens and then relaxes |
| 22 | GLASS CLD | PAD 3 | FM | custom FM on algorithm 21 (the built-ins use 1, 5 and 32), inharmonic modulators | glassy, shimmering pad whose upper partials sit at bell ratios |
| 23 | CRACK TOLL | BELL 1 | FM | no custom FM bell; algorithm 19 | cracked, inharmonic toll |
| 24 | HOLLOW BAR | KEYS 1 | FM | no bar or marimba keys; algorithm 24 (five carriers) is not in the built-ins | dull wooden bar whose upper partials (2.76, 5.4, 8.96 times the note) die first |
| 25 | BURNT ORG | ORGAN 1 | WHEEL | PERC is OFF in every factory WHEEL sound; DRIVE at most 20 there; no volume-gated tremolo | overdriven organ with a 3rd percussion and stuttering tremolo |
| 26 | KEENING | VOICE 1 | VOICE | GLIDE unused; no gliding solo voice | single wailing voice sliding between notes |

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

| Category | VA | FM | SAMPLE | VOICE | WHEEL | PHYS | PHASE | Total |
|---|---|---|---|---|---|---|---|---|
| DRONE | 2 | 2 | . | 2 | 1 | 3 | . | 10 |
| PAD | 4 | 3 | . | . | . | . | 2 | 9 |
| BELL | . | 5 | . | . | . | 2 | . | 7 |
| ORGAN | . | . | . | . | 3 | . | . | 3 |
| KEYS | 1 | 4 | . | . | . | 2 | 3 | 10 |
| BASS | 1 | 1 | . | . | 1 | 1 | 1 | 5 |
| TEXTURE | . | . | 3 | 2 | . | . | 1 | 6 |
| VOICE | . | 1 | . | 9 | . | . | . | 10 |
| OTHER | 2 | 1 | . | . | . | 6 | 1 | 10 |
| Total | 10 | 17 | 3 | 13 | 5 | 14 | 8 | 70 |

### 5.2 Features used

The counts include the factory sounds; compare with section 1.

| Feature | Sounds | Which |
|---|---|---|
| GLIDE > 0 | 2 | KEENING, TIDE SUB |
| chord mode ON (bit 7) | 2 | PALL CHOIR, PARISH |
| LATCH | 25 | CRYPT PAD, ASH VEIL, FROZEN HALL, LAST LIGHT, MOSS, BLACK VELVET ... |
| FM custom patch (byte 18 bit 7) | 5 | CRACK TOLL, GLASS CLD, HOLLOW BAR, INHARM WEL, ROT REED |
| PHASE LINE 2 WAVE/DCW set | 2 | RING MAW, SALT |
| PHASE RING | 1 | RING MAW |
| PHASE NOISE | 1 | SALT |
| PHASE DCW ENV | 2 | DCW DAWN, RING MAW |
| PHASE PITCH ENV | 2 | RING MAW, SINK |
| PHASE DETUNE > 0 (line 2 tuned apart) | 6 | LAST LIGHT, CATHEDRAL KEYS, CANDLE, DCW DAWN, RING MAW, SALT |
| SAMPLE source | 3 | ASH FALL, LEAF SCAN, TAPE RUIN |
| PHYS MEMBRANE | 4 | CAVE TOM, FRAME, TABLA, THUD |
| PHYS SYMPATH | 3 | LUTE, BARROW, SYMP DRONE |
| VOICE TYPE != SOLO | 5 | GREGORIAN, PLAINCHANT, CATHEDRAL CHOIR, NUNS, PALL CHOIR |
| LFO depth > 1 | 20 | CRYPT PAD, ASH VEIL, FROZEN HALL, LAST LIGHT, MONK DRONE, ABYSS ... |

### 5.3 LFO destinations and shapes

| Destination | Sounds |
|---|---|
| PITCH | 9 |
| VOLUME | 4 |
| PAN | 1 |
| KNOB 1 | 3 |
| KNOB 2 | 3 |
| KNOB 3 | 4 |
| KNOB 4 | 1 |
| REV SEND | 1 |
| GRAIN SEND | 1 |
| TRK CUTOFF | 1 |

| Shape | Sounds |
|---|---|
| SINE | 14 |
| TRIANGLE | 2 |
| SAW UP | 1 |
| SAW DOWN | 2 |
| SQUARE | 2 |
| RANDOM | 3 |
| DRIFT | 4 |

### 5.4 Register x role

factory:

| Weight at C2 | sustained | evolving | decaying | percussive |
|---|---|---|---|---|
| bass-heavy (>50 %) | 13 | 3 | 2 | 5 |
| some bass (10-50 %) | 8 | . | 1 | 3 |
| little bass (<10 %) | 4 | 4 | 1 | . |

| Colour at C4 | sustained | evolving | decaying | percussive |
|---|---|---|---|---|
| dark (<600 Hz) | 7 | 3 | 1 | . |
| mid (600-2000) | 14 | 1 | 3 | 7 |
| bright (>2 kHz) | 4 | 3 | . | 1 |

sub-capable (lowest strong partial < 45 Hz at C1): 39 of 44

new:

| Weight at C2 | sustained | evolving | decaying | percussive |
|---|---|---|---|---|
| bass-heavy (>50 %) | 8 | 4 | 1 | 6 |
| some bass (10-50 %) | 4 | 1 | . | . |
| little bass (<10 %) | . | 2 | . | . |

| Colour at C4 | sustained | evolving | decaying | percussive |
|---|---|---|---|---|
| dark (<600 Hz) | 3 | 1 | . | 1 |
| mid (600-2000) | 7 | 3 | 1 | 4 |
| bright (>2 kHz) | 2 | 3 | . | 1 |

sub-capable (lowest strong partial < 45 Hz at C1): 26 of 26

Factory level at C4: RMS (first 2 s) median -27.1 dBFS (min -38.7, max -20.8); peak median -15.4 (min -23.7, max -9.0)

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
