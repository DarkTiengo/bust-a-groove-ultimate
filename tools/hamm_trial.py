#!/usr/bin/env python3
"""Build a private, reversible HAMM character-asset trial for Bust A Groove 2.

This does not convert BAG1's character format or add a menu slot. It replaces
the two Bi-O battle asset variants (and their duplicate set) in a copy of the
BAG2 disc, allowing a controlled compatibility test with BAG2's existing slot.
Game data is written only to an ignored local trial folder; the original disc
image and tracked source files are untouched.
"""

import argparse
import json
import shutil
import struct
from pathlib import Path

import hamm_anim  # noqa: E402
from inspect_disc import Disc, FORM1_SIZE, SECTOR_SIZE

ROOT = Path(__file__).resolve().parents[1]
SOURCE_CUE = ROOT / "Bust A Groove (USA).cue"
TARGET_CUE = ROOT / "Bust A Groove 2 (USA)" / "Bust A Groove 2 (USA).cue"
SOURCE_PATH = "PLAYER1E/P_HAM_A1.DFS;1"
TARGET_PATH = "BUST2.BIN;1"
TARGET_ENTRIES = (87, 88, 159, 160)
# Bi-O's body archives (model, animations, extra table): one pair per set.
# Each pair holds two identical copies, adjacent on the disc.
BODY_SOURCE_PATH = "PLAYER2/P_HAM_A2.DFS;1"
BODY_PAIRS = ((123, 124), (195, 196))
HAMM_DBI_BASE = 0x801DB310
BIO_DBI_BASE = 0x801CC510


def children_from_dfs(data):
    if data[:4] != b"DFS_" or len(data) < 8:
        raise ValueError("invalid DFS source")
    count = struct.unpack_from("<I", data, 4)[0]
    if count > (len(data) - 8) // 8:
        raise ValueError("DFS child table exceeds source")
    result = []
    for index in range(count):
        offset, size = struct.unpack_from("<II", data, 8 + index * 8)
        if offset < 8 + count * 8 or offset + size > len(data):
            raise ValueError(f"DFS child {index} exceeds source")
        result.append(data[offset:offset + size])
    return result


def build_dfs(children, capacity):
    result = bytearray(b"DFS_" + struct.pack("<I", len(children)))
    result.extend(bytes(8 * len(children)))
    for index, child in enumerate(children):
        result.extend(bytes((-len(result)) % 4))
        struct.pack_into("<II", result, 8 + index * 8, len(result), len(child))
        result.extend(child)
    if len(result) > capacity:
        raise ValueError(f"replacement DFS is {len(result)} bytes; slot holds {capacity}")
    return bytes(result) + bytes(capacity - len(result)), len(result)


def relocate_hamm_dbi(data):
    """Translate HAMM's ten known in-file RAM pointers into Bi-O's model buffer."""
    if data[:4] != b"DBI_" or len(data) != 5976 or struct.unpack_from("<I", data, 16)[0] != HAMM_DBI_BASE + 0x28:
        raise ValueError("unexpected HAMM DBI pointer layout")
    result = bytearray(data)
    count = 0
    for offset in range(0, len(result) - 3, 4):
        value = struct.unpack_from("<I", result, offset)[0]
        if HAMM_DBI_BASE <= value < HAMM_DBI_BASE + len(result):
            struct.pack_into("<I", result, offset, BIO_DBI_BASE + value - HAMM_DBI_BASE)
            count += 1
    if count != 10:
        raise ValueError(f"expected 10 HAMM DBI pointers, found {count}")
    return bytes(result)


# Bi-O's overlay init writes the rig's node -> clip-group map at CharStruct
# + 0x7cc (BAG1 keeps the same 30-byte map at + 0x36b4, see OpenGroove's
# formats/Animations.md) and the shadow node list at + 0x7ea.  Bi-O skips
# nodes 4, 5, 15 and 16 of its 42-node model; HAMM's init maps 0..18 to
# themselves.  --node-map rewrites the init in place with HAMM's values.
NODE_MAP_SIGNATURE = 0x248207CC          # addiu v0, a0, 0x7cc
HAMM_SHADOW_LIST = (0, 1, 2, 3, 4, 6, 8, 16, 13, 11, 14, 15, 17, 18)
HAMM_SHADOW_EXTRA = (12, 8)              # BAG1 + 0x36f2 / + 0x36f3


def _addiu(rt, rs, imm):
    return (9 << 26) | (rs << 21) | (rt << 16) | (imm & 0xFFFF)


def _sb(rt, offset, base):
    return (40 << 26) | (base << 21) | (rt << 16) | (offset & 0xFFFF)


