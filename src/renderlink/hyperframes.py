"""Render a HyperFrames project on this PC and the paired worker at once.

HyperFrames' own distributed primitives (@hyperframes/producer/distributed) do the work:
  1. plan:     this PC turns the project into a Plan v2 folder (frames split into chunks).
  2. chunk:    both machines take chunks from one queue. Each chunk is a closed-GOP MP4 rendered with
               software GL (SwiftShader), so the machine barely changes the picture.
  3. assemble: this PC joins the chunks and the plan's audio into the final MP4.

Both machines run the same Node build and producer; the worker also gets this PC's headless shell and
ffprobe, and must already have the same FFmpeg. Worker tools are installed into content-addressed
folders that are never replaced, so a running job keeps the build it started with. Anything that goes
wrong on the worker side stops only the worker: in auto this PC finishes the job. Only validated
numbers, constants and generated names reach PowerShell; every path the runner needs travels inside a
JSON request file.
"""

import json
import math
import msvcrt
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import uuid
import zipfile
from contextlib import contextmanager
from html.parser import HTMLParser
from pathlib import Path

from .awake import awake
from .capture import FAILURES, Queue
from .jobs import check_id, digest, media
from .transport import STATE, Worker

PRODUCER = "0.10.56"
NODE = "26.7.0"
NODE_DIR = f"node-v{NODE}-win-x64"
NODE_ZIP = NODE_DIR + ".zip"
NODE_URL = f"https://nodejs.org/dist/v{NODE}/"
SHELL_EXE = "chrome-headless-shell.exe"
SHELL_DIR = "chrome-headless-shell-win64"
RUNNER = Path(__file__).with_name("hf_runner.mjs")
QUALITIES = ("draft", "standard", "high")
KEEP = 2  # versions of each tool kept, on both machines: the one in use and the one before it
LEASE = "uses.txt"  # in each job folder: the tool versions that job uses
STALE = 24 * 3600  # a lease not refreshed for this long belongs to a job that died
LOCK_STALE = 2 * 3600  # a worker setup lock not refreshed for this long is from a setup that died
PLAN_LIMIT = 2 << 30  # larger plans stay on this PC
REMOTE = "RenderLink/hyperframes"
HOME = STATE / "hyperframes"
HEAD = "$t=Join-Path $HOME 'RenderLink/tools'\n" f"$hf=Join-Path $HOME '{REMOTE}'\n"
MARKER = ".renderlink-complete"
SKIP = {"debug.log"}  # Chrome writes this into its own folder while it runs
# Worker parts: the file a job uses inside each installed folder.
NEEDED = {
    "node": f"{NODE_DIR}/node.exe",
    "producer": "node_modules/@hyperframes/producer/package.json",
    "shell": SHELL_EXE,
    "ffprobe": "ffprobe.exe",
}


@contextmanager
def file_lock(path):
    """Hold an exclusive lock on path; freed when the process ends. Not re-entrant."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as f:
        while True:
            try:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                time.sleep(1)
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


@contextmanager
def heartbeat(lease, every=600):
    """Refresh a lease file every few minutes until the block ends, so long jobs keep their versions."""
    done = threading.Event()

    def beat():
        while not done.wait(every):
            try:
                os.utime(lease)
            except OSError:
                pass
    t = threading.Thread(target=beat, daemon=True)
    t.start()
    try:
        yield
    finally:
        done.set()
        t.join()


# ---------------------------------------------------------------- this PC

def node_zip():
    """The official Node zip, checked against nodejs.org's SHASUMS256 once and cached."""
    folder = STATE / "downloads"
    archive = folder / NODE_ZIP
    known = archive.with_name(NODE_ZIP + ".sha256")  # written only after a verified download
    with file_lock(HOME / "download.lock"):
        if archive.is_file() and known.is_file() and digest(archive) == known.read_text().strip():
            return archive
        folder.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(NODE_URL + "SHASUMS256.txt", timeout=60) as r:  # noqa: S310, fixed https URL
            sums = r.read().decode()
        line = next((x for x in sums.splitlines() if x.endswith("  " + NODE_ZIP)), None)
        if not line:
            raise RuntimeError(f"{NODE_ZIP} is not listed in SHASUMS256.txt")
        want = line.split()[0]
        if not archive.is_file() or digest(archive) != want:
            part = archive.with_suffix(".partial")
            with urllib.request.urlopen(NODE_URL + NODE_ZIP, timeout=600) as r, part.open("wb") as f:  # noqa: S310
                shutil.copyfileobj(r, f)
            if digest(part) != want:
                part.unlink()
                raise RuntimeError("Node download failed its SHA-256 check")
            part.replace(archive)
        known.write_text(want)
        return archive


def leased(jobs, skip=None):
    """Paths named in the lease files of live jobs: a lease not refreshed within STALE is from a job that died."""
    used = set()
    for lease in Path(jobs).glob(f"*/{LEASE}"):
        if lease.parent == skip:
            continue
        try:
            if time.time() - lease.stat().st_mtime < STALE:
                used.update(x for x in lease.read_text(encoding="utf-8").splitlines() if x)
        except OSError:
            pass
    return used


