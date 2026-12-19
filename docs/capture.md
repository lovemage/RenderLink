# Capture: render WebGL shots on the handheld

`renderlink capture` renders frame-exact videos from a static web page, such as a Three.js scene
built with Vite. It can run on the paired handheld, on this PC, or on both at once. The browser
draws each frame and sends the raw pixels to a small local server. The server feeds them to ffmpeg
(libx264, CRF 0–18), so the output is a high-quality master. Capture does not use the 8 Mb/s
`share` rate.

```
renderlink capture <bundle> shots.json --out <folder> [--target worker|local|auto] [--crf 12] [--preset medium] [--plan]
```

- `bundle`: a folder with `index.html` and its files (for example `vite build --outDir bundle`).
  It must be static, contain no links (symlinks or junctions), and be 1 GiB or less.
- `shots.json`: `[{"name": "01_title.mp4", "params": {"scene": "title", "fps": "60"}, "cost": 4.2, "timeout": 3600}]`
  - `name`: letters, digits, `_ . -`, ending in `.mp4`.
  - `params` become the page's query string. Keys must match `[A-Za-z][A-Za-z0-9_]{0,31}`. Values
    may use only `A-Z a-z 0-9 _ . , : + -`, so no value can reach a shell.
  - `cost` is any number that grows with render time, such as seconds × samples. The most
    expensive shots go first.
  - `timeout` is in seconds (30–86400).
- `--target`
  - `worker` (default): the handheld renders every shot. The bundle is zipped, uploaded once,
    checked by SHA-256, and deleted when the job ends.
  - `local`: this PC's Chrome or Edge renders.
  - `auto`: both machines take shots from one queue. A shot that fails on the handheld goes back
    to the PC.
- `--plan` lists what would run and sends nothing.

Each finished file is checked before it is kept: the frame count and size come from ffprobe and
must match the page's header. Results are written as `name.partial.mp4` and renamed only after
they pass.

## The page contract

Capture opens `index.html?<params>&renderlink=ws://127.0.0.1:<port>/renderlink` in headless
Chrome or Edge. The flags are `--use-angle=d3d11 --enable-gpu --ignore-gpu-blocklist
--force-color-profile=srgb`. When the page sees `renderlink=` in its URL:

1. Open a WebSocket to that URL.
2. Send one text message as a JSON header: `{"width": 1080, "height": 1920, "fps": 60, "frames": 300, "flip": true}`.
   `flip: true` means the rows come bottom-up, as `gl.readPixels` returns them.
3. For each frame, draw it, then send one binary message of `width × height × 4` RGBA bytes.
   Wait for the text reply `ok` before drawing the next frame.
4. Send `done` and wait for `bye`. The video is complete only after `bye`.
5. On failure, send `error:<message>`. The shot fails with that message.

A minimal bridge:

```js
const ws = new WebSocket(url); await new Promise((r) => (ws.onopen = r));
const next = () => new Promise((r) => (ws.onmessage = (e) => r(e.data)));
ws.send(JSON.stringify({ width, height, fps, frames, flip: true }));
for (let i = 0; i < frames; i++) { draw(i); gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, buf); ws.send(buf); await next(); }
ws.send('done'); await next();
```

Render deterministically: drive time from the frame number, not from the clock, so every machine
produces the same frames.

## Choosing a machine: colour

The handheld (AMD Radeon 890M, Edge in Session 0) matched the reference render: background
(229,230,235) in both, SSIM 0.9976 over a full shot. On this PC (Intel Arc B390), the installed
Chrome 158 and Edge both drew the same scene with a blue cast: background (230,235,255), even at
one sample. A plain WebGL clear was correct on both machines, so the cast comes from this PC's
browser and GPU path, not from capture. None of these removed it: `--force-color-profile=srgb`
(still kept), Chrome instead of Edge, `--disable-direct-composition`, turning off the HDR
features, or `--disable-gpu-compositing`.

This is why `worker` is the default target. Before you use `local` or `auto` for final output on a
machine, compare one frame against a known-good render.

## Encoding existing videos: quality

`renderlink render`, `plan`, `smoke` and the MCP tools take `--quality`:

| quality | rate control | use |
|---|---|---|
| `share` | 8 Mb/s, the old fixed rate | previews and quick uploads |
| `high` (default) | constant quality: libx264 CRF 18, QSV `-global_quality 20`, AMF CQP 18/20/22, NVENC CQ 19 | delivery files |
| `master` | libx264 CRF 14 `slow`, on any machine | files that will be edited again |

Measured on the 10-second 1080p smoke clip (PSNR against the source):

| quality | machine | encoder | PSNR |
|---|---|---|---|
| share | PC | QSV | 47.9 dB |
| share | handheld | AMF | 46.7 dB |
| high | PC | QSV | 49.1 dB |
| high | handheld | AMF | 52.7 dB |
| master | PC | libx264 | 54.0 dB |

`batch` sends the longest files first, each to the machine with the least total duration
assigned so far.
