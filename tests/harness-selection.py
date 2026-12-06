"""Plan named harnesses through the deployment language and the released reader."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
LAYERS = ("Structure", "Agents", "Host")
SEATS = {
    "alpha": ("reviewer", "harness : local-base"),
    "bravo": ("reviewer", "harness : coding"),
    "charlie": ("author", "harness : local-base"),
    "shell": ("none", 'command : ["/bin/sh"]'),
}
BASE = ["/usr/bin/printf", "%s", "literal with spaces; $HOME"]
CODING = ["/usr/bin/printf", "%s", "another adapter"]
CATALOG = f"local-base : {json.dumps(BASE)}\ncoding : {json.dumps(CODING)}\n"


class HarnessSelection(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.config = self.root / "site"
        self.programs = self.config / "programs"
        self.programs.mkdir(parents=True)
        (self.config / "layers").mkdir()
        layers = [f"layers/{name}.typify" for name in LAYERS]
        for layer in layers:
            shutil.copyfile(REPO / layer, self.config / layer)
        (self.config / "workplace.json").write_text(json.dumps({"layers": layers}))
        (self.config / "tmux.conf").touch()
        (self.root / "work").mkdir()
        (self.programs / "STRUCTURE.typify").write_text(
            "office : local = Local\nroom : local / lab = Lab : tiled\n"
            + "".join(f"seat : {name} = local / lab / {name}\n" for name in SEATS)
        )
        (self.programs / "KINDS.typify").write_text("kind : reviewer\nkind : author\n")
        self.catalog = self.programs / "HARNESSES.typify"
        self.catalog.write_text(CATALOG)
        for name, (kind, selection) in SEATS.items():
            run = self.start(name).parent
            run.mkdir(parents=True)
            (run.parent / "DIRECTORIES.typify").write_text(
                f"agent : {kind}\ndirectory : work\n"
            )
            self.start(name).write_text(selection + "\n")

    def start(self, name):
        return self.programs / f"OFFICE[local]/ROOM[lab]/SEAT[{name}]/run/START.typify"

    def plan(self, refused=None):
        result = subprocess.run(
            [REPO / "bin/workplace", "plan", "--no-inventory"],
            env=dict(
                os.environ,
                WORKPLACE_CONFIG=str(self.config),
                WORKPLACE_ROOT=str(self.root),
            ),
            capture_output=True,
            text=True,
            timeout=120,
        )
        if refused:
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn(refused, result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads((self.config / "PLAN/plan.json").read_text())
        starts = [
            event["term"]
            for program in plan["programs"]
            if program["language"] == "Start"
            for event in program["plan"]
        ]
        self.assertCountEqual([term[3] for term in starts], SEATS)
        for term in starts:
            self.assertEqual(term[:3], ["start", "local", "lab"])
            self.assertEqual(term[4], "work")
        return {term[3]: json.loads(term[5]) for term in starts}

    def test_role_and_harness_are_independent(self):
        self.assertEqual(
            self.plan(),
            {"alpha": BASE, "bravo": CODING, "charlie": BASE, "shell": ["/bin/sh"]},
        )

    def test_site_can_add_its_own_name(self):
        # Extend only the fixture site's declarations and program.
        host = self.config / "layers/Host.typify"
        source = (
            host.read_text()
            .replace(
                "count : coding = 0..1",
                "count : coding = 0..1\nterm : notebook : argv\nform : notebook : <argv>\n"
                "does : notebook <argv>\ncount : notebook = 0..1",
            )
            .replace(
                "count : launch = 1",
                "form : harness : notebook\n"
                "does : launch (context Directories.select-kind) (context Harnesses.notebook)\n"
                "count : launch = 1",
            )
        )
        host.write_text(source)
        self.catalog.write_text(CATALOG + 'notebook : ["/usr/bin/true"]\n')
        self.start("charlie").write_text("harness : notebook\n")
        self.assertEqual(self.plan()["charlie"], ["/usr/bin/true"])

    def test_direct_command_needs_no_catalog(self):
        self.catalog.unlink()
        for name in SEATS:
            self.start(name).write_text('command : ["/bin/sh"]\n')
        self.assertEqual(self.plan(), dict.fromkeys(SEATS, ["/bin/sh"]))

    def test_none_cannot_select_a_harness(self):
        self.start("shell").write_text("harness : local-base\n")
        self.plan(refused="E_CONTEXT")

    def test_used_name_requires_a_configured_command(self):
        self.catalog.write_text(f"coding : {json.dumps(CODING)}\n")
        self.plan(refused="E_CONTEXT")

    def test_unknown_name_is_refused(self):
        self.start("alpha").write_text("harness : unregistered\n")
        self.plan(refused="E_FORM_NONE")

    def test_duplicate_mapping_is_refused(self):
        self.catalog.write_text(CATALOG + f"coding : {json.dumps(BASE)}\n")
        self.plan(refused="E_PROGRAM_COUNT")

    def test_each_seat_chooses_one_start(self):
        for source in ("", 'harness : coding\ncommand : ["/bin/sh"]\n'):
            with self.subTest(source=source):
                self.start("alpha").write_text(source)
                self.plan(refused="E_PROGRAM_COUNT")


if __name__ == "__main__":
    unittest.main()