def prune_local(current, owned, used, companion=None):
    """Keep current and the most recently used other version in owned (only versions RenderLink made);
    delete the rest unless a live job uses them. Each is renamed first, so one that is open stays."""
    now = time.time()
    os.utime(current, (now, now))
    others = sorted((x for x in owned if x != current), key=lambda x: x.stat().st_mtime, reverse=True)
    removed = []
    for old in others[KEEP - 1:]:
        if str(old) in used:
            removed.append(f"busy {old}")
            continue
        gone = old.with_name(f"{old.name}.old-{uuid.uuid4().hex}")
        try:
            old.rename(gone)
        except OSError:
            removed.append(f"busy {old}")
            continue
        failed = []
        if gone.is_dir():
            rmtree(gone, failed.append)
        else:
            try:
                gone.unlink()
            except OSError:
                failed.append(gone)
        if companion:
            companion(old).unlink(missing_ok=True)
        removed.append(f"left {gone}" if failed else f"removed {old}")
    return removed


def owned_producer(folder):
    return folder.is_dir() and re.fullmatch(r"\d+\.\d+\.\d+", folder.name) is not None and (folder / MARKER).is_file()


def prune_pc(node_dir, archive, modules, work):
    """Apply the keep-2 rule to this PC's Node folders, Node zips and producer installs."""
    used = leased(HOME / "jobs", skip=work)

    def sha(x):  # written only by RenderLink, so it proves the version is ours
        return x.with_name(x.name + ".sha256")

    downloads = STATE / "downloads"
    removed = prune_local(node_dir, [x for x in (HOME / "node").glob("node-v*-win-x64") if x.is_dir() and sha(x).is_file()], used, sha)
    removed += prune_local(archive, [x for x in downloads.glob("node-v*-win-x64.zip") if sha(x).is_file()], used, sha)
    removed += prune_local(modules, [x for x in HOME.iterdir() if owned_producer(x)], used)
    leftovers = {  # what an interrupted delete leaves: only names RenderLink generates
        HOME / "node": r"node-v[0-9.]+-win-x64",
        downloads: r"node-v[0-9.]+-win-x64\.zip",
        HOME: r"\d+\.\d+\.\d+",
    }
    for folder, name in leftovers.items():
        for x in folder.iterdir():
            if re.fullmatch(name + r"\.old-[0-9a-f]{32}", x.name):
                if x.is_dir():
                    shutil.rmtree(x, ignore_errors=True)
                else:
                    x.unlink(missing_ok=True)
    return removed


def local_node():
    """This PC runs the same Node build as the worker, unpacked from the same verified zip."""
    archive = node_zip()
    root = HOME / "node"
    exe = root / NODE_DIR / "node.exe"
    stamp = root / (NODE_DIR + ".sha256")
    sha = digest(archive)
    with file_lock(HOME / "node.lock"):
        if not (exe.is_file() and stamp.is_file() and stamp.read_text().strip() == sha):
            shutil.rmtree(root / NODE_DIR, ignore_errors=True)
            with zipfile.ZipFile(archive) as z:
                for name in z.namelist():
                    if not name.startswith(NODE_DIR + "/") or ".." in Path(name).parts:
                        raise ValueError(f"Unexpected entry in the Node zip: {name}")
                z.extractall(root)
            stamp.write_text(sha)
    return exe


def runtime():
    """This PC's producer install, created on first use (npm, no install scripts)."""
    root = HOME / PRODUCER
    marker = root / "node_modules" / "@hyperframes" / "producer" / "package.json"
    with file_lock(HOME / "runtime.lock"):
        if not marker.is_file():
            npm = shutil.which("npm.cmd") or shutil.which("npm")
            if not npm:
                raise RuntimeError("npm is not on PATH: install Node.js 22.19 or newer")
            root.mkdir(parents=True, exist_ok=True)
            (root / "package.json").write_text('{"private": true}\n', encoding="utf-8")
            subprocess.run(
                [npm, "install", "--ignore-scripts", "--no-audit", "--no-fund", "--prefix", str(root),
                 f"@hyperframes/producer@{PRODUCER}"],
                check=True, capture_output=True, timeout=1800,
            )
        if json.loads(marker.read_text(encoding="utf-8"))["version"] != PRODUCER:
            raise RuntimeError(f"Producer install at {root} is not {PRODUCER}")
        (root / MARKER).write_text(PRODUCER, encoding="utf-8")  # proves RenderLink made this folder
    return root


def ff_paths():
    ff, probe = shutil.which("ffmpeg.exe"), shutil.which("ffprobe.exe")
    if not (ff and probe):
        raise RuntimeError("ffmpeg and ffprobe must be on PATH")
    return Path(ff), Path(probe)


def local_env(shell):
    ff, probe = ff_paths()
    env = os.environ.copy()
    env.update(HYPERFRAMES_FFMPEG_PATH=str(ff), HYPERFRAMES_FFPROBE_PATH=str(probe))
    if shell:
        env["PRODUCER_HEADLESS_SHELL_PATH"] = str(shell)
    return env


