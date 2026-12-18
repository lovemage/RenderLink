"""One explicitly paired Windows worker. User filenames never enter remote commands."""

import base64
import ctypes
import ipaddress
import json
import os
import re
import subprocess
import sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)
CHECKOUT = Path(__file__).resolve().parents[2]
# A pip, uv tool or uvx install keeps pairing state outside its replaceable environment.
INSTALLED = not FROZEN and not (CHECKOUT / "renderlink.py").is_file()
ROOT = Path(sys.executable).parent if FROZEN else CHECKOUT
STATE = Path.home() / ".renderlink" if INSTALLED else ROOT / ".renderlink"
KEY = Path.home() / ".ssh" / "renderlink_ed25519"


def ssh_environment():
    # MCP launchers may omit ProgramData, required by Windows OpenSSH.
    env = os.environ.copy()
    if os.name == "nt" and "PROGRAMDATA" not in os.environ:
        path = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 0x23, None, 0, path) == 0:
            env["PROGRAMDATA"] = path.value
    return env


def run(args, timeout=60):
    p = subprocess.run(
        args,
        stdin=subprocess.DEVNULL,
        env=ssh_environment(),
        capture_output=True,
        timeout=timeout,
        check=False,
    )
    if p.returncode:
        msg = p.stderr.decode("utf8", "replace").strip()
        raise RuntimeError(f"{args[0]} exited {p.returncode}: {msg[-1200:]}")
    return p.stdout.decode("utf8", "replace").strip()


def ps(script, prefix=None, timeout=60):
    head = "$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);\n"
    code = base64.b64encode((head + script).encode("utf-16le")).decode()
    return run(
        [
            *(prefix or []),
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-OutputFormat",
            "Text",
            "-EncodedCommand",
            code,
        ],
        timeout,
    )


class Worker:
    def __init__(self, host, user="renderlink"):
        ip = ipaddress.IPv4Address(host)
        if not any(
            ip in ipaddress.IPv4Network(cidr)
            for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
        ):
            raise ValueError("Use a private LAN IPv4 address")
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]{0,19}", user):
            raise ValueError("Invalid worker username")
        self.dest = f"{user}@{ip}"
        self.options = [
            "-F",
            "none",
            "-o",
            f'UserKnownHostsFile="{(STATE / "known_hosts").as_posix()}"',
            "-o",
            "GlobalKnownHostsFile=none",
            "-o",
            "StrictHostKeyChecking=yes",
            "-o",
            "HostKeyAlgorithms=ssh-ed25519",
            "-o",
            "ConnectTimeout=6",
            "-o",
            "IdentitiesOnly=yes",
            "-o",
            "BatchMode=yes",
            "-i",
            str(KEY),
        ]

    @classmethod
    def configured(cls):
        path = STATE / "config.json"
        if path.is_file():
            return cls(**json.loads(path.read_text(encoding="utf-8-sig")))
        return None

    def shell(self, script, timeout=60):
        return ps(script, ["ssh", "-T", *self.options, self.dest], timeout)

    def copy(self, local, relative, upload=False):
        paths = [str(local.resolve()), self.dest + ":" + relative]
        run(["scp", *self.options, *(paths if upload else paths[::-1])], 7200)
