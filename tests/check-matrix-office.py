"""Check an exported matrix office against Foundation and its shared formatter."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

FRAME = Path(__file__).resolve().parents[1]


def verify(method, foundation, seats):
    spec = importlib.util.spec_from_file_location(
        "site_format", foundation / "scripts/format-site.py"
    )
    site_format = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(site_format)
    formatter = method / "node_modules/.bin/formatter"
    reader = [
        "racket",
        str(Path(os.environ["FORMATTER_TYPIFY_SOURCE"]) / "src/main.rkt"),
    ]
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        config = root / "config"
        src = foundation / "config"
        for directory in ("layers", "programs", "floors"):
            shutil.copytree(src / directory, config / directory)
        imported = config / "offices/matrix"
        shutil.copytree(method / "workplace", imported, symlinks=True)
        doc = json.loads((src / "workplace.json").read_bytes())
        doc["offices"] = [{"source": "offices/matrix", "floor": "foundation"}]
        (config / "workplace.json").write_text(json.dumps(doc))
        (config / "programs/KINDS.typify").write_text("kind : claude\n")

        adapter = FRAME / "adapters/claude/bin/workplace-adapt-claude"
        catalog_argv = [str(adapter), "--workplace-seat-v1"]
        (config / "programs/HARNESSES.typify").write_text(
            "claude : " + json.dumps(catalog_argv) + "\n"
        )

        assembled = root / "assembled"
        assembled.mkdir()
        # This is the same assembly entry the public planner and starter formatter use.
        subprocess.run(
            [
                "bash",
                "-ec",
                'source "$1"; root="$2"; clone="$root/config"; assemble "$3"',
                "check-office",
                FRAME / "bin/workplace",
                root,
                assembled,
            ],
            check=True,
        )
        tree = assembled / "tree"
        layers = [Path("config") / name for name in doc["layers"]]
        programs = {
            path.relative_to(root): path.relative_to(root)
            for path in (config / "programs").rglob("*.typify")
        }
        fragment = imported / "STRUCTURE.typify"
        for path in imported.rglob("*.typify"):
            if path != fragment:
                assembled_path = Path("config/programs") / path.relative_to(imported)
                programs[assembled_path] = path.relative_to(root)
        fragment = fragment.relative_to(root)
        original = {
            path: (root / path).read_bytes()
            for path in [*layers, *programs.values(), fragment]
        }
        formatted = site_format.site_outputs(
            tree,
            formatter,
            reader,
            layers,
            programs,
            [(fragment, "foundation")],
            original,
        )
        changes = [str(p) for p in formatted if formatted[p] != original[p]]
        if changes:
            raise ValueError(f"shared formatter would change {', '.join(changes)}")

        names = {}
        for line in (imported / "STRUCTURE.typify").read_text().splitlines():
            if line.startswith("seat : "):
                name, address = line.removeprefix("seat : ").split(" = ")
                names[tuple(address.split(" / "))] = name
        seen = set()
        tails = {}
        for start in tree.glob("programs/OFFICE*/ROOM*/SEAT*/run/START.typify"):
            if start.is_relative_to(tree / "programs/OFFICE[home]"):
                continue
            lines = start.read_text().splitlines()
            if len(lines) != 2 or "harness : claude" not in lines:
                raise ValueError(
                    f"{start}: expected the Claude adapter and seat arguments"
                )
            options = next(line for line in lines if line.startswith("arguments : "))
            args = json.loads(options.removeprefix("arguments : "))
            name = args[args.index("-n") + 1]
            role = args[-1].split()[0].removeprefix("/")
            address = tuple(
                part.split("[", 1)[1][:-1]
                for part in start.relative_to(tree / "programs").parts[:3]
            )
            seat_key = address[2]
            room = start.parents[2].name
            paired = room in ("ROOM[cores]", "ROOM[discussion]")
            if paired:
                expected_role = "core" if room == "ROOM[cores]" else "analyst"
                effort = {"0": "xhigh", "1": "high", "2": "medium"}[seat_key[-1]]
            else:
                expected_role = (
                    "processor" if seat_key.startswith("processor-") else seat_key
                )
                effort = "xhigh"
            fixed = [
                "-n",
                name,
                "--model",
                "sonnet" if paired else "opus",
                "--effort",
                effort,
            ]
            if expected_role == "core":
                fixed += ["--tools", "Read,Write", "--"]
            if (
                args[:-1] != fixed
                or role != expected_role
                or name != names.get(address)
                or name in seen
                or not (method / ".claude/skills" / role / "SKILL.md").is_file()
            ):
                raise ValueError(
                    f"{start}: invalid role, model, effort or tool selection"
                )
            seat_root = start.parent.parent
            cwd = (seat_root / "DIRECTORIES.typify").read_text().splitlines()
            if (
                "agent : claude" not in cwd
                or f"directory : matrices/{method.name}" not in cwd
            ):
                raise ValueError(
                    f"{seat_root}: missing method working directory or agent kind"
                )
            seen.add(name)
            tails[address] = args
        if len(seen) != seats:
            raise ValueError(f"expected {seats} seats, found {len(seen)}")
        (root / "matrices" / method.name).mkdir(parents=True)
        (root / "seats/shell").mkdir(parents=True)
        subprocess.run(
            [FRAME / "bin/workplace", "plan", "--no-inventory"],
            env=dict(
                os.environ, WORKPLACE_ROOT=str(root), WORKPLACE_CONFIG=str(config)
            ),
            check=True,
        )
        manifest = json.loads((config / "PLAN/manifest.json").read_bytes())
        receipts = manifest["adapters"]
        expected = set(names)
        if (
            {tuple(r["seat"]) for r in receipts} != expected
            or len(receipts) != seats
            or any(
                r["path"] != str(adapter)
                or r["harness"] != "claude"
                or r.get("arguments") != tails[tuple(r["seat"])]
                for r in receipts
            )
        ):
            raise ValueError(
                "the plan must admit the dedicated Claude adapter for every imported seat"
            )
        print(
            f"{len(seen)} distinct launches and project skills checked in the formatted Foundation site"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "method",
        type=Path,
        help="checkout with its repository name, e.g. simulation-matrix",
    )
    parser.add_argument("foundation", type=Path)
    parser.add_argument("--seats", type=int, required=True)
    args = parser.parse_args()
    verify(args.method.absolute(), args.foundation.resolve(), args.seats)