def call(node, step, request, work, env, timeout):
    """Run one runner step on this PC and return its JSON result."""
    tag = uuid.uuid4().hex
    path, out, log = (work / f"{step}-{tag}.{ext}" for ext in ("json", "result.json", "log"))
    path.write_text(json.dumps({**request, "result": str(out), "log": str(log)}), encoding="utf-8")
    try:
        p = subprocess.run([str(node), str(RUNNER), step, str(path)], capture_output=True, env=env,
                           timeout=timeout, check=False)
        text = out.read_text(encoding="utf-8") if out.is_file() else ""
        tail = log.read_text(encoding="utf-8", errors="replace")[-1500:] if log.is_file() else ""
        if not text:
            tail = f"exit {p.returncode}. {p.stderr.decode('utf8', 'replace')[-800:]} {tail}"
    finally:
        for f in (path, out, log):
            f.unlink(missing_ok=True)
    return result(text, tail, step)


def result(text, log, step):
    try:
        data = json.loads(text.strip().splitlines()[-1])
    except (IndexError, ValueError):
        raise RuntimeError(f"{step}: no result. {log}") from None
    if not data.get("ok"):
        raise RuntimeError(f"{step}: {data.get('error')}")
    return data


class _Root(HTMLParser):
    def __init__(self):
        super().__init__()
        self.attrs = None

    def handle_starttag(self, tag, attrs):
        if self.attrs is None and any(k == "data-composition-id" for k, _ in attrs):
            self.attrs = dict(attrs)


def root_settings(project):
    """Width, height and fps of the root composition: the first element with data-composition-id."""
    parser = _Root()
    parser.feed((project / "index.html").read_text(encoding="utf-8", errors="replace"))
    attrs = parser.attrs
    if attrs is None:
        raise ValueError("index.html has no element with data-composition-id")

    def number(name, default=None):
        key = f"data-{name}"
        if key not in attrs:
            if default is None:
                raise ValueError(f"The root composition needs {key}")
            return default
        raw = attrs[key]
        try:
            value = float(raw)
        except (TypeError, ValueError):
            raise ValueError(f"{key}={raw!r} is not a number") from None
        if value <= 0 or value != int(value):
            raise ValueError(f"{key}={raw!r} must be a positive whole number")
        return int(value)

    return number("width"), number("height"), number("fps", 30)


def zip_folder(source, archive, skip=()):
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for f in sorted(Path(source).rglob("*")):
            if f.is_symlink():
                raise ValueError(f"Links are not allowed: {f}")
            if f.is_file() and f.name.lower() not in skip:
                z.write(f, f.relative_to(source).as_posix())
    return archive


def zip_file(source, archive, name):
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        z.write(source, name)
    return archive


def zip_totals(archive):
    """File count and total size of a zip's files, as they will be on disk."""
    with zipfile.ZipFile(archive) as z:
        files = [i for i in z.infolist() if not i.is_dir() and Path(i.filename).name.lower() not in SKIP]
    return len(files), sum(i.file_size for i in files)


def folder_bytes(path):
    return sum(f.stat().st_size for f in Path(path).rglob("*") if f.is_file())


def managed_shell(path):
    """Only a downloaded headless-shell build folder from a producer cache goes to the worker."""
    exe = Path(path)
    caches = [Path.home() / ".cache" / "hyperframes" / "chrome", Path.home() / ".cache" / "puppeteer"]
    if not (exe.name.lower() == SHELL_EXE and exe.parent.name == SHELL_DIR
            and re.fullmatch(r"win64-[0-9.]+", exe.parent.parent.name)
            and exe.parent.parent.parent.name == "chrome-headless-shell"
            and any(inside(exe, c) for c in caches)):
        raise ValueError(f"{exe} is not a downloaded chrome-headless-shell build, so it is not sent to the "
                         "worker. Run `npx hyperframes browser ensure`, or use --target local.")
    return exe


def chunk_ranges(total, size):
    return [(s, min(s + size, total)) for s in range(0, total, size)]


def checked_chunk(data, expected, part):
    if (data["frameRange"]["startFrame"], data["frameRange"]["endFrame"]) != expected:
        raise ValueError(f"Chunk covers {data['frameRange']}, expected frames {expected}")
    if data["framesEncoded"] != expected[1] - expected[0]:
        raise ValueError("Chunk frame count does not match its range")
    if digest(part) != data["sha256"]:
        raise ValueError("Chunk file does not match the producer's SHA-256")


def rmtree(folder, failed):
    def note(_func, path, _exc):
        failed(path)
    if sys.version_info >= (3, 12):
        shutil.rmtree(folder, onexc=note)
    else:
        shutil.rmtree(folder, onerror=note)  # the 3.10/3.11 spelling


def inside(path, folder):
    try:
        Path(path).relative_to(folder)
        return True
    except ValueError:
        return False


# ---------------------------------------------------------------- the worker

