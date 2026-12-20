"""Shared job planner for the command line and MCP."""

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .awake import awake
from .jobs import QUALITY, execute, fetch, media
from .scheduler import TARGETS, discover, routes
from .transport import Worker


def batch(inputs, output, target="auto", plan=False, smoke=False, quality="high"):
    if quality not in QUALITY:
        raise ValueError("Quality must be one of " + ", ".join(QUALITY))
    if not smoke and not inputs:
        raise ValueError("Supply at least one video")
    folder = Path(output).resolve()
    items, destinations = [], set()
    for raw in [None] if smoke else inputs:
        src = Path(raw).resolve(strict=True) if raw else None
        if not smoke and (
            not src
            or not src.is_file()
            or src.suffix.lower() not in {".mp4", ".mov", ".mkv", ".webm"}
        ):
            raise ValueError("Expected a local MP4, MOV, MKV or WebM file")
        final = folder / ((src.stem if src else "smoke") + ".renderlink.mp4")
        if final in destinations or final.exists():
            raise FileExistsError(f"Output exists or repeats: {final}")
        destinations.add(final)
        spec = media(src) if src else {"smoke": True, "duration": 10, "audio": True}
        items.append(dict(input=str(src) if src else None, output=str(final), **spec))
    worker, nodes = discover(target)
    choices = routes(nodes, target, quality)
    # Longest first, each to the machine with the least work so far (by duration, then count).
    load = {m: [0.0, 0] for m, _ in choices}
    for item in sorted(items, key=lambda j: -float(j.get("duration") or 0)):
        machine, enc = min(choices, key=lambda c: tuple(load[c[0]]))
        load[machine][0] += float(item.get("duration") or 0)
        load[machine][1] += 1
        item.update(machine=machine, encoder=enc, quality=quality)
    report = {"nodes": nodes, "quality": quality, "jobs": items}
    if plan:
        return report

    def queue(machine):
        selected = [j for j in items if j["machine"] == machine]
        if not selected:
            return
        try:
            with awake(worker if machine == "worker" else None):
                for j in selected:
                    try:
                        j["result"] = execute(worker, j)
                    except (
                        RuntimeError,
                        ValueError,
                        OSError,
                        subprocess.SubprocessError,
                        TimeoutError,
                        KeyError,
                    ) as exc:
                        j["error"] = str(exc)
        except (
            RuntimeError,
            ValueError,
            OSError,
            subprocess.SubprocessError,
            TimeoutError,
            KeyError,
        ) as exc:
            for j in selected:
                if "result" not in j:
                    j["error"] = str(exc)

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(queue, [m for m, _ in choices]))
    report["ok"] = all("result" in j for j in items)
    return report


def main():
    parser = argparse.ArgumentParser(prog="renderlink")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("doctor")
    sub.add_parser("mcp")
    sub.add_parser("setup")
    sub.add_parser("fetch").add_argument("job")
    pair = sub.add_parser("pair")
    pair.add_argument("host")
    cap = sub.add_parser("capture", help="render WebGL shots from a static page bundle")
    cap.add_argument("bundle", help="folder with index.html that follows docs/capture.md")
    cap.add_argument("shots", help='JSON file: [{"name": "a.mp4", "params": {...}, "cost": 1}]')
    cap.add_argument("--target", choices=("auto", "local", "worker"), default="worker",
                     help="worker (default): the handheld renders; local and auto also use this PC's browser")
    cap.add_argument("--out", default="output")
    cap.add_argument("--crf", type=int, default=12)
    cap.add_argument("--preset", default="medium")
    cap.add_argument("--plan", action="store_true")
    hf = sub.add_parser("hyperframes", help="render a HyperFrames project on this PC and the worker together")
    hf.add_argument("project", help="HyperFrames project folder (index.html with the root composition)")
    hf.add_argument("-o", "--output", required=True, help="new .mp4 file")
    hf.add_argument("--target", choices=("auto", "local", "worker"), default="auto",
                    help="auto (default): both machines take chunks; worker: only the handheld; local: only this PC")
    hf.add_argument("--quality", choices=("draft", "standard", "high"), default="high")
    hf.add_argument("--crf", type=int)
    hf.add_argument("--fps", type=int, help="default: the root composition's data-fps, else 30")
    hf.add_argument("--chunk-seconds", type=float, default=10)
    hf.add_argument("--plan", action="store_true")
    for name in ("plan", "render", "smoke"):
        cmd = sub.add_parser(name)
        if name != "smoke":
            cmd.add_argument("inputs", nargs="+")
        cmd.add_argument("--target", choices=TARGETS, default="auto")
        cmd.add_argument("--out", default="output")
        cmd.add_argument("--quality", choices=QUALITY, default="high",
                         help="share: 8 Mb/s; high: constant quality (default); master: libx264 CRF 14")
    if len(sys.argv) == 1 and getattr(sys, "frozen", False):
        sys.argv.append("setup")
    args = parser.parse_args()
    try:
        if args.action == "mcp":
            from .server import serve

            serve()
            return 0
        if args.action in ("setup", "pair"):
            from .setup import pair_host, wizard

            if args.action == "setup":
                wizard()
            else:
                pair_host(args.host)
            return 0
        if args.action == "doctor":
            data = discover()[1]
        elif args.action == "capture":
            from .capture import capture

            shots = json.loads(Path(args.shots).read_text(encoding="utf-8-sig"))
            data = capture(args.bundle, shots, args.out, args.target, args.crf, args.preset, args.plan)
        elif args.action == "hyperframes":
            from .hyperframes import hyperframes

            data = hyperframes(args.project, args.output, args.target, args.quality, args.crf, args.fps,
                               args.chunk_seconds, args.plan)
        elif args.action == "fetch":
            worker = Worker.configured()
            if worker is None:
                raise ValueError("No paired worker")
            with awake(worker):
                data = fetch(worker, args.job)
        else:
            data = batch(
                getattr(args, "inputs", []),
                args.out,
                args.target,
                args.action == "plan",
                args.action == "smoke",
                args.quality,
            )
        print(json.dumps(data, indent=2))
        return 0 if data.get("ok", True) else 1
    except (
        RuntimeError,
        ValueError,
        OSError,
        subprocess.SubprocessError,
        TimeoutError,
        KeyError,
    ) as exc:
        print(json.dumps({"error": str(exc)}))
        return 1
