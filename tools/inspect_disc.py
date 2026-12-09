#!/usr/bin/env python3
"""Inspect Bust A Groove 2's PlayStation disc without extracting game assets.

Only CD-XA Mode 2 Form 1 sectors are read as ISO file data. XA audio and STR
video are inventoried but not decoded or extracted by this tool.
"""

import argparse
import hashlib
import json
import re
import struct
from pathlib import Path

SECTOR_SIZE = 2352
FORM1_SIZE = 2048


def u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def signature(data):
    if len(data) == 4 and all(32 <= b < 127 for b in data):
        return data.decode("ascii")
    return data.hex()


class Disc:
    def __init__(self, cue):
        self.cue = Path(cue).resolve()
        cue_text = self.cue.read_text(encoding="ascii")
        files = re.findall(r'^FILE\s+"([^"]+)"\s+BINARY\s*$', cue_text, re.I | re.M)
        if len(files) != 1 or not re.search(r"TRACK\s+01\s+MODE2/2352", cue_text, re.I):
            raise ValueError("expected a single-track MODE2/2352 BIN/CUE image")
        self.bin = (self.cue.parent / files[0]).resolve()
        self.file = self.bin.open("rb")
        self.bytes = self.bin.stat().st_size
        if self.bytes % SECTOR_SIZE:
            raise ValueError("BIN size is not a multiple of 2352")
        self.sectors = self.bytes // SECTOR_SIZE

    def close(self):
        self.file.close()

    def sector(self, lba):
        if lba < 0 or lba >= self.sectors:
            raise ValueError(f"sector {lba} outside the image")
        self.file.seek(lba * SECTOR_SIZE)
        raw = self.file.read(SECTOR_SIZE)
        if len(raw) != SECTOR_SIZE or raw[:12] != bytes.fromhex("00ffffffffffffffffffff00"):
            raise ValueError(f"invalid sector sync at {lba}")
        if raw[15] != 2:
            raise ValueError(f"expected Mode 2 at sector {lba}")
        return raw

    def form1(self, lba):
        raw = self.sector(lba)
        if raw[18] & 0x20:
            raise ValueError(f"sector {lba} is Form 2 (XA/STR), not ISO Form 1")
        return raw[24 : 24 + FORM1_SIZE]

    def read(self, extent, offset, length, file_size=None):
        if offset < 0 or length < 0 or (file_size is not None and offset + length > file_size):
            raise ValueError("read outside file")
        output = bytearray()
        while length:
            sector_number = extent + offset // FORM1_SIZE
            within = offset % FORM1_SIZE
            count = min(length, FORM1_SIZE - within)
            output.extend(self.form1(sector_number)[within : within + count])
            length -= count
            offset += count
        return bytes(output)

    def iso_records(self):
        pvd = self.form1(16)
        if pvd[:7] != b"\x01CD001\x01":
            raise ValueError("missing ISO 9660 primary volume descriptor")
        root = self.record(pvd, 156)
        return list(self._directory(root["extent"], root["size"], ""))

    @staticmethod
    def record(data, pos):
        size = data[pos]
        if size < 34 or pos + size > len(data):
            raise ValueError("invalid ISO directory record")
        name_length = data[pos + 32]
        name = data[pos + 33 : pos + 33 + name_length].decode("ascii")
        return {
            "name": name,
            "extent": u32(data, pos + 2),
            "size": u32(data, pos + 10),
            "directory": bool(data[pos + 25] & 2),
        }

    def _directory(self, extent, size, prefix):
        if len(prefix) > 256:
            raise ValueError("ISO directory nesting is too deep")
        data = self.read(extent, 0, size)
        pos = 0
        while pos < len(data):
            if data[pos] == 0:
                pos = ((pos // FORM1_SIZE) + 1) * FORM1_SIZE
                continue
            item = self.record(data, pos)
            pos += data[pos]
            if item["name"] in ("\x00", "\x01"):
                continue
            item["path"] = prefix + item.pop("name")
            yield item
            if item["directory"]:
                yield from self._directory(item["extent"], item["size"], item["path"] + "/")

    def archive(self, file_record):
        extent, size = file_record["extent"], file_record["size"]
        header = self.read(extent, 0, 8, size)
        if header[:4] != b"DF2_":
            raise ValueError("BUST2.BIN does not start with DF2_")
        count = u32(header, 4)
        if count > (size - 8) // 8:
            raise ValueError("DF2 table exceeds archive")
        table = self.read(extent, 8, count * 8, size)
        entries = []
        for index in range(count):
            offset, length = struct.unpack_from("<II", table, index * 8)
            if offset < 8 + count * 8 or offset + length > size or offset % FORM1_SIZE:
                raise ValueError(f"invalid DF2 entry {index}")
            magic = self.read(extent, offset, min(4, length), size)
            entry = {"index": index, "offset": offset, "size": length, "signature": signature(magic)}
            if magic == b"DFS_":
                entry["children"] = self._dfs(extent, size, offset, length, index)
            entries.append(entry)
        return entries

    def _dfs(self, extent, archive_size, parent_offset, parent_size, parent_index):
        count = u32(self.read(extent, parent_offset + 4, 4, archive_size), 0)
        if count > (parent_size - 8) // 8:
            raise ValueError(f"DFS {parent_index} table exceeds entry")
        table = self.read(extent, parent_offset + 8, count * 8, archive_size)
        children = []
        for index in range(count):
            offset, length = struct.unpack_from("<II", table, index * 8)
            if offset < 8 + count * 8 or offset + length > parent_size:
                raise ValueError(f"invalid DFS {parent_index} child {index}")
            magic = self.read(extent, parent_offset + offset, min(4, length), archive_size)
            children.append({"index": index, "offset": offset, "size": length, "signature": signature(magic)})
        return children

    def sha256(self):
        digest = hashlib.sha256()
        self.file.seek(0)
        while chunk := self.file.read(4 * 1024 * 1024):
            digest.update(chunk)
        return digest.hexdigest()


def inspect(cue):
    disc = Disc(cue)
    try:
        files = disc.iso_records()
        archive_file = next((item for item in files if item["path"] == "BUST2.BIN;1"), None)
        exe_file = next((item for item in files if item["path"] == "SLUS_011.59;1"), None)
        if archive_file is None or exe_file is None:
            raise ValueError("expected Bust A Groove 2 USA disc files are missing")
        exe = disc.read(exe_file["extent"], 0, 2048, exe_file["size"])
        if exe[:8] != b"PS-X EXE":
            raise ValueError("boot executable has an invalid PS-X EXE header")
        entries = disc.archive(archive_file)
        return {
            "image": {"sha256": disc.sha256(), "bytes": disc.bytes, "sectors": disc.sectors},
            "boot": {"path": exe_file["path"], "pc": f"0x{u32(exe, 0x10):08x}", "load_address": f"0x{u32(exe, 0x18):08x}", "load_bytes": u32(exe, 0x1c)},
            "files": files,
            "archive": {"path": archive_file["path"], "format": "DF2_", "entries": entries},
        }
    finally:
        disc.close()


def extract(cue, entry_index, child_index, output):
    disc = Disc(cue)
    try:
        record = next(item for item in disc.iso_records() if item["path"] == "BUST2.BIN;1")
        entries = disc.archive(record)
        if not 0 <= entry_index < len(entries):
            raise ValueError(f"DF2 entry must be between 0 and {len(entries) - 1}")
        entry = entries[entry_index]
        offset, size = entry["offset"], entry["size"]
        if child_index is not None:
            children = entry.get("children")
            if children is None:
                raise ValueError(f"DF2 entry {entry_index} is not a DFS archive")
            if not 0 <= child_index < len(children):
                raise ValueError(f"DFS child must be between 0 and {len(children) - 1}")
            child = children[child_index]
            offset += child["offset"]
            size = child["size"]
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("wb") as target:
            for start in range(0, size, 1024 * 1024):
                target.write(disc.read(record["extent"], offset + start, min(1024 * 1024, size - start), record["size"]))
        return size
    finally:
        disc.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cue", type=Path, help="path to Bust A Groove 2 .cue")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="validate disc and generate a metadata-only manifest")
    scan.add_argument("--output", type=Path, help="write JSON manifest to this path")
    take = sub.add_parser("extract", help="extract one indexed archive member (private use)")
    take.add_argument("entry", type=int)
    take.add_argument("--child", type=int)
    take.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "scan":
        result = inspect(args.cue)
        entries = result["archive"]["entries"]
        summary = {
            "sha256": result["image"]["sha256"],
            "iso_files": len(result["files"]),
            "archive_entries": len(entries),
            "nested_entries": sum(len(item.get("children", [])) for item in entries),
        }
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(summary, indent=2))
    else:
        print(f"extracted {extract(args.cue, args.entry, args.child, args.output)} bytes to {args.output}")


if __name__ == "__main__":
    main()
