<p align="center">
  <img src="docs/assets/renderlink.png" alt="RenderLink: a Windows PC and a handheld gaming PC sharing a video encoding batch over the local network">
</p>

<h3 align="center">That idle handheld or spare PC can encode your videos.</h3>

<p align="center">
  <a href="https://github.com/lovemage/RenderLink/actions/workflows/tests.yml"><img src="https://github.com/lovemage/RenderLink/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="https://github.com/lovemage/RenderLink/releases/latest"><img src="https://img.shields.io/github/v/release/lovemage/RenderLink?color=ffa568" alt="Release"></a>
  <img src="https://img.shields.io/badge/Windows-x64-0078D4?logo=windows&logoColor=white" alt="Windows x64">
  <img src="https://img.shields.io/badge/MCP-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Gemini%20CLI-6E56CF" alt="MCP for Claude Code, Codex and Gemini CLI">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT"></a>
</p>

<p align="center">
  <b>1.9× faster than CPU-only</b> · <b>hand the whole batch to the handheld and keep your PC free</b> · <b>one sentence from your AI assistant</b>
</p>

<p align="center">
  Read in: <b>English</b> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <a href="https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip"><b>⬇ Download for Windows x64</b></a> ·
  <a href="#quick-start">Quick start</a> · <a href="#benchmarks">Benchmarks</a> · <a href="#how-it-works">How it works</a> ·
  <a href="#use-it-from-your-ai-assistant">AI assistants</a> · <a href="#faq">FAQ</a>
</p>

---

A batch of videos on one PC waits in a single queue, while the hardware encoder in the ROG Ally, old laptop or second desktop next to it sits idle. RenderLink tests the real FFmpeg encoders on both machines, splits the batch file by file over SSH, runs both queues at once, and verifies every MP4 before it lands in your folder. No cloud upload, no account, and it also works on one PC alone.

> Ask your AI assistant: *"Use RenderLink to plan A.mov and B.mp4. If the handheld is available, split the batch. Show me the verified outputs."*

## Start here

