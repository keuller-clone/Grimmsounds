#!/usr/bin/env python3
"""Put the bank's sounds into the EMPTY user slots of a GR!MM backup file and write a new backup.  No FM-1 needed.

  python3 tools/merge_bank.py MY_BACKUP.json [-o OUT.json] [--bank bank] [--renumber]

MY_BACKUP.json: a backup made with the editor page (BACKUP) or tools/fm1_editor_test.py --backup.  The new file is
the same backup with each new sound in the lowest empty slot still free (the bank's order), nothing else changed:
settings, slots A-D, sounds already there, samples and any other key are byte for byte as they were.  Restore it on the
editor page (RESTORE) or with tools/fm1_editor_test.py --restore.

A sound already in the backup (the same 64 bytes) is not added twice: running it again adds nothing.  If there are fewer
empty slots than new sounds it stops, says how many it needs and writes nothing.
--renumber: the category number in the record (the "BASS 03" the screen shows when a sound has no name) continues after the
user sounds already in that category; without it the bank's own numbers (1, 2, ...) stay.  Names are always shown first.
"""
import argparse
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bank_io as bio  # noqa: E402


def check_backup(b):
    """editor_core.js checkBackup(): every object has its size and CRC.  The size of an object is that of the backup's own object of
    the same kind (settings, a slot, a sound: 64); -> list of problems"""
    bad = []
    if b.get("format") != "grimm-backup" or b.get("version") != 1:
        return ["not a GR!MM backup file"]
    ids = [o["id"] for o in b["objects"]]
    if len(set(ids)) != len(ids):
        bad.append("an object appears twice")
    for o in b["objects"]:
        d = base64.b64decode(o["data"])
        if bio.crc32(d) != o["crc"]:
            bad.append(f"object {o['id']}: crc")
        if o["id"] in range(bio.SND_ID0, bio.SND_ID0 + bio.SND_N) and len(d) != 64:
            bad.append(f"object {o['id']}: {len(d)} bytes, not 64")
        if o["id"] in range(bio.SND_ID0, bio.SND_ID0 + bio.SND_N) and d != bio.EMPTY and not bio.record_ok(d):
            bad.append(f"object {o['id']}: not a sound")
    return bad


def merge(b, bank, renumber=False):
    """-> (new backup, [(slot, name)], [names already there]); SystemExit with a report if there are too few empty slots"""
    by_id = {o["id"]: o for o in b["objects"]}
    slots = {}
    for k in range(bio.SND_N):
        o = by_id.get(bio.SND_ID0 + k)
        if o is None:
            sys.exit(f"the backup has no object {bio.SND_ID0 + k} (sound {k + 1}): not a complete backup, nothing written")
        slots[k + 1] = base64.b64decode(o["data"])
    have = {d for d in slots.values() if d != bio.EMPTY}
    todo = [(n, r) for n, r in bank if r not in have]
    already = [n for n, r in bank if r in have]
    empty = [k for k, d in slots.items() if d == bio.EMPTY]
    if len(empty) < len(todo):
        lines = [f"NOT ENOUGH EMPTY SLOTS: {len(todo)} new sounds, {len(empty)} empty user slots ({len(slots) - len(empty)} of {bio.SND_N} used).",
                 f"Free {len(todo) - len(empty)} more slot(s) on the FM-1 (SOUNDS page: empty a user sound) or in the backup, back it up again, and run this again.",
                 "Nothing was written. Slots in use:"]
        used = sorted((k, bio.name_of(d) or "(no name)", bio.CATS[d[1]]) for k, d in slots.items() if d != bio.EMPTY)
        lines += [f"  {k:2d}  {n}  [{c}]" for k, n, c in used]
        sys.exit("\n".join(lines))
    top = {}                                             # the highest number per category among the user sounds there
    for d in slots.values():
        if d != bio.EMPTY and bio.record_ok(d):
            top[d[1]] = max(top.get(d[1], 0), d[2])
    placed = []
    for (n, r), k in zip(todo, empty):
        r = bytearray(r)
        if renumber:
            top[r[1]] = top.get(r[1], 0) + 1
            if top[r[1]] > 99:
                sys.exit(f"{n}: category {bio.CATS[r[1]]} has no number left (99): nothing written")
            r[2] = top[r[1]]
            r[60:64] = bio.crc32(r[:60]).to_bytes(4, "little")
        r = bytes(r)
        assert bio.record_ok(r)
        slots[k] = r
        placed.append((k, n))
    new = json.loads(json.dumps(b))                      # a copy; every key kept, in its order
    for o in new["objects"]:
        k = o["id"] - bio.SND_ID0 + 1
        if 1 <= k <= bio.SND_N and any(k == p[0] for p in placed):
            o["len"] = 64
            o["crc"] = bio.crc32(slots[k])
            o["data"] = base64.b64encode(slots[k]).decode()
    return new, placed, already


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("backup")
    ap.add_argument("-o", "--out")
    ap.add_argument("--bank", default=str(Path(__file__).resolve().parent.parent / "bank"))
    ap.add_argument("--renumber", action="store_true")
    a = ap.parse_args(argv)
    b = json.loads(Path(a.backup).read_text())
    bad = check_backup(b)
    if bad:
        sys.exit(f"{a.backup} fails the editor's own check, nothing written:\n  " + "\n  ".join(bad))
    new, placed, already = merge(b, bio.load_bank(a.bank), a.renumber)
    bad = check_backup(new)
    if bad:                                              # (cannot happen; the output must pass the same check)
        sys.exit("internal error, the result fails the check:\n  " + "\n  ".join(bad))
    out = Path(a.out) if a.out else Path(a.backup).with_name(Path(a.backup).stem + "_bank.json")
    if out.resolve() == Path(a.backup).resolve():
        sys.exit("the output would overwrite the input: give another -o")
    out.write_text(json.dumps(new, indent=1))
    print(f"{out}: {len(placed)} sounds added, {len(already)} already there" + (f" ({', '.join(already)})" if already else ""))
    for k, n in placed:
        print(f"  slot {k:2d}  {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
