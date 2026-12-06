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
        programs = [
            Path("config") / p.relative_to(tree)
            for p in (tree / "programs").rglob("*.typify")
        ]
        original = {p: (root / p).read_bytes() for p in layers}
        original.update(
            {p: (tree / p.relative_to("config")).read_bytes() for p in programs}
        )
        formatted = site_format.site_outputs(
            tree, formatter, reader, layers, programs, original
        )
        changes = [str(p) for p in formatted if formatted[p] != original[p]]
        if changes:
            raise ValueError(f"shared formatter would change {', '.join(changes)}")

        seen = set()
        for start in tree.glob("programs/OFFICE*/ROOM*/SEAT*/run/START.typify"):
            if start.is_relative_to(tree / "programs/OFFICE[home]"):
                continue
            command = json.loads(start.read_text().removeprefix("command : "))
            name = command[command.index("-n") + 1]
            role = command[-1].split()[0].removeprefix("/")
            if (
                command[0] != "claude"
                or name in seen
                or not (method / ".claude/skills" / role / "SKILL.md").is_file()
            ):
                raise ValueError(f"{start}: invalid role launch")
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
        if len(seen) != seats:
            raise ValueError(f"expected {seats} seats, found {len(seen)}")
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
