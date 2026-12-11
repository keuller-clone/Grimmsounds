#!/usr/bin/env python3
"""Shared helpers for the sound-bank tools: names and ranges parsed from the firmware source (never typed in twice),
the 64-byte sound record, pack7, CRC, and decoders for the display values.

Everything here is read from firmware/src when it can be: the factory table (store.c SND_FACTORY, SND_FNAME), the
engines' max[] and knob names, the name tables of each engine, CUTOFF_HZ, the LFO enums.  Where a table is not
worth parsing (the formulas of voices.c, lfo.c) the formula is written here with its source line named.
"""
import re
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "firmware" / "src"

CATS = ["DRONE", "PAD", "BELL", "ORGAN", "KEYS", "BASS", "TEXTURE", "VOICE", "OTHER"]   # store.c CAT_NAME
ENGS = ["VA", "FM", "SAMPLE", "VOICE", "WHEEL", "PHYS", "PHASE"]                           # voices.c enum order
SOUND_SIZE = 64


def _text(name):
    return (SRC / name).read_text(encoding="utf-8")


def _strs(src, var):
    """the string list of `static const char *const VAR[...] = {"A", "B"}`"""
    m = re.search(r"\b" + re.escape(var) + r"\s*(?:\[[^\]]*\])+\s*=\s*\{(.*?)\};", src, re.S)
    if not m:
        raise KeyError(var)
    return re.findall(r'"([^"]*)"', m.group(1))


def source_tables():
    t = {}
    an, ph, py, wh, fo, lf, sc = (_text(f) for f in ("analog.c", "phase.c", "phys.c", "wheel.c", "formant.c", "lfo.c", "scale.c"))
    t["va_wave"] = _strs(an, "WAVE_NAME")
    t["pd_wave"] = _strs(ph, "N_PD_WAVE")
    t["pd_wave2"] = _strs(ph, "N_PD_WAVE2")
    t["phys_model"] = _strs(py, "N_PHYS_MODEL")
    t["phys_chord"] = _strs(py, "N_PHYS_CHORD")
    t["drw_reg"] = _strs(wh, "N_DRW_REG")
    t["drw_perc"] = _strs(wh, "N_DRW_PERC")
    t["vt_name"] = _strs(fo, "VT_NAME")
    t["lfo_shape"] = _strs(lf, "LFO_SHAPE_NAME")
    dn = re.search(r"LFO_DEST_NAME\[NLFODEST\]\s*=\s*\{(.*?)\};", lf, re.S).group(1)
    t["lfo_dest"] = [("" if x.strip() == "0" else x.strip().strip(chr(34))) for x in dn.replace("\n", " ").split(",")]   # 0 entries are KNOB 1..4
    t["ch_short"] = _strs(sc, "CH_SHORT")
    t["vc_name"] = _strs(sc, "VC_NAME")
    t["fm_patch"] = _strs((ROOT / "firmware" / "gen" / "grimm_fm.h").read_text(), "FM_PATCH_NAME")
    gen = (ROOT / "firmware" / "gen" / "analog_tables.h").read_text()
    body = re.search(r"CUTOFF_HZ\[128\]\s*=\s*\{(.*?)\};", gen, re.S).group(1)
    t["cutoff_hz"] = [int(x) for x in re.findall(r"\d+", body)]
    assert len(t["cutoff_hz"]) == 128
    # engine ranges: max[] of each engine_t, in the order of voices.c ENGINES
    mx = {}
    for f in ("analog.c", "fm.c", "sampler.c", "formant.c", "wheel.c", "phys.c", "phase.c"):
        s = _text(f)
        m = re.search(r'static const engine_t \w+ = \{"(\w+)", \{([^}]*)\}, \{([^}]*)\}', s)
        mx[m.group(1)] = (re.findall(r'"([^"]*)"', m.group(2)), m.group(3).strip())
    t["engine_raw"] = mx
    nwave = len(t["va_wave"])
    fm_np = len(t["fm_patch"])
    smp_slots = int(re.search(r"#define SMP_SLOTS (\d+)", _text("samples.c") + _text("voices.c") + _text("sampler.c") + _text("grimm.c")).group(1))
    pm_count = len(t["phys_model"])
    subs = {"NWAVE - 1": nwave - 1, "FM_NPATCH - 1": fm_np - 1, "SMP_SLOTS - 1": smp_slots - 1, "PM_COUNT - 1": pm_count - 1}
    maxes = {}
    for k, (names, raw) in mx.items():
        vals = []
        for x in [y.strip() for y in raw.split(",")]:
            vals.append(subs[x] if x in subs else int(x))
        maxes[k] = vals
    t["max"] = {e: maxes[e] for e in ENGS}
    t["knob_names"] = {e: mx[e][0] for e in ENGS}
    return t


