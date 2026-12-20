$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
python -m PyInstaller --clean --noconfirm --onedir --name renderlink --specpath build --paths . --add-data "$PWD\src\renderlink\*.ps1;src/renderlink" --add-data "$PWD\src\renderlink\*.mjs;src/renderlink" --collect-submodules mcp.server.fastmcp --copy-metadata mcp --copy-metadata jsonschema --collect-data jsonschema_specifications "$PWD\renderlink.py"
if ($LASTEXITCODE) { throw 'Build failed' }
