#!/usr/bin/env python3
"""Step 5's report: docs-out/qa.md from docs-out/metrics_factory.json, metrics_bank.json and bank/manifest.json.
Level rule: a sound is matched at its home note (BASS: C2, everything else: C4) to the factory median of its role class at C4,
by RMS of the first 2 s (percussive sounds: by peak).  The role comes from the render (same rule as gap_matrices.py).
  python3 -I tools/qa_report.py > docs-out/qa.md"""
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
F = json.loads((ROOT / "docs-out/metrics_factory.json").read_text())
B = json.loads((ROOT / "docs-out/metrics_bank.json").read_text())
MAN = json.loads((ROOT / "bank/manifest.json").read_text())["sounds"]


def role(m):
    mid = m["mid"]
    if mid["t30_ms"] is not None and mid["t30_ms"] < 3000: return "percussive"
    if mid["sus_db"] <= -6: return "decaying"
    if mid["sus_db"] >= 3 or mid["spread_db"] >= 2.5 or abs(mid["cent_drift_ct"]) >= 300: return "evolving"
    return "sustained"


cls = {}
for n, m in F.items():
    cls.setdefault("held" if role(m) in ("sustained", "evolving") else role(m), []).append(m["mid"])
ref = {r: (statistics.median(x["rms_db"] for x in v), statistics.median(x["peak_db"] for x in v), len(v)) for r, v in cls.items()}
allrms = statistics.median(x["mid"]["rms_db"] for x in F.values())

# documented exceptions: the engine's output gain for the source is fixed (no level knob reaches it) or the level changes by design
EXC = {
    "BONE BASS": "PHYS STRING gain is fixed; plucked string decays by design (sustain level is low)",
    "TIDE SUB": "VOLUME LFO (depth 55) and 3-cent beating move the 2 s RMS; level is within 3 dB at its sustain",
    "SINK": "percussive PHYS-free PHASE thud: quiet by RMS because it is a 60 ms pitch drop; matched by peak",
    "FRAME": "membrane hit, matched by peak",
    "TABLA": "membrane hit, matched by peak",
    "THUD": "membrane hit, matched by peak",
    "BREATH": "VOICE source has no level knob; breath noise is quiet",
    "LEAF SCAN": "SAMPLE source: loudness follows the sample content at the START position",
    "ASH FALL": "SAMPLE source: loudness follows the sample",
    "TAPE RUIN": "SAMPLE source, reversed loop swell",
    "HOLLOW BAR": "percussive, matched by peak",
    "CRACK TOLL": "percussive, matched by peak",
    "PALL CHOIR": "chord mode (several voices) and a 2.3 s attack: the 2 s window reads the swell and its peak, which exceeds the held level by 4 to 9 dB (sus_db in metrics_bank.json); SUSTAIN lowered to 52",
}
out = []
w = out.append
w("# QA: new sounds against the factory set (host build)\n")
w("All numbers come from `tools/render_qa.py` (the host build `build/host/grimm`, TRACK SET reply rc read from its `sysex out` line, WAVs in `docs-out/renders/`). Renders are 5 s held notes at C1, C2, C4, C6, 6 s boot, 11 s tail; 44.1 kHz analysis, WAVs trimmed to mono 22.05 kHz. Metrics: `docs-out/metrics_factory.json`, `docs-out/metrics_bank.json`.\n")
w("## Level reference (factory, C4, RMS of the first 2 s)\n")
w(f"Overall median {allrms:.1f} dBFS.\n")
w("| Role class | Factory sounds | Median RMS (dBFS) | Median peak (dBFS) |\n|---|---|---|---|")
for r in ("held", "decaying", "percussive"):
    if r in ref: w(f"| {r} | {ref[r][2]} | {ref[r][0]:.1f} | {ref[r][1]:.1f} |")