def install_part(worker, name, archive, status, refresh=lambda: None):
    """Install one zip into $hf/v/<name>-<id>, a folder named by the zip's hash. A complete folder is
    reused, never replaced; an incomplete one is moved aside first, which Windows refuses while a job
    has files open in it."""
    sha = digest(archive)
    folder = f"v/{name}-{sha[:16]}"
    count, size = zip_totals(archive)
    expect = f"{count} {size}"
    dest = f"$dest=Join-Path $hf '{folder}'\n"
    # Test-Part: the marker, the file a job needs, and "<files> <bytes>" (without the marker and
    # Chrome's debug.log) all match what the zip holds.
    measure = (
        "function Measure-Part($p) { $f=@(Get-ChildItem -LiteralPath $p -Recurse -File -Force | "
        f"Where-Object {{ $_.Name -ne '{MARKER}' -and $_.Name -ne 'debug.log' }}); "
        "'' + $f.Count + ' ' + [long](($f | Measure-Object Length -Sum).Sum) }\n"
        f"function Test-Part($p) {{ (Test-Path -LiteralPath (Join-Path $p '{MARKER}')) -and "
        f"(Test-Path -LiteralPath (Join-Path $p '{NEEDED[name]}')) -and ((Measure-Part $p) -eq '{expect}') }}\n"
    )
    have = worker.shell(HEAD + dest + measure + "if (Test-Path -LiteralPath $dest) { Test-Part $dest }", 300)
    if have.strip() == "True":
        status[name] = "current"
        return folder
    tag = uuid.uuid4().hex
    upload = f"{REMOTE}/upload-{tag}.zip"
    try:
        worker.copy(archive, upload, upload=True)
        refresh()
        worker.shell(
            HEAD + dest + measure + USED
            + f"""$z=Join-Path $HOME '{upload}'
$stage=$dest+'.new-{tag}'
try {{
  if ((Get-FileHash -LiteralPath $z).Hash -ne '{sha.upper()}') {{ throw 'Upload mismatch' }}
  Expand-Archive -LiteralPath $z -DestinationPath $stage
  [IO.File]::WriteAllText((Join-Path $stage '{MARKER}'), '{expect}')
  if (!(Test-Part $stage)) {{ throw "Unpacked $(Measure-Part $stage), expected {expect} with {NEEDED[name]}" }}
  # Another setup may have published the same version meanwhile: then keep that one.
  if (!((Test-Path -LiteralPath $dest) -and (Test-Part $dest))) {{
    if ((Test-Path -LiteralPath $dest) -and $used.ContainsKey('{folder}')) {{ throw 'busy: a running job uses {folder}' }}
    if (Test-Path -LiteralPath $dest) {{ Move-Item -LiteralPath $dest -Destination ($dest+'.old-{uuid.uuid4().hex}') }}
    Move-Item -LiteralPath $stage -Destination $dest
  }}
}} finally {{
  if (Test-Path -LiteralPath $stage) {{ Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue }}
}}
""",
            1800,
        )
    finally:
        try:
            worker.shell(HEAD + f"$z=Join-Path $HOME '{upload}'\nif (Test-Path -LiteralPath $z) {{ Remove-Item -LiteralPath $z }}")
        except FAILURES as exc:
            status.setdefault("cleanup", []).append(f"worker upload {upload} was not removed: {exc}")
    status[name] = "installed"
    return folder


# The first layout put one copy of each part here, with a stamp file that proves RenderLink made it.
# ffprobe had no stamp, so that copy is never touched.
LEGACY = {
    "node": (f"RenderLink/tools/{NODE_DIR}", "installed-node.txt"),
    "producer": (f"{REMOTE}/{PRODUCER}", "installed-producer.txt"),
    "shell": ("RenderLink/tools/chrome-headless-shell", "installed-shell.txt"),
    "ffprobe": ("", ""),
}
PART_NAMES = "|".join(NEEDED)
# $used: the versions that live jobs' leases name. Only RenderLink's own job folders are read.
USED = (
    "$used=@{}; $now=[DateTime]::UtcNow\n"
    "foreach ($j in @(Get-ChildItem -LiteralPath (Join-Path $hf 'jobs') -Directory | Where-Object { $_.Name -match '^[0-9a-f]{32}$' })) {\n"
    f"  $l=Join-Path $j.FullName '{LEASE}'; $i=Get-Item -LiteralPath $l -ErrorAction SilentlyContinue\n"
    f"  if ($i -and ($now-$i.LastWriteTimeUtc).TotalSeconds -lt {STALE}) {{\n"
    "    try { $c=[IO.File]::ReadAllText($l) } catch [IO.FileNotFoundException],[IO.DirectoryNotFoundException] { $c=$null }  # its job just ended; other errors stop pruning\n"
    "    if ($c) { foreach ($u in $c.Split(';')) { if ($u.Trim()) { $used[$u.Trim()]=1 } } } } }\n"
)


