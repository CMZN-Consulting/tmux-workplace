"""Plan and launch named harnesses through the deployment language and released reader."""

import json
import os
import pty
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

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


class HarnessSelection(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        home = self.root / "home"
        home.mkdir()
        sockets = self.root / "tmux"
        sockets.mkdir(mode=0o700)
        self.env = dict(
            os.environ,
            HOME=str(home),
            XDG_STATE_HOME=str(self.root / "state"),
            TMUX_TMPDIR=str(sockets),
            WORKPLACE_CONFIG=str(self.root / "site"),
            WORKPLACE_ROOT=str(self.root),
        )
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
        self.base = self.adapter("local-base", BASE)
        self.coding = self.adapter("coding", CODING)
        self.catalog_text = f"local-base : {json.dumps(self.base)}\ncoding : {json.dumps(self.coding)}\n"
        self.catalog.write_text(self.catalog_text)
        for name, (kind, selection) in SEATS.items():
            run = self.start(name).parent
            run.mkdir(parents=True)
            (run.parent / "DIRECTORIES.typify").write_text(
                f"agent : {kind}\ndirectory : work\n"
            )
            self.start(name).write_text(selection + "\n")

    def adapter(self, name, arguments):
        executable = self.root / f"{name} adapter"
        executable.write_text(
            '#!/bin/sh\ntest "$1" = --workplace-seat-v1 || exit 2\nshift\nexec "$@"\n'
        )
        executable.chmod(0o755)
        self.descriptor(executable).write_text(
            json.dumps(
                {
                    "api": 1,
                    "harness": name,
                    "capabilities": {
                        "mail": "manual",
                        "readiness": "process",
                        "approvals": "none",
                    },
                }
            )
        )
        return [str(executable), "--workplace-seat-v1", *arguments]

    @staticmethod
    def descriptor(executable):
        return Path(str(executable) + ".json")

    def start(self, name):
        return self.programs / f"OFFICE[local]/ROOM[lab]/SEAT[{name}]/run/START.typify"

    def workplace(self, *args, check=True):
        return subprocess.run(
            [REPO / "bin/workplace", *args],
            env=self.env,
            capture_output=True,
            text=True,
            timeout=120,
            check=check,
        )

    def plan(self, refused=None):
        result = self.workplace("plan", "--no-inventory", check=False)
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
            {
                "alpha": self.base,
                "bravo": self.coding,
                "charlie": self.base,
                "shell": ["/bin/sh"],
            },
        )

    def test_panes_run_their_selected_commands(self):
        local = ["/usr/bin/sleep", "180"]
        coding = ["/usr/bin/sleep", "181"]
        self.catalog.write_text(
            f"local-base : {json.dumps(self.base[:2] + local)}\ncoding : {json.dumps(self.coding[:2] + coding)}\n"
        )
        self.start("alpha").write_text('harness : local-base\narguments : ["27"]\n')
        expected = {
            "alpha": [*local, "27"],
            "bravo": coding,
            "charlie": local,
            "shell": ["/bin/sh"],
        }
        self.plan()
        self.workplace("build")
        run = self.config / "BUILD/RUN"

        def stop():
            try:
                self.workplace("down")
            finally:
                # A failed startup or teardown can leave the fixture's private server.
                for path in run.glob("*"):
                    if path.is_socket():
                        subprocess.run(
                            ["tmux", "-S", path, "kill-server"],
                            env=self.env,
                            check=False,
                            capture_output=True,
                            timeout=10,
                        )

        self.addCleanup(stop)
        self.workplace("up")
        state = json.loads((run / "state.json").read_text())
        socket = Path(state["slots"]['["socket-path"]'])
        self.assertEqual(socket.parent, run)
        panes = subprocess.run(
            [
                "tmux",
                "-S",
                socket,
                "list-panes",
                "-a",
                "-F",
                "#{pane_title} #{pane_pid}",
            ],
            env=self.env,
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        ).stdout
        processes = {
            title: Path("/proc", pid, "cmdline")
            for title, pid in (line.split() for line in panes.splitlines())
        }
        self.assertCountEqual(processes, expected)
        # The launcher execs in place. Wait for each pane PID to reach its final argv.
        deadline = time.monotonic() + 20
        while True:
            observed = {
                title: [os.fsdecode(arg) for arg in file.read_bytes().split(b"\0")[:-1]]
                for title, file in processes.items()
            }
            if observed == expected or time.monotonic() >= deadline:
                break
            time.sleep(0.1)
        self.assertEqual(observed, expected)

    def test_distinct_literal_options_are_sealed_for_seats_sharing_claude(self):
        executable = REPO / "adapters/claude/bin/workplace-adapt-claude"
        base = [str(executable), "--workplace-seat-v1", "--model", "sonnet"]
        self.catalog.write_text(self.catalog_text + f"claude : {json.dumps(base)}\n")
        options = [
            "-n",
            "S Core (L0)",
            "--tools",
            "Read,Write",
            "/core $HOME; $(date)",
            "",
            "λ",
        ]
        self.start("alpha").write_text(
            f"harness : claude\narguments : {json.dumps(options)}\n"
        )
        self.start("charlie").write_text("arguments : []\nharness : claude\n")
        plan = self.plan()
        self.assertEqual(plan["alpha"], base)
        self.assertEqual(plan["charlie"], base)
        manifest_path = self.config / "PLAN/manifest.json"
        manifest = json.loads(manifest_path.read_text())
        receipts = {entry["seat"][-1]: entry for entry in manifest["adapters"]}
        self.assertEqual(receipts["alpha"]["arguments"], options)
        self.assertNotIn("arguments", receipts["charlie"])
        self.assertEqual(receipts["alpha"]["path"], str(executable))
        self.assertEqual(
            receipts["alpha"]["capabilities"],
            dict(mail="manual", readiness="process", approvals="native"),
        )
        receipts["alpha"]["arguments"][0] = "changed"
        manifest_path.write_text(json.dumps(manifest))
        self.assertNotEqual(self.workplace("build", check=False).returncode, 0)

    def test_packaged_native_adapters_share_a_site_with_the_direct_shell(self):
        providers = {"alpha": "codex", "bravo": "agy", "charlie": "claude"}
        expected = {"shell": ["/bin/sh"]}
        catalog = []
        for seat, provider in providers.items():
            adapter = REPO / f"adapters/{provider}/bin/workplace-adapt-{provider}"
            expected[seat] = [str(adapter), "--workplace-seat-v1"]
            catalog.append(f"{provider} : {json.dumps(expected[seat])}\n")
            self.start(seat).write_text(f"harness : {provider}\n")
        self.catalog.write_text("".join(catalog))
        self.assertEqual(self.plan(), expected)
        manifest = json.loads((self.config / "PLAN/manifest.json").read_text())
        self.assertEqual(len(manifest["adapters"]), len(providers))
        for receipt in manifest["adapters"]:
            self.assertEqual(receipt["harness"], providers[receipt["seat"][-1]])
            self.assertEqual(
                receipt["capabilities"],
                {
                    "mail": "manual",
                    "readiness": "process",
                    "approvals": "native",
                },
            )

    def test_invalid_or_duplicate_seat_arguments_are_refused(self):
        for source, reason in (
            ("arguments : [123]\n", "JSON list of strings"),
            ("arguments : [bad]\n", "JSON list of strings"),
            ('arguments : ["bad\\u0000arg"]\n', "without NUL"),
            ("arguments : []\narguments : []\n", "E_PROGRAM_COUNT"),
        ):
            with self.subTest(source=source):
                self.start("alpha").write_text("harness : local-base\n" + source)
                self.plan(refused=reason)
        self.start("alpha").write_text("harness : local-base\n")
        self.start("shell").write_text('command : ["/bin/sh"]\narguments : []\n')
        self.plan(refused="E_ENSURE")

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
                "does : launch (context Directories.select-kind) notebook (context Harnesses.notebook)\n"
                "count : launch = 1",
            )
        )
        host.write_text(source)
        notebook = self.adapter("notebook", ["/usr/bin/true"])
        self.catalog.write_text(
            self.catalog_text + f"notebook : {json.dumps(notebook)}\n"
        )
        self.start("charlie").write_text("harness : notebook\n")
        self.assertEqual(self.plan()["charlie"], notebook)

    def test_api_modes_require_only_the_declared_provider(self):
        for layer in ("Access", "Runtime"):
            shutil.copyfile(
                REPO / f"layers/{layer}.typify", self.config / f"layers/{layer}.typify"
            )
        layers = ["Structure", "Access", "Agents", "Host", "Runtime"]
        (self.config / "workplace.json").write_text(
            json.dumps({"layers": [f"layers/{layer}.typify" for layer in layers]})
        )
        (self.programs / "WORKPLACE.typify").write_text("view : / = read-only\n")
        modes = {
            "alpha": ("claude-api", "ANTHROPIC_API_KEY"),
            "bravo": ("codex-api", "OPENAI_API_KEY"),
            "charlie": ("agy-api", "GEMINI_API_KEY"),
        }
        for seat, (mode, _) in modes.items():
            (self.start(seat).parent.parent / "RUNTIME.typify").write_text(
                f"auth : {mode}\n"
            )
        self.plan()
        seats = json.loads((self.config / "PLAN/view.json").read_text())["seats"]
        for seat in seats:
            key = seat["seat"][-1]
            names = [entry["name"] for entry in seat.get("expects", [])]
            self.assertEqual(names, [modes[key][1]] if key in modes else [])

    def test_direct_command_needs_no_catalog(self):
        self.catalog.unlink()
        for name in SEATS:
            (self.start(name).parent.parent / "DIRECTORIES.typify").write_text(
                "agent : none\ndirectory : work\n"
            )
            self.start(name).write_text('command : ["/bin/sh"]\n')
        self.assertEqual(self.plan(), {name: ["/bin/sh"] for name in SEATS})

    def test_none_cannot_select_a_harness(self):
        self.start("shell").write_text("harness : local-base\n")
        self.plan(refused="E_CONTEXT")

    def test_named_seat_cannot_bypass_adapter(self):
        self.start("alpha").write_text('command : ["/bin/sh"]\n')
        self.plan(refused="E_CONTEXT")

    def test_plan_refuses_bare_launch_and_retains_prior_plan(self):
        self.plan()
        manifest = self.config / "PLAN/manifest.json"
        previous = manifest.read_bytes()
        self.catalog.write_text(
            self.catalog_text.replace('"--workplace-seat-v1"', '"--wrong"')
        )
        self.plan(refused="--workplace-seat-v1")
        self.assertEqual(previous, manifest.read_bytes())

    def test_missing_and_broken_adapter(self):
        path = Path(self.base[0])
        desc = self.descriptor(path)
        original = json.loads(desc.read_bytes())
        for patch, reason in [
            ({"api": 2}, "integer api 1"),
            ({"api": True}, "integer api 1"),
            ({"harness": "other"}, "must name harness"),
            ({"capabilities": {"mail": "native", "readiness": "process"}}, "approvals"),
        ]:
            with self.subTest(patch=patch):
                desc.write_text(json.dumps({**original, **patch}))
                self.plan(refused=reason)
        desc.unlink()
        self.plan(refused="missing adapter descriptor")
        path.chmod(0o644)
        self.plan(refused="missing or not executable")
        path.unlink()
        self.plan(refused="missing or not executable")

    def test_site_preflight_projects_destination_dependencies_without_opening_them(
        self,
    ):
        Path(self.base[0]).unlink()
        programs = json.loads(self.workplace("plan", "--site-requirements").stdout)[
            "programs"
        ]
        for program in ("python3", self.base[0], self.coding[0]):
            self.assertIn(program, programs)

    def test_build_rechecks_edited_or_removed_package(self):
        self.plan()
        path = Path(self.base[0])
        path.write_text(path.read_text() + "# upgrade\n")
        result = self.workplace("build", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("adapter has changed since plan", result.stderr)
        path.unlink()
        result = self.workplace("build", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing or not executable", result.stderr)
        self.assertFalse((self.config / "BUILD").exists())

    def test_up_rechecks_descriptor_before_creating_a_pane(self):
        self.plan()
        self.workplace("build")
        path = self.descriptor(self.base[0])
        path.write_text(path.read_text() + "\n")
        result = self.workplace("up", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("adapter has changed since plan", result.stderr)
        self.assertFalse((self.config / "BUILD/RUN").exists())

    def test_used_name_requires_a_configured_command(self):
        self.catalog.write_text(f"coding : {json.dumps(self.coding)}\n")
        self.plan(refused="E_CONTEXT")

    def test_unknown_name_is_refused(self):
        self.start("alpha").write_text("harness : unregistered\n")
        self.plan(refused="E_FORM_NONE")

    def test_duplicate_mapping_is_refused(self):
        self.catalog.write_text(
            self.catalog_text + f"coding : {json.dumps(self.base)}\n"
        )
        self.plan(refused="E_PROGRAM_COUNT")

    def test_each_seat_chooses_one_start(self):
        for source in ("", "harness : coding\nharness : local-base\n"):
            with self.subTest(source=source):
                self.start("alpha").write_text(source)
                self.plan(refused="E_PROGRAM_COUNT")


class NativeAdapters(unittest.TestCase):
    providers = {
        "claude": ("ANTHROPIC_API_KEY", "CLAUDE_CONFIG_DIR"),
        "codex": ("OPENAI_API_KEY", "CODEX_HOME"),
        "agy": ("GEMINI_API_KEY", "XDG_CONFIG_HOME"),
    }

    def test_native_terminal_gets_exact_argv_and_keeps_its_process(self):
        args = ["--model", "name with spaces", "$(touch changed); $HOME", "", "λ"]
        for provider, (key, profile) in self.providers.items():
            with (
                self.subTest(provider=provider),
                tempfile.TemporaryDirectory() as directory,
            ):
                self.check_launch(Path(directory), provider, key, profile, args)

    def check_launch(self, root, provider, key, profile, args):
        adapter = REPO / f"adapters/{provider}/bin/workplace-adapt-{provider}"
        stub = root / provider
        stub.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys\n"
            "from pathlib import Path\n"
            "assert len({os.ttyname(fd) for fd in (0,1,2)}) == 1\n"
            "Path('receipt').write_text(json.dumps([os.getpid(), sys.argv[1:], "
            f"os.environ['HOME'], os.environ[{profile!r}], "
            f"os.environ[{key!r}]]))\n"
            "sys.exit(23)\n"
        )
        stub.chmod(0o755)
        env = {
            "PATH": f"{root}:/usr/bin",
            "HOME": str(root),
            profile: str(root / "profile"),
            key: "fixture",
        }
        master, slave = pty.openpty()
        try:
            with subprocess.Popen(
                [adapter, "--workplace-seat-v1", *args],
                cwd=root,
                env=env,
                stdin=slave,
                stdout=slave,
                stderr=slave,
            ) as child:
                self.assertEqual(child.wait(timeout=10), 23)
                self.assertEqual(
                    json.loads((root / "receipt").read_text()),
                    [
                        child.pid,
                        args,
                        str(root),
                        str(root / "profile"),
                        "fixture",
                    ],
                )
            self.assertFalse((root / "changed").exists())
        finally:
            os.close(master)
            os.close(slave)

    def test_bad_marker_and_absent_cli_have_distinct_exits(self):
        with tempfile.TemporaryDirectory() as empty:
            for provider in self.providers:
                adapter = REPO / f"adapters/{provider}/bin/workplace-adapt-{provider}"
                for args, code in (
                    ([], 2),
                    (["--wrong"], 2),
                    (["--workplace-seat-v1"], 127),
                ):
                    with self.subTest(provider=provider, args=args):
                        result = subprocess.run(
                            [adapter, *args],
                            env={"PATH": empty},
                            cwd=empty,
                            capture_output=True,
                            text=True,
                        )
                        self.assertEqual(result.returncode, code)
                        self.assertIn(f"workplace-adapt-{provider}:", result.stderr)


if __name__ == "__main__":
    unittest.main()