T = source_tables()


# ---- decoders (voices.c env_coef, lfo.c lfo_hz_q16, fm.c fm_text, phys.c phys_text, ...)
def atk_ms(v): return 1.0 * 2 ** (v * 20 / 192)
def dec_ms(v): return 10.0 * 2 ** (v * 15 / 192)
def rel_ms(v): return 10.0 * 2 ** (v * 16.5 / 192)
def glide_ms(v): return 10.0 * 2 ** (v * 12 / 192) if v else 0.0   # store.c / editor_core.js glideText; voices.c gl_k
def sus_pct(v): return v * 100 / 127
def lfo_hz(rate): return 2 ** (rate * 1965 / 127 / 192) / 60.0   # lfo.c lfo_hz_q16: pow2_q16(rate * 1965 / 127), 1/60 Hz units


def pc(v): return (v * 100 + 63) // 127


def knob_text(eng, p):
    """the four knobs as the screen's text functions show them (analog.c va_text, fm.c fm_text, phys.c phys_text, ...)"""
    e = ENGS[eng]
    out = []
    for k in range(4):
        v = p[k]
        if e == "VA":
            s = [T["va_wave"][min(v, len(T["va_wave"]) - 1)], f"{v}" + ("" if p[0] == 2 else " ct"), f"{T['cutoff_hz'][min(v, 127)]} Hz", f"{v}"][k]
        elif e == "FM":
            s = T["fm_patch"][min(v, len(T["fm_patch"]) - 1)] if k == 0 else (f"{v}" if k == 3 else ("-" if v < 64 else "+") + str(abs(v - 64)))
        elif e == "SAMPLE":
            s = [f"SLOT {v + 1}", f"{pc(v)}%", f"{pc(v)}%", "ON" if v else "OFF"][k]
        elif e == "VOICE":
            if k == 0:
                x = v * 4 * 256 // 127
                vow = "AEIOU"
                s = vow[x >> 8] if ((x & 255) < 64 or x >> 8 >= 4) else (vow[(x >> 8) + 1] if (x & 255) >= 192 else vow[x >> 8] + "-" + vow[(x >> 8) + 1])
            elif k == 1:
                s = "0" if v == 12 else (("-" if v < 12 else "+") + str(abs(v - 12)))
            else:
                s = f"{pc(v)}%"
        elif e == "WHEEL":
            s = [T["drw_reg"][min(v, 15)], T["drw_perc"][min(v, 6)], f"{pc(v)}%", f"{pc(v)}%"][k]
        elif e == "PHYS":
            md = min(p[0], 3)
            if k == 0: s = T["phys_model"][md]
            elif k == 1: s = T["phys_chord"][min(v >> 4, 7)] if md == 3 else (("HARM " if md == 2 else "") + f"{pc(v)}%")
            elif k == 3:
                s = ("BEND " if md == 2 else "BUZZ " if md == 3 else "") + f"{pc(v)}%" if (md in (2, 3) or v) else "STRUCK"
            else: s = f"{pc(v)}%"
        else:   # PHASE
            s = [T["pd_wave"][min(v, 7)], T["pd_wave2"][min(v, 8)], f"{pc(v)}%", f"{v} ct" if v else "OFF"][k]
        out.append(s)
    return out


