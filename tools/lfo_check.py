#!/usr/bin/env python3
"""Is LFO DEPTH 1 audible?  For each factory sound with LFO depth 1, render the mid note with the LFO and with DEPTH 0, track
the fundamental's instantaneous frequency (band-pass, analytic signal) over 3 s, and report the deviation in cents.
Derivation from source (lfo.c): PITCH: lfo_p16 = amt * 192 / 32767 in 1/16 semitones, amt = shape * DEPTH / 100, so DEPTH 1 is
+-0.12 semitones = +-12 cents (DEPTH 100 = +-12 semitones).  Any knob destination: +-DEPTH% * range / 2 (DEPTH 1 on a 0..127 knob: +-0.6 steps).
  python3 -I tools/lfo_check.py
"""
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt, hilbert

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grimm_lib as g
import render_qa as rq

NOTE = 60
f0 = 440 * 2 ** ((NOTE - 69) / 12)


def dev_cents(x):
    s = x[int((rq.ONSET + 1500) / 1000 * rq.FS):int((rq.ONSET + 4500) / 1000 * rq.FS)]
    sos = butter(4, [f0 * 0.85, f0 * 1.18], btype="band", fs=rq.FS, output="sos")
    a = hilbert(sosfiltfilt(sos, s))
    ph = np.unwrap(np.angle(a))
    f = np.gradient(ph) * rq.FS / (2 * np.pi)
    k = int(0.02 * rq.FS)
    f = np.convolve(f, np.ones(k) / k, "same")[k:-k]
    c = 1200 * np.log2(np.clip(f, 1, None) / f0)
    c -= np.mean(c)
    sp = np.abs(np.fft.rfft(c * np.hanning(len(c))))
    fr = np.fft.rfftfreq(len(c), 1 / rq.FS)
    m = (fr > 0.3) & (fr < 15)
    return float(np.std(c)), float(np.ptp(c)), float(fr[m][np.argmax(sp[m])])


rows = []
for name, rec in g.factory():
    r = bytearray(rec)
    if r[15] != 1:
        continue
    r0 = bytearray(r)
    r0[15] = 0
    jobs = [(f"lfo_{name}_on".replace(" ", "_"), g.seal(r), NOTE, 5000, 3000), (f"lfo_{name}_off".replace(" ", "_"), g.seal(r0), NOTE, 5000, 3000)]
    out = [rq.render_one(j) for j in jobs]
    on, off = dev_cents(out[0][2]), dev_cents(out[1][2])
    d = g.decode(rec)
    rows.append((name, g.ENGS[d["eng"]], d["lfo"], on, off))
print("| Sound | Source | LFO (rate, depth, dest, shape) | pitch dev RMS / p-p, LFO on (cents) | LFO off (cents) | modulation peak (Hz) |")
print("|---|---|---|---|---|---|")
for name, e, l, on, off in rows:
    print(f"| {name} | {e} | {l[0]} ({g.lfo_hz(l[0]):.2f} Hz), {l[1]}, {g.lfo_dest_name(l[2])}, {g.T['lfo_shape'][l[3]]} | {on[0]:.1f} / {on[1]:.1f} | {off[0]:.1f} / {off[1]:.1f} | {on[2]:.1f} |")