def hamm_node_map_code():
    """MIPS for: map[i] = i (i < 19), then HAMM's shadow list; a leaf."""
    a0, v0, v1, at = 4, 2, 3, 1
    code = [
        _addiu(v0, a0, 0x7CC),
        _addiu(v1, 0, 0),
        _sb(v1, 0, v0),                  # loop:
        _addiu(v1, v1, 1),
        (10 << 26) | (v1 << 21) | (at << 16) | 19,          # slti at, v1, 19
        (5 << 26) | (at << 21) | (0 << 16) | (-4 & 0xFFFF),  # bne at, zero, loop
        _addiu(v0, v0, 1),
    ]
    for i, node in enumerate(HAMM_SHADOW_LIST + HAMM_SHADOW_EXTRA):
        offset = 0x7EA + (i if i < len(HAMM_SHADOW_LIST) else 0x20 + i - len(HAMM_SHADOW_LIST))
        code += [_addiu(at, 0, node), _sb(at, offset, a0)]
    return code + [0x03E00008, 0]        # jr ra; nop


def patch_node_map(dbi):
    """Replace Bi-O's node-map init inside a DBI_ overlay; returns new bytes."""
    words = [struct.unpack_from("<I", dbi, i)[0] for i in range(0, len(dbi) - 3, 4)]
    hits = [i for i, w in enumerate(words) if w == NODE_MAP_SIGNATURE]
    if len(hits) != 1:
        raise ValueError(f"expected one node-map init, found {len(hits)}")
    start = hits[0] - 1
    if words[start] != 0x27BDFFF8:       # addiu sp, sp, -8
        raise ValueError("node-map init prologue changed")
    end = next(i for i in range(hits[0], hits[0] + 80) if words[i] == 0x03E00008) + 2
    code = hamm_node_map_code()
    if len(code) > end - start:
        raise AssertionError("HAMM node map does not fit in Bi-O's init")
    code += [0] * (end - start - len(code))
    result = bytearray(dbi)
    for k, word in enumerate(code):
        struct.pack_into("<I", result, (start + k) * 4, word)
    return bytes(result)


def trial_entries(relocate_dbi=False, textures_only=False, node_map=False):
    if relocate_dbi and textures_only:
        raise ValueError("relocate_dbi and textures_only are mutually exclusive")
    source = Disc(SOURCE_CUE)
    target = Disc(TARGET_CUE)
    try:
        source_record = next(r for r in source.iso_records() if r["path"] == SOURCE_PATH)
        target_record = next(r for r in target.iso_records() if r["path"] == TARGET_PATH)
        source_data = source.read(source_record["extent"], 0, source_record["size"])
        hamm = children_from_dfs(source_data)
        if len(hamm) != 8 or [h[:4] for h in hamm[3:]] != [
            b"DBI_", b"\x10\x00\x00\x00", b"\x10\x00\x00\x00", b"SEDT", b"SEDT"
        ]:
            raise ValueError("unexpected HAMM A1 asset layout")
        if relocate_dbi:
            hamm[3] = relocate_hamm_dbi(hamm[3])
        archive = target.archive(target_record)
        replacements = []
        for index in TARGET_ENTRIES:
            entry = archive[index]
            old = target.read(target_record["extent"], entry["offset"], entry["size"], target_record["size"])
            children = children_from_dfs(old)
            expected_count = 6 if index % 2 else 5
            if len(children) != expected_count:
                raise ValueError(f"BAG2 entry {index} changed: expected {expected_count} children")
            if children[0][:4] != (b"\x10\x00\x00\x00" if index % 2 else b"DBI_"):
                raise ValueError(f"BAG2 entry {index} has an unexpected layout")
            if textures_only:
                # Safe rendering probe: keep BAG2 geometry and animations, so
                # any visible change comes only from HAMM's two skin atlases.
                chosen = list(children)
                start = 2 if index % 2 else 1
                chosen[start:start + 2] = hamm[4:6]
                if node_map:
                    dbi = 1 if index % 2 else 0
                    chosen[dbi] = patch_node_map(chosen[dbi])
            else:
                # Preserve BAG2's character-specific UI TIM in its A set.
                # BAG1 HAMM has three earlier TIMs with a different layout.
                chosen = ([children[0]] if index % 2 else []) + hamm[3:]
            payload, used = build_dfs(chosen, entry["size"])
            if len(children_from_dfs(payload)) != len(chosen):
                raise AssertionError("replacement DFS failed its own round trip")
            replacements.append({"index": index, "archive_offset": entry["offset"],
                                 "slot_bytes": entry["size"], "used_bytes": used,
                                 "payload": payload})
        return target_record, target.bin, replacements
    finally:
        source.close()
        target.close()


