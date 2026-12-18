"""Interactive Windows setup. Passwords stay in native net.exe and ssh.exe prompts."""

import base64
import ctypes
import hashlib
import json
import re
import shutil
import socket
import subprocess
import sys
import uuid
from pathlib import Path

from .jobs import digest
from .transport import INSTALLED, KEY, ROOT, STATE, Worker, ps, run


def yes(question):
    return input(question + " [y/N] ").strip().lower() == "y"


def script(name):
    return Path(__file__).with_name(name + ".ps1").read_text(encoding="utf8")


def worker_setup():
    if not ctypes.windll.shell32.IsUserAnAdmin():
        raise RuntimeError("Run the worker setup as Administrator on the handheld.")
    host = input("Main PC LAN IPv4: ").strip()
    Worker(host)
    print("Install and auto-start OpenSSH Server. Allow TCP 22 from", host)
    print("Existing firewall rules may allow other devices. Use a trusted network.")
    if not yes("Continue and create a standard RenderLink account if missing?"):
        return
    if subprocess.run(
        ["net.exe", "user", "RenderLink"], capture_output=True, check=False
    ).returncode:
        print("Set a new strong RenderLink password twice. Input is hidden.")
        subprocess.run(["net.exe", "user", "RenderLink", "*", "/add"], check=True)
    else:
        print("Existing account kept. Verify it is a standard local user.")
    awake_ac = yes(
        "Never sleep while plugged in, so jobs can reach it after a restart? "
        "Recommended for a dedicated worker. Battery settings stay as they are."
    )
    print("Setting up OpenSSH. Windows Update may take several minutes.")
    flags = f"$hostIP='{host}'\n$awakeAC=${'true' if awake_ac else 'false'}\n"
    print(ps(flags + script("worker"), timeout=1800))
    print("Compare this SHA256 fingerprint on the main PC before connecting.")


def pin(host):
    lines = run(["ssh-keyscan", "-T", "8", "-t", "ed25519", host]).splitlines()
    key = next(
        (line.split()[2] for line in lines if line.startswith(host + " ssh-ed25519 ")),
        None,
    )
    if not key:
        raise ValueError("No Ed25519 host key")
    fp = (
        base64.b64encode(hashlib.sha256(base64.b64decode(key, validate=True)).digest())
        .decode()
        .rstrip("=")
    )
    path = STATE / "known_hosts"
    line = host + " ssh-ed25519 " + key
    if path.exists():
        if path.read_text().strip() != line:
            raise ValueError(
                "Pinned host or key changed. Verify the device before re-pairing."
            )
        return
    print("Worker fingerprint: SHA256:" + fp)
    if not yes("Does the FULL fingerprint match the one shown on the handheld?"):
        raise ValueError("Pairing cancelled")
    with path.open("x", encoding="ascii") as out:
        out.write(line + "\n")


def pair_host(host):
    worker = Worker(host)
    STATE.mkdir(parents=True, exist_ok=True)
    pin(host)
    KEY.parent.mkdir(exist_ok=True)
    if not KEY.exists():
        run(
            [
                "ssh-keygen",
                "-q",
                "-t",
                "ed25519",
                "-N",
                "",
                "-C",
                "RenderLink",
                "-f",
                str(KEY),
            ]
        )
    with socket.create_connection((host, 22), timeout=6) as sock:
        local = sock.getsockname()[0]
    pub = Path(str(KEY) + ".pub").read_text().split()
    if pub[0] != "ssh-ed25519" or not re.fullmatch("[A-Za-z0-9+/=]+", pub[1]):
        raise ValueError("Invalid public key")
    entry = f'from="{local}",restrict ssh-ed25519 {pub[1]} RenderLink'
    print(f"Authorize the local key for the standard RenderLink account from {local}.")
    print("Enter the worker's RenderLink password at the SSH prompt.")
    code = "$ErrorActionPreference='Stop'\n$entry='" + entry + "'\n" + script("pair")
    payload = base64.b64encode(code.encode("utf-16le")).decode()
    # Password prompt is interactive and belongs to OpenSSH.
    subprocess.run(
        [
            "ssh",
            "-T",
            "-o",
            "BatchMode=no",
            "-o",
            "PreferredAuthentications=password",
            *worker.options,
            worker.dest,
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-EncodedCommand",
            payload,
        ],
        check=True,
    )
    print(worker.shell("whoami"))
    binary = Path(shutil.which("ffmpeg.exe") or "missing")
    if not binary.is_file():
        raise ValueError("Install FFmpeg on this PC before deploying the worker.")
    status = worker.shell("""
$d=Join-Path $HOME 'RenderLink/tools'
if (!(Test-Path $d)) { New-Item -ItemType Directory -Path $d | Out-Null }
if (Test-Path "$d/ffmpeg.exe") { (Get-FileHash "$d/ffmpeg.exe").Hash }
""")
    if not status:
        if not yes(
            "Copy the host's standalone ffmpeg.exe to the worker for your own use?"
        ):
            raise ValueError(
                "Place ffmpeg.exe under RenderLink/tools on the worker, then re-run pairing."
            )
        temp = "RenderLink/tools/" + uuid.uuid4().hex + ".part"
        worker.copy(binary, temp, True)
        worker.shell(f"""
if ((Get-FileHash '{temp}').Hash -ne '{digest(binary)}') {{throw 'Hash mismatch'}}
Rename-Item -LiteralPath '{temp}' -NewName 'ffmpeg.exe'
""")
    worker.shell(
        "& ./RenderLink/tools/ffmpeg.exe -version | Select-Object -First 1\nif ($LASTEXITCODE -ne 0) {throw 'FFmpeg failed'}"
    )
    (STATE / "config.json").write_text(json.dumps({"host": host}), encoding="utf8")
    print("Paired. Run renderlink doctor.")


