"""Regression cases for office composition, scoped source files and collisions."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

COMPOSER = Path(__file__).resolve().parents[1] / "libexec/office-exports.py"
LOCAL = "office : local = Local : team\n"
FRAGMENT = (
    "office : review = Review\nroom : review / desk = Desk : tiled\n"
    "seat : Reviewer = review / desk / reviewer\n"
)


class OfficeExports(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.source = self.root / "offices/review"
        seat = self.source / "OFFICE[review]/ROOM[desk]/SEAT[reviewer]"
        (seat / "run").mkdir(parents=True)
        (seat / "DIRECTORIES.typify").write_text("agent : none\ndirectory : work\n")
        (seat / "run/START.typify").write_text('command : ["bash"]\n')
        (self.source / "STRUCTURE.typify").write_text(FRAGMENT)
        self.tree = self.root / "tree"
        self.tree.mkdir()
        (self.tree / "STRUCTURE.typify").write_text(LOCAL)
        self.entry = {"source": "offices/review", "floor": "team"}

    def run_imports(self, entries, error=None):
        config = {"floors": [{"key": "team", "houses": "offices"}], "offices": entries}
        (self.root / "workplace.json").write_text(json.dumps(config))
        proc = subprocess.run(
            [sys.executable, COMPOSER, self.root, self.tree], capture_output=True
        )
        self.assertEqual(proc.returncode == 0, error is None, proc.stderr)
        if error:
            self.assertIn(error.encode(), proc.stderr)
        return proc.stdout.decode().split("\0")[:-1]

    def test_scoped_copy_and_input_inventory(self):
        inputs = self.run_imports([self.entry])
        self.assertCountEqual(
            inputs,
            [str(p.relative_to(self.root)) for p in self.source.rglob("*.typify")],
        )
        self.assertEqual(
            (self.tree / "STRUCTURE.typify").read_text(),
            LOCAL + FRAGMENT.replace(" = Review\n", " = Review : team\n"),
        )
        for path in self.source.rglob("*.typify"):
            if path.name != "STRUCTURE.typify":
                self.assertEqual(
                    path.read_bytes(),
                    (self.tree / path.relative_to(self.source)).read_bytes(),
                )
        self.assertEqual((self.source / "STRUCTURE.typify").read_text(), FRAGMENT)

    def test_local_office_collision(self):
        (self.tree / "STRUCTURE.typify").write_text(
            LOCAL + "office : review = Existing : team\n"
        )
        self.run_imports([self.entry], "already defined")

    def test_site_policy_can_extend_imported_seat(self):
        seat = self.tree / "OFFICE[review]/ROOM[desk]/SEAT[reviewer]"
        seat.mkdir(parents=True)
        local_file = seat / "RUNTIME.typify"
        local_file.write_text("expect : EXAMPLE\n")
        self.run_imports([self.entry])
        self.assertEqual(local_file.read_text(), "expect : EXAMPLE\n")
        self.assertTrue((seat / "run/START.typify").is_file())

    def test_file_collision_preserves_local_program(self):
        dest = self.tree / "OFFICE[review]/ROOM[desk]/SEAT[reviewer]/run/START.typify"
        dest.parent.mkdir(parents=True)
        dest.write_text('command : ["own"]\n')
        self.run_imports([self.entry], "already supplied")
        self.assertEqual(dest.read_text(), 'command : ["own"]\n')

    def test_repeated_import(self):
        self.run_imports([self.entry, self.entry], "already defined")

    def test_unknown_floor(self):
        self.run_imports([dict(self.entry, floor="elsewhere")], "must house offices")

    def test_foreign_seat(self):
        (self.source / "STRUCTURE.typify").write_text(
            FRAGMENT + "seat : Peer = local / desk / peer\n"
        )
        self.run_imports([self.entry], "expected a room or seat in review")

    def test_source_cannot_escape(self):
        self.run_imports(
            [dict(self.entry, source="offices/../../other")], "offices/KEY"
        )
        (self.root / "offices/link").symlink_to(self.source)
        self.run_imports([dict(self.entry, source="offices/link")], "without symlinks")

    def test_linked_program(self):
        p = self.source / "OFFICE[review]/linked.typify"
        p.symlink_to(self.root / "workplace.json")
        self.run_imports([self.entry], "links and control")


if __name__ == "__main__":
    unittest.main()
