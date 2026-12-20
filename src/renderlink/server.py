"""Local stdio only. No shell, pairing or credentials in the tool surface."""

from pathlib import Path
from typing import Literal

from .cli import batch
from .scheduler import discover

Target = Literal["auto", "cpu", "gpu", "local", "worker"]
Quality = Literal["share", "high", "master"]
CaptureTarget = Literal["worker", "local", "auto"]


def checked(path: str):
    if not (Path(path).is_absolute() and path[1:3] in (":\\", ":/")):
        raise ValueError("Use absolute local Windows paths")
    resolved = Path(path).resolve()
    if resolved.drive.startswith("\\\\"):
        raise ValueError("Network shares are unsupported")
    return str(resolved)


def serve():
    from mcp.server.fastmcp import FastMCP

    server = FastMCP(
        "RenderLink",
        instructions="Plan and encode trusted local videos. Auto and worker may transfer media to the paired Windows device.",
    )

    @server.tool()
    def renderlink_doctor() -> dict:
        """Test H.264 encoders on this PC and its configured handheld. Return GPU, CPU and free RAM."""
        return discover()[1]

    @server.tool()
    def renderlink_plan(
        inputs: list[str], output_dir: str, target: Target = "auto", quality: Quality = "high"
    ) -> dict:
        """Preview placement for absolute local video paths. Sends no media. Probes encoders."""
        return batch([checked(p) for p in inputs], checked(output_dir), target, True, quality=quality)

    @server.tool()
    def renderlink_render(
        inputs: list[str], output_dir: str, target: Target = "auto", quality: Quality = "high"
    ) -> dict:
        """Encode approved files to new H.264 MP4 files. quality: share = 8 Mb/s, high = constant quality, master = libx264 CRF 14. Auto/worker can send media over SSH. Use local for private files. Check ok and per-job errors."""
        return batch([checked(p) for p in inputs], checked(output_dir), target, quality=quality)

    @server.tool()
    def renderlink_capture(
        bundle_dir: str,
        shots: list[dict],
        output_dir: str,
        target: CaptureTarget = "worker",
        crf: int = 12,
        preset: str = "medium",
        plan: bool = False,
    ) -> dict:
        """Render WebGL shots from a static page bundle (index.html that follows docs/capture.md) to H.264 MP4.
        shots: [{"name": "a.mp4", "params": {"key": "value"}, "cost": 1}]. worker (default) renders on the handheld,
        which sends the bundle there; local and auto also use this PC's browser. Check ok and per-shot errors."""
        from .capture import capture

        return capture(checked(bundle_dir), shots, checked(output_dir), target, crf, preset, plan)

    @server.tool()
    def renderlink_hyperframes(
        project_dir: str,
        output_file: str,
        target: CaptureTarget = "auto",
        quality: Literal["draft", "standard", "high"] = "high",
        crf: int | None = None,
        fps: int | None = None,
        chunk_seconds: float = 10,
        plan: bool = False,
    ) -> dict:
        """Render a HyperFrames project (folder with index.html) to a new MP4, split into chunks that this PC
        and the handheld render together (auto, default), only the handheld (worker) or only this PC (local).
        auto/worker send the project to the handheld; use local for private material. Chunks use software GL,
        so the two machines' frames match closely. Plans over 2 GiB stay on this PC. Check ok, chunks and status."""
        from .hyperframes import hyperframes

        return hyperframes(checked(project_dir), checked(output_file), target, quality, crf, fps, chunk_seconds, plan)

    server.run(transport="stdio")
