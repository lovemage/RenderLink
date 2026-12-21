"""Create a release from a clean PyInstaller build, never from a configured folder."""

import hashlib
import sys
from importlib import metadata
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
app = root / "dist/renderlink"
archive = app.parent / "RenderLink-Windows-x64.zip"
with ZipFile(archive, "w", compression=ZIP_DEFLATED) as z:

    def add(src, name):
        if src.is_symlink() or any(
            part in (".renderlink", ".ssh") for part in src.parts
        ):
            raise ValueError("Refusing runtime state")
        z.write(src, "RenderLink/" + name)

    add(app / "renderlink.exe", "renderlink.exe")
    for f in sorted((app / "_internal").rglob("*")):
        if f.is_file():
            add(f, f.relative_to(app).as_posix())
    for f in [
        root / "LICENSE",
        *root.glob("README*.md"),
        root / "skills/renderlink/SKILL.md",
        root / "setup/handheld-setup.cmd",
        *root.glob("docs/*.md"),
        *root.glob("docs/assets/*"),
    ]:
        add(f, f.relative_to(root).as_posix())
    add(Path(sys.base_prefix) / "LICENSE.txt", "licenses/Python.txt")
    for dist in metadata.distributions():
        for f in dist.files or []:
            if ".dist-info/" in str(f) and f.name.lower().startswith(
                ("license", "copying", "notice")
            ):
                add(Path(dist.locate_file(f)), "licenses/" + str(f))
sha = hashlib.sha256(archive.read_bytes()).hexdigest()
(archive.parent / "SHA256SUMS.txt").write_text(
    f"{sha}  {archive.name}\n", encoding="ascii"
)
print(sha, archive)