@contextmanager
def worker_lock(worker):
    """A setup lock on the worker itself, so RenderLink on any PC (any state folder) takes turns.
    Taking, taking over a stale lock, refreshing and releasing each run under one named mutex on the
    worker, so two of them never interleave. The holder refreshes the lock between steps and stops if
    it has lost it; a lock not refreshed within LOCK_STALE is from a setup that died."""
    me = uuid.uuid4().hex

    def locked(body):
        return worker.shell(
            HEAD + "$l=Join-Path $hf 'setup.lock'; $o=Join-Path $l 'owner'\n"
            "$mx=New-Object Threading.Mutex($false, 'Global\\RenderLinkHyperFramesSetup')\n"
            "try { [void]$mx.WaitOne() } catch [Threading.AbandonedMutexException] { }\n"
            "try {\n" + body + "\n} finally { $mx.ReleaseMutex(); $mx.Dispose() }"
        ).strip()

    take = f"""New-Item -ItemType Directory -Force -Path $hf | Out-Null
if (Test-Path -LiteralPath $l) {{
  $i=Get-Item -LiteralPath $o -ErrorAction SilentlyContinue
  $t0=if ($i) {{ $i.LastWriteTimeUtc }} else {{ (Get-Item -LiteralPath $l).LastWriteTimeUtc }}
  if (([DateTime]::UtcNow-$t0).TotalSeconds -le {LOCK_STALE}) {{ 'busy'; return }}
  Remove-Item -LiteralPath $l -Recurse -Force
}}
New-Item -ItemType Directory -Path $l | Out-Null; [IO.File]::WriteAllText($o,'{me}'); 'got'"""
    mine = f"if ((Test-Path -LiteralPath $o) -and [IO.File]::ReadAllText($o) -eq '{me}') {{ "
    deadline = time.time() + LOCK_STALE + 600
    while locked(take) != "got":
        if time.time() > deadline:
            raise RuntimeError("Another RenderLink setup on the worker did not finish")
        time.sleep(10)

    def refresh():
        if locked(mine + "(Get-Item -LiteralPath $o).LastWriteTimeUtc=[DateTime]::UtcNow; 'ok' } else { 'lost' }") != "ok":
            raise RuntimeError("Lost the worker setup lock to another setup")
    try:
        yield refresh
    finally:
        try:
            locked(mine + "Remove-Item -LiteralPath $l -Recurse -Force }")
        except FAILURES:
            pass  # left behind, it goes stale and the next setup takes it over


def lease_worker(worker, head, folders):
    """Record which versions this job uses, in its own job folder, and remove what dead setups and
    dead jobs left (only names RenderLink generates)."""
    worker.shell(head + f"""New-Item -ItemType Directory -Force -Path $d | Out-Null
[IO.File]::WriteAllText((Join-Path $d '{LEASE}'), '{";".join(folders.values())}')
$v=Join-Path $hf 'v'; $now=[DateTime]::UtcNow
foreach ($x in @(Get-ChildItem -LiteralPath $v -Directory)) {{
  if ($x.Name -match '^({PART_NAMES})-([0-9a-f]{{16}}|legacy)\\.(old|new)-[0-9a-f]{{32}}$' -and
      ($x.Name -like '*.old-*' -or ($now - $x.LastWriteTimeUtc).TotalSeconds -gt {STALE})) {{
    Remove-Item -LiteralPath $x.FullName -Recurse -Force -ErrorAction SilentlyContinue }}
}}
foreach ($x in @(Get-ChildItem -LiteralPath (Join-Path $hf 'jobs') -Directory)) {{
  $l=Join-Path $x.FullName '{LEASE}'
  $i=Get-Item -LiteralPath $l -ErrorAction SilentlyContinue
  $t0=if ($i) {{ $i.LastWriteTimeUtc }} else {{ $x.LastWriteTimeUtc }}
  if ($x.Name -match '^[0-9a-f]{{32}}$' -and ($now - $t0).TotalSeconds -gt {STALE}) {{
    Remove-Item -LiteralPath $x.FullName -Recurse -Force -ErrorAction SilentlyContinue }}
}}
""", 600)


def prune_worker(worker, folders):
    """Keep this job's version of each part and the most recently used other one. Delete older versions
    RenderLink made, unless a live job's lease names them. Each is moved aside first, which Windows
    refuses while files in it are open, and reported as removed only once it is really gone."""
    parts = ";".join(f"{name},{folder},{LEGACY[name][0]},{LEGACY[name][1]}" for name, folder in folders.items())
    script = HEAD + USED + f"""$v=Join-Path $hf 'v'; $out=@()
foreach ($row in '{parts}'.Split(';')) {{
  $name,$cur,$old,$stamp=$row.Split(',')
  (Get-Item -LiteralPath (Join-Path (Join-Path $hf $cur) '{MARKER}')).LastWriteTimeUtc=$now
  $all=@(Get-ChildItem -LiteralPath $v -Directory | Where-Object {{ $_.Name -match ('^'+$name+'-[0-9a-f]{{16}}$') -and ('v/'+$_.Name) -ne $cur }} |
    ForEach-Object {{ $m=Join-Path $_.FullName '{MARKER}'
      if (Test-Path -LiteralPath $m) {{ [pscustomobject]@{{Rel='v/'+$_.Name; Path=$_.FullName; Stamp=''; Used=(Get-Item -LiteralPath $m).LastWriteTimeUtc}} }} }})
  if ($stamp -and (Test-Path -LiteralPath (Join-Path $hf $stamp)) -and (Test-Path -LiteralPath (Join-Path $HOME $old))) {{
    $all+=[pscustomobject]@{{Rel=$old; Path=(Join-Path $HOME $old); Stamp=$stamp; Used=[DateTime]::MinValue}} }}
  foreach ($x in @($all | Sort-Object Used -Descending | Select-Object -Skip {KEEP - 1})) {{
    if ($used.ContainsKey($x.Rel)) {{ $out+="busy $($x.Rel)"; continue }}
    $leaf=$(if ($x.Stamp) {{ $name+'-legacy' }} else {{ Split-Path $x.Path -Leaf }})
    $gone=Join-Path $v ($leaf+'.old-'+[guid]::NewGuid().ToString('N'))
    try {{ Move-Item -LiteralPath $x.Path -Destination $gone -ErrorAction Stop }} catch {{ $out+="busy $($x.Rel)"; continue }}
    Remove-Item -LiteralPath $gone -Recurse -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $gone) {{ $out+="left $($x.Rel) as $(Split-Path $gone -Leaf)"; continue }}
    if ($x.Stamp) {{ Remove-Item -LiteralPath (Join-Path $hf $x.Stamp) -ErrorAction SilentlyContinue }}
    $out+="removed $($x.Rel)"
  }}
}}
$out
"""
    text = worker.shell(script, 600)
    return [x.strip() for x in text.splitlines() if x.strip()]


