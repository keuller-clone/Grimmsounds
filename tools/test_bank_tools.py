#!/usr/bin/env python3
"""Step 7's checks, no FM-1 and no MIDI: merge_bank.py and load_bank.py against synthetic backups and a fake FM-1 that speaks
INFO / GET / PUT (docs/EDITOR_PROTOCOL.md), with rc 3 injected; then web/editor_core.js checkBackup() / parseSound() (Node) on the
merged backup.   python3 tools/test_bank_tools.py"""
import base64
import copy
import json
import os
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import bank_io as bio  # noqa: E402
import fm1_editor_test as ed  # noqa: E402
import load_bank as lb  # noqa: E402
import merge_bank as mb  # noqa: E402

BANK = bio.load_bank(ROOT / "bank")
ok_n = 0


def check(cond, what):
    global ok_n
    if not cond:
        sys.exit(f"FAIL: {what}")
    ok_n += 1
    print(f"ok   {what}")


def obj(i, d):
    return dict(id=i, len=len(d), crc=zlib.crc32(d) & 0xFFFFFFFF, data=base64.b64encode(d).decode())


def user_sound(cat, num, name, seed=1):
    r = bytearray(64)
    r[0], r[1], r[2], r[3] = 0x54, cat, num, 0
    r[4:8] = bytes([1, seed, 3, 4])
    r[50:50 + len(name)] = name.encode()
    r[60:64] = (zlib.crc32(bytes(r[:60])) & 0xFFFFFFFF).to_bytes(4, "little")
    return bytes(r)


def synthetic(used):                         # used {slot: record}
    objs = [obj(0, bytes([5, 0, 0, 1]) + bytes(166))] + [obj(1 + k, bytes([k + 1]) * 2532) for k in range(4)]
    objs += [obj(16 + k, used.get(k + 1, bio.EMPTY)) for k in range(64)]
    smp = [None, dict(slot=2, name="LEAVE", len=600, crc=zlib.crc32(b"s" * 600) & 0xFFFFFFFF, data=base64.b64encode(b"s" * 600).decode()), None, None]
    return dict(format="grimm-backup", version=1, proto=2, fmt=1, firmware="3.0-dev", date="2026-01-01 00:00:00", objects=objs, samples=smp, work="AAAA")


class FakeLink:
    """an FM-1: INFO, GET, PUT of the 64 user sounds; busy = how many BEGIN / COMMIT answers are rc 3 first"""
    def __init__(self, slots, busy_begin=0, busy_commit=0, corrupt_slot=None):
        self.s = dict(slots)
        self.open = None
        self.bb, self.bc, self.corrupt = busy_begin, busy_commit, corrupt_slot
        self.puts = []

    def req(self, cmd, args, timeout=3.0):
        if cmd == ed.INFO:
            return [2, 1] + list(b"3.0-dev") + [0, 64, 64, 44] + ed.u35(2532) + ed.u35(170) + [4, 1]
        if cmd == ed.GET:
            o = args[0]
            off = ed.rd35(args[1:6])
            c = args[6] | args[7] << 7
            d = self.s[o - 16] if 16 <= o < 80 else bytes(256)
            return [o, 0] + ed.u35(off) + [c & 127, c >> 7] + ed.pack7(d[off:off + c])
        if cmd == ed.PUT:
            op, o = args[0], args[1]
            if op == ed.BEGIN:
                if self.bb:
                    self.bb -= 1
                    return [op, o, 3]
                assert ed.rd35(args[3:8]) == 64
                self.open = dict(o=o, crc=ed.rd35(args[8:13]), data=b"")
                return [op, o, 0]
            if op == ed.DATA:
                assert ed.rd35(args[2:7]) == len(self.open["data"])
                self.open["data"] += ed.unpack7(bytes(args[7:]))
                return [op, o, 0]
            if op == ed.COMMIT:
                if self.bc:
                    self.bc -= 1
                    return [op, o, 3]
                d = self.open["data"]
                if zlib.crc32(d) & 0xFFFFFFFF != self.open["crc"] or not (d == bio.EMPTY or bio.record_ok(d)):
                    return [op, o, 2]
                self.puts.append(o - 16 + 1)
                self.s[o - 16] = bytes(63) + b"\x00" if self.corrupt == o - 16 + 1 else d
                return [op, o, 0]
            if op == ed.ABORT:
                self.open = None
                return [op, o, 0]
        raise AssertionError(cmd)


