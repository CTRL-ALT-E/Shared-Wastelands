import json
import os
import tempfile
import subprocess
import sys
from pathlib import Path
import unittest
from unittest import mock
import audit_save_growth as audit


class GrowthAudit(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="sw-growth-")
        self.base = Path(self.temp.name)
        self.root = self.base / "world"
        self.root.mkdir()
        self.out = self.base / "snapshot.json"

    def tearDown(self):
        self.temp.cleanup()

    def write(self, relative, data):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def snap(self):
        return audit.snapshot({"world": self.root}, self.out)

    def test_ten_interval_extension_accounting_through_cli(self):
        script = str(Path(audit.__file__))
        self.write("zone.1.platoon", b"abc")
        before = self.base / "00.json"

        def capture(target):
            subprocess.run([sys.executable, script, "snapshot", "--root", f"world={self.root}",
                            "--out", str(target)], capture_output=True, check=True)

        capture(before)
        for cycle in range(1, 11):
            self.write(f"repair/{cycle}/copy.PLATOON", b"abc")
            self.write("cycle", bytes(cycle))
            after = self.base / f"{cycle:02d}.json"
            capture(after)
            output = self.base / f"delta-{cycle}.json"
            subprocess.run([sys.executable, script, "compare", str(before), str(after),
                            "--out", str(output)], capture_output=True, check=True)
            result = json.loads(output.read_text())
            rows = {r["extension"]: r for r in result["by_extension"]}
            self.assertTrue(result["content_complete"])
            self.assertEqual(rows[".platoon"]["delta_bytes"], 3)
            self.assertEqual(rows[".platoon"]["delta_files"], 1)
            self.assertEqual(rows[""]["delta_bytes"], 1)
            self.assertEqual(sum(r["delta_files"] for r in rows.values()), result["delta_files"])
            self.assertEqual(sum(r["delta_bytes"] for r in rows.values()), result["delta_bytes"])
            before = after

    def test_same_size_replacement_and_actual_append(self):
        path = self.write("zone.4.5.area", b"abcd")
        first = self.snap()
        path.write_bytes(b"efgh")
        delta = audit.compare(first, self.snap())
        self.assertEqual(delta["delta_bytes"], 0)
        self.assertEqual(delta["changes"][0]["kind"], "changed")
        path.write_bytes(b"efgh0123")
        self.assertEqual(audit.compare(first, self.snap())["delta_bytes"], 4)

    def test_retained_and_live_data_are_not_conflated(self):
        self.write("zone.4.5.platoon", b"a" * 10)
        self.write("zone.4.5.platoon.prev", b"b" * 10)
        self.write("repair/g1-s1/zone.4.5.platoon", b"c" * 10)
        self.write("checkpoint/world/g1-s1/file.rec", b"d" * 10)
        self.write("x.part/file.rec", b"e" * 10)
        self.write("server.log", b"f" * 10)
        snap = self.snap()
        self.assertEqual(snap["total_bytes"], 60)
        self.assertEqual(sum(row["bytes"] for row in snap["groups"]), 60)
        self.assertEqual({row["tier"] for row in snap["files"]},
                         {"live", "previous", "repair", "checkpoint", "temporary"})
        self.assertEqual(next(row for row in snap["files"] if row["path"] == "server.log")["family"], "diagnostic-log")

    def test_world_area_payload_is_not_misreported_as_a_squad(self):
        self.assertEqual(audit.classify("zone.20.32.platoon"), ("live", "world-zone"))
        self.assertEqual(audit.classify("repair/g4/zone.20.32.platoon.prev"), ("repair", "world-zone"))
        self.assertEqual(audit.classify("box.20.32.key.platoon")[1], "world-box")
        self.assertEqual(audit.classify("world_relations.txt")[1], "faction-relations")
        self.assertEqual(audit.classify("server.lock"), ("control", "process-lock"))

    def test_deleted_files_have_negative_growth(self):
        path = self.write("old.meta", b"old")
        first = self.snap()
        path.unlink()
        delta = audit.compare(first, self.snap())
        self.assertEqual((delta["delta_bytes"], delta["delta_files"]), (-3, -1))
        self.assertEqual(delta["changes"][0]["kind"], "deleted")

    def test_scope_mismatch_is_refused(self):
        first, second = self.snap(), self.snap()
        second["roots"] = {"world": str(self.base / "another-world")}
        with self.assertRaisesRegex(ValueError, "different roots"):
            audit.compare(first, second)

    def test_output_inside_save_root_is_refused(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            audit.snapshot({"world": self.root}, self.root / "report.json")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_overlapping_roots_are_refused(self):
        child = self.root / "own"
        child.mkdir()
        with self.assertRaisesRegex(ValueError, "overlap"):
            audit.snapshot({"world": self.root, "own": child}, self.out)

    def test_unreadable_file_does_not_claim_complete_sample(self):
        self.write("quick.save", b"save")
        with mock.patch.object(audit, "read_file", side_effect=OSError("changed while sampling")):
            snap = self.snap()
        self.assertFalse(snap["complete"])
        self.assertEqual(len(snap["errors"]), 1)
        self.assertFalse(audit.compare(snap, snap)["complete"])

    def test_linked_directory_is_not_followed(self):
        hidden = self.root / "linked"
        hidden.mkdir()
        self.write("linked/quick.save", b"do not count")
        real = audit.linked
        with mock.patch.object(audit, "linked", side_effect=lambda path: path == hidden or real(path)):
            snap = self.snap()
        self.assertEqual(snap["total_bytes"], 0)
        self.assertFalse(snap["complete"])
        self.assertEqual(snap["skipped_links"][0]["path"], "linked")

    def test_cli_refuses_overwriting_input_snapshot(self):
        snap = self.snap()
        before, after = self.base / "before.json", self.base / "after.json"
        text = json.dumps(snap)
        before.write_text(text, encoding="utf-8")
        after.write_text(text, encoding="utf-8")
        result = subprocess.run([sys.executable, str(Path(audit.__file__)), "compare",
                                 str(before), str(after), "--out", str(before)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("must not overwrite", result.stderr)
        self.assertEqual(before.read_text(encoding="utf-8"), text)

    def test_exclusive_lock_waiver_is_explicit_and_reported(self):
        self.write("server.lock", b"")
        with mock.patch.object(audit, "read_file", side_effect=PermissionError("locked")):
            self.assertFalse(self.snap()["complete"])
            snap = audit.snapshot({"world": self.root}, self.out, allow_exclusive_locks=True)
        self.assertTrue(snap["complete"])
        self.assertFalse(snap["content_complete"])
        self.assertEqual(snap["metadata_only_locks"], 1)
        self.assertIsNone(snap["files"][0]["sha256"])

    def test_lock_waiver_never_waives_save_read_failure(self):
        self.write("quick.save", b"important")
        with mock.patch.object(audit, "read_file", side_effect=PermissionError("locked")):
            snap = audit.snapshot({"world": self.root}, self.out, allow_exclusive_locks=True)
        self.assertFalse(snap["complete"])
        self.assertEqual(snap["metadata_only_locks"], 0)
        self.assertEqual(len(snap["errors"]), 1)

    @unittest.skipUnless(os.name == "nt", "Windows share-delete behavior")
    def test_reader_allows_atomic_game_file_replacement(self):
        path = self.write("own.index", b"committed")
        with audit.open_shared(path) as stream:
            moved = path.with_suffix(".prev")
            path.replace(moved)
            path.write_bytes(b"next")
            self.assertEqual(stream.read(), b"committed")
        self.assertEqual(path.read_bytes(), b"next")
        self.assertEqual(moved.read_bytes(), b"committed")

    def test_inventory_does_not_modify_input_files(self):
        path = self.write("quick.save", b"original")
        before = path.stat().st_mtime_ns
        snap = self.snap()
        self.assertTrue(snap["complete"])
        self.assertEqual(path.read_bytes(), b"original")
        self.assertEqual(path.stat().st_mtime_ns, before)
        self.assertEqual(list(self.root.iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