def ensure_worker(worker, head, modules, shell, work, status):
    """Install this PC's Node, producer, headless shell and ffprobe on the worker (what is missing),
    lease them for this job, prune old versions, and return the PowerShell lines that point a job at them."""
    ff, probe = ff_paths()
    setup = status.setdefault("setup", {})
    with file_lock(HOME / "worker-setup.lock"), worker_lock(worker) as refresh:
        have = worker.shell(HEAD + "if (Test-Path -LiteralPath (Join-Path $t 'ffmpeg.exe')) { (Get-FileHash (Join-Path $t 'ffmpeg.exe')).Hash }")
        if have.strip().lower() != digest(ff):
            raise RuntimeError("The worker's ffmpeg.exe differs from this PC's, so chunks would not match. Re-run pairing.")
        worker.shell(HEAD + "New-Item -ItemType Directory -Force -Path (Join-Path $hf 'v'),(Join-Path $hf 'jobs') | Out-Null")
        makers = {
            "node": node_zip,
            "producer": lambda: zip_folder(modules, work / "producer.zip", {MARKER}),  # the worker writes its own
            "shell": lambda: zip_folder(shell.parent, work / "shell.zip", SKIP),
            "ffprobe": lambda: zip_file(probe, work / "ffprobe.zip", "ffprobe.exe"),
        }
        folders = {}
        for name, make in makers.items():
            folders[name] = install_part(worker, name, make(), setup, refresh)
            refresh()
        lease_worker(worker, head, folders)
        removed = prune_worker(worker, folders)
        if removed:
            status["pruned"] = removed
    tools = (
        f"$node=Join-Path $hf '{folders['node']}/{NEEDED['node']}'\n"
        f"$modules=Join-Path $hf '{folders['producer']}'\n"
        "$env:HYPERFRAMES_FFMPEG_PATH=Join-Path $t 'ffmpeg.exe'\n"
        f"$env:HYPERFRAMES_FFPROBE_PATH=Join-Path $hf '{folders['ffprobe']}/ffprobe.exe'\n"
        f"$env:PRODUCER_HEADLESS_SHELL_PATH=Join-Path $hf '{folders['shell']}/{SHELL_EXE}'\n"
    )
    version = worker.shell(HEAD + tools + "& $node --version")
    if version.strip() != f"v{NODE}":
        raise RuntimeError(f"Worker node reports {version!r}")
    return tools


def run_worker(worker, job, queue, others, timeout, status):
    """Check, set up, send the plan, then render chunks until the queue is empty or a chunk fails.
    Every failure stops the worker: in auto the chunk goes back to this PC; in worker mode it and the
    chunks still queued are reported as not rendered."""
    tag = uuid.uuid4().hex
    base = f"{REMOTE}/jobs/{check_id(tag)}"
    head = HEAD + f"$d=Join-Path $HOME '{base}'\n"
    started = False
    try:
        try:
            if job["plan_bytes"] > PLAN_LIMIT:
                raise ValueError(f"plan is {job['plan_bytes'] / 2**30:.1f} GiB, over the 2 GiB the worker takes")
            shell = managed_shell(job["shell"])
            with awake(worker):
                started = True  # from here the job folder (and its lease) may exist, even if a reply is lost
                tools = ensure_worker(worker, head, job["modules"], shell, job["work"], status)
                plan_zip = zip_folder(job["plan"], job["work"] / "plan.zip")
                sha = digest(plan_zip)
                worker.copy(plan_zip, f"{base}/plan.zip", upload=True)
                worker.copy(RUNNER, f"{base}/hf_runner.mjs", upload=True)
                worker.shell(
                    head
                    + f"""$z=Join-Path $d 'plan.zip'
if ((Get-FileHash -LiteralPath $z).Hash -ne '{sha.upper()}') {{ throw 'Plan mismatch' }}
if ((Get-FileHash -LiteralPath (Join-Path $d 'hf_runner.mjs')).Hash -ne '{digest(RUNNER).upper()}') {{ throw 'Runner mismatch' }}
Expand-Archive -LiteralPath $z -DestinationPath (Join-Path $d 'plan')
Remove-Item -LiteralPath $z
""",
                    1800,
                )
                plan_zip.unlink()
                return chunks_on_worker(worker, head + tools, base, queue, others, timeout, status)
        except FAILURES as exc:
            return f"worker unavailable: {exc}"
    finally:
        if started:
            try:
                worker.shell(head + "if (Test-Path -LiteralPath $d) { Remove-Item -LiteralPath $d -Recurse -Force }", 300)
            except FAILURES as exc:
                status.setdefault("cleanup", []).append(f"worker job folder {base} was not removed: {exc}")