# 1. merge: empty backup, then a partly used one, in PRESETS order
b0 = synthetic({})
new, placed, already = mb.merge(b0, BANK)
check(len(placed) == 26 and [p[0] for p in placed] == list(range(1, 27)), "empty backup: 26 sounds into slots 1..26 in bank order")
check(not mb.check_backup(new), "merged backup passes the checkBackup rules (sizes, CRCs) in Python")
same = [o for o, n in zip(b0["objects"], new["objects"]) if o["id"] < 16 or o["id"] >= 42]
check(all(o == n for o, n in zip(b0["objects"], new["objects"]) if o["id"] < 16 or o["id"] >= 42), "settings, slots A-D and untouched slots identical")
check(new["samples"] == b0["samples"] and new["work"] == b0["work"] and list(new) == list(b0), "samples, 'work' and key order preserved")
used = {1: user_sound(5, 1, "MY BASS"), 2: user_sound(0, 1, "MY DRONE"), 7: user_sound(6, 1, "MY TEX"), 40: user_sound(8, 3, "ZED")}
b1 = synthetic(used)
new1, placed1, _ = mb.merge(b1, BANK)
slots1 = [p[0] for p in placed1]
check(slots1[:6] == [3, 4, 5, 6, 8, 9] and not (set(slots1) & set(used)), "partly used backup: only empty slots, in order, none of the used")
for k, r in used.items():
    check(base64.b64decode(next(o for o in new1["objects"] if o["id"] == 15 + k)["data"]) == r, f"user slot {k} kept")
# 2. not enough slots: writes nothing, reports
full = synthetic({k: user_sound(k % 9, 1, f"S{k}", k) for k in range(1, 50)})      # 15 empty < 26
try:
    mb.merge(full, BANK)
    check(False, "too few slots stops")
except SystemExit as e:
    check("NOT ENOUGH EMPTY SLOTS: 26 new sounds, 15 empty" in str(e), "too few empty slots: stops with a report (26 needed, 15 free)")
