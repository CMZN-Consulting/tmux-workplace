"""Compose site-selected office programs in the assembler's private tree."""

import json
import re
import sys
from pathlib import Path

KEY = r"[A-Za-z0-9][A-Za-z0-9_-]*"
NAME = r"[A-Za-z0-9][A-Za-z0-9 ()_-]*"


def program(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"{path}: expected a regular program file")
    data = path.read_bytes()
    if not data.endswith(b"\n") or any(
        c in data for c in (b"\x00", b"\r", b"\xef\xbb\xbf")
    ):
        raise ValueError(f"{path}: expected UTF-8 lines terminated by LF")
    return data.decode("utf-8")


def compose(site, destination):
    config = json.loads((site / "workplace.json").read_text())
    floors = {
        entry["key"]
        for entry in config.get("floors", [])
        if entry["houses"] == "offices"
    }
    imports = config["offices"]
    if not isinstance(imports, list):
        raise ValueError("workplace.json offices must be a list")
    structure_path = destination / "STRUCTURE.typify"
    if not imports:
        return []
    local_structure = structure_path.read_text() if structure_path.exists() else ""
    if local_structure and not local_structure.endswith("\n"):
        local_structure += "\n"
    seen = set(
        re.findall(rf"^office : ({KEY}) = ", local_structure, flags=re.MULTILINE)
    )
    pieces = [local_structure]
    inputs = []
    for entry in imports:
        if not isinstance(entry, dict) or set(entry) != {"source", "floor"}:
            raise ValueError("each office export needs source and floor")
        source, floor = entry["source"], entry["floor"]
        if not isinstance(floor, str) or floor not in floors:
            raise ValueError(f"office export floor {floor!r} must house offices")
        if not isinstance(source, str) or not re.fullmatch(rf"offices/{KEY}", source):
            raise ValueError(f"office source must be offices/KEY: {source!r}")
        package = site / source
        if package.resolve() != package or not package.is_dir():
            raise ValueError(
                f"{package}: expected a site-local directory without symlinks"
            )

        fragment = package / "STRUCTURE.typify"
        lines = program(fragment).splitlines()
        head = (
            re.fullmatch(rf"office : ({KEY}) = ({NAME})", lines[0]) if lines else None
        )
        if not head:
            raise ValueError(f"{fragment}: first line must declare one office")
        key = head[1]
        # An office cannot contribute rooms or seats to a peer.
        for number, row in enumerate(lines[1:], 2):
            if not (
                re.fullmatch(rf"room : {key} / {KEY} = {NAME} : {KEY}", row)
                or re.fullmatch(rf"seat : {NAME} = {key} / {KEY} / {KEY}", row)
            ):
                raise ValueError(
                    f"{fragment}:{number}: expected a room or seat in {key}"
                )
        office = f"OFFICE[{key}]"
        if {path.name for path in package.iterdir()} != {"STRUCTURE.typify", office}:
            raise ValueError(f"{package}: expected STRUCTURE.typify and {office}")
        subtree = package / office
        if subtree.is_symlink() or not subtree.is_dir():
            raise ValueError(f"{subtree}: expected an office directory")
        if key in seen:
            raise ValueError(f"{office}: office already defined in this site")
        seen.add(key)
        inputs.append(fragment.relative_to(site))
        pieces.append("\n".join([lines[0] + " : " + floor, *lines[1:]]) + "\n")

        def copy_tree(folder):
            children = sorted(folder.iterdir())
            if not children:
                raise ValueError(f"{folder}: empty export directory")
            for child in children:
                target = destination / child.relative_to(package)
                if child.is_symlink() or any(
                    ord(c) < 32 or ord(c) == 127 for c in child.name
                ):
                    raise ValueError(
                        f"{child}: links and control characters are refused"
                    )
                if child.is_dir():
                    copy_tree(child)
                elif child.suffix == ".typify":
                    if target.exists():
                        raise ValueError(
                            f"{target.relative_to(destination)}: program already supplied by site or export"
                        )
                    content = program(child)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(content.encode("utf-8"))
                    inputs.append(child.relative_to(site))
                else:
                    raise ValueError(
                        f"{child}: only Typify program files belong in an office"
                    )

        copy_tree(subtree)
    structure_path.write_bytes("".join(pieces).encode("utf-8"))
    return inputs


if __name__ == "__main__":
    try:
        for path in compose(Path(sys.argv[1]), Path(sys.argv[2])):
            sys.stdout.buffer.write(bytes(path) + b"\x00")
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"workplace: office exports: {error}")
