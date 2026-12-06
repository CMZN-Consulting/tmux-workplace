"""Inspect a site's chosen launch adapters without running their programs."""

import hashlib
import json
import os
from pathlib import Path
import sys


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON member {key!r}")
        result[key] = value
    return result


def file_digest(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect(path, name):
    if not os.path.isfile(path) or not os.access(path, os.X_OK):
        raise ValueError(f"adapter is missing or not executable: {path}")
    metadata = Path(path + ".json")
    if not metadata.is_file():
        raise ValueError(f"missing adapter descriptor: {metadata}")
    with metadata.open("rb") as source:
        data = source.read(65537)
    if len(data) > 65536:
        raise ValueError(f"adapter descriptor exceeds 64 KiB: {metadata}")
    desc = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object)
    if (
        not isinstance(desc, dict)
        or type(desc.get("api")) is not int
        or desc["api"] != 1
    ):
        raise ValueError(f"adapter descriptor needs integer api 1: {metadata}")
    if desc.get("harness") != name:
        raise ValueError(f"adapter descriptor must name harness {name!r}: {metadata}")
    caps = desc.get("capabilities")
    for key, values in (
        ("mail", ("manual", "native")),
        ("readiness", ("process", "native")),
        ("approvals", ("none", "native")),
    ):
        if not isinstance(caps, dict) or caps.get(key) not in values:
            raise ValueError(f"adapter descriptor needs {key} in {values}: {metadata}")
    return {
        "path": path,
        "harness": name,
        "api": 1,
        "capabilities": caps,
        "executableSha256": file_digest(path),
        "descriptorSha256": hashlib.sha256(data).hexdigest(),
    }


def literal_argv(arguments):
    return isinstance(arguments, list) and all(
        isinstance(word, str) and "\x00" not in word for word in arguments
    )


def selected_launches(plan):
    selections = {
        tuple(row["key"]): row["value"] for row in plan["state"]["seat-adapters"]
    }
    starts = {}
    for program in plan["programs"]:
        for entry in program["plan"]:
            term = entry["term"] if isinstance(entry, dict) else entry
            if term[0] == "start":
                starts[tuple(term[1:4])] = term[5]
    if selections.keys() != starts.keys():
        raise ValueError(
            "adapter selections must cover exactly the planned seat starts"
        )
    tails = {}
    for row in plan["state"].get("seat-arguments", []):
        seat = tuple(row["key"])
        if seat not in selections or selections[seat][0] == "none":
            raise ValueError(f"{'/'.join(seat)}: arguments require a named adapter")
        if seat in tails or len(row["value"]) != 1:
            raise ValueError(f"{'/'.join(seat)}: expected one seat argument list")
        try:
            tail = json.loads(row["value"][0])
        except (ValueError, TypeError):
            tail = None
        if not literal_argv(tail):
            raise ValueError(
                f"{'/'.join(seat)}: arguments must be a JSON list of strings without NUL"
            )
        tails[seat] = tail
    for seat, (name, arguments) in sorted(selections.items()):
        if starts[seat] != arguments:
            raise ValueError(
                f"{'/'.join(seat)}: adapter argv differs from the planned start"
            )
        if name == "none":
            continue
        argv = json.loads(arguments)
        if (
            not literal_argv(argv)
            or len(argv) < 2
            or not argv[0].startswith("/")
            or any(part in ("", ".", "..") for part in argv[0].split("/")[1:])
            or argv[1] != "--workplace-seat-v1"
        ):
            raise ValueError(
                f"{'/'.join(seat)}: harness {name!r} requires an absolute adapter path"
                ' followed by "--workplace-seat-v1"'
            )
        yield seat, name, argv[0], tails.get(seat, [])


def snapshot(plan, view):
    views = {tuple(row["seat"]): row for row in view.get("seats", [])}
    receipts = []
    packages = {}
    for seat, name, path, tail in selected_launches(plan):
        key = (path, name)
        if key not in packages:
            packages[key] = inspect(*key)
        receipt = packages[key]
        seat_view = views.get(seat, {})
        if receipt["capabilities"]["mail"] == "manual" and (
            seat_view.get("wake") or seat_view.get("clientNotice")
        ):
            raise ValueError(
                f"{'/'.join(seat)}: manual adapter mail conflicts with an automatic wake or notice"
            )
        per_seat = dict(receipt, seat=list(seat))
        if tail:
            per_seat["arguments"] = tail
        receipts.append(per_seat)
    return receipts


def verify(receipts):
    packages = {}
    for expected in receipts:
        if not literal_argv(expected.pop("arguments", [])):
            raise ValueError("invalid sealed seat arguments")
        key = (expected["path"], expected["harness"])
        if key not in packages:
            packages[key] = inspect(*key)
        if dict(packages[key], seat=expected["seat"]) != expected:
            raise ValueError(
                f"{'/'.join(expected['seat'])}: adapter has changed since plan: {key[0]}"
            )


if __name__ == "__main__":
    try:
        if sys.argv[1] == "snapshot":
            plan = json.loads(Path(sys.argv[2]).read_bytes())
            with open(sys.argv[3], "rb") as f:
                view = json.loads(f.read() or b"{}")
            print(json.dumps(snapshot(plan, view), sort_keys=True))
        elif sys.argv[1] == "requirements":
            plan = json.loads(Path(sys.argv[2]).read_bytes())
            print(
                json.dumps(sorted({path for _, _, path, _ in selected_launches(plan)}))
            )
        elif sys.argv[1] == "verify":
            verify(json.load(sys.stdin))
        else:
            raise ValueError("unknown adapter validation command")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        sys.exit(f"workplace: {exc}")