| You have | Go to |
|---|---|
| **One Windows PC** | [Quick start](#quick-start), steps 1 and 5 only. `--target local` picks QSV, AMF or NVENC with no SSH. |
| **A PC plus a Windows handheld or spare PC** | [Quick start](#quick-start): pair once, then every batch can use both. |
| **Claude Code, Codex or Gemini CLI** | [Use it from your AI assistant](#use-it-from-your-ai-assistant). |
| **uv instead of a ZIP** | [Install with uv](#install-with-uv). |
| **Want proof first** | [Benchmarks](#benchmarks). |

## Quick start

Both machines run Windows x64 on a trusted LAN. The main PC needs OpenSSH Client plus FFmpeg and ffprobe on PATH (the wizard offers FFmpeg via WinGet).

**1 · Download.** Get the [ZIP](https://github.com/lovemage/RenderLink/releases/latest/download/RenderLink-Windows-x64.zip), check its [SHA-256](https://github.com/lovemage/RenderLink/releases/latest) and extract the whole folder on each machine. It is unsigned and includes Python and MCP.

**2 · Main PC.** Double-click `renderlink.exe`, choose **1** and note your LAN IPv4. Accept PATH integration if you like. Leave the pairing question open.

**3 · Worker.** On the handheld, run `renderlink.exe` as administrator and choose **2**. Enter the PC's IP and set a password for the dedicated standard account twice. Setup installs OpenSSH Server, starts it at boot and adds a firewall rule scoped to your PC. Keep the fingerprint on screen. Without copying RenderLink to the handheld: copy [`setup/handheld-setup.cmd`](setup/handheld-setup.cmd) there, for example on a USB stick, double-click it and accept the administrator prompt. It asks the same questions and runs the same steps as option **2**.

**4 · Pair.** Back on the PC, accept pairing, enter the handheld's IPv4 and compare the **entire** SHA-256 fingerprint. Type the new RenderLink password at the SSH prompt and approve copying a standalone FFmpeg. Keep using the handheld under your usual account. Then pick the AI clients to register, or come back to option **3** later.

**5 · Encode.**

```powershell
renderlink doctor                                   # what each machine can encode
renderlink smoke --target worker --out check        # 10-second test pattern with sound
renderlink plan   A.mov B.mp4 --out exports         # preview placement, sends no media
renderlink render A.mov B.mp4 --out exports         # encode, fetch, verify
```

Replace the example paths with your videos. Use an empty output folder or distinct names. Existing files are never replaced. After PATH changes, sign out and back in, or run `.\renderlink.exe` from the extracted folder.

## Benchmarks

Four 60-second 1080p60 clips (290 MB each, 40 Mb/s H.264 with AAC), encoded to H.264 8 Mb/s (`--quality share`). Wall-clock time for the whole batch, **including** transfer over the LAN, SHA-256 checks and full-decode verification.

| Where it ran | `--target` | Batch time | vs CPU-only |
|---|---|---:|---:|
| Main PC CPU (Core Ultra X7 358H, libx264) | `cpu` | 151 s | 1.0× |
| Handheld alone (ROG Xbox Ally X, Radeon 890M AMF) | `worker` | 141 s | 1.1× |
| Main PC GPU (Intel Arc B390 QSV) | `local` | 88 s | 1.7× |
| **Both, split automatically** (QSV + AMF) | `auto` | **80 s** | **1.9×** |

What this means:

- With no hardware encoder on the PC, adding the handheld roughly halves the batch.
- The handheld alone finishes faster than the PC's CPU, so `--target worker` frees the PC for editing or gaming while the batch runs.
- With a fast GPU already on the PC, the handheld adds about 10%. A raw QSV encode of one clip takes 9.2 s, and most of the remaining time is verification. So verification is the next thing to speed up.

### Single clips

One file at a time, same source format and the same end-to-end timing:

| Clip length | PC CPU | PC GPU (QSV) | Handheld only |
|---|---:|---:|---:|
| 15 s | 10.2 s | 7.6 s | 24.9 s |
| 60 s | 35.2 s | 21.6 s | 44.8 s |
| 180 s | 104.1 s | 60.2 s | 97.2 s |

Uploading 289 MB took 7.6 s, so the network is not the bottleneck. Each worker job carries about 18 s of fixed overhead (SSH sessions, the power request, the encoder probe and verification). For a single clip, the handheld beats a CPU-only PC from roughly 2 minutes of footage and never beats a PC with a hardware encoder. Keep single short clips on the PC. The handheld pays off for batches, or when you want the PC free.

Synthetic test media on one home setup. Your numbers depend on source codecs, the network and power limits. Run the same commands on your own files to compare. Details are in the [test log](docs/validation.md).

## How it works

![Where each video runs](docs/assets/routing.svg)

| Step | What happens |
|---|---|
| **Probe** | Each machine encodes five test frames with QSV, AMF, NVENC and libx264. Only encoders that actually work are offered. Free RAM is measured too. |
| **Route** | Hardware first, the local PC on ties. The longest files go first, each to the machine with the least total duration so far. Offline machines and those under 2 GiB free are skipped. |
| **Transfer** | Whole files go to the paired worker over SSH, with a pinned Ed25519 host key and a key restricted to your PC's address. |
| **Encode** | One queue per machine, running at the same time. One file uses one machine. |
| **Verify** | The returned MP4 must match its SHA-256, have H.264 video, the expected audio and duration, and decode end to end. |
| **Clean up** | The worker's copy is deleted only after the PC's copy checks out. |

**No cloud, no overwrites, no shared admin account, and nothing on the worker is deleted until your copy is verified.**

### Choose where it runs

| `--target` | Where each video runs |
|---|---|
| `auto` | Skip offline machines or those with under 2 GiB available. Prefer hardware, then local on ties. Balance total duration across eligible machines. |
| `local` | Only the PC, hardware first, CPU fallback at probe time. No SSH. |
| `cpu` | Only local libx264. |
| `gpu` | Only local H.264 hardware, trying QSV, AMF and NVENC in that order. |
| `worker` | Only the paired Windows worker. Fails if unavailable. |

Input is trusted SDR MP4, MOV, MKV or WebM. Output is 8-bit H.264, with the first audio track as AAC if present. `--quality` sets the rate control:

| `--quality` | Rate control |
|---|---|
| `share` | 8 Mb/s, for previews and quick uploads |
| `high` (default) | Constant quality on each machine's encoder: libx264 CRF 18, QSV 20, AMF CQP 18/20/22, NVENC CQ 19 |
| `master` | libx264 CRF 14 `slow` on every machine, for files that will be edited again |

### Render WebGL shots

`renderlink capture <bundle> shots.json --out <folder>` renders frame-exact videos from a static web page, such as a Three.js scene, on the handheld (`--target worker`, the default), on this PC (`local`) or on both (`auto`). Frames go straight from the browser to libx264 at CRF 0–18. See [docs/capture.md](docs/capture.md) for the page contract, and for why the handheld is the default (this PC's browsers drew a colour cast in testing).

### Render HyperFrames projects

`renderlink hyperframes <project> -o out.mp4` renders a HyperFrames project on this PC and the handheld together (`--target auto`, the default), splitting it into chunks with HyperFrames' own distributed renderer and joining them on this PC. Both machines run the same Node, producer and headless shell builds (the handheld gets them on first use, and only the 2 most recently used versions of each are kept; FFmpeg must already match, as pairing sets up), and chunks use software GL, so the two machines' frames match closely. See [docs/hyperframes.md](docs/hyperframes.md).

## Use it from your AI assistant

Option **3** registers the local stdio MCP server with the clients it finds. To do it by hand:

```powershell
claude mcp add --scope user renderlink -- renderlink mcp
codex mcp add renderlink -- renderlink mcp
gemini mcp add --scope user renderlink renderlink mcp
```

Use an absolute executable path if `renderlink` is not on PATH. The tools are `renderlink_doctor`, `renderlink_plan`, `renderlink_render`, `renderlink_capture` and `renderlink_hyperframes`. Plan and render take `inputs` (absolute file paths), `output_dir`, `target` and `quality`. Capture takes `bundle_dir`, `shots` and `output_dir`, and sends the bundle to the handheld by default. Allow the client to use local tools. `auto` and `worker` can send the full input to your paired device, so use `local` for private material. A [Codex skill](skills/renderlink/SKILL.md) is included.

## Install with uv

Prefer not to download the ZIP? With [uv](https://docs.astral.sh/uv/) installed, this puts `renderlink` on PATH with Python and MCP included. Pairing state is kept in `%USERPROFILE%\.renderlink`. On the worker, run `renderlink setup` as administrator and choose **2**.

```powershell
uv tool install git+https://github.com/lovemage/RenderLink
renderlink setup
```

Or register the MCP server without installing anything:

```powershell
claude mcp add --scope user renderlink -- uvx --from git+https://github.com/lovemage/RenderLink renderlink mcp
```

From a checkout, replace `renderlink` with `python renderlink.py` (Python 3.10+) and install `requirements-mcp.txt` for MCP.

## Supported hardware

| Hardware | Encoder | Status |
|---|---|---|
| Intel Arc B390 (Core Ultra X7 358H) | `h264_qsv` | Tested |
| ROG Xbox Ally X (Radeon 890M) | `h264_amf` | Tested |
| Any x64 CPU | `libx264` | Tested |
| NVIDIA GeForce / RTX | `h264_nvenc` | Probed, not yet hardware-tested |
| Other Windows 10/11 x64 PCs as worker | any of the above | Should work, reports welcome |
| Steam Deck running Windows | `h264_amf` | Untested |
| SteamOS, Linux, macOS | | Not supported |

Tried it on something else? [Open an issue](https://github.com/lovemage/RenderLink/issues) with your `renderlink doctor` output and we'll add it here.

## Screen off, sleep and recovery

During jobs, RenderLink asks Windows to keep the active machines awake while still letting the screens turn off. Option **4** on the worker keeps it awake for 1–480 minutes before a job arrives. Plug in. Manual sleep, battery policy and Modern Standby can still interrupt SSH, so wake a sleeping worker first.

If retrieval fails after encoding, run `renderlink fetch JOB_ID`. Cleanup follows SHA-256 comparison and full decoding. An interrupted encode needs a new job. Keep `.renderlink` private.

## After a restart

Nothing from RenderLink runs on the worker between jobs. The PC connects over SSH for each batch, so the worker only needs the OpenSSH Server service, which starts at boot without anyone signing in.

- **SSH must start at boot.** Option **2** sets this. `renderlink doctor` shows a `warning` when the worker's SSH starts manually. To fix it, re-run option **2** on the worker as administrator. The existing account and firewall rule are kept. Or double-click [`setup/handheld-setup.cmd`](setup/handheld-setup.cmd) on the worker again (see step 3).
- **Sleep.** RenderLink cannot wake a sleeping worker. Answer **Y** to *never sleep while plugged in* in option **2**, or use option **4** before a batch. Battery settings are left alone.
- **Keep both IP addresses fixed.** Pairing is tied to the worker's address, and the worker only accepts the key from the PC's address. Reserve both in your router's DHCP settings. If one changes, see [the guide](docs/guide.md#an-existing-ssh-installation).
- **A restart during a job** stops that encode. If the worker finished encoding first, `renderlink fetch JOB_ID` retrieves the file. Otherwise, run the job again.

<a id="manual"></a>

## Manual SSH setup

<details>
<summary>Set up the worker by hand instead of using option 2</summary>

On a fresh handheld, run in elevated PowerShell and enter the main PC's IPv4. For existing SSH accounts and firewall rules, follow the [guide](docs/guide.md) to preserve their settings.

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

The standard account needs a password separate from the Windows Hello PIN.

</details>

## FAQ

**Do my videos leave my network?**
No. They only go to the worker you paired, over SSH on your LAN. `--target local`, `cpu` and `gpu` never open an SSH connection.

**Does it split one long video across machines?**
No. One file runs on one machine. A batch of several files is where the second machine helps.

**My PC already has a fast GPU. Is this worth it?**
It adds a second queue (about 10% in the benchmark above), or it takes the whole batch with `--target worker` so the PC stays free.

**What formats and settings are supported?**
Input: SDR MP4, MOV, MKV or WebM. Output: H.264 plus AAC, at `share` (8 Mb/s), `high` (constant quality, the default) or `master` (libx264 CRF 14). HDR, subtitles and HEVC/AV1 are not supported yet.

**I edit one-minute shorts. Should I send them to the handheld?**
Not one at a time. A 60-second clip takes 22 s on a PC with QSV and 45 s on the handheld, including transfer. Send a batch instead, or use the handheld to keep the PC free. See [Single clips](#single-clips).

**Will it overwrite my files?**
Never. It refuses an existing output name, and originals are not modified.

**The ZIP is unsigned. Is that safe?**
Check the SHA-256 on the release page, or install from source with [uv](#install-with-uv) and read the code first. It is about 1,000 lines.

**Does the handheld need to stay on my account?**
No. Encoding runs under a separate standard `RenderLink` account over SSH. You keep playing under your usual login.

## Contributing

Bug reports, hardware reports and pull requests are welcome in [Issues](https://github.com/lovemage/RenderLink/issues). See the [setup and troubleshooting guide](docs/guide.md) and the [build notes](docs/build.md). Tests run with `python -m unittest discover -s tests -v`.

⭐ If RenderLink saves you encoding time, a star helps other handheld and home-lab users find it.

## License

[MIT](LICENSE)
