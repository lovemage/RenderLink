"""Render browser shots (WebGL pages) on this PC and the paired worker from one shared queue.

A page follows the capture contract in docs/capture.md: it reads ?renderlink=<ws url>, sends a JSON
header, then raw RGBA frames, waiting for "ok" after each, then "done". The runner (capture.ps1)
serves the bundle on 127.0.0.1, opens headless Microsoft Edge and pipes the frames into libx264.
Only validated numbers, presets and generated names reach PowerShell; the bundle travels as a zip.
"""

import json
import re
import shutil
import subprocess
import tempfile
import threading
import uuid
import zipfile
from pathlib import Path
from urllib.parse import urlencode

from .awake import awake
from .jobs import check_id, digest, media
from .scheduler import FF
from .transport import Worker, ps

RUNNER = Path(__file__).with_name("capture.ps1")
# The runner holds C# source, too long for a command line: it is staged as a file and dot-sourced.
LOAD = ". ([scriptblock]::Create([IO.File]::ReadAllText({})))\n"
PRESETS = ("ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}\.mp4")
KEY = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,31}")
VALUE = re.compile(r"[A-Za-z0-9_.,:+-]{0,4000}")
BUNDLE_LIMIT = 1 << 30
LOCAL_FF = "$ff=(Get-Command ffmpeg.exe).Source\n"
FAILURES = (RuntimeError, ValueError, OSError, subprocess.SubprocessError, TimeoutError, KeyError)


def literal(text):
    return "'" + str(text).replace("'", "''") + "'"


def query(params):
    if not isinstance(params, dict):
        raise ValueError("Shot params must be an object")  # noqa: TRY004, the CLI and MCP report ValueError
    pairs = []
    for key, value in params.items():
        if not KEY.fullmatch(str(key)) or key == "renderlink":
            raise ValueError(f"Bad shot parameter name: {key!r}")
        if isinstance(value, bool) or not isinstance(value, (str, int, float)):
            raise ValueError(f"Shot parameter {key} must be a string or number")  # noqa: TRY004
        text = repr(value) if isinstance(value, float) else str(value)
        if not VALUE.fullmatch(text):
            raise ValueError(f"Shot parameter {key} has unsupported characters")
        pairs.append((key, text))
    return urlencode(pairs)


def shot_list(shots, folder):
    if not shots:
        raise ValueError("Supply at least one shot")
    out, names = [], set()
    for i, s in enumerate(shots):
        name = str(s.get("name", ""))
        if not NAME.fullmatch(name) or name.lower() in names:
            raise ValueError(f"Shot {i}: name must be a new, unique file name ending in .mp4")
        names.add(name.lower())
        final = folder / name
        if final.exists():
            raise FileExistsError(f"Output exists: {final}")
        cost = float(s.get("cost", 1))
        limit = int(s.get("timeout", 3600))
        if not (0 < cost < 1e9 and 30 <= limit <= 86400):
            raise ValueError(f"Shot {i}: bad cost or timeout")
        out.append({"index": i, "name": name, "query": query(s.get("params", {})), "output": str(final), "cost": cost, "timeout": limit})
    return out


def script(ff, root, out, item, crf, preset, runner):
    """root, out and runner are PowerShell expressions: literal() paths here, Join-Path on the worker."""
    return (
        ff
        + f"$root={root}\n$out={out}\n$query={literal(item['query'])}\n"
        + f"$crf={int(crf)}\n$preset={literal(preset)}\n$limit={int(item['timeout'])}\n"
        + LOAD.format(runner)
    )


def pack(bundle):
    root = Path(bundle).resolve(strict=True)
    if not (root / "index.html").is_file():
        raise ValueError("Bundle folder needs an index.html")
    tmp = Path(tempfile.mkdtemp(prefix="renderlink-"))
    archive = tmp / "bundle.zip"
    total = 0
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(root.rglob("*")):
            if f.is_symlink():
                raise ValueError(f"Links are not allowed in a bundle: {f}")
            if f.is_file():
                total += f.stat().st_size
                if total > BUNDLE_LIMIT:
                    raise ValueError("Bundle is larger than 1 GiB")
                z.write(f, f.relative_to(root).as_posix())
    return tmp, archive


def check(path, report):
    actual = media(path, True)
    if actual["video"] != "h264" or actual["frames"] != report["frames"]:
        raise ValueError(f"Output has {actual['frames']} frames, page sent {report['frames']}")
    if (actual["width"], actual["height"]) != (report["width"], report["height"]):
        raise ValueError("Output size does not match the page")
    return dict(actual, sha256=digest(path))


class Queue:
    """Largest cost first; each machine takes the next shot when it is free."""

    def __init__(self, items):
        self.items = sorted(items, key=lambda s: -s["cost"])
        self.lock = threading.Lock()

    def take(self):
        with self.lock:
            return self.items.pop(0) if self.items else None

    def give_back(self, item):
        with self.lock:
            self.items.insert(0, item)


def run_local(bundle, items, queue, crf, preset):
    while (item := queue.take()) is not None:
        final = Path(item["output"])
        part = final.with_name(f".{uuid.uuid4().hex}.partial.mp4")
        try:
            report = json.loads(ps(script(LOCAL_FF, literal(bundle), literal(part), item, crf, preset, literal(RUNNER)), timeout=item["timeout"] + 120).splitlines()[-1])
            result = check(part, report)
            part.rename(final)
            item["result"] = {**result, "page": report, "machine": "local", "output": str(final)}
        except FAILURES as exc:
            item["error"] = f"local: {exc}"
        finally:
            part.unlink(missing_ok=True)