def body_entries(compact_anim=False):
    """HAMM's model+animation archive over Bi-O's body pairs.

    BAG1 and BAG2 share the body format (animation header 0x1c/0x13020035),
    but HAMM's archive (~344 KB) is larger than one Bi-O copy (~300 KB). Both
    copies of a pair are identical and adjacent, so the archive is written
    once across the pair and both DF2 entries point at it.
    """
    source = Disc(SOURCE_CUE)
    target = Disc(TARGET_CUE)
    try:
        record = next(r for r in source.iso_records() if r["path"] == BODY_SOURCE_PATH)
        body = source.read(record["extent"], 0, record["size"])
        children = children_from_dfs(body)
        if len(children) != 3 or children[1][4:12] != bytes.fromhex("1c00000035000213"):
            raise ValueError("unexpected HAMM body archive layout")
        target_record = next(r for r in target.iso_records() if r["path"] == TARGET_PATH)
        archive = target.archive(target_record)
        writes = []
        if compact_anim:
            # BAG2 packs memory to ~18 KB of the 2 MB end: HAMM's +43 KB body
            # pushes the GPU packet buffer past RAM, which wraps into the EXE.
            first = archive[BODY_PAIRS[0][0]]
            bio = children_from_dfs(target.read(target_record["extent"], first["offset"],
                                                first["size"], target_record["size"]))
            children[1] = hamm_anim.compact_anim(children[1], bio[1])
            image, used = build_dfs(children, sum(map(len, children)) + 64)
            body = image[:used]
            if len(body) > first["size"]:
                raise AssertionError("compacted HAMM body is larger than Bi-O's")
        for first, second in BODY_PAIRS:
            a, b = archive[first], archive[second]
            old_a = target.read(target_record["extent"], a["offset"], a["size"], target_record["size"])
            old_b = target.read(target_record["extent"], b["offset"], b["size"], target_record["size"])
            if old_a != old_b or len(children_from_dfs(old_a)) != 3:
                raise ValueError(f"BAG2 body pair {first}/{second} changed")
            span = b["offset"] + b["size"] - a["offset"]
            if b["offset"] < a["offset"] + a["size"] or len(body) > span:
                raise ValueError(f"HAMM body does not fit pair {first}/{second}")
            writes.append({"index": first, "archive_offset": a["offset"],
                           "slot_bytes": span, "used_bytes": len(body), "payload": body})
            table = struct.pack("<II", a["offset"], len(body))
            for index in (first, second):
                writes.append({"index": index, "archive_offset": 8 + index * 8,
                               "slot_bytes": 8, "used_bytes": 8, "payload": table})
        return writes
    finally:
        source.close()
        target.close()


def patch_image(source_bin, output_bin, archive_extent, replacements):
    output_bin.parent.mkdir(parents=True, exist_ok=True)
    if output_bin.exists():
        raise FileExistsError(f"refusing to overwrite existing trial image: {output_bin}")
    # copyfile uses the host's fast-copy path where available. The original
    # image is only opened read-only and remains bit-for-bit untouched.
    shutil.copyfile(source_bin, output_bin)
    with output_bin.open("r+b") as image:
        for entry in replacements:
            data = entry["payload"]
            offset = entry["archive_offset"]
            for start in range(0, len(data), FORM1_SIZE):
                logical = offset + start
                lba = archive_extent + logical // FORM1_SIZE
                within = logical % FORM1_SIZE
                chunk = data[start:start + min(FORM1_SIZE - within, len(data) - start)]
                image.seek(lba * SECTOR_SIZE + 24 + within)
                image.write(chunk)
            entry.pop("payload")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "bag1" / "trial")
    parser.add_argument("--dry-run", action="store_true", help="validate layouts without copying the disc")
    parser.add_argument("--relocate-dbi", action="store_true", help="adjust HAMM DBI internal RAM pointers for Bi-O's model buffer")
    parser.add_argument("--textures-only", action="store_true", help="replace only the two skin TIMs, preserving Bi-O's geometry and animations")
    parser.add_argument("--node-map", action="store_true", help="with --body: make Bi-O's init write HAMM's node map and shadow list")
    parser.add_argument("--compact-anim", action="store_true", help="with --body: halve HAMM's animation keys and lay them out on BAG2's 101 clips so the body fits Bi-O's memory")
    parser.add_argument("--body", action="store_true", help="HAMM skins plus HAMM's model and animations (PLAYER2) in Bi-O's slot; Bi-O's code and sounds stay")
    args = parser.parse_args()
    record, source_bin, replacements = trial_entries(args.relocate_dbi, args.textures_only or args.body, args.node_map)
    if args.body:
        replacements += body_entries(args.compact_anim)
    manifest = {"source_character": SOURCE_PATH, "target_archive": TARGET_PATH,
                "target_slot": "Bi-O battle assets (experimental)",
                "relocate_dbi": args.relocate_dbi,
                "textures_only": args.textures_only,
                "body": args.body,
                "node_map": args.node_map,
                "compact_anim": args.compact_anim,
                "target_entries": [{k: v for k, v in e.items() if k != "payload"} for e in replacements],
                "warning": "No format conversion or game-logic change; boot and stage play must be tested."}
    if args.dry_run:
        print(json.dumps(manifest, indent=2))
        return
    output_dir = args.output_dir.resolve()
    output_bin = output_dir / "hamm-in-bag2.bin"
    output_cue = output_dir / "hamm-in-bag2.cue"
    if output_cue.exists():
        raise FileExistsError(f"refusing to overwrite existing trial cue: {output_cue}")
    patch_image(source_bin, output_bin, record["extent"], replacements)
    output_cue.write_text('FILE "hamm-in-bag2.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Created {output_cue} ({output_bin.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
