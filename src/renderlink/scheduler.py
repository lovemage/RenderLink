"""Probe the actual H.264 pipelines and select one serial queue per machine."""

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .transport import Worker, ps

FF = "$ff=Join-Path $HOME 'RenderLink/tools/ffmpeg.exe'\n"
PROBE = Path(__file__).with_name("probe.ps1").read_text(encoding="utf8")
TARGETS = ("auto", "cpu", "gpu", "local", "worker")
BOOT_WARNING = (
    "SSH on the worker starts manually, so after a restart the worker stays offline. "
    "On the worker, re-run renderlink setup option 2 as administrator, "
    "or run Set-Service sshd -StartupType Automatic in an elevated PowerShell."
)


def inspect(worker=None):
    try:
        data = (
            worker.shell(FF + PROBE)
            if worker
            else ps("$ff=(Get-Command ffmpeg.exe).Source\n" + PROBE)
        )
        return json.loads(data)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        return {"error": str(exc), "encoders": []}


def discover(target="auto"):
    worker = Worker.configured() if target in ("auto", "worker") else None
    with ThreadPoolExecutor(max_workers=2) as pool:
        future = pool.submit(inspect, worker) if worker else None
        local = inspect() if target != "worker" else None
        remote = future.result() if future else None
    if remote and remote.get("ssh_autostart") is False:
        remote["warning"] = BOOT_WARNING
    return worker, {"local": local, "worker": remote}


def routes(nodes, target, quality="high"):
    choices = []
    for name, node in nodes.items():
        if not node or (target == "worker" and name != "worker"):
            continue
        if name == "worker" and target not in ("auto", "worker"):
            continue
        encoders = [
            e
            for e in node["encoders"]
            if (target != "cpu" or e == "libx264")
            and (target != "gpu" or e != "libx264")
            and (quality != "master" or e == "libx264")
        ]
        if not encoders or (target == "auto" and node["free_gib"] < 2):
            continue
        choices.append((name, encoders[0]))
    if not choices:
        raise RuntimeError(
            "No eligible encoder or insufficient free RAM. Check doctor and --target."
        )
    # Hardware before CPU, local before network at equal rank.
    return sorted(choices, key=lambda pair: (pair[1] == "libx264", pair[0] == "worker"))
