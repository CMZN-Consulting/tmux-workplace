"""Read-only, HQ-side preflight for an inventory of workplace sites."""

import concurrent.futures
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

FRAME = Path(__file__).resolve().parents[1]
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
VERSION = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?([a-z]?)")
SSH_OPTIONS = [
    "BatchMode=yes",
    "PreferredAuthentications=publickey",
    "IdentitiesOnly=yes",
    "StrictHostKeyChecking=yes",
    "UpdateHostKeys=no",
    "ForwardAgent=no",
    "ClearAllForwardings=yes",
    "ForwardX11=no",
    "PermitLocalCommand=no",
    "ControlPath=none",
    "ConnectTimeout=6",
    "ConnectionAttempts=1",
    "ServerAliveInterval=5",
    "ServerAliveCountMax=1",
]


def run(args, **kwargs):
    return subprocess.run(args, capture_output=True, text=True, timeout=30, **kwargs)


def word(value, what):
    if not isinstance(value, str) or not NAME.fullmatch(value):
        raise ValueError(f"invalid {what}: {value!r}")
    return value


def path_string(value, what):
    if (
        not isinstance(value, str)
        or not value
        or any(ord(c) < 32 or ord(c) == 127 for c in value)
    ):
        raise ValueError(f"invalid {what}")
    return value


def endpoint(value):
    user, sep, host = path_string(value, "endpoint").rpartition("@")
    if sep:
        word(user, "SSH user")
    if ":" in host:
        if host.startswith("[") != host.endswith("]"):
            raise ValueError(f"unbalanced brackets in SSH endpoint {value!r}")
        host = str(ipaddress.IPv6Address(host[1:-1] if host.startswith("[") else host))
        return user + sep + host, user + sep + "[" + host + "]"
    word(host, "SSH host or alias")
    return value, value


def check_fields(obj, allowed, what):
    if not isinstance(obj, dict) or set(obj) - set(allowed):
        raise ValueError(f"invalid fields in {what} (allowed: {', '.join(allowed)})")


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate inventory field {key!r}")
        result[key] = value
    return result


def display_name(value, what):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError(f"invalid {what}: {value!r}")
    return value


def load_inventory(file):
    doc = json.loads(file.read_text(), object_pairs_hook=unique_fields)
    check_fields(doc, ("hq", "plans", "sites", "ssh_config"), "inventory")
    if (
        not isinstance(doc.get("plans"), dict)
        or not isinstance(doc.get("sites"), list)
        or not doc["sites"]
    ):
        raise ValueError("inventory needs plans and at least one site")
    base = file.parent
    plans = {}
    for key, spec in doc["plans"].items():
        display_name(key, "plan name")
        if isinstance(spec, str):
            root = (base / path_string(spec, "plan directory")).resolve()
            config = root if (root / "workplace.json").is_file() else root / "config"
        else:
            check_fields(spec, ("root", "config"), "plan")
            root = (base / path_string(spec.get("root"), "plan root")).resolve()
            config = (base / path_string(spec.get("config"), "plan config")).resolve()
        if not (config / "workplace.json").is_file() or not config.is_relative_to(root):
            raise ValueError(
                f"{key}: expected a site configuration beneath the plan root"
            )
        plans[key] = (root, config)
    options = []
    if "ssh_config" in doc:
        config = (base / path_string(doc["ssh_config"], "SSH config")).resolve(
            strict=True
        )
        options += ["-F", str(config)]
    for option in SSH_OPTIONS:
        options += ["-o", option]
    for site in doc["sites"]:
        check_fields(
            site, ("endpoint", "plan", "name", "directory", "identity", "port"), "site"
        )
        endpoint(site.get("endpoint"))
        if display_name(site.get("plan"), "plan reference") not in plans:
            raise ValueError(f"{site['endpoint']}: unknown plan {site['plan']}")
        if "name" in site:
            display_name(site["name"], "site name")
        if "directory" in site:
            destination = Path(path_string(site["directory"], "destination directory"))
            if not destination.is_absolute() or ".." in destination.parts:
                raise ValueError(
                    f"{site['endpoint']}: directory must be absolute with no '..' components"
                )
        if site["endpoint"] == "local" and ("identity" in site or "port" in site):
            raise ValueError("the local site does not use SSH")
        if "identity" in site:
            identity = (base / path_string(site["identity"], "identity file")).resolve(
                strict=True
            )
            if not identity.is_file() or not os.access(identity, os.R_OK):
                raise ValueError(f"{site['endpoint']}: unreadable SSH identity")
            site["identity"] = str(identity)
        if "port" in site and (
            type(site["port"]) is not int or not 1 <= site["port"] <= 65535
        ):
            raise ValueError("invalid SSH port")
    if sum(s["endpoint"] == "local" for s in doc["sites"]) != 1:
        raise ValueError("run on HQ and declare exactly one local endpoint")
    if "hq" in doc or len(doc["sites"]) != 1:
        display_name(doc.get("hq"), "HQ reference")
    return doc, plans, options


