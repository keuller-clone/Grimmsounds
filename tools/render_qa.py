#!/usr/bin/env python3
"""Render sounds on the host build and measure them (steps 5 of the task).

A sound is injected with the editor's TRACK SET (7D 47 52 17 01 00 <pack7 of the 64-byte record>), as tests/levels_test.py's
sx() does, after the ~6 s boot.  T1 gets its REV send set to 0 (FX object value 29: 28 + 4 * track + 1) so the render is
the track's dry sound.  One host process per (sound, note): boot, SET, note on, hold, note off (a latched sound: the same
note again, which toggles it off), tail.

  python3 -I tools/render_qa.py factory  [--out docs-out/renders]
  python3 -I tools/render_qa.py bank     (renders every sound in bank/*.grimmsound)

The metrics (mono mix of L and R, 44.1 kHz): peak and RMS dBFS, spectral centroid over the hold, DC offset, onset (time to 90 %
of the peak envelope), T-30 (time from the peak to 30 dB under it, inside the hold), release T-40 (from note off), the lowest
strong partial (lowest spectral peak within 20 dB of the strongest, 20 Hz and up), and a pitch track for the vibrato check.
"""
import json
import os
import re
import subprocess
import sys
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grimm_lib as g

EXE = g.ROOT / "build" / "host" / "grimm"
SCRATCH = Path(os.environ.get("RENDER_SCRATCH", "/tmp/claude-0/s/146650194531/scratchpad/render"))
FS = 44100
NOTES = {"sub": 24, "low": 36, "mid": 60, "high": 84}   # MIDI note numbers: C1 (32.7 Hz), C2, C4, C6; the host plays note n at 440 * 2^((n-69)/12) (checked on the renders)
ONSET = 6500                                     # ms: boot is ~6 s; SET at 6000
HOLD = 5000
TAIL = 11000


def sx(t, *b):
    return f"{t} sx " + " ".join(f"{x:02X}" for x in (0x7D, 0x47, 0x52) + b)


def render_one(args):
    key, rec, note, hold, tail = args[:5]
    opts = args[5] if len(args) > 5 else {}
    rec = bytes(rec)
    d = SCRATCH / key
    d.mkdir(parents=True, exist_ok=True)
    latched = rec[12] & 1
    fx = opts.get("fx", [(29, 0)])                   # (FX object value index, value): 29 = T1's REV send; 30 = T1's GRAIN send
    script = [sx(6000, 0x17, 0x01, 0x00, *g.pack7(rec))] + [sx(6050 + 10 * i, 25, 1, i_, v_) for i, (i_, v_) in enumerate(fx)] + [
              f"{ONSET} midi 0x90 {note} 100",
              f"{ONSET + hold} midi {'0x90' if latched else '0x80'} {note} {100 if latched else 0}",
              f"{ONSET + hold + tail} end"]
    sp = d / "s.txt"
    sp.write_text("\n".join(script) + "\n")
    p = subprocess.run([str(EXE), str(d / "r"), str(sp)], capture_output=True, text=True)
    m = re.search(r"sysex out F0 7D 47 52 17 01 (\d\w) (\d\w) (\d\w) F7", p.stdout)
    rc = int(m.group(3), 16) if m else -1
    w = wave.open(str(d / "r.wav"))
    x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, 2).astype(np.float64) / 32768.0
    for f in d.glob("*.ppm"):
        f.unlink()
    return key, rc, (x if opts.get("stereo") else x.mean(axis=1)), note, hold


def db(v):
    return 20 * np.log10(max(float(v), 1e-9))