# 3. idempotent, and --renumber
n2, p2, a2 = mb.merge(new, BANK)
check(not p2 and len(a2) == 26, "second run adds nothing")
nr, pr, _ = mb.merge(synthetic({1: user_sound(5, 7, "OLD BASS")}), BANK, renumber=True)
bass = [base64.b64decode(o["data"]) for o in nr["objects"] if o["id"] >= 16 and base64.b64decode(o["data"]) != bio.EMPTY]
check(sorted(r[2] for r in bass if r[1] == 5 and r[50:57] != b"OLD BAS") == [8, 9, 10, 11, 12] and all(bio.record_ok(r) for r in bass), "--renumber: BASS continues after 7, CRCs fixed")
# 4. CLI round trip
with tempfile.TemporaryDirectory() as td:
    p = Path(td) / "b.json"
    p.write_text(json.dumps(b1))
    check(mb.main([str(p), "-o", str(Path(td) / "m.json")]) == 0, "merge_bank.py CLI")
    m = json.loads((Path(td) / "m.json").read_text())
    # 5. Node: the editor's own checkBackup, parseSound, and the order PRESETS shows
    js = f"""import {{ checkBackup, parseSound, backupObjects, unb64 }} from "{ROOT}/web/editor_core.js";
import {{ readFileSync }} from "node:fs";
const b = JSON.parse(readFileSync("{Path(td) / 'm.json'}", "utf8"));
const info = {{ fmt: 1, setSize: 170, slotSize: 2532, sounds: 64, soundSize: 64, sampleSlots: 4 }};
const objs = checkBackup(b, info);
const meta = {{ fmPatches: [0,1,2,3].map(() => ({{ fm: new Uint8Array(32) }})) }};
const cats = ["DRONE","PAD","BELL","ORGAN","KEYS","BASS","TEXTURE","VOICE","OTHER"];
const out = {{ n: objs.length, sounds: [] }};
for (const o of objs) if (o.id >= 16 && o.id < 80 && !o.data.every((x) => x === 255)) {{ const s = parseSound(o.data, meta); out.sounds.push([o.id - 15, cats[s.cat], s.name]); }}
console.log(JSON.stringify(out));"""
    (Path(td) / "t.mjs").write_text(js)
    r = subprocess.run(["node", str(Path(td) / "t.mjs")], capture_output=True, text=True)
    check(r.returncode == 0, "Node checkBackup() accepts the merged backup" + (": " + r.stderr[-300:] if r.returncode else ""))
    res = json.loads(r.stdout)
    check(res["n"] == 69, "69 objects (settings, 4 slots, 64 sounds)")
    names = {s[2]: (s[0], s[1]) for s in res["sounds"]}
    man = json.loads((ROOT / "bank/manifest.json").read_text())["sounds"]
    check(all(s["name"] in names and names[s["name"]][1] == s["category"] for s in man), "all 26 new sounds present with their names, each in its category (parseSound)")
    order = bio.presets_order([(k, base64.b64decode(next(o for o in m["objects"] if o["id"] == 15 + k)["data"])) for k in range(1, 65)
                               if base64.b64decode(next(o for o in m["objects"] if o["id"] == 15 + k)["data"]) != bio.EMPTY])
    bass = order["BASS"]
    check(bass == ["MY BASS", "TIDE SUB", "ROT REED", "RING MAW", "BONE BASS", "PEDAL 16"], "PRESETS order, BASS user sounds in slot order: " + ", ".join(bass))
    check(order["OTHER"] == ["FRAME", "TABLA", "THUD", "CAVE TOM", "SINK", "ZED"], "OTHER: new sounds in slot order, the user's ZED (slot 40) after them")
# 6. loader against the fake FM-1
log = []
fl = FakeLink({k: base64.b64decode(o["data"]) for k, o in enumerate(synthetic(used)["objects"][5:])})
before = dict(fl.s)
lb.run(fl, ed, BANK, dry=True, yes=True, log=log.append)
check(not fl.puts and fl.s == before, "--dry-run: reads, plans, writes nothing")
fl = FakeLink(before, busy_begin=3, busy_commit=2)
sl = []
lb.run(fl, ed, BANK, dry=False, yes=True, sleep=lambda s: sl.append(s), log=log.append)
check(len(fl.puts) == 26 and len(sl) == 5, "rc 3 at BEGIN (x3) and COMMIT (x2): waited, tried again, all 26 written")
check(all(fl.s[k - 1] == r for k, r in used.items()), "occupied slots unchanged")
check(not (set(fl.puts) & set(used)), "no write into an occupied slot")
check(sorted(bio.name_of(fl.s[k - 1]) for k in fl.puts) == sorted(n for n, _ in BANK), "every bank sound read back in its slot")
fl2 = FakeLink({k: bio.EMPTY for k in range(64)}, busy_begin=10**6)
try:
    lb.put_sound(fl2, ed, 16, BANK[0][1], 1, "slot 1", wait=0.0, sleep=lambda s: None, log=log.append)
    check(False, "gives up")
except SystemExit as e:
    check("not silent" in str(e) and fl2.open is None, "rc 3 for longer than --wait: gives up, aborted")
try:
    lb.run(FakeLink({k: bio.EMPTY for k in range(64)}, corrupt_slot=1), ed, BANK, False, True, log=log.append)
    check(False, "read-back mismatch caught")
except SystemExit as e:
    check("read back differs" in str(e), "read-back mismatch stops the load")
try:
    lb.run(FakeLink({k: user_sound(k % 9, 1, f"S{k}", k) for k in range(60)} | {k: bio.EMPTY for k in range(60, 64)}), ed, BANK, False, True, log=log.append)
    check(False, "full device stops")
except SystemExit as e:
    check("NOT ENOUGH EMPTY SLOTS" in str(e), "FM-1 with 4 empty slots: stops before writing")
print(f"\n{ok_n} checks passed")
