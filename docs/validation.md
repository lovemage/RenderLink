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
| Power | Both execution state calls succeeded during a real worker job. Long-duration battery standby, forced sleep and restart recovery have not been validated. |

The initial pair was configured manually. The packaged setup wizard has not been through a separate clean Windows onboarding cycle. Registration in a client is distinct from validating a live model session. NVIDIA NVENC is probed where available and has not been hardware-tested here. Steam Deck hardware has not been tested under Windows. SteamOS and Linux workers are outside this release.
