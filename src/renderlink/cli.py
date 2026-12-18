"""Shared job planner for the command line and MCP."""

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .awake import awake
from .jobs import execute, fetch, media
from .scheduler import TARGETS, discover, routes
from .transport import Worker


def batch(inputs, output, target="auto", plan=False, smoke=False):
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
    choices = routes(nodes, target)
    for i, item in enumerate(items):
        machine, enc = choices[i % len(choices)]
        item.update(machine=machine, encoder=enc)
    report = {"nodes": nodes, "jobs": items}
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
    for name in ("plan", "render", "smoke"):
        cmd = sub.add_parser(name)
        if name != "smoke":
            cmd.add_argument("inputs", nargs="+")
        cmd.add_argument("--target", choices=TARGETS, default="auto")
        cmd.add_argument("--out", default="output")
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