def analyse(x, note, hold):
    """x: mono float, whole render from t = 0 (boot included)."""
    o = int(ONSET / 1000 * FS)
    pre = x[o - 9000:o - 1500]   # (the host's audio runs ~4 ms ahead of its script: the window stops 34 ms before the note)
    seg = x[o:]
    nh = int(hold / 1000 * FS)
    hseg = seg[:nh]
    peak = float(np.max(np.abs(seg)))
    win = int(0.02 * FS)
    nwin = len(seg) // win
    env = np.sqrt(np.mean(seg[:nwin * win].reshape(nwin, win) ** 2, axis=1))      # 20 ms RMS
    epk = float(env.max()) if len(env) else 0.0
    ipk = int(np.argmax(env)) if len(env) else 0
    first2 = seg[:int(2.0 * FS)]
    rms2 = float(np.sqrt(np.mean(first2 ** 2)))
    hold_env = env[:int(hold / 20)]
    onset_ms = 20 * int(np.argmax(hold_env >= 0.9 * epk)) if epk > 0 else 0
    # T-30 inside the hold: first time after the peak the envelope is 30 dB under it
    t30 = None
    after = hold_env[ipk:] if ipk < len(hold_env) else np.array([])
    below = np.nonzero(after < epk * 10 ** (-30 / 20))[0]
    if len(below):
        t30 = 20 * int(below[0])
    # release T-40 from note-off, on the envelope that follows
    rel = env[int(hold / 20):]
    ref = float(hold_env[-10:].mean()) if len(hold_env) >= 10 else 0.0
    t40 = None
    if ref > 1e-5:
        b = np.nonzero(rel < ref * 10 ** (-40 / 20))[0]
        if len(b):
            t40 = 20 * int(b[0])
    # spectrum over a 1 s window in the middle of the hold (or the first second when the sound decays fast: the first 1 s)
    s0 = int(0.3 * FS)
    S = hseg[s0:s0 + FS] if len(hseg) >= s0 + FS else hseg[:FS]
    if t30 is not None and t30 < 1500:       # percussive: its first 0.6 s
        S = seg[:int(0.6 * FS)]
    if len(S) < 2048:
        S = seg[:FS]
    N = 1 << int(np.ceil(np.log2(len(S) * 2)))
    sp = np.abs(np.fft.rfft(S * np.hanning(len(S)), N))
    fr = np.fft.rfftfreq(N, 1 / FS)
    cent = float((fr * sp).sum() / sp.sum()) if sp.sum() > 0 else 0.0
    sel = fr >= 20
    spm = sp * sel
    mx = spm.max() if spm.max() > 0 else 1.0
    pk = [i for i in range(2, len(sp) - 2) if sel[i] and sp[i] > sp[i - 1] and sp[i] >= sp[i + 1] and sp[i] >= sp[i - 2] and sp[i] >= sp[i + 2] and sp[i] > mx * 10 ** (-20 / 20)]
    low = float(fr[pk[0]]) if pk else 0.0
    f0 = 440.0 * 2 ** ((note - 69) / 12)
    top = sorted(pk, key=lambda i: -sp[i])[:6]
    partials = [[round(float(fr[i] / f0), 2), round(db(sp[i] / mx), 1)] for i in sorted(top)]   # the strongest peaks: ratio to the note's f0, dB under the strongest
    peakf = float(fr[int(np.argmax(spm))])
    pw = sp ** 2
    tot = pw.sum() if pw.sum() > 0 else 1.0
    low150 = float(pw[fr < 150].sum() / tot)         # share of the spectral power below 150 Hz (bass weight)
    hi4k = float(pw[fr > 4000].sum() / tot)          # .. above 4 kHz (air)
    # RMS drift over the hold (runaway, evolution): 1 s windows after 1 s
    wins = [db(np.sqrt(np.mean(hseg[i:i + FS] ** 2))) for i in range(0, max(len(hseg) - FS + 1, 1), FS // 2)] if len(hseg) >= FS else [db(rms2)]
    sus_db = wins[-1] - max(wins[:3]) if len(wins) > 1 else 0.0
    spread = float(np.std(wins))
    # centroid drift over the hold: a 0.5 .. 1.5 s window against a 3.0 .. 4.0 s one (evolving timbre)
    def cen(a):
        q = hseg[int(a * FS):int((a + 1.0) * FS)]
        if len(q) < 4096: return 0.0
        z = np.abs(np.fft.rfft(q * np.hanning(len(q))))
        f = np.fft.rfftfreq(len(q), 1 / FS)
        return float((f * z).sum() / z.sum()) if z.sum() > 0 else 0.0
    c1, c2 = cen(0.5), cen(3.0)
    drift = round(float(1200 * np.log2(c2 / c1)), 0) if c1 > 0 and c2 > 0 else 0.0
    # flags
    flags = []
    if db(rms2) < -60: flags.append("SILENT")
    if peak >= 0.995: flags.append("CLIP")
    dc = float(np.mean(hseg)) if len(hseg) else 0.0
    if abs(dc) > 0.01: flags.append("DC")
    i0 = int((onset_ms + 500) / 500) + 1                                      # (windows are 1 s long, every 0.5 s: after the attack)
    if len(wins) - i0 > 3:
        slope = float(np.polyfit(np.arange(i0, len(wins)) * 0.5, wins[i0:], 1)[0])   # dB per second once the attack is over
        if slope > 1.5 and wins[-1] - wins[i0] > 4: flags.append("RUNAWAY")
    if db(float(np.abs(pre).max())) > -50: flags.append("PRE-NOISE")
    return dict(peak_db=round(db(peak), 1), rms_db=round(db(rms2), 1), centroid_hz=round(cent), dc=round(dc, 4), onset_ms=onset_ms,
                t30_ms=t30, rel_t40_ms=t40, lowest_hz=round(low, 1), peakf_hz=round(peakf, 1), sus_db=round(sus_db, 1),
                spread_db=round(spread, 1), cent_drift_ct=drift, partials=partials, low150=round(low150, 3), hi4k=round(hi4k, 3), flags=flags)


def save_wav(path, x, hold, fs_out=22050):
    """trim to the sound: from the note, until the envelope is 70 dB under its peak (at most hold + 11 s), mono 16 bit 22.05 kHz"""
    o = int(ONSET / 1000 * FS)
    seg = x[o - int(0.05 * FS):]
    win = 2048
    n = len(seg) // win
    e = np.sqrt(np.mean(seg[:n * win].reshape(n, win) ** 2, axis=1))
    pk = e.max() if n else 0
    last = int(np.nonzero(e > max(pk * 10 ** (-70 / 20), 1e-5))[0].max()) if n and pk > 0 else 0
    seg = seg[:min(len(seg), (last + 2) * win)]
    y = resample_poly(seg, 1, 2)
    y = np.clip(y, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(fs_out)
        w.writeframes((y * 32767).astype("<i2").tobytes())


def run(sounds, outdir, label, jobs=4, hold=HOLD, tail=TAIL):
    """sounds: [(name, record)] -> {name: {note: metrics}}"""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    tasks = []
    for name, rec in sounds:
        for nn, nv in NOTES.items():
            tasks.append((f"{label}_{re.sub('[^A-Z0-9]+', '_', name)}_{nn}", rec, nv, hold, tail))
    res = {}
    with ProcessPoolExecutor(jobs) as ex:
        for key, rc, x, note, hd in ex.map(render_one, tasks):
            m = analyse(x, note, hd)
            m["rc"] = rc
            save_wav(outdir / f"{key}.wav", x, hd)
            res[key] = m
    out = {}
    for name, _ in sounds:
        k = re.sub("[^A-Z0-9]+", "_", name)
        out[name] = {nn: res[f"{label}_{k}_{nn}"] for nn in NOTES}
    return out


def pitch_track(x, note, fs=FS):
    """a coarse f0 track (autocorrelation, 50 ms hops) over the hold: for the vibrato check of the depth-1 LFO sounds"""
    o = int(ONSET / 1000 * fs) + int(0.5 * fs)
    f0 = 440.0 * 2 ** ((note - 69) / 12)
    out = []
    for i in range(o, o + int(3.5 * fs), int(0.05 * fs)):
        s = x[i:i + 8192]
        if len(s) < 8192:
            break
        s = s - s.mean()
        ac = np.correlate(s, s, "full")[len(s) - 1:]
        lo, hi = int(fs / (f0 * 1.06)), int(fs / (f0 / 1.06))
        k = lo + int(np.argmax(ac[lo:hi]))
        # parabolic refine
        if 1 < k < len(ac) - 1:
            a, b, c = ac[k - 1], ac[k], ac[k + 1]
            k = k + 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else k
        out.append(1200 * np.log2((fs / k) / f0))
    return out


if __name__ == "__main__":
    which = sys.argv[1]
    src_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else g.ROOT / "bank"
    outd = Path(sys.argv[3]) if len(sys.argv) > 3 else g.ROOT / "docs-out" / "renders" / which
    if which == "factory":
        sounds = g.factory()
    else:
        sounds = []
        for p in sorted(src_dir.glob("*.grimmsound")):
            j = json.loads(p.read_text())
            sounds.append((j["name"], bytes(j["rec"])))
    r = run(sounds, outd, which)
    mp = Path(sys.argv[4]) if len(sys.argv) > 4 else g.ROOT / "docs-out" / f"metrics_{which}.json"
    mp.write_text(json.dumps(r, indent=1))
    bad = [(n, nn, m["flags"], m["rc"]) for n, d in r.items() for nn, m in d.items() if m["flags"] or m["rc"] != 0]
    print(f"{len(sounds)} sounds rendered; flagged: {len(bad)}")
    for b in bad:
        print("  ", b)
    if "--table" in sys.argv:
        print(f"{'name':14s} {'note':4s}  peak   rms  cent  lowHz pkHz  t30  relT40 on   sus  sprd drift low150 hi4k")
        for n, d in r.items():
            for nn, x in d.items():
                print(f"{n:14s} {nn:4s} {x['peak_db']:5.1f} {x['rms_db']:5.1f} {x['centroid_hz']:5d} {x['lowest_hz']:6.1f} {x['peakf_hz']:6.0f} {str(x['t30_ms']):5s} {str(x['rel_t40_ms']):5s} {x['onset_ms']:5d} {x['sus_db']:5.1f} {x['spread_db']:4.1f} {x['cent_drift_ct']:5.0f} {x['low150']:.2f} {x['hi4k']:.2f}")