# ---- the record
def crc32(b): return zlib.crc32(bytes(b)) & 0xFFFFFFFF


def pack7(b):
    out = bytearray()
    for i in range(0, len(b), 7):
        g = b[i:i + 7]
        out.append(sum(((x >> 7) & 1) << j for j, x in enumerate(g)))
        out.extend(x & 0x7F for x in g)
    return bytes(out)


def unpack7(b):
    out = bytearray()
    i = 0
    while i < len(b):
        top = b[i]
        g = b[i + 1:i + 8]
        out.extend((x | (((top >> j) & 1) << 7)) for j, x in enumerate(g))
        i += 1 + len(g)
    return bytes(out)


def u35(v): return bytes((v >> (7 * k)) & 0x7F for k in range(5))


def seal(r):
    """set bytes 60..63 to the CRC-32 (LE) of bytes 0..59"""
    r = bytearray(r)
    r[60:64] = crc32(r[:60]).to_bytes(4, "little")
    return bytes(r)


def record_ok(r):
    """editor_core.js recordOk()"""
    return len(r) == 64 and r[0] == 0x54 and r[1] < 9 and r[3] < 7 and int.from_bytes(r[60:64], "little") == crc32(r[:60])


def decode(r):
    """a record -> dict (editor_core.js parseSound(), plus decoded text)"""
    return dict(cat=r[1], num=r[2], eng=r[3], k=list(r[4:8]), env=list(r[8:12]), latch=r[12] & 1, glide=r[12] >> 1,
                chord_on=r[13] >> 7, voicing=(r[13] >> 4) & 7, chord=r[13] & 15, lfo=list(r[14:18]),
                name=bytes(c for c in r[50:60] if 32 <= c < 127).decode().strip())


def lfo_dest_name(d):
    n = T["lfo_dest"][d] if d < len(T["lfo_dest"]) else ""
    return n or f"KNOB {d - 2}"


# ---- the factory table (store.c)
def factory():
    src = _text("store.c")
    i = src.index("static const uint8_t SND_FACTORY")
    j = src.index("static const char *const SND_FNAME")
    body = src[i:j]
    names = _strs(src, "SND_FNAME")
    cats = {"CAT_" + c: n for n, c in enumerate(CATS)}
    engs = {"ENG_" + e: n for n, e in enumerate(ENGS)}
    vts = {"VT_SOLO": 0, "VT_GREG": 1, "VT_NUNS": 2, "VT_CATH": 3}
    out = []
    for m in re.finditer(r"^\s*(FSNDV?)\(([^;]*?)\),\s*/\*", body, re.M):
        macro, args = m.group(1), [a.strip() for a in m.group(2).split(",")]
        c = cats[args[0]]; n = int(args[1])
        if macro == "FSND":
            e = engs[args[2]]; rest = [int(x, 0) for x in args[3:]]; ty = 0
        else:
            e = 3; ty = vts[args[2]]; rest = [int(x, 0) for x in args[3:]]
        k, env, la, ch, lr, ld, lt, ls = rest[0:4], rest[4:8], rest[8], rest[9], rest[10], rest[11], rest[12], rest[13]
        r = bytearray(64)
        r[0], r[1], r[2], r[3] = 0x54, c, n, e
        r[4:8], r[8:12], r[12], r[13] = bytes(k), bytes(env), la, ch
        r[14:18] = bytes([lr, ld, lt, ls])
        if macro == "FSNDV":
            r[18] = ty
        out.append(bytes(r))
    assert len(out) == len(names), (len(out), len(names))
    return [(nm, seal(r)) for nm, r in zip(names, out)]


def name_bytes(name):
    nm = name.upper().encode("ascii")
    assert len(nm) <= 10, name
    return nm.ljust(10, b"\0")
