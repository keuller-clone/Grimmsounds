#!/usr/bin/env python3
"""Step 2's tables: coverage matrices of the factory set (from the parsed records and metrics_factory.json) -> stdout (markdown).
  python3 -I tools/gap_matrices.py [factory|all]    ('all': the factory set and the bank together, for the after picture)
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grimm_lib as g

which = sys.argv[1] if len(sys.argv) > 1 else "factory"
sounds = [(n, r, "F") for n, r in g.factory()]
met = json.loads((g.ROOT / "docs-out" / "metrics_factory.json").read_text())
if which == "all":
    for p in sorted((g.ROOT / "bank").glob("*.grimmsound")):
        j = json.loads(p.read_text())
        sounds.append((j["name"], bytes(j["rec"]), "N"))
    met.update(json.loads((g.ROOT / "docs-out" / "metrics_bank.json").read_text()))


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


# ---- category x source
M = defaultdict(Counter)
for n, r, o in sounds:
    M[g.CATS[r[1]]][g.ENGS[r[3]]] += 1
print("### Category x source\n")
print(table(["Category"] + g.ENGS + ["Total"], [[c] + [M[c][e] or "." for e in g.ENGS] + [sum(M[c].values())] for c in g.CATS]
            + [["Total"] + [sum(M[c][e] for c in g.CATS) for e in g.ENGS] + [len(sounds)]]))

# ---- features
def feat(pred):
    return [n for n, r, o in sounds if pred(r)]
def row(label, names):
    return [label, len(names), ", ".join(names[:6]) + (" ..." if len(names) > 6 else "") if names else "none"]
F = []
F.append(row("GLIDE > 0", feat(lambda r: r[12] >> 1 > 0)))
F.append(row("chord mode ON (bit 7)", feat(lambda r: r[13] >> 7)))
F.append(row("LATCH", feat(lambda r: r[12] & 1)))
F.append(row("FM custom patch (byte 18 bit 7)", feat(lambda r: r[3] == 1 and r[18] & 0x80)))
F.append(row("PHASE LINE 2 WAVE/DCW set", feat(lambda r: r[3] == 6 and (r[19] or r[20]))))
F.append(row("PHASE RING", feat(lambda r: r[3] == 6 and r[18] & 1)))
F.append(row("PHASE NOISE", feat(lambda r: r[3] == 6 and r[18] & 2)))
F.append(row("PHASE DCW ENV", feat(lambda r: r[3] == 6 and r[21])))
F.append(row("PHASE PITCH ENV", feat(lambda r: r[3] == 6 and r[23])))
F.append(row("PHASE DETUNE > 0 (line 2 tuned apart)", feat(lambda r: r[3] == 6 and r[7])))
F.append(row("SAMPLE source", feat(lambda r: r[3] == 2)))
F.append(row("PHYS MEMBRANE", feat(lambda r: r[3] == 5 and r[4] == 2)))
F.append(row("PHYS SYMPATH", feat(lambda r: r[3] == 5 and r[4] == 3)))
F.append(row("VOICE TYPE != SOLO", feat(lambda r: r[3] == 3 and r[18] > 0)))
F.append(row("LFO depth > 1", feat(lambda r: r[15] > 1)))
print("\n### Features used\n")
print(table(["Feature", "Sounds", "Which"], F))

dest = Counter(); shape = Counter()
for n, r, o in sounds:
    if r[15] > 0:
        dest[g.lfo_dest_name(r[16]) if r[16] < 3 or r[16] > 6 else f"KNOB {r[16] - 2}"] += 1
        shape[g.T["lfo_shape"][r[17]]] += 1
alld = ["PITCH", "VOLUME", "PAN", "KNOB 1", "KNOB 2", "KNOB 3", "KNOB 4", "REV SEND", "GRAIN SEND", "TRK CUTOFF"]
print("\n### LFO destinations and shapes (sounds with DEPTH > 0)\n")
print(table(["Destination", "Sounds"], [[d, dest[d] or "0 (unused)"] for d in alld]))
print()
print(table(["Shape", "Sounds"], [[s, shape[s] or "0 (unused)"] for s in g.T["lfo_shape"]]))

# ---- per-engine settings used
print("\n### Settings used per source\n")
def used(e, k, names):
    c = Counter(r[4 + k] for n, r, o in sounds if g.ENGS[r[3]] == e)
    return ", ".join(f"{names(v)}x{c[v]}" for v in sorted(c))
print(table(["Source", "Knob", "Values used (count)"], [
    ["VA", "WAVE", used("VA", 0, lambda v: g.T["va_wave"][v])],
    ["FM", "PATCH", used("FM", 0, lambda v: g.T["fm_patch"][v])],
    ["PHYS", "MODEL", used("PHYS", 0, lambda v: g.T["phys_model"][v])],
    ["WHEEL", "DRAWBARS", used("WHEEL", 0, lambda v: g.T["drw_reg"][v])],
    ["WHEEL", "PERC", used("WHEEL", 1, lambda v: g.T["drw_perc"][v])],
    ["PHASE", "WAVE", used("PHASE", 0, lambda v: g.T["pd_wave"][v])],
    ["VOICE", "TYPE (byte 18)", ", ".join(f"{g.T['vt_name'][t]}x{c}" for t, c in sorted(Counter(r[18] for n, r, o in sounds if g.ENGS[r[3]] == 'VOICE').items()))],
]))

# ---- register / role from the renders
def role(m):
    mid = m["mid"]
    if mid["t30_ms"] is not None and mid["t30_ms"] < 3000: return "percussive"
    if mid["sus_db"] <= -6: return "decaying"
    if mid["sus_db"] >= 3 or mid["spread_db"] >= 2.5 or abs(mid["cent_drift_ct"]) >= 300: return "evolving"
    return "sustained"
def reach(m):
    s = m["sub"]["lowest_hz"]
    return "sub (<45 Hz)" if 0 < s < 45 else "low (45-80 Hz)" if s < 80 else "mid+"
def weight(m):      # bass weight at C2: the share of spectral power under 150 Hz
    f = m["low"]["low150"]
    return "bass-heavy (>50 %)" if f > 0.5 else "some bass (10-50 %)" if f > 0.1 else "little bass (<10 %)"
def bright(m):
    c = m["mid"]["centroid_hz"]
    return "dark (<600 Hz)" if c < 600 else "mid (600-2000)" if c < 2000 else "bright (>2 kHz)"
R = []
for n, r, o in sounds:
    m = met[n]
    R.append((o, n, g.CATS[r[1]], g.ENGS[r[3]], role(m), reach(m), weight(m), bright(m),
              f"{m['sub']['lowest_hz']:.0f}", f"{m['low']['low150']*100:.0f}%", f"{m['mid']['rms_db']:.1f}", f"{m['mid']['peak_db']:.1f}"))
print("\n### Register and role per sound (from the renders; notes C1, C2, C4, C6)\n")
print(table(["", "Sound", "Cat", "Src", "Role (C4)", "Reach (C1)", "Weight (C2)", "Colour (C4)", "Lowest partial C1 (Hz)", "<150 Hz share C2", "RMS 2 s C4", "Peak C4"],
            [list(x) for x in R]))
print("\n### Register x role (count of sounds)\n")
roles = ["sustained", "evolving", "decaying", "percussive"]
regs = ["bass-heavy (>50 %)", "some bass (10-50 %)", "little bass (<10 %)"]
for tag, label in (("F", "factory"), ("N", "new")):
    if tag == "N" and which != "all": continue
    C = Counter((x[6], x[4]) for x in R if x[0] == tag)
    print(f"\n{label}:\n")
    print(table(["Weight at C2"] + roles, [[rg] + [C[(rg, ro)] or "." for ro in roles] for rg in regs]))
    C2 = Counter((x[7], x[4]) for x in R if x[0] == tag)
    print()
    print(table(["Colour at C4"] + roles, [[b] + [C2[(b, ro)] or "." for ro in roles] for b in ["dark (<600 Hz)", "mid (600-2000)", "bright (>2 kHz)"]]))
    print(f"\nsub-capable (lowest strong partial < 45 Hz at C1): {sum(1 for x in R if x[0]==tag and x[5].startswith('sub'))} of {sum(1 for x in R if x[0]==tag)}")
import statistics
rms = [met[n]["mid"]["rms_db"] for n, r, o in sounds if o == "F"]; pk = [met[n]["mid"]["peak_db"] for n, r, o in sounds if o == "F"]
print(f"\nFactory level at C4: RMS (first 2 s) median {statistics.median(rms):.1f} dBFS (min {min(rms):.1f}, max {max(rms):.1f}); peak median {statistics.median(pk):.1f} (min {min(pk):.1f}, max {max(pk):.1f})")

# ---- bass: what is usable as a bass at C2 (65 Hz): most power under 150 Hz and a centroid under 400 Hz
print("\n### Bass-usable at C2 (>= 50 % of the power under 150 Hz and spectral centroid under 400 Hz)\n")
B = []
for n, r, o in sounds:
    lo = met[n]["low"]
    if lo["low150"] >= 0.5 and lo["centroid_hz"] < 400:
        B.append([o, n, g.CATS[r[1]], g.ENGS[r[3]], role(met[n]), f"{lo['onset_ms']}", "LATCH" if r[12] & 1 else "-",
                  f"{lo['centroid_hz']}", f"{lo['low150']*100:.0f}%", f"{lo['lowest_hz']:.0f}", f"{r[12] >> 1}"])
print(table(["", "Sound", "Cat", "Src", "Role (C4)", "Time to 90% peak at C2 (ms)", "Latch", "Centroid C2 (Hz)", "<150 Hz share", "Lowest strong partial C2 (Hz)", "Glide"], B))
fast = [b for b in B if b[0] == "F" and int(b[5]) <= 150 and b[6] == "-"]
print(f"\nOf {sum(1 for b in B if b[0] == 'F')} factory sounds that are bass-usable at C2, {len(fast)} start within 150 ms and are not latched: "
      + ", ".join(f"{b[1]} ({b[2]}, {b[3]})" for b in fast))
