![RenderLink](docs/assets/renderlink.png)

[English](README.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

# RenderLink

Encode a batch of videos on a Windows PC and a paired handheld. RenderLink tests the actual FFmpeg encoders on both devices, routes whole files over SSH, then checks the returned MP4s. It also works with the PC alone.

**[⬇ Download Windows x64](https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip)** · [Setup page](https://lovemage.github.io/RenderLink/#en) · [SHA-256](https://github.com/lovemage/RenderLink/releases/latest) · [MIT](LICENSE)

> Try asking your AI assistant “Use RenderLink to plan A.mov and B.mp4. If the handheld is available, split the batch. Show me the verified outputs.”

![Where each video runs](docs/assets/routing.svg)

## First run

Use Windows x64 on a trusted LAN. The main PC needs OpenSSH Client, FFmpeg and ffprobe on PATH. The wizard offers FFmpeg via WinGet. The unsigned ZIP includes Python and MCP. Verify its SHA-256, then extract the whole folder on each machine.

1. On the PC, double-click `renderlink.exe`, choose **1** and note your LAN IPv4. Accept PATH integration if desired. Leave the pairing question open.
2. On the handheld, run `renderlink.exe` as administrator and choose **2**. Enter the PC IP and set the dedicated standard account password twice. Setup installs OpenSSH Server, starts it at boot and adds a scoped firewall rule. Keep the fingerprint visible.
3. On the PC, accept pairing, enter the handheld IPv4 and compare the **entire** SHA-256 fingerprint. Enter the new RenderLink password in SSH and approve copying a standalone FFmpeg. Continue using the handheld under your usual account.
4. Choose the AI clients to register or revisit **3**. Restart clients. After PATH changes, sign out and back in or use `.\renderlink.exe` from the extracted folder.

```powershell
renderlink doctor
renderlink smoke --target worker --out check
renderlink plan A.mov B.mp4 --out exports
renderlink render A.mov B.mp4 --out exports
```

Replace the example paths with your videos. `plan` sends no media. `smoke` creates a 10-second test pattern with sound. Use an empty output directory or distinct stems. Existing files are never replaced.

## Choose an encoder

| `--target` | Where each video runs |
|---|---|
| `auto` | Skip offline machines or those with under 2 GiB available. Prefer hardware, then local on ties. Alternate files across eligible machines. |
| `local` | Only the PC, hardware first, CPU fallback at probe time. No SSH. |
| `cpu` | Only local libx264. |
| `gpu` | Only local H.264 hardware, trying QSV, AMF and NVENC in that order. |
| `worker` | Only the paired Windows worker. Fails if unavailable. |

Independent queues run concurrently. One file uses one machine. RAM is measured separately. Input is trusted SDR MP4, MOV, MKV or WebM. Output is 8-bit H.264 at a target 8 Mb/s with the first audio track as AAC if present. No project rendering, subtitles or HDR preservation.

## Codex · Gemini CLI · Claude Code

Option **3** registers the local stdio MCP server with installed clients. For manual setup, choose the command for your client. Use an absolute executable path if necessary.

```powershell
codex mcp add renderlink -- renderlink mcp
gemini mcp add --scope user renderlink renderlink mcp
claude mcp add --scope user renderlink -- renderlink mcp
```

Use `renderlink_doctor`, `renderlink_plan` and `renderlink_render`. The latter two take `inputs` (absolute file paths), `output_dir` and `target`. Allow the client to use local tools. `auto` and `worker` can transfer the full input to your paired device. Use `local` for private material.

## Screen off, sleep and recovery

During jobs, RenderLink requests that Windows keep the active machines awake while allowing the screens to turn off. Option **4** on the worker requests 1–480 minutes awake before a job arrives. Plug in. Manual sleep, battery policy and Modern Standby can interrupt SSH. Wake a sleeping worker first.

If retrieval fails after encoding, run `renderlink fetch JOB_ID`. Cleanup follows SHA-256 comparison and full decoding. Incomplete encodes require a new job. Keep `.renderlink` private.

<a id="manual"></a>

## Manual SSH setup

On a fresh handheld, run in elevated PowerShell. Enter the main PC IPv4. For existing SSH accounts and firewall rules, follow the [guide](docs/guide.md) to preserve their settings.

```powershell
$pc = Read-Host 'Main PC IPv4'
net.exe user RenderLink * /add
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
Get-NetFirewallRule -Name OpenSSH-Server-In-TCP | Set-NetFirewallRule -RemoteAddress $pc -Profile Any -Enabled True
Set-Service sshd -StartupType Automatic
Start-Service sshd
Get-NetTCPConnection -LocalPort 22 -State Listen
Get-NetConnectionProfile
ipconfig
ssh-keygen.exe -lf "$env:ProgramData\ssh\ssh_host_ed25519_key.pub"
```

On the PC, compare the fingerprint displayed by `pair` with the handheld before accepting.

```powershell
$worker = Read-Host 'Handheld IPv4'
Test-NetConnection $worker -Port 22
renderlink pair $worker
renderlink doctor
```

Source users can replace `renderlink` with `python renderlink.py` using Python 3.10+. Install `requirements-mcp.txt` for MCP. The standard account needs a password separate from the Windows Hello PIN.

## What has been tested

Intel Arc B390 QSV, CPU libx264 and ROG Xbox Ally X Radeon 890M AMF. A 1080p30 synthetic clip took 1.81 s to encode on the handheld, excluding transfer and verification. Steam Deck is untested. SteamOS is unsupported.

[Setup & troubleshooting](docs/guide.md) · [Test log](docs/validation.md) · [Codex skill](skills/renderlink/SKILL.md) · [Build](docs/build.md) · [Issues](https://github.com/lovemage/RenderLink/issues)