def chunks_on_worker(worker, head, base, queue, others, timeout, status):
    while (item := queue.take()) is not None:
        i = item["index"]
        name = f"chunk-{i:05d}.mp4"
        try:
            # The runner writes its log and result to files, and Node's own stderr goes to a file too:
            # PowerShell 5.1 turns a native program's stderr into errors under 'Stop'.
            body = (
                head
                + f"(Get-Item -LiteralPath (Join-Path $d '{LEASE}')).LastWriteTimeUtc=[DateTime]::UtcNow\n"
                + f"$req=Join-Path $d 'req-{i}.json'\n$res=Join-Path $d 'res-{i}.json'\n"
                + f"$log=Join-Path $d 'chunk-{i}.log'\n$err=Join-Path $d 'chunk-{i}.err'\n"
                + "$json=@{modules=$modules; planDir=(Join-Path $d 'plan'); "
                + f"index={int(i)}; output=(Join-Path $d '{name}'); result=$res; log=$log}} | ConvertTo-Json -Compress\n"
                + "[IO.File]::WriteAllText($req, $json)\n"
                + "$ErrorActionPreference='Continue'\n"
                + "& $node (Join-Path $d 'hf_runner.mjs') chunk $req 2> $err | Out-Null\n"
                + "$code=$LASTEXITCODE\n$ErrorActionPreference='Stop'\n"
                + "if (Test-Path -LiteralPath $res) { Get-Content -Raw -Encoding UTF8 -LiteralPath $res }\n"
                + "else { \"exit $code\"; foreach ($f in $log,$err) { if (Test-Path -LiteralPath $f) { Get-Content -Tail 15 -Encoding UTF8 -LiteralPath $f } } }\n"
            )
            text = worker.shell(body, timeout)
            data = result(text, text, f"worker chunk {i}")
            worker.copy(item["part"], f"{base}/{name}")
            checked_chunk(data, item["range"], item["part"])
            item["result"] = {**data, "machine": "worker"}
        except FAILURES as exc:
            item.setdefault("notes", []).append(f"worker: {exc}")
            item["part"].unlink(missing_ok=True)
            if others:
                queue.give_back(item)  # this PC renders it; the worker takes no more
            else:
                item["error"] = f"worker: {exc}"
            return f"worker stopped: {exc}"
        try:
            worker.shell(head + f"Remove-Item -LiteralPath (Join-Path $d '{name}')")
        except FAILURES as exc:
            status.setdefault("cleanup", []).append(f"worker copy of {name} was not removed: {exc}")
    return "ok"


def run_local(node, job, queue, env, timeout):
    while (item := queue.take()) is not None:
        os.utime(job["work"] / LEASE)  # this job still uses its tool versions
        try:
            data = call(node, "chunk", {"modules": str(job["modules"]), "planDir": str(job["plan"]),
                                        "index": item["index"], "output": str(item["part"])},
                        job["work"], env, timeout)
            checked_chunk(data, item["range"], item["part"])
            item["result"] = {**data, "machine": "local"}
            item.pop("error", None)
        except FAILURES as exc:
            item["part"].unlink(missing_ok=True)
            item["error"] = f"local: {exc}"


# ---------------------------------------------------------------- the job

def hyperframes(project, output, target="auto", quality="high", crf=None, fps=None,
                chunk_seconds=10, plan=False, timeout=3600):
    if target not in ("auto", "local", "worker"):
        raise ValueError("Target must be auto, local or worker")
    if quality not in QUALITIES:
        raise ValueError("Quality must be one of " + ", ".join(QUALITIES))
    if crf is not None and not (0 <= int(crf) <= 51):
        raise ValueError("CRF must be 0-51")
    if not (1 <= float(chunk_seconds) <= 600):
        raise ValueError("chunk_seconds must be 1-600")
    root = Path(project).resolve(strict=True)
    if not (root / "index.html").is_file():
        raise ValueError("Project folder needs an index.html")
    final = Path(output).resolve()
    if final.suffix.lower() != ".mp4":
        raise ValueError("Output must be an .mp4 file")
    if final.exists():
        raise FileExistsError(f"Output exists: {final}")
    if final.parent.exists() and not final.parent.is_dir():
        raise ValueError(f"Output folder is a file: {final.parent}")
    width, height, root_fps = root_settings(root)
    fps = int(fps or root_fps)
    worker = Worker.configured() if target in ("auto", "worker") else None
    if target == "worker" and worker is None:
        raise ValueError("No paired worker")
    machines = (["local"] if target != "worker" else []) + (["worker"] if worker else [])
    size = max(10, round(fps * float(chunk_seconds)))
    config = {"fps": fps, "width": width, "height": height, "format": "mp4", "quality": quality,
              "chunkSize": size, "maxParallelChunks": 100000}
    if crf is not None:
        config["crf"] = int(crf)
    report = {"project": str(root), "output": str(final), "machines": machines, "config": config}
    if plan:
        return report

    # The plan copies the whole project, so its folder must not sit inside the project.
    work = HOME / "jobs" / uuid.uuid4().hex
    if inside(work, root):
        raise ValueError("The project folder contains RenderLink's own state folder")
    final.parent.mkdir(parents=True, exist_ok=True)
    partial = final.with_name(f".{uuid.uuid4().hex}.partial.mp4")  # same drive as the output
    status = {}
    work.mkdir(parents=True)
    try:
        with awake(), heartbeat(work / LEASE):  # this PC stays up, and the job's lease stays live
            return run_job(root, final, partial, work, worker, target, machines, config, fps, width, height,
                           timeout, report, status)
    finally:
        partial.unlink(missing_ok=True)
        failed = []
        rmtree(work, failed.append)
        if failed:
            status.setdefault("cleanup", []).append(f"{len(failed)} files left in {work}")
            report.setdefault("status", status)