def register():
    if getattr(sys, "frozen", False):
        binary = [sys.executable]
    elif INSTALLED:
        found = shutil.which("renderlink")
        binary = [found] if found else [sys.executable, "-m", "renderlink"]
    else:
        binary = [sys.executable, str(ROOT / "renderlink.py")]
    for client, args in {
        "codex": ["mcp", "add", "renderlink", "--"],
        "claude": ["mcp", "add", "--scope", "user", "renderlink", "--"],
        "gemini": ["mcp", "add", "--scope", "user", "renderlink"],
    }.items():
        command = shutil.which(client)
        if not command:
            print("Not found:", client)
        elif yes("Register RenderLink MCP for " + client + "?"):
            p = subprocess.run([command, *args, *binary, "mcp"], check=False)
            print(
                client,
                "registered"
                if not p.returncode
                else "check existing MCP configuration",
            )


def host_setup():
    print("Keep this folder in a permanent, user-writable location.")
    if getattr(sys, "frozen", False) and yes("Add this folder to your user PATH?"):
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            "Environment",
            0,
            winreg.KEY_READ | winreg.KEY_WRITE,
        ) as k:
            try:
                path, kind = winreg.QueryValueEx(k, "Path")
            except FileNotFoundError:
                path, kind = "", winreg.REG_EXPAND_SZ
            if str(ROOT).lower() not in path.lower().split(";"):
                winreg.SetValueEx(
                    k,
                    "Path",
                    0,
                    kind,
                    path.rstrip(";") + ";" + str(ROOT) if path else str(ROOT),
                )
        print("Sign out and back in to refresh PATH in all programs.")
    print(
        ps(
            "Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notmatch '^(127|169\\.254)\\.' } | Select-Object InterfaceAlias,IPAddress | Format-Table | Out-String"
        )
    )
    if not all(shutil.which(c) for c in ("ffmpeg", "ffprobe")):
        if shutil.which("winget") and yes("Install Gyan.FFmpeg using WinGet?"):
            subprocess.run(
                ["winget", "install", "--id", "Gyan.FFmpeg", "--exact"], check=True
            )
        print("Ensure ffmpeg and ffprobe are on PATH, then reopen setup.")
        return
    if yes("Pair a handheld now?"):
        pair_host(input("Handheld LAN IPv4: ").strip())
    register()


def stay_ready():
    from time import sleep

    from .awake import awake

    minutes = int(input("Keep this PC awake for how many minutes (1-480)? "))
    if not 1 <= minutes <= 480:
        raise ValueError("Choose between 1 and 480 minutes")
    with awake():
        print("Stay plugged in. Keep this window open. Press Ctrl+C to release early.")
        sleep(minutes * 60)


def wizard():
    try:
        print(
            "RenderLink  |  1. Main PC   2. Windows handheld (administrator)   3. AI integrations   4. Stay awake"
        )
        selection = input("Choose 1, 2, 3 or 4: ").strip()
        {"1": host_setup, "2": worker_setup, "3": register, "4": stay_ready}[
            selection
        ]()
    except Exception as exc:
        print("Setup stopped:", exc)
        raise
    finally:
        input("Press Enter to close.")
