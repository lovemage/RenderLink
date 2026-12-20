# HyperFrames: render one project on both machines

`renderlink hyperframes` renders a [HyperFrames](https://www.npmjs.com/package/hyperframes) project
(a folder with `index.html` holding the root composition) on this PC and the paired handheld at the
same time.

```
renderlink hyperframes <project> -o <new.mp4> [--target auto|worker|local] [--quality high] [--crf N] [--fps N] [--chunk-seconds 10] [--plan]
```

It uses HyperFrames' own distributed renderer, `@hyperframes/producer/distributed` (the same
primitives its Lambda and Cloud Run renders use):

1. **Plan** (this PC): the project, its media and fonts are frozen into a Plan v2 folder, and the
   frames are split into chunks of `--chunk-seconds` (default 10 s).
2. **Chunks** (both machines): each machine takes the next chunk from one queue, like
   `capture --target auto`. A chunk is a closed-GOP H.264 file. A chunk that fails on the handheld,
   or that is lost when the handheld disconnects, goes back to this PC, and the handheld takes no more.
3. **Assemble** (this PC): the chunks are joined without re-encoding and the plan's audio is added.
   The result must have the plan's frame count and size before it replaces `name.mp4`.

`--target auto` (default) uses both machines, `worker` only the handheld, `local` only this PC.
`auto` and `worker` send the whole plan folder (the project and its media) to the handheld; use
`local` for private material. A plan folder over 2 GiB is not sent to the handheld: `auto` renders it
on this PC, `worker` fails. The plan is built under RenderLink's own state folder, never
inside the project, and the output must not exist yet: the finished file is moved into place only if
no other job has published that name meanwhile.

## The picture on both machines

Distributed chunks render with software GL (SwiftShader), with the virtual-time shim and fixed fonts,
so the machine barely changes the picture. In testing (a 48.7 s 1080×1920 Short), the chunk the
handheld drew matched this PC's render of the same frames at 56.5 dB PSNR. Two renders on this PC
differed from each other by the same amount (56–60 dB). Text, CJK fonts and colours looked identical.
The pixels are close, not guaranteed identical.

To keep them close, both machines run the same builds. This PC also runs the Node below (not the one
on PATH). The handheld gets each build the first time, in a folder named after the build's hash under
`hyperframes/v`. A folder is never replaced, so a job that is running keeps its build; later runs reuse
whatever is unchanged:

| part | from | to, under the worker's `RenderLink` folder |
|---|---|---|
| Node.js 26.7.0 | nodejs.org zip, checked against `SHASUMS256.txt` | `hyperframes/v/node-…` |
| `@hyperframes/producer` 0.10.56 | this PC's install in `.renderlink/hyperframes` | `hyperframes/v/producer-…` |
| chrome-headless-shell | the downloaded build this PC's producer picks (only a build in the HyperFrames or Puppeteer cache) | `hyperframes/v/shell-…` |
| ffprobe | this PC's | `hyperframes/v/ffprobe-…` |

FFmpeg must already be the same build on both machines. Pairing copies it; this command only
compares, and the worker side stops if they differ.

## Checks and failures

- Each chunk must cover exactly its planned frame range, and its file must match the SHA-256 the
  producer reported after it is copied back.
- The assembled file must be H.264 with the planned frame count, size and duration, and must have an
  audio track exactly when the plan has audio.
- A worker folder counts as installed only if its file count and size match the zip it came from.
- Each tool keeps only its 2 most recently used versions, on the handheld and on this PC; older ones
  are deleted automatically (`status.pruned`, `status.pruned_pc`). Only versions RenderLink installed
  are ever deleted, never the one the job uses, and never one a running job has leased: every job
  writes the versions it uses into a lease file in its job folder and refreshes it while it runs. A
  lease not refreshed for 24 hours belongs to a job that died. A version that cannot be moved aside
  because its files are open is skipped as busy.
- Setup on the handheld takes a lock on the handheld itself, so RenderLink running on two PCs takes
  turns. A lock not refreshed for 2 hours is from a setup that died and is taken over.
- If the handheld is offline, the browser is not a downloaded build, or its setup or a chunk fails, `auto` finishes on this PC and reports why
  in `status.worker`. With `--target worker` the job fails and the chunks left are reported as not
  rendered.
- Folders that could not be removed afterwards are listed in `status.cleanup`.

## Speed

Software GL is CPU work. On the test Short, a 300-frame chunk took about 17 s on this PC
(6 browsers) and 65 s on the handheld (3 browsers, limited by its free memory). The handheld adds
roughly a quarter of this PC's speed, and leaves this PC's CPU free for one more chunk at a time.
Compositions that lean on WebGL or video decoding are slower in software GL than in a normal
`hyperframes render`, which can use the GPU.