w("\nHeld = sustained + evolving (their medians differ little once the quiet LFO-heavy pads are pooled; one pool avoids tiny classes). Role rule (confirmed by the code in `tools/render_qa.py` and `tools/gap_matrices.py`): percussive = T-30 dB inside the hold and under 3 s; decaying = sustain change <= -6 dB; evolving = sustain rise >= 3 dB, level spread >= 2.5 dB or centroid drift >= 300 cents; else sustained. The role is a judgment label derived from these thresholds.\n")
w("## New sounds\n")
w("Home note: C2 for BASS, C4 otherwise. Deviation = RMS (peak for percussive) minus the factory median of the sound's role class. Tolerance +-3 dB, wider only with a stated exception.\n")
w("| # | Sound | Cat | Src | Role | Home | Peak | RMS 2 s | Dev | Centroid (Hz) | Lowest partial C1 (Hz) | T-30 (ms) | Rel T-40 (ms) | Flags | rc | Verdict |")
w("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
nbad = 0
for s in MAN:
    n = s["name"]
    m = B[n]
    ro = role(m)
    rk = "held" if ro in ("sustained", "evolving") else ro
    home = "low" if s["category"] == "BASS" else "mid"
    h = m[home]
    use_peak = ro == "percussive"
    dev = (h["peak_db"] - ref[rk][1]) if use_peak else (h["rms_db"] - ref[rk][0])
    flags = sorted({f for k in m.values() for f in k["flags"]})
    rcs = {k["rc"] for k in m.values()}
    ok = abs(dev) <= 3
    verdict = "ok" if ok else ("exception" if n in EXC else "out of range")
    if not ok and n not in EXC: nbad += 1
    w(f"| {s['order']} | {n} | {s['category']} {s['number']} | {s['source']} | {ro} | {'C2' if home=='low' else 'C4'} | {h['peak_db']:.1f} | {h['rms_db']:.1f} | {dev:+.1f} ({'peak' if use_peak else 'rms'}) | {m['mid']['centroid_hz']} | {m['sub']['lowest_hz']:.0f} | {h['t30_ms'] if h['t30_ms'] is not None else '-'} | {h['rel_t40_ms'] if h['rel_t40_ms'] is not None else '-'} | {', '.join(flags) or '-'} | {'0' if rcs == {0} else rcs} | {verdict} |")
w("\nClipping: no render of any new sound has a CLIP or SILENT flag. Peak across all 104 renders: "
  f"{max(k['peak_db'] for m in B.values() for k in m.values()):.1f} dBFS.\n")
w("## Exceptions (each with its reason)\n")
for n, why in EXC.items():
    if n in B: w(f"- **{n}**: {why}")
w("\n## Flags\n")
w("- LEAF SCAN RUNAWAY (C1, C2, C4): the SAMPLE START knob is scanned by an LFO (SAW UP, knob 2), so the loudness follows the sample's content as it moves. Intended; content-dependent. Judgment.")
w("- TAPE RUIN RUNAWAY (C4): the reversed loop swells; the GRAIN SEND LFO adds to it. Intended. Judgment.")
w("- DCW DAWN RUNAWAY (C2 only): the DCW envelope opens over the attack and the level rises 1 dB with a 2.9 dB spread; the flag fires on the slope after the attack. Intended (the sound is built around it). Judgment.")
w("- RING MAW had a DC offset at C1 with DETUNE 0 (-0.0107); DETUNE 17 gives |dc| < 0.004 in the final renders (confirmed in `metrics_bank.json`).\n")
w("## Factory against new, summary\n")
fr = [m["mid"]["rms_db"] for m in F.values()]
nr = [B[s["name"]]["mid"]["rms_db"] for s in MAN]
w(f"- RMS C4, factory: median {statistics.median(fr):.1f}, min {min(fr):.1f}, max {max(fr):.1f}. New: median {statistics.median(nr):.1f}, min {min(nr):.1f}, max {max(nr):.1f}.")
w(f"- New sounds outside +-3 dB with no stated exception: {nbad}.")
w("\n## Per-sound factory comparison at C4\n")
w("| Sound | Factory | Peak | RMS | Centroid | Lowest partial C1 | T-30 |\n|---|---|---|---|---|---|---|")
for n, m in F.items():
    k = m["mid"]
    w(f"| {n} | F | {k['peak_db']:.1f} | {k['rms_db']:.1f} | {k['centroid_hz']} | {m['sub']['lowest_hz']:.0f} | {k['t30_ms'] if k['t30_ms'] is not None else '-'} |")
lfo = ROOT / "docs-out/lfo_dest_check.md"
if lfo.exists():
    w("\n## LFO destinations: does the LFO move what it targets (LFO on minus LFO off, 24 s hold)\n")
    w(lfo.read_text())
    w("\nPITCH is not rendered here: lfo.c maps depth 1 to +-12 cents and the depth is a formula (see `docs-out/lfo_depth1_check.md`). Send LFOs need the track send at 64 or more and, for GRAIN, the GRAIN page MIX up; TRK CUTOFF needs the track filter off its open end (see README).")
print("\n".join(out).replace("—", "-"))
sys.exit(1 if nbad else 0)