def run_worker(worker, archive, queue, crf, preset, others):
    """Upload the bundle once, then render shots until the queue is empty. On a transport failure
    the shot goes back to the queue for this PC and the worker stops taking work."""
    job = uuid.uuid4().hex
    base = f"RenderLink/jobs/{check_id(job)}"
    head = FF + f"$d=Join-Path $HOME '{base}'\n"
    sha = digest(archive)
    try:
        worker.shell(head + "New-Item -ItemType Directory -Path $d | Out-Null")
        worker.copy(archive, f"{base}/bundle.zip", upload=True)
        worker.copy(RUNNER, f"{base}/capture.ps1", upload=True)
        worker.shell(
            head
            + f"""$z=Join-Path $d 'bundle.zip'
if ((Get-FileHash -LiteralPath $z).Hash -ne '{sha}') {{ throw 'Bundle mismatch' }}
if ((Get-FileHash -LiteralPath (Join-Path $d 'capture.ps1')).Hash -ne '{digest(RUNNER).upper()}') {{ throw 'Runner mismatch' }}
Expand-Archive -LiteralPath $z -DestinationPath (Join-Path $d 'site')
Remove-Item -LiteralPath $z
""",
            600,
        )
    except FAILURES as exc:
        return f"worker unavailable: {exc}"
    try:
        while (item := queue.take()) is not None:
            name = f"shot-{item['index']:04d}.mp4"
            final = Path(item["output"])
            part = final.with_name(f".{job}-{item['index']}.partial.mp4")
            try:
                body = script(head, "(Join-Path $d 'site')", f"(Join-Path $d '{name}')", item, crf, preset, "(Join-Path $d 'capture.ps1')")
                report = json.loads(worker.shell(body, item["timeout"] + 120).splitlines()[-1])
                remote = worker.shell(head + f"(Get-FileHash -LiteralPath (Join-Path $d '{name}')).Hash").lower()
                worker.copy(part, f"{base}/{name}")
                if digest(part) != remote:
                    raise ValueError("SHA-256 mismatch after copy")
                result = check(part, report)
                part.rename(final)
                worker.shell(head + f"Remove-Item -LiteralPath (Join-Path $d '{name}')")
                item["result"] = {**result, "page": report, "machine": "worker", "output": str(final)}
            except (subprocess.TimeoutExpired, OSError) as exc:
                item.setdefault("notes", []).append(f"worker: {exc}")
                if others:
                    queue.give_back(item)
                else:
                    item["error"] = f"worker: {exc}"
                return f"worker stopped: {exc}"
            except FAILURES as exc:
                if "ssh exited 255" in str(exc) and others:
                    item.setdefault("notes", []).append(f"worker: {exc}")
                    queue.give_back(item)
                    return f"worker stopped: {exc}"
                item["error"] = f"worker: {exc}"
            finally:
                part.unlink(missing_ok=True)
    finally:
        try:
            worker.shell(head + "if (Test-Path -LiteralPath $d) { Remove-Item -LiteralPath $d -Recurse -Force }", 120)
        except FAILURES:
            pass
    return "ok"


def capture(bundle, shots, output, target="worker", crf=12, preset="medium", plan=False):
    if target not in ("auto", "local", "worker"):
        raise ValueError("Capture target must be auto, local or worker")
    if not (0 <= int(crf) <= 18) or preset not in PRESETS:
        raise ValueError("CRF must be 0-18 and preset one of " + ", ".join(PRESETS))
    folder = Path(output).resolve()
    items = shot_list(shots, folder)
    root = Path(bundle).resolve(strict=True)
    if not (root / "index.html").is_file():
        raise ValueError("Bundle folder needs an index.html")
    worker = Worker.configured() if target in ("auto", "worker") else None
    if target == "worker" and worker is None:
        raise ValueError("No paired worker")
    machines = (["local"] if target != "worker" else []) + (["worker"] if worker else [])
    report = {"machines": machines, "crf": int(crf), "preset": preset, "shots": items}
    if plan:
        return report
    folder.mkdir(parents=True, exist_ok=True)
    queue = Queue(items)
    status = {}
    tmp = None
    try:
        threads = []
        if worker:
            tmp, archive = pack(root)

            def remote():
                try:
                    with awake(worker):
                        status["worker"] = run_worker(worker, archive, queue, crf, preset, "local" in machines)
                except Exception as exc:  # noqa: BLE001 - a thread must report, never vanish
                    status["worker"] = f"worker unavailable: {exc}"

            threads.append(threading.Thread(target=remote))
        if "local" in machines:
            def here():
                try:
                    run_local(str(root), items, queue, crf, preset)
                    status["local"] = "ok"
                except Exception as exc:  # noqa: BLE001
                    status["local"] = f"local stopped: {exc}"

            threads.append(threading.Thread(target=here))
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        if "local" in machines and queue.items:
            run_local(str(root), items, queue, crf, preset)  # shots the worker handed back late
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    for item in queue.items:
        item.setdefault("error", "not rendered: no machine left")
    report["status"] = status
    report["ok"] = all("result" in s for s in items)
    return report
