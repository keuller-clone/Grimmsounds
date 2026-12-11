#!/usr/bin/env python3
"""Load the bank's sounds into the EMPTY user slots of an FM-1 running GR!MM, over USB-MIDI (docs/EDITOR_PROTOCOL.md).

  python3 tools/load_bank.py --dry-run                 read the FM-1, show what would go where, write nothing
  python3 tools/load_bank.py                           the same, then ask (type YES) and write
  python3 tools/load_bank.py --yes                     write without asking
  python3 tools/load_bank.py --from-backup FILE        no FM-1: plan against a backup file (always a dry run)
  options: --bank DIR (default bank/), --wait SECONDS (how long to wait for the FM-1 to be silent, default 120)

What it does: INFO; GET all 64 user sounds; a bank sound already there (the same 64 bytes) is left; each other one goes into the
lowest empty slot (BEGIN, DATA, COMMIT), never into a slot that holds a sound; if there are too few empty slots it says so and
writes nothing.  The FM-1 only writes while it is stopped and silent (rc 3): the tool waits and tries again (stop the sequencer,
release or unlatch every note, let DELAY and SPACE tails end).  After each write the slot is read back and compared; at the end
all 64 slots are read again: the new ones must be as written, every other one as it was.  Settings, slots A-D and the sample
slots are never touched.  It does not change the FM-1's playing project; the sounds are on SOUNDS and PRESETS.
Needs mido and python-rtmidi like tools/fm1_editor_test.py (only for a real FM-1; --from-backup needs neither).
"""
import argparse
import base64
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bank_io as bio  # noqa: E402

BEGIN, DATA, COMMIT, ABORT = 0, 1, 2, 3
PUT = 22
RC3 = "stop the sequencer, release every note and let DELAY and SPACE tails end"


def plan(slots, bank):
    """slots {1..64: 64 bytes} -> (placements [(slot, name, record)], already [names]); SystemExit if too few empty slots"""
    have = {d for d in slots.values() if d != bio.EMPTY}
    todo = [(n, r) for n, r in bank if r not in have]
    already = [n for n, r in bank if r in have]
    empty = [k for k, d in sorted(slots.items()) if d == bio.EMPTY]
    if len(empty) < len(todo):
        used = sorted((k, bio.name_of(d) or "(no name)", bio.CATS[d[1]] if d[1] < 9 else "?") for k, d in slots.items() if d != bio.EMPTY)
        sys.exit(f"NOT ENOUGH EMPTY SLOTS: {len(todo)} new sounds, {len(empty)} empty user slots. Free {len(todo) - len(empty)} more "
                 f"(SOUNDS page) and run again. Nothing was written. In use:\n" + "\n".join(f"  {k:2d}  {n}  [{c}]" for k, n, c in used))
    return [(k, n, r) for (n, r), k in zip(todo, empty)], already


def put_sound(link, ed, obj, data, fmt, what, wait=120.0, sleep=time.sleep, log=print):
    """BEGIN, DATA, COMMIT.  rc 3 (the FM-1 plays or still sounds) at BEGIN: wait and begin again; at COMMIT the PUT stays open: wait
    and commit again.  Any other rc: ABORT and stop."""
    t0 = time.time()
    told = False

    def step(args, timeout=3.0, retry3=False):
        nonlocal told
        while True:
            r = link.req(PUT, args, timeout)
            rc = r[2]
            if rc == 3 and retry3:
                if time.time() - t0 > wait:
                    link.req(PUT, [ABORT, obj])
                    sys.exit(f"{what}: still not silent after {wait:.0f} s: {RC3}")
                if not told:
                    log(f"  {what}: the FM-1 says rc 3, waiting ({RC3})")
                    told = True
                sleep(2.0)
                continue
            if rc:
                link.req(PUT, [ABORT, obj])
                sys.exit(f"{what}: {ed.RC.get(rc, f'rc {rc}')}")
            return
    step([BEGIN, obj, fmt] + ed.u35(len(data)) + ed.u35(bio.crc32(data)), retry3=True)
    for off in range(0, len(data), 256):
        step([DATA, obj] + ed.u35(off) + ed.pack7(data[off:off + 256]))
    step([COMMIT, obj], 10.0, retry3=True)


def read_slots(link, ed, inf, log=print):
    out = {}
    for k in range(inf["sounds"]):
        log(f"\r  reading sound {k + 1:2d}/{inf['sounds']}", end="", flush=True) if log is print else None
        out[k + 1] = ed.get(link, ed.O_SND + k, inf["sound_size"])
    if log is print:
        print()
    return out


def run(link, ed, bank, dry, yes, wait=120.0, sleep=time.sleep, ask=input, log=print):
    inf = ed.info(link)
    log(f"FM-1: GR!MM {inf['firmware']}, protocol {inf['proto']}, {inf['sounds']} user sounds of {inf['sound_size']} bytes")
    if inf["sounds"] != bio.SND_N or inf["sound_size"] != 64:
        sys.exit(f"unexpected INFO ({inf['sounds']} sounds of {inf['sound_size']} bytes): this tool knows 64 of 64")
    before = read_slots(link, ed, inf, log)
    placements, already = plan(before, bank)
    log(f"{sum(1 for d in before.values() if d != bio.EMPTY)} user slots in use, {sum(1 for d in before.values() if d == bio.EMPTY)} empty; "
        f"{len(placements)} to write, {len(already)} already there")
    for k, n, r in placements:
        log(f"  slot {k:2d}  {n:<10s}  {bio.CATS[r[1]]} {r[2]}")
    if dry or not placements:
        log("dry run: nothing written" if dry else "nothing to do")
        return 0
    if not yes and ask("Write these to the FM-1? Type YES: ").strip() != "YES":
        sys.exit("not confirmed, nothing written")
    for k, n, r in placements:
        obj = ed.O_SND + k - 1
        log(f"  writing slot {k:2d} {n}")
        put_sound(link, ed, obj, r, inf["fmt"], f"slot {k} {n}", wait, sleep, log)
        back = ed.get(link, obj, 64)
        if back != r:
            sys.exit(f"slot {k} {n}: read back differs from what was written (stopped; the other slots are untouched)")
    after = read_slots(link, ed, inf, log)
    want = dict(before)
    want.update({k: r for k, n, r in placements})
    wrong = [k for k in want if after[k] != want[k]]
    if wrong:
        sys.exit(f"final check FAILED, slots {wrong}: not as expected")
    log(f"done: {len(placements)} sounds written and read back; the other {64 - len(placements)} slots read again, unchanged")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bank", default=str(Path(__file__).resolve().parent.parent / "bank"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--wait", type=float, default=120.0)
    ap.add_argument("--from-backup", metavar="FILE")
    a = ap.parse_args(argv)
    bank = bio.load_bank(a.bank)
    if a.from_backup:
        b = json.loads(Path(a.from_backup).read_text())
        objs = {o["id"]: base64.b64decode(o["data"]) for o in b["objects"]}
        slots = {k + 1: objs[bio.SND_ID0 + k] for k in range(bio.SND_N)}
        placements, already = plan(slots, bank)
        print(f"{sum(1 for d in slots.values() if d != bio.EMPTY)} slots in use; {len(placements)} to write, {len(already)} already there")
        for k, n, r in placements:
            print(f"  slot {k:2d}  {n:<10s}  {bio.CATS[r[1]]} {r[2]}")
        print("(from a backup file: nothing is written)")
        return 0
    import fm1_editor_test as ed
    from fm1_sample_upload import Link
    return run(Link(), ed, bank, a.dry_run, a.yes, a.wait)


if __name__ == "__main__":
    sys.exit(main())
