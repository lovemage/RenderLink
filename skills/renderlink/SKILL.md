---
name: renderlink
description: Use RenderLink to check Windows PC and paired handheld encoders or plan and transcode trusted video files on local CPU, Intel QSV, AMD AMF, NVIDIA NVENC or a paired ROG Xbox Ally X, and render WebGL shots from a static page bundle on the handheld. Use for RenderLink, 掌機轉檔, 雙機派工, 掌機錄 3D 鏡頭, or requests to offload FFmpeg encoding. Does not open editing project files.
---

Prefer the RenderLink MCP tools. Fall back to the installed renderlink CLI or python renderlink.py in a trusted checkout. Use absolute paths for approved input and output locations.

- Inspect capabilities with renderlink_doctor or `renderlink doctor`. A missing worker or failed probe means it is unavailable. Do not scan the LAN.
- Preview with renderlink_plan or `renderlink plan INPUT... --out DIR --target auto`. For a plan-only request stop here. Report selected machine, encoder, memory and any fallback.
- For an approved transcode call renderlink_render with inputs, output_dir, target and quality or `renderlink render INPUT... --out DIR --target auto --quality high`. Quality is share (8 Mb/s), high (default, constant quality) or master (libx264 CRF 14); keep the default unless the user asks. Submit a batch together. The worker receives full copies of assigned files. Use local when media may not leave this computer. Respect explicit CPU (cpu), local hardware (gpu), paired handheld (worker), or automatic distribution (auto). Do not silently override an explicit target.
- For WebGL shots call renderlink_capture with bundle_dir (a folder whose index.html follows docs/capture.md), shots and output_dir, or `renderlink capture BUNDLE shots.json --out DIR`. The default target worker sends the whole bundle to the handheld; use local when it may not leave this computer. Use plan true to preview the split.
- For a HyperFrames project call renderlink_hyperframes with project_dir and output_file, or `renderlink hyperframes PROJECT -o OUT.mp4`. The default target auto splits it into chunks rendered on this PC and the handheld together and sends the project to the handheld; use local when it may not leave this computer. See docs/hyperframes.md.
- Output is H.264 MP4 and optional AAC. Preserve originals. Report success only for verified results and disclose any job errors. After a retrieval failure, use `renderlink fetch JOB_ID` for that completed job. Never request passwords in chat. Pairing belongs in the interactive setup wizard.
- Publishing videos and sharing files externally are separate decisions.
