import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from hamm_trial import (build_dfs, children_from_dfs, hamm_node_map_code,  # noqa: E402
                        patch_node_map, trial_entries)
from inspect_disc import Disc  # noqa: E402


class HammTrialTest(unittest.TestCase):
    def test_dfs_builder_preserves_child_boundaries(self):
        children = [b"DBI_abc", b"\x10\0\0\0" + bytes(range(9)), b"SEDTxy"]
        image, used = build_dfs(children, 64)
        self.assertEqual(len(image), 64)
        self.assertEqual(children_from_dfs(image), children)
        self.assertTrue(all(b == 0 for b in image[used:]))
        self.assertEqual(struct.unpack_from("<I", image, 4)[0], 3)

    def test_dfs_builder_rejects_oversize(self):
        with self.assertRaisesRegex(ValueError, "slot holds"):
            build_dfs([bytes(100)], 64)

    def test_node_map_patch_replaces_only_the_init(self):
        # A synthetic init: prologue, the 0x7cc signature, a body, jr ra; delay.
        words = [0x11111111, 0x27BDFFF8, 0x248207CC] + [0] * 60 + [0x03E00008, 0x27BD0008, 0x22222222]
        dbi = b"".join(struct.pack("<I", w) for w in words)
        new = patch_node_map(dbi)
        self.assertEqual(len(new), len(dbi))
        self.assertEqual(new[:4], dbi[:4])
        self.assertEqual(new[-4:], dbi[-4:])
        code = hamm_node_map_code()
        self.assertEqual(struct.unpack_from("<I", new, 4)[0], code[0])
        self.assertIn(0x03E00008, struct.unpack_from(f"<{len(code)}I", new, 4))

    def test_node_map_patch_rejects_unknown_code(self):
        with self.assertRaisesRegex(ValueError, "node-map init"):
            patch_node_map(bytes(64))

    def test_local_hamm_assets_fit_the_four_bag2_slots(self):
        if not (ROOT / "Bust A Groove (USA).cue").exists():
            self.skipTest("first-game disc not present")
        _, _, entries = trial_entries()
        self.assertEqual([e["index"] for e in entries], [87, 88, 159, 160])
        for entry in entries:
            self.assertLess(entry["used_bytes"], entry["slot_bytes"])
            self.assertEqual(len(entry["payload"]), entry["slot_bytes"])

    def test_texture_trial_keeps_bio_geometry_and_animations(self):
        if not (ROOT / "Bust A Groove (USA).cue").exists():
            self.skipTest("first-game disc not present")
        _, _, entries = trial_entries(textures_only=True)
        disc = Disc(ROOT / "Bust A Groove 2 (USA)" / "Bust A Groove 2 (USA).cue")
        try:
            record = next(r for r in disc.iso_records() if r["path"] == "BUST2.BIN;1")
            archive = disc.archive(record)
            for replacement in entries:
                original = archive[replacement["index"]]
                original_data = disc.read(record["extent"], original["offset"], original["size"])
                before = children_from_dfs(original_data)
                after = children_from_dfs(replacement["payload"])
                self.assertEqual(before[0], after[0])
                self.assertEqual(before[-2:], after[-2:])
                if replacement["index"] % 2:
                    self.assertEqual(before[1], after[1])
        finally:
            disc.close()


if __name__ == "__main__":
    unittest.main()
