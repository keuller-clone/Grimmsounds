"""Shared by merge_bank.py and load_bank.py (Python 3 standard library only): read the bank's .grimmsound files and check a record
the way web/editor_core.js recordOk() does.  The order is bank/manifest.json's, else the file names'."""
import json
import sys
import zlib
from pathlib import Path

CATS = ["DRONE", "PAD", "BELL", "ORGAN", "KEYS", "BASS", "TEXTURE", "VOICE", "OTHER"]   # firmware/src/store.c CAT_NAME
EMPTY = bytes([0xFF]) * 64                                                               # an empty slot (EDITOR_PROTOCOL.md)
SND_ID0, SND_N = 16, 64                                                                  # backup objects 16..79 = user sounds 1..64


def crc32(b):
    return zlib.crc32(bytes(b)) & 0xFFFFFFFF


def record_ok(r):                                        # editor_core.js recordOk(), plus the length
    return len(r) == 64 and r[0] == 0x54 and r[1] < 9 and r[3] < 7 and int.from_bytes(r[60:64], "little") == crc32(r[:60])


def name_of(r):
    return bytes(c for c in r[50:60] if 32 <= c < 127).decode("ascii").strip()


def read_sound_file(path):
    j = json.loads(Path(path).read_text())
    if j.get("format") != "grimm-sound" or j.get("version") != 1 or not isinstance(j.get("rec"), list):
        raise ValueError(f"{path}: not a grimm-sound file")
    r = bytes(j["rec"])
    if not record_ok(r):
        raise ValueError(f"{path}: the record fails recordOk()")
    if name_of(r) != j.get("name"):
        raise ValueError(f"{path}: the name in the file ({j.get('name')}) is not the record's ({name_of(r)})")
    return r


def load_bank(bank_dir):
    """-> [(name, record)] in install order"""
    d = Path(bank_dir)
    man = d / "manifest.json"
    if man.exists():
        files = [s["file"] for s in sorted(json.loads(man.read_text())["sounds"], key=lambda s: s["order"])]
    else:
        files = sorted(p.name for p in d.glob("*.grimmsound"))
    if not files:
        sys.exit(f"{d}: no .grimmsound files")
    out = []
    for f in files:
        r = read_sound_file(d / f)
        out.append((name_of(r), r))
    names = [n for n, _ in out]
    if len(set(names)) != len(names):
        sys.exit("duplicate names in the bank")
    return out


def presets_order(sounds):
    """store.c cat_item: per category the factory sounds first, then the user sounds in slot order.  sounds: [(slot 1..64, record)]
    (empty slots left out) -> {category name: [user sound names in PRESETS order]}"""
    out = {c: [] for c in CATS}
    for slot, r in sorted(sounds):
        out[CATS[r[1]]].append(name_of(r))
    return out
