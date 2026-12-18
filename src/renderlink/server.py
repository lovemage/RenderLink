"""Local stdio only. No shell, pairing or credentials in the tool surface."""

from pathlib import Path
from typing import Literal

from .cli import batch
from .scheduler import discover

Target = Literal["auto", "cpu", "gpu", "local", "worker"]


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
        inputs: list[str], output_dir: str, target: Target = "auto"
    ) -> dict:
        """Preview placement for absolute local video paths. Sends no media. Probes encoders."""
        return batch([checked(p) for p in inputs], checked(output_dir), target, True)

    @server.tool()
    def renderlink_render(
        inputs: list[str], output_dir: str, target: Target = "auto"
    ) -> dict:
        """Encode approved files to new H.264 MP4 files. Auto/worker can send media over SSH. Use local for private files. Check ok and per-job errors."""
        return batch([checked(p) for p in inputs], checked(output_dir), target)

    server.run(transport="stdio")
