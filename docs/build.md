# Build on Windows x64

Use CPython 3.13 with a clean virtual environment. The source CLI uses the standard library. MCP is optional for the source checkout and included in the Windows package. FFmpeg is installed separately.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-mcp.txt pyinstaller==6.22.3
python -m unittest discover -s tests -v
.\setup\build.ps1
python setup/test-mcp.py "$PWD\dist\renderlink\renderlink.exe"
python setup/package.py
```

Use a dedicated build folder. PyInstaller replaces its previous build output. Keep live configurations outside dist. The packaging script includes the application, embedded runtime, documentation and license notices. It writes a Windows ZIP and SHA256SUMS.txt under dist. Never add your SSH configuration or media to a release.

The main PC requires Windows OpenSSH Client and FFmpeg with ffprobe. A paired Windows worker requires OpenSSH Server and a standalone ffmpeg.exe. See [setup](guide.md) for the wizard, manual installation and removal.
