"""Exercise the HQ preflight over four private loopback SSH endpoints."""

import getpass
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import socket
import subprocess
import tempfile
import time
import unittest

FRAME = Path(__file__).resolve().parents[1]
TOOLS = "bash cat cp env flock hostname jq mkdir mktemp rm setpriv sha256sum stat timeout".split()


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def snapshot(root):
    return {
        str(path.relative_to(root)): (
            path.stat().st_ino,
            path.stat().st_mtime_ns,
            hashlib.sha256(path.read_bytes()).digest() if path.is_file() else None,
        )
        for path in root.rglob("*")
    }


class Sites(unittest.TestCase):
    def test_refusal_and_retry(self):
        with tempfile.TemporaryDirectory(prefix="site-fixture-") as directory:
            tmp = Path(directory)
            config = tmp / "source/config"
            config.mkdir(parents=True)
            shutil.copytree(FRAME / "layers", config / "layers")
            layers = [
                f"layers/{name}.typify" for name in ("Structure", "Agents", "Host")
            ]
            write(config / "workplace.json", json.dumps({"layers": layers}))
            write(config / "tmux.conf", "")
            program = config / "programs"
            write(
                program / "STRUCTURE.typify",
                "office : home = Home\nroom : home / main = Main : tiled\nseat : Shell = home / main / sh\n",
            )
            seat = program / "OFFICE[home]/ROOM[main]/SEAT[sh]"
            write(
                seat / "DIRECTORIES.typify", "agent : none\ndirectory : seats/shell\n"
            )
            write(seat / "run/START.typify", 'command : ["bash"]\n')
            write(config / "PLAN/sentinel", "previous plan\n")
            write(tmp / "source/seats/shell/.keep", "")

            clients = tmp / "ssh_config"
            ports = []
            sockets = [socket.socket() for _ in range(4)]
            for sock in sockets:
                sock.bind(("127.0.0.1", 0))
                ports.append(sock.getsockname()[1])
            for sock in sockets:
                sock.close()
            for key in ("host", "identity"):
                subprocess.run(
                    ["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", tmp / key],
                    check=True,
                )

            # The probe only runs tmux -V. A controlled binary makes the version and absence deterministic.
            available = tmp / "bins"
            available.mkdir()
            for tool in TOOLS:
                (available / tool).symlink_to(shutil.which(tool))
            tmux = available / "tmux"
            write(tmux, '#!/bin/sh\ntest "$1" = -V && echo "tmux 3.5a"\n')
            tmux.chmod(0o755)
            limited = tmp / "limited"
            limited.mkdir()
            for tool in TOOLS:
                (limited / tool).symlink_to(available / tool)
            server = [
                "ListenAddress 127.0.0.1",
                *[f"Port {port}" for port in ports],
                f"HostKey {tmp}/host",
                f"AuthorizedKeysFile {tmp}/identity.pub",
                f"PidFile {tmp}/sshd.pid",
                "PasswordAuthentication no",
                "KbdInteractiveAuthentication no",
                "StrictModes no",
                "UsePAM no",
                "Subsystem sftp internal-sftp",
            ]
            hostkey = " ".join((tmp / "host.pub").read_text().split()[:2])
            client_lines = [
                "Host *",
                f"  User {getpass.getuser()}",
                f"  UserKnownHostsFile {tmp}/known",
            ]
            known = []
            sites = [{"name": "desk", "endpoint": "local", "plan": "shared"}]
            for i, port in enumerate(ports, 1):
                name = f"node{i}"
                known.append(f"[127.0.0.1]:{port} {hostkey}")
                client_lines += [f"Host {name}", "  HostName 127.0.0.1"]
                bindir = limited if i == 4 else available
                # Only the probe's noninteractive Bash reads this file. SFTP uses the real internal subsystem.
                startup = tmp / f"environment-{i}"
                write(startup, f"export PATH={shlex.quote(str(bindir))}\n")
                server += [f"Match LocalPort {port}", f"    SetEnv BASH_ENV={startup}"]
                sites.append(
                    {
                        "name": name,
                        "endpoint": name,
                        "plan": "shared",
                        "identity": "identity",
                        "port": port,
                    }
                )
            write(clients, "\n".join(client_lines) + "\n")
            write(tmp / "known", "\n".join(known) + "\n")
            write(tmp / "server", "\n".join(server) + "\n")
            for site in sites:
                dest = tmp / "targets" / site.get("name")
                write(dest / "BUILD/receipt", "previous build\n")
                site["directory"] = str(dest)
            inventory = {
                "hq": "desk",
                "plans": {"shared": "source"},
                "sites": sites,
                "ssh_config": "ssh_config",
            }
            file = tmp / "sites.json"
            write(file, json.dumps(inventory))
            previous = snapshot(tmp / "targets"), snapshot(config)
            env = dict(
                os.environ, PATH=str(available) + os.pathsep + os.environ["PATH"]
            )

            def check():
                result = subprocess.run(
                    [FRAME / "bin/workplace", "build", "--check-sites", file],
                    text=True,
                    capture_output=True,
                    env=env,
                    timeout=150,
                )
                self.assertEqual(
                    previous, (snapshot(tmp / "targets"), snapshot(config))
                )
                return result

            with (tmp / "sshd.log").open("w+") as log:
                daemon = subprocess.Popen(
                    [shutil.which("sshd"), "-D", "-e", "-f", tmp / "server"], stderr=log
                )
                try:
                    for _ in range(100):
                        if (tmp / "sshd.pid").exists() or daemon.poll() is not None:
                            break
                        time.sleep(0.05)
                    log.seek(0)
                    self.assertIsNone(daemon.poll(), log.read())
                    failed = check()
                    self.assertEqual(
                        failed.returncode, 1, failed.stderr + failed.stdout
                    )
                    self.assertEqual(failed.stdout.count("OK  "), 4, failed.stdout)
                    self.assertIn("FAIL  node4 [shared]  missing tmux", failed.stdout)
                    (limited / "tmux").symlink_to(tmux)
                    green = check()
                    self.assertEqual(green.returncode, 0, green.stderr + green.stdout)
                    self.assertEqual(green.stdout.count("OK  "), 5)

                    # Without explicit names, two aliases of this machine report the same hostname.
                    del sites[1]["name"], sites[2]["name"]
                    write(file, json.dumps(inventory))
                    collision = check()
                    self.assertEqual(collision.returncode, 1)
                    self.assertEqual(
                        collision.stdout.count("duplicate site name"),
                        2,
                        collision.stdout,
                    )
                    self.assertIn("node1, node2", collision.stdout)
                finally:
                    daemon.terminate()
                    daemon.wait(timeout=10)

            # A local-only inventory needs neither an SSH server nor an explicit name or HQ selector.
            write(
                file,
                json.dumps(
                    {
                        "plans": {"shared": "source"},
                        "sites": [{"endpoint": "local", "plan": "shared"}],
                    }
                ),
            )
            single = check()
            self.assertEqual(single.returncode, 0, single.stderr + single.stdout)
            self.assertEqual(
                single.stdout.strip(), f"OK  {socket.gethostname()} (HQ) [shared]"
            )


if __name__ == "__main__":
    unittest.main()