def requirements(source):
    root, config = source
    result = subprocess.run(
        [FRAME / "bin/workplace", "plan", "--site-requirements"],
        env={
            **os.environ,
            "WORKPLACE_ROOT": str(root),
            "WORKPLACE_CONFIG": str(config),
        },
        text=True,
        capture_output=True,
        timeout=300,
    )
    if result.returncode:
        raise ValueError(result.stderr.strip() or "could not compile plan requirements")
    return json.loads(result.stdout)


def version_tuple(text):
    match = VERSION.search(text)
    if not match:
        raise ValueError(f"unrecognized version {text!r}")
    major, minor, patch, suffix = match.groups()
    return int(major), int(minor), int(patch or 0), suffix


def probe(site, options, needs, local_config):
    host, scp_host = endpoint(site["endpoint"])
    remote = host != "local"
    options = options.copy()
    if "identity" in site:
        options += ["-i", site["identity"]]
    if "port" in site:
        options += ["-o", f"Port={site['port']}"]
    commands = [
        "remote=" + ("yes" if remote else "no"),
        "destination="
        + shlex.quote(site.get("directory", "" if remote else str(local_config))),
        "programs=(" + shlex.join(needs["programs"]) + ")",
        "versioned=(" + shlex.join(needs["minimum"]) + ")",
        (FRAME / "libexec/site-probe.bash").read_text(),
    ]
    args = ["ssh", *options, "-T", "--", host, "bash -s"] if remote else ["bash", "-s"]
    observed, issues, versions, checksum = "", [], {}, ""
    result = run(args, input="\n".join(commands))
    lines = result.stdout.splitlines()
    for line in lines:
        fields = line.split("\t")
        if len(fields) == 2 and fields[0] == "hostname":
            observed = word(fields[1], "observed hostname")
        elif len(fields) == 2 and fields[0] == "problem":
            issues.append(fields[1])
        elif len(fields) == 3 and fields[0] == "version":
            versions[fields[1]] = fields[2]
        elif len(fields) == 2 and fields[0] == "transfer":
            checksum = fields[1]
    if result.returncode or lines[-1:] != ["complete"] or not observed:
        issues.append(result.stderr.strip() or "host probe did not complete")
        return observed, issues
    for program, minimum in needs["minimum"].items():
        if program not in versions:
            if "missing " + program not in issues:
                issues.append(f"{program} did not report its version")
        elif version_tuple(versions[program]) < version_tuple(minimum):
            issues.append(f"{versions[program]} is below {minimum}")
    if remote:
        with tempfile.NamedTemporaryFile() as downloaded:
            transfer = run(
                ["scp", "-qB", *options, "--", scp_host + ":/bin/sh", downloaded.name]
            )
            if transfer.returncode:
                issues.append(
                    "SCP read failed: "
                    + (transfer.stderr.strip() or str(transfer.returncode))
                )
            elif hashlib.sha256(downloaded.read()).hexdigest() != checksum:
                issues.append("SCP bytes differ from the SSH checksum")
    return observed, issues


def main(file):
    inventory, plans, options = load_inventory(Path(file).resolve())
    sites = inventory["sites"]
    sources = {plans[site["plan"]] for site in sites}
    with concurrent.futures.ThreadPoolExecutor() as pool:
        compiled = {source: pool.submit(requirements, source) for source in sources}

        def check(site):
            source = plans[site["plan"]]
            try:
                return probe(site, options, compiled[source].result(), source[1])
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                return "", [str(error)]

        results = list(pool.map(check, sites))
    names = [s.get("name") or observed for s, (observed, _) in zip(sites, results)]
    success = True
    for site, name, (_, issues) in zip(sites, names, results):
        local = site["endpoint"] == "local"
        if name and names.count(name) > 1:
            others = ", ".join(s["endpoint"] for s, n in zip(sites, names) if n == name)
            issues.append(f"duplicate site name {name}: {others}")
        if local and name and inventory.get("hq", name) != name:
            issues.append("hq must name the local endpoint")
        success = success and not issues
        label = (name or site["endpoint"]) + (" (HQ)" if local else "")
        reason = "  " + "; ".join(issues) if issues else ""
        print(f"{'FAIL' if issues else 'OK'}  {label} [{site['plan']}]{reason}")
    return 0 if success else 1


if __name__ == "__main__":
    if sys.version_info < (3, 9):
        sys.exit("workplace: site preflight needs Python 3.9 or later on HQ")
    try:
        sys.exit(main(sys.argv[1]))
    except (OSError, ValueError) as error:
        sys.exit(f"workplace: {error}")
