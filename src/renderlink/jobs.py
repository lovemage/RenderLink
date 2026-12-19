"""Encode into unique staging files. Acknowledge only verified local copies."""

import hashlib
import json
import re
import uuid
from pathlib import Path

from .scheduler import FF
from .transport import STATE, run


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def check_id(job):
    if not re.fullmatch("[0-9a-f]{32}", job):
        raise ValueError("Bad job ID")
    return job


def media(path, count=False):
    info = json.loads(
        run(
            [
                "ffprobe",
                "-v",
                "error",
                "-protocol_whitelist",
                "file",
                "-format_whitelist",
                "mov,matroska,webm",
                *(["-count_frames"] if count else []),
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(path),
            ],
            7200,
        )
    )
    video = next(
        (
            s
            for s in info["streams"]
            if s["codec_type"] == "video"
            and not s.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    if not video:
        raise ValueError("No video stream")
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), {})
    return {
        "duration": float(video.get("duration", info["format"].get("duration", 0))),
        "audio": audio.get("codec_name"),
        "video": video["codec_name"],
        "frames": int(video.get("nb_read_frames", 0)),
        "width": video["width"],
        "height": video["height"],
    }


def validate(path, spec, expected=None):
    sha = digest(path)
    if expected and sha != expected:
        raise ValueError("SHA-256 mismatch")
    actual = media(path, True)
    if (
        actual["video"] != "h264"
        or not actual["frames"]
        or actual["audio"] != ("aac" if spec["audio"] else None)
    ):
        raise ValueError("Output streams do not match")
    if spec["duration"] and abs(actual["duration"] - spec["duration"]) > 0.5:
        raise ValueError("Duration mismatch")
    if spec.get("smoke") and (
        actual["frames"],
        actual["width"],
        actual["height"],
        actual["duration"],
    ) != (300, 1920, 1080, 10):
        raise ValueError("Invalid smoke test")
    run(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-xerror",
            "-i",
            str(path),
            "-map",
            "0:v",
            "-map",
            "0:a?",
            "-f",
            "null",
            "-",
        ],
        7200,
    )
    return dict(actual, sha256=sha)


QUALITY = ("share", "high", "master")


def rate(encoder, quality):
    """Rate control per quality. share: 8 Mb/s for uploads and previews. high: constant
    quality on whichever encoder the machine has. master: libx264 CRF 14, for footage that
    will be edited again."""
    if quality == "share":
        return ["-b:v", "8M"]
    if quality == "master":
        if encoder != "libx264":
            raise ValueError("master quality needs libx264")
        return ["-crf", "14", "-preset", "slow"]
    if quality != "high":
        raise ValueError("Quality must be one of " + ", ".join(QUALITY))
    return {
        "libx264": ["-crf", "18", "-preset", "medium"],
        "h264_qsv": ["-global_quality", "20", "-preset", "slower"],
        "h264_amf": ["-rc", "cqp", "-qp_i", "18", "-qp_p", "20", "-qp_b", "22", "-quality", "quality"],
        "h264_nvenc": ["-rc", "vbr", "-cq", "19", "-b:v", "0", "-preset", "p6"],
    }[encoder]


def arguments(source, encoder, quality="high"):
    args = ["-nostdin", "-n", "-v", "error", "-xerror"]
    if source:
        args += [
            "-protocol_whitelist",
            "file",
            "-format_whitelist",
            "mov,matroska,webm",
            "-i",
            str(source),
            "-map",
            "0:V:0",
            "-map",
            "0:a:0?",
        ]
    else:
        args += [
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=1920x1080:rate=30:duration=10",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:sample_rate=48000:duration=10",
        ]
    fmt = "yuv420p" if encoder == "libx264" else "nv12"
    return args + [
        "-map_metadata",
        "-1",
        "-map_chapters",
        "-1",
        "-vf",
        "pad=ceil(iw/2)*2:ceil(ih/2)*2,format=" + fmt,
        "-c:v",
        encoder,
        *rate(encoder, quality),
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        "-f",
        "mp4",
    ]


def paths(job):
    return (
        FF
        + f"""
$d=Join-Path $HOME 'RenderLink/jobs/{check_id(job)}'
$src=Join-Path $d 'input.bin'
$out=Join-Path $d 'encoded.mp4'
"""
    )


def record_path(job):
    return STATE / (check_id(job) + ".json")


def fetch(worker, job):
    record = record_path(job)
    spec = json.loads(record.read_text(encoding="utf8"))
    final = Path(spec["output"])
    expected = worker.shell(
        paths(job) + "(Get-FileHash -LiteralPath $out).Hash"
    ).lower()
    if not re.fullmatch("[a-f0-9]{64}", expected):
        raise RuntimeError("Missing output hash")
    if final.exists():
        # Previous retrieval succeeded but acknowledgement might have been interrupted.
        result = validate(final, spec, expected)
    else:
        part = final.with_name(f".{job}.partial")
        if part.is_symlink():
            raise ValueError("Unexpected output link")
        worker.copy(part, f"RenderLink/jobs/{job}/encoded.mp4")
        result = validate(part, spec, expected)
        part.rename(final)
    worker.shell(
        paths(job)
        + f"""
if ((Get-FileHash -LiteralPath $out).Hash -ne '{expected}') {{ throw 'Changed output' }}
if (Test-Path -LiteralPath $src) {{ Remove-Item -LiteralPath $src }}
Remove-Item -LiteralPath $out
[IO.Directory]::Delete($d, $false)
if (Test-Path -LiteralPath $d) {{ throw 'Job directory still present' }}
"""
    )
    record.unlink()
    return dict(result, output=str(final), job=job, cleaned=True)


def execute(worker, item):
    final = Path(item["output"])
    source = Path(item["input"]) if item["input"] else None
    final.parent.mkdir(parents=True, exist_ok=True)
    if final.exists():
        raise FileExistsError(final)
    job = uuid.uuid4().hex
    spec = dict(item)
    if item["machine"] == "local":
        part = final.with_name(f".{job}.partial")
        try:
            run(["ffmpeg", *arguments(source, item["encoder"], item.get("quality", "high")), str(part)], 7200)
            result = validate(part, spec)
            part.rename(final)
            return dict(result, output=str(final))
        finally:
            part.unlink(missing_ok=True)

    STATE.mkdir(parents=True, exist_ok=True)
    record_path(job).write_text(json.dumps(spec), encoding="utf8")
    try:
        worker.shell(paths(job) + "New-Item -ItemType Directory -Path $d | Out-Null")
        script = paths(job) + "Set-Location -LiteralPath $d\n"
        if source:
            sha = digest(source)
            worker.copy(source, f"RenderLink/jobs/{job}/input.bin", upload=True)
            script += f"if ((Get-FileHash $src).Hash -ne '{sha}') {{ throw 'Source mismatch' }}\n"
        # Only fixed argument tokens and the probed encoder travel to PowerShell.
        args = arguments("input.bin" if source else None, item["encoder"], item.get("quality", "high"))
        script += (
            "$argv = @("
            + ",".join("'" + s.replace("'", "''") + "'" for s in args)
            + ")\n"
        )
        script += """
& $ff @argv 'encoding.mp4'
if ($LASTEXITCODE -ne 0) { throw 'FFmpeg failed' }
[IO.File]::Move((Join-Path $d 'encoding.mp4'), $out)
"""
        worker.shell(script, 7200)
        return fetch(worker, job)
    except Exception as exc:
        raise RuntimeError(
            f"Worker job {job}: {exc}. If encoding finished, use fetch {job}"
        ) from exc
