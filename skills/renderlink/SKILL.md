---
name: renderlink
description: Use RenderLink to check Windows PC and paired handheld encoders or plan and transcode trusted video files on local CPU, Intel QSV, AMD AMF, NVIDIA NVENC or a paired ROG Xbox Ally X. Use for RenderLink, 掌機轉檔, 雙機派工, or requests to offload FFmpeg encoding. Does not render 3D or editing project files.
---

Prefer the RenderLink MCP tools. Fall back to the installed renderlink CLI or python renderlink.py in a trusted checkout. Use absolute paths for approved input and output locations.

- Inspect capabilities with renderlink_doctor or `renderlink doctor`. A missing worker or failed probe means it is unavailable. Do not scan the LAN.
- Preview with renderlink_plan or `renderlink plan INPUT... --out DIR --target auto`. For a plan-only request stop here. Report selected machine, encoder, memory and any fallback.
- For an approved transcode call renderlink_render with inputs, output_dir and target or `renderlink render INPUT... --out DIR --target auto`. Submit a batch together. The worker receives full copies of assigned files. Use local when media may not leave this computer. Respect explicit CPU (cpu), local hardware (gpu), paired handheld (worker), or automatic distribution (auto). Do not silently override an explicit target.
- Output is H.264 MP4 and optional AAC. Preserve originals. Report success only for verified results and disclose any job errors. After a retrieval failure, use `renderlink fetch JOB_ID` for that completed job. Never request passwords in chat. Pairing belongs in the interactive setup wizard.
- Publishing videos and sharing files externally are separate decisions.