def run_job(root, final, partial, work, worker, target, machines, config, fps, width, height, timeout, report, status):
    # Choosing versions, leasing them and pruning share one lock, so a job never loses a version it chose.
    with file_lock(HOME / "versions.lock"):
        node = local_node()
        modules = runtime()
        archive = node_zip()
        (work / LEASE).write_text("\n".join(map(str, (node.parent, archive, modules))), encoding="utf-8")
        removed = prune_pc(node.parent, archive, modules, work)
        if removed:
            status["pruned_pc"] = removed
    shell = call(node, "browser", {"modules": str(modules)}, work, local_env(None), 120)["path"]
    if not shell:
        raise RuntimeError("No headless shell on this PC: run `npx hyperframes browser ensure`")
    shell = Path(shell)
    env = local_env(shell)
    planned = call(node, "plan", {"modules": str(modules), "project": str(root), "planDir": str(work / "plan"),
                                  "config": config}, work, env, 7200)
    report["plan"] = {k: planned[k] for k in ("chunkCount", "totalFrames", "fps", "width", "height", "hasAudio", "planHash")}
    ranges = chunk_ranges(planned["totalFrames"], config["chunkSize"])
    if planned["chunkCount"] != len(ranges):
        raise RuntimeError(f"Plan has {planned['chunkCount']} chunks, expected {len(ranges)}")
    # cost = -index: Queue takes the highest cost first, so chunks go out in order.
    items = [{"index": i, "cost": -i, "range": r, "part": work / f"chunk-{i:05d}.mp4"} for i, r in enumerate(ranges)]
    queue = Queue(items)
    job = {"modules": modules, "plan": Path(planned["planDir"]), "work": work, "shell": shell,
           "plan_bytes": folder_bytes(planned["planDir"])}
    threads = []
    if worker and (len(items) > 1 or target == "worker"):
        def remote():
            try:
                status["worker"] = run_worker(worker, job, queue, "local" in machines, timeout, status)
            except Exception as exc:  # noqa: BLE001 - a thread must report, never vanish
                status["worker"] = f"worker unavailable: {exc}"
        threads.append(threading.Thread(target=remote))
    if "local" in machines:
        def here():
            try:
                run_local(node, job, queue, env, timeout)
                status["local"] = "ok"
            except Exception as exc:  # noqa: BLE001
                status["local"] = f"local stopped: {exc}"
        threads.append(threading.Thread(target=here))
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if "local" in machines and queue.items:
        run_local(node, job, queue, env, timeout)  # chunks the worker handed back late
    for item in queue.items:
        item.setdefault("error", "not rendered: no machine left")
    report["status"] = status
    report["chunks"] = [
        {"index": it["index"], "frames": list(it["range"]),
         **({"machine": it["result"]["machine"], "ms": it["result"]["durationMs"],
             "browsers": it["result"].get("workers"), "mode": it["result"].get("captureMode")}
            if "result" in it else {"error": it.get("error", "not rendered")}),
         **({"notes": it["notes"]} if it.get("notes") else {})}
        for it in items
    ]
    if not all("result" in it for it in items):
        report["ok"] = False
        return report
    done = call(node, "assemble", {"modules": str(modules), "planDir": str(job["plan"]),
                                   "chunks": [str(it["part"]) for it in items], "output": str(partial),
                                   "captureModes": [it["result"].get("captureMode") for it in items],
                                   "launchModes": [it["result"].get("launchCaptureMode") for it in items]},
                work, env, 7200)
    actual = media(partial, True)
    problems = []
    if actual["video"] != "h264" or actual["frames"] != planned["totalFrames"]:
        problems.append(f"{actual['video']} with {actual['frames']} frames, plan has {planned['totalFrames']}")
    if (actual["width"], actual["height"]) != (width, height):
        problems.append(f"size {actual['width']}x{actual['height']}, plan has {width}x{height}")
    if bool(actual["audio"]) != bool(planned["hasAudio"]):
        problems.append("audio track " + ("missing" if planned["hasAudio"] else "unexpected"))
    if not math.isclose(actual["duration"], planned["totalFrames"] / fps, abs_tol=1.5 / fps):
        problems.append(f"duration {actual['duration']:.3f}s, plan has {planned['totalFrames'] / fps:.3f}s")
    if problems:
        raise ValueError("Assembled file failed checks: " + "; ".join(problems))
    partial.rename(final)  # fails if another job published the same name meanwhile
    report["result"] = {**actual, "sha256": digest(final), "assembleMs": done["durationMs"]}
    report["ok"] = True
    return report
