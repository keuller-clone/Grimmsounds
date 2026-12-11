#!/usr/bin/env python3
"""Does each LFO of the new bank move what it says?  Each bank sound with LFO DEPTH > 0 is rendered for 24 s with its LFO and with DEPTH 0,
and the quantity its DESTINATION moves is compared (std of a 0.5 s series): VOLUME: RMS dB; PAN: left/right balance dB; KNOB n and TRK
CUTOFF: spectral centroid (octaves); REV SEND / GRAIN SEND: RMS dB with the send up (T1's send 100, GRAIN MIX 100); PITCH: see lfo_check.py.
  python3 -I tools/lfo_dest_check.py > docs-out/lfo_dest_check.md
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grimm_lib as g
import render_qa as rq

FS = rq.FS
rows = []
for p in sorted((g.ROOT / "bank").glob("*.grimmsound")):
    j = json.loads(p.read_text())
    rec = bytearray(j["rec"])
    if rec[15] == 0:
        continue
    dest = rec[16]
    rec0 = bytearray(rec)
    rec0[15] = 0
    fx = [(29, 100), (30, 100), (7, 100), (14, 100)] if dest in (7, 8) else [(29, 0)]      # sends up for the send destinations (GRAIN MIX = value 7, SPACE MIX = 14)
    outs = []
    for r in (rec, rec0):
        _, rc, x, _, _ = rq.render_one((f"lfd_{j['name']}_{len(outs)}".replace(" ", "_"), g.seal(r), 48, 24000, 4000, {"fx": fx, "stereo": True}))
        outs.append(x)
    o = int(rq.ONSET / 1000 * FS) + int(2.0 * FS)
    def series(x):
        w = int(0.5 * FS)
        seg = x[o:o + 20 * FS]
        n = len(seg) // w
        m = seg[:n * w].mean(axis=1)
        if dest == 2:                                  # PAN: L/R balance
            L = seg[:n * w, 0].reshape(n, w); R = seg[:n * w, 1].reshape(n, w)
            return 20 * np.log10((np.sqrt((L ** 2).mean(1)) + 1e-9) / (np.sqrt((R ** 2).mean(1)) + 1e-9)), "L/R dB"
        if dest in (3, 4, 5, 6, 9):                    # spectral centroid in octaves
            c = []
            for i in range(n):
                q = m[i * w:(i + 1) * w]
                z = np.abs(np.fft.rfft(q * np.hanning(len(q)))); f = np.fft.rfftfreq(len(q), 1 / FS)
                c.append(np.log2((f * z).sum() / max(z.sum(), 1e-9) + 1))
            return np.array(c), "centroid oct"
        return 20 * np.log10(np.sqrt((m[:n * w].reshape(n, w) ** 2).mean(1)) + 1e-9), "RMS dB"
    d = rec[14:18]
    if dest in (7, 8):                                 # a send: its wet part is small beside the dry sound, so compare the signals themselves:
        _, _, base, _, _ = rq.render_one((f"lfd_{j['name']}_b".replace(" ", "_"), g.seal(rec0), 48, 24000, 4000, {"fx": [(29, 0), (30, 0)], "stereo": True}))
        rm = lambda x: float(np.sqrt((x[o:o + 20 * FS] ** 2).mean()))
        wet, mod = rm(outs[1] - base), rm(outs[0] - outs[1])      # the send's whole part of the sound, and what the LFO changes of it
        rows.append((j["name"], g.lfo_dest_name(dest), g.T["lfo_shape"][d[3]], g.lfo_hz(d[0]), d[1], "LFO change / whole send part (time domain)", mod / max(wet, 1e-9), mod / max(wet, 1e-9)))
        continue
    a, unit = series(outs[0]); b, _ = series(outs[1])
    diff = a - b                                       # (the host is deterministic: the same note twice differs only by the LFO)
    rows.append((j["name"], g.lfo_dest_name(dest) if dest < 3 or dest > 6 else f"KNOB {dest - 2}", g.T["lfo_shape"][d[3]], g.lfo_hz(d[0]), d[1], unit, float(np.std(diff)), float(np.ptp(diff))))
print("| Sound | Destination | Shape | Rate (Hz) | Depth | Measured (LFO on minus LFO off, per 0.5 s) | std | range | moves it |")
print("|---|---|---|---|---|---|---|---|---|")
for r in rows:
    thr = 0.05 if r[5].startswith("centroid") else 0.5
    ok = r[7] > (0.1 if r[5].startswith("LFO change") else 4 * thr)
    if r[1] == "PITCH": print(f"| {r[0]} | PITCH | {r[2]} | {r[3]:.3f} | {r[4]} | see tools/lfo_check.py (pitch, not level) | | | by formula |"); continue
    print(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]:.3f} | {r[4]} | {r[5]} | {r[6]:.2f} | {r[7]:.2f} | {'yes' if ok else 'NO'} |")
