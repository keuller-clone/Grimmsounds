#!/usr/bin/env python3
"""Step 7 on the firmware itself: the merged bank's 26 sounds are PUT (BEGIN, DATA, COMMIT) into empty user slots of the host build
(build/host/grimm, firmware/src/host.c: the script's "sx" lines are editor frames as from USB), every COMMIT's rc must be 0 (the
firmware checks the CRC and the contents), then each slot is GET back and compared with the file.  Nothing here touches a real FM-1.
  python3 tools/host_load_test.py [OUT.txt]"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import bank_io as bio  # noqa: E402
import grimm_lib as g  # noqa: E402

EXE = ROOT / "build/host/grimm"
BANK = bio.load_bank(ROOT / "bank")
PUT, GET, BEGIN, DATA, COMMIT = 22, 21, 0, 1, 2


def sx(t, *b):
    return f"{t} sx " + " ".join(f"{x:02X}" for x in (0x7D, 0x47, 0x52) + tuple(b))


script, t = [], 6000
slot0 = 16                                         # user slots 1..26 (the host boots with every user slot empty)
for i, (name, r) in enumerate(BANK):
    o = slot0 + i
    # (two DATA frames of 32 bytes: host.c reads a script line into 256 characters, a 64 byte DATA frame is 270 and would lose its last byte;
    # the FM-1's USB path has no such limit, tools/load_bank.py sends one DATA of 64)
    script += [sx(t, PUT, BEGIN, o, 1, *g.u35(64), *g.u35(g.crc32(r))), sx(t + 20, PUT, DATA, o, *g.u35(0), *g.pack7(r[:32])),
               sx(t + 40, PUT, DATA, o, *g.u35(32), *g.pack7(r[32:])), sx(t + 60, PUT, COMMIT, o)]
    t += 500
t += 500
for i in range(len(BANK)):
    script.append(sx(t + 40 * i, GET, slot0 + i, *g.u35(0), 64, 0))
t += 40 * len(BANK) + 500
script.append(f"{t} end")
with tempfile.TemporaryDirectory() as td:
    (Path(td) / "s.txt").write_text("\n".join(script) + "\n")
    p = subprocess.run([str(EXE), str(Path(td) / "o"), str(Path(td) / "s.txt")], capture_output=True, text=True)
lines = re.findall(r"sysex out F0 7D 47 52 ((?:[0-9A-F]{2} )+)F7", p.stdout)
rep = [[int(x, 16) for x in l.split()] for l in lines]
puts = [r for r in rep if r[0] == PUT]
gets = [r for r in rep if r[0] == GET]
commits = [r for r in puts if r[1] == COMMIT]
res = [f"PUT replies {len(puts)} (BEGIN, DATA x 2, COMMIT: {4 * len(BANK)} expected), COMMIT rc: {sorted({r[3] for r in commits})}, other PUT rc: {sorted({r[3] for r in puts if r[1] != COMMIT})}"]
bad = 0
for i, (name, r) in enumerate(BANK):
    got = next((x for x in gets if x[1] == slot0 + i and x[2] == 0), None)
    back = bytes(g.unpack7(bytes(got[10:]))) if got else b""
    same = back == r
    bad += not same
    res.append(f"slot {slot0 - 15 + i:2d}  {name:<10s} rc {got[2] if got else '-'}  read back {'identical' if same else 'DIFFERENT'}")
res.append(f"{len(BANK) - bad} of {len(BANK)} sounds committed and read back identical" + ("" if len(commits) == len(BANK) else f"; only {len(commits)} COMMIT replies"))
txt = "\n".join(res)
print(txt)
if len(sys.argv) > 1:
    Path(sys.argv[1]).write_text(txt + "\n")
sys.exit(1 if bad or len(commits) != len(BANK) else 0)
