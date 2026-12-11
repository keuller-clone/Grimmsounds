#!/usr/bin/env python3
"""The record generator: tools/bank_spec.yaml -> bank/*.grimmsound (+ bank/manifest.json), one 64-byte record per sound.

  python3 -I tools/build_bank.py [spec.yaml] [--out bank] [--node]     (--node: also run tools/validate_bank.mjs)

Names (WAVE, PATCH, MODEL, DRAWBARS, ...) and ranges are the firmware's own, parsed from firmware/src by grimm_lib.py; a value out
of its engine's max[] stops the build.  The file format is exportSound()'s in web/editor.js:
    {"format": "grimm-sound", "version": 1, "name": <text>, "rec": [64 byte values]}   named <NAME with [^A-Z0-9]+ -> _>.grimmsound
(exportSound's text is soundTitle(): the record's name, so a user sound's file is its name.)

Layout (docs/EDITOR_PROTOCOL.md "A sound", checked against web/editor_core.js buildRecord and firmware/src/store.c snd_pack):
 0 0x54 | 1 category | 2 number | 3 source | 4-7 knobs | 8-11 ENV | 12 LATCH | GLIDE << 1 | 13 chord byte | 14-17 LFO |
 18-49 FM patch (byte 18 = 0x80 | ALGO 0..31, 19 FEEDBACK, then 6 x [RATIO FINE LEVEL ATTACK DECAY], OP1 first) / VOICE TYPE (18) /
 PHASE (18 RING | NOISE << 1, 19 LINE 2 WAVE, 20 its DCW, 21 DCW ENV, 22 its DECAY, 23 PITCH ENV, 24 its DECAY) | 50-59 name | 60-63 CRC-32.
FM "alg" in the spec is the number the FM-1's screen shows (1..32); the record stores it minus 1 (editor.js: String(v + 1)).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grimm_lib as g

T = g.T


def idx(table, v, what):
    if isinstance(v, int):
        return v
    s = str(v).upper()
    for i, x in enumerate(table):
        if x.upper() == s:
            return i
    raise ValueError(f"{what}: {v!r} is not one of {table}")


def knob_values(s):
    e = g.ENGS.index(s["src"])
    k = list(s["k"])
    assert len(k) == 4, f"{s['name']}: four knobs"
    en = g.ENGS[e]
    if en == "VA":
        k[0] = idx(T["va_wave"], k[0], "VA WAVE")
    elif en == "FM":
        k[0] = idx(T["fm_patch"], k[0], "FM PATCH")
    elif en == "SAMPLE":
        k[0] = int(k[0]) - 1                      # the spec says SLOT 1..4, the screen's number
    elif en == "WHEEL":
        k[0] = idx(T["drw_reg"], k[0], "DRAWBARS")
        k[1] = idx(T["drw_perc"], k[1], "PERC")
    elif en == "PHYS":
        k[0] = idx(T["phys_model"], k[0], "MODEL")
        if k[0] == 3 and isinstance(k[1], str):    # SYMPATH: STRUCTURE >> 4 is the CHORD (phys.c phys_text)
            k[1] = idx(T["phys_chord"], k[1], "SYMPATH CHORD") * 16 + 8
    elif en == "PHASE":
        k[0] = idx(T["pd_wave"], k[0], "PHASE WAVE")
        k[1] = idx(T["pd_wave2"], k[1] if k[1] != "SAME" else "-", "PHASE WAVE2")
    for i, v in enumerate(k):
        if not isinstance(v, int) or not 0 <= v <= T["max"][en][i]:
            raise ValueError(f"{s['name']}: {en} knob {i + 1} = {v!r} outside 0..{T['max'][en][i]}")
    return k


def lfo_values(l):
    rate, depth, dest, shape = l
    if isinstance(dest, str):
        m = re.fullmatch(r"KNOB\s*([1-4])", dest.upper())
        dest = int(m.group(1)) + 2 if m else idx([x or "-" for x in T["lfo_dest"]], dest, "LFO DEST")
    shape = idx(T["lfo_shape"], shape, "LFO SHAPE")
    assert 0 <= rate <= 127 and 0 <= depth <= 100 and 0 <= dest <= 9 and 0 <= shape <= 6, l
    return [rate, depth, dest, shape]


def build(s, num):
    r = bytearray(64)
    e = g.ENGS.index(s["src"])
    r[0], r[1], r[2], r[3] = 0x54, g.CATS.index(s["cat"]), num, e
    r[4:8] = bytes(knob_values(s))
    env = s["env"]
    assert len(env) == 4 and all(0 <= v <= 127 for v in env), s["name"]
    r[8:12] = bytes(env)
    glide = int(s.get("glide", 0))
    assert 0 <= glide <= 127
    r[12] = (1 if s.get("latch") else 0) | glide << 1
    ch = s.get("chord", {})
    assert set(ch) <= {"enable", "type", "voicing"}, (s["name"], "chord keys", list(ch))   # YAML 1.1 reads a bare `on:` as True
    r[13] = (0x80 if ch.get("enable") else 0) | idx(T["vc_name"], ch.get("voicing", "CLOSE"), "VOICING") << 4 | idx(T["ch_short"], ch.get("type", "SCALE"), "CHORD")
    r[14:18] = bytes(lfo_values(s.get("lfo", [40, 0, "PITCH", "SINE"])))
    if s["src"] == "FM":
        fm = s["fm"]
        assert 1 <= fm["alg"] <= 32 and 0 <= fm["fb"] <= 7 and len(fm["ops"]) == 6, s["name"]
        r[18] = 0x80 | (fm["alg"] - 1)
        r[19] = fm["fb"]
        for i, op in enumerate(fm["ops"]):
            assert len(op) == 5 and 0 <= op[0] <= 31 and all(0 <= x <= 99 for x in op[1:]), (s["name"], i, op)
            r[20 + i * 5:25 + i * 5] = bytes(op)
    elif s["src"] == "VOICE":
        r[18] = idx(T["vt_name"], s.get("voice_type", "SOLO"), "VOICE TYPE")
    elif s["src"] == "PHASE":
        p = s.get("phase", {})
        r[18] = (1 if p.get("ring") else 0) | (2 if p.get("noise") else 0)
        r[19] = idx(T["pd_wave2"], p.get("wave2", "-") if p.get("wave2", "-") != "SAME" else "-", "LINE 2 WAVE")
        r[20] = p.get("dcw2", 0)
        r[21] = p.get("dcw_env", 0)
        r[22] = p.get("dcw_env_decay", 0)
        r[23] = p.get("pitch_env", 0) & 255
        r[24] = p.get("pitch_env_decay", 0)
        assert 0 <= r[20] <= 127 and 0 <= r[21] <= 127 and 0 <= r[22] <= 127 and -64 <= p.get("pitch_env", 0) <= 63 and 0 <= r[24] <= 127, s["name"]
    nm = s["name"].upper()
    assert re.fullmatch(r"[A-Z0-9 ]{1,10}", nm), f"name {nm!r}"
    r[50:60] = nm.encode().ljust(10, b"\0")
    return g.seal(r)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else g.ROOT / "bank"
    if "--out" in sys.argv:
        args = [a for a in args if a != str(out)]
    spec = Path(args[0]) if args else g.ROOT / "tools" / "bank_spec.yaml"
    sounds = yaml.safe_load(spec.read_text())["sounds"]
    factory_names = {n for n, _ in g.factory()}
    seen, counts, recs = set(), {}, []
    for s in sounds:
        nm = s["name"].upper()
        assert nm not in factory_names and nm not in seen, f"duplicate name {nm}"
        seen.add(nm)
        c = s["cat"]
        counts[c] = counts.get(c, 0) + 1
        rec = build(s, counts[c])
        assert g.record_ok(rec)
        recs.append((s, rec))
    out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("*.grimmsound"):
        f.unlink()
    man = []
    for i, (s, rec) in enumerate(recs):
        nm = s["name"].upper()
        fn = re.sub(r"[^A-Z0-9]+", "_", nm) + ".grimmsound"
        (out / fn).write_text(json.dumps({"format": "grimm-sound", "version": 1, "name": nm, "rec": list(rec)}))
        man.append({"order": i + 1, "name": nm, "file": fn, "category": s["cat"], "number": rec[2], "source": s["src"],
                    "gap": s.get("gap", ""), "role": s.get("role", ""), "fx": s.get("fx", ""), "notes": s.get("notes", ""), "rec_hex": rec.hex()})
    (out / "manifest.json").write_text(json.dumps({"format": "grimm-bank-manifest", "version": 1, "sounds": man}, indent=1))
    print(f"{len(recs)} sounds -> {out}")
    if "--node" in sys.argv:
        subprocess.run(["node", str(g.ROOT / "tools" / "validate_bank.mjs"), str(out)], check=True)


if __name__ == "__main__":
    main()
