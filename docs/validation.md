# Validation log · Windows x64

The test media consisted of a synthetic 1920 × 1080 pattern at 30 fps and a 440 Hz tone. These observations describe one setup. Actual throughput depends on source decoding, filters, network and power limits.

| Test | Observed result |
| --- | --- |
| OpenSSH pairing | A dedicated standard account authenticated with a source-restricted Ed25519 key. A vendor account and desktop PIN were unnecessary. |
| Main PC | Intel Core Ultra X7 358H, Intel Arc B390. H.264 QSV and CPU libx264 passed. |
| ROG Xbox Ally X | Ryzen AI Z2 Extreme, Radeon 890M. H.264 AMF and CPU libx264 passed probes. |
| Initial standalone worker test | FFmpeg 9.0.2, H.264 AMF, 8 Mb/s target, AAC 128 kb/s. Worker encoding took 1.808 s. Total duration was 10.000 s, 300 frames. Transfer and validation are outside that time. |
| Offline preflight | During a connection timeout both files completed on local QSV. |
| Connected batch | Two distinct files assigned to QSV and AMF in concurrent queues. Both returned 300 frames and AAC. Hash and full decode checks passed. Worker job directory removed. |
| Retrieval retry | Simulated a transfer failure after real remote encoding. Fetch recovered all 300 frames and verified the output before cleanup. |
| Packaged MCP | SDK stdio client discovered three tools. Doctor, plan and render ran on two devices. Verified an environment fix for Windows OpenSSH when ProgramData is omitted by the client. |
| Batch benchmark | Four synthetic 60 s 1080p60 clips, 290 MB each (40 Mb/s H.264, AAC), to H.264 8 Mb/s. End-to-end wall time including LAN transfer, SHA-256 and full-decode verification: `cpu` 151 s, `worker` 141 s, `local` (QSV) 88 s, `auto` (QSV + AMF) 80 s. All 16 outputs verified. A raw QSV encode of one clip without verification took 9.2 s. |
| Single-clip timing | Same source format, one file per run, end to end: 15 s clip `cpu` 10.2 s, `local` 7.6 s, `worker` 24.9 s; 60 s clip 35.2 s, 21.6 s, 44.8 s; 180 s clip 104.1 s, 60.2 s, 97.2 s. Raw SCP upload of 289 MB to the worker took 7.6 s. A worker job carries roughly 18 s of fixed overhead. |
| Package install | `uv build` wheel installed with uvx on Python 3.10 and 3.13. `doctor` ran, MCP stdio listed three tools, state resolved to `%USERPROFILE%\.renderlink`. |
| HyperFrames (0.3.0) | A 48.7 s 1080×1920 30 fps HyperFrames Short, 1462 frames in 5 chunks of 300. `auto`: 4 chunks on this PC (about 17 s each, 6 browsers) and 1 on the handheld (65 s, 3 browsers), 122–137 s end to end, H.264 + AAC with the planned frame count, size and duration. The handheld's chunk matched this PC's render of the same frames at 56.5 dB PSNR, the same spread as two PC renders (56–60 dB). A paired but unreachable worker: `auto` finished on this PC (about 105 s), `worker` failed in about 20 s with every chunk reported. Pruning on the handheld removed an unused old version, kept a leased one as busy and left a folder RenderLink did not make untouched. A second setup waited for the handheld setup lock. Packaged build: MCP stdio listed five tools, and `hyperframes --target worker` from a fresh state rendered all 5 chunks on the handheld (about 65 s each), output verified. |
| Handheld setup file (0.3.1) | `setup/handheld-setup.cmd` holds `worker.ps1` unchanged (a test checks this); its PowerShell parses without errors and its private-IPv4 check accepted and refused 9 sample inputs as expected. The launcher read and ran its own script from a path with spaces. On the paired handheld, whose SSH had been set to start manually, the same elevation and `Set-Service sshd -StartupType Automatic` commands from a USB copy set it to automatic, and after a restart the PC reached it over SSH within about a minute of boot. The full file has not yet been run on a fresh handheld. |
| Power | Both execution state calls succeeded during a real worker job. Long-duration battery standby, forced sleep and restart recovery have not been validated. |

The initial pair was configured manually. The packaged setup wizard has not been through a separate clean Windows onboarding cycle. Registration in a client is distinct from validating a live model session. NVIDIA NVENC is probed where available and has not been hardware-tested here. Steam Deck hardware has not been tested under Windows. SteamOS and Linux workers are outside this release.
