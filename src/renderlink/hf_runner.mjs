// RenderLink's HyperFrames runner. One call does one step of a distributed render:
//   node hf_runner.mjs browser  <request.json>   (the headless shell the producer would use)
//   node hf_runner.mjs plan     <request.json>   (this PC: project -> Plan v2 folder)
//   node hf_runner.mjs chunk    <request.json>   (either machine: one chunk -> mp4)
//   node hf_runner.mjs assemble <request.json>   (this PC: chunks -> final mp4)
// The request is a JSON file, so no path or value passes through a shell. The JSON result is written
// to request.result; the producer's log goes to request.log (or stderr).
import { appendFileSync, readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const [, , step, requestPath] = process.argv;
const request = JSON.parse(readFileSync(requestPath, "utf8").replace(/^\uFEFF/, ""));
const require = createRequire(join(request.modules, "package.json"));
const load = async (name) => import(pathToFileURL(require.resolve(name)).href);

const write = (level, args) => {
  const line = `[${level}] ` + args.map((a) => (typeof a === "string" ? a : JSON.stringify(a))).join(" ") + "\n";
  if (request.log) appendFileSync(request.log, line);
  else process.stderr.write(line);
};
const logger = {
  debug() {},
  info: (...a) => write("info", a),
  warn: (...a) => write("warn", a),
  error: (...a) => write("error", a),
  child() { return logger; },
};

async function run() {
  if (step === "browser") {
    const engine = await load("@hyperframes/engine");
    return { path: engine.resolveHeadlessShellPath() ?? null, node: process.version };
  }
  const producer = await load("@hyperframes/producer/distributed");
  if (step === "plan") {
    const r = await producer.planV2(request.project, { ...request.config, logger }, request.planDir);
    const manifest = producer.readPlanV2Manifest(r.planDir);
    const assembler = producer.listPlanV2ArtifactsForTarget(manifest, { role: "assembler" });
    return {
      hasAudio: assembler.some((a) => producer.isPlanAudioArtifactPath(a.path)),
      planDir: r.planDir, planHash: r.planHash, chunkCount: r.chunkCount, totalFrames: r.totalFrames,
      fps: r.fps, width: r.width, height: r.height, format: r.format,
      ffmpegVersion: r.ffmpegVersion, producerVersion: r.producerVersion, limitations: r.limitations,
    };
  }
  if (step === "chunk") {
    const r = await producer.renderChunkV2(request.planDir, request.index, request.output, { logger });
    return {
      outputPath: r.outputPath, framesEncoded: r.framesEncoded, frameRange: r.frameRange, sha256: r.sha256,
      durationMs: r.durationMs, workers: r.workers, captureMode: r.captureMode,
      launchCaptureMode: r.launchCaptureMode ?? null,
    };
  }
  if (step === "assemble") {
    const r = await producer.assembleV2(request.planDir, request.chunks, request.output, {
      logger, chunkCaptureModes: request.captureModes, chunkLaunchModes: request.launchModes,
    });
    return { outputPath: r.outputPath, framesEncoded: r.framesEncoded, fileSize: r.fileSize, durationMs: r.durationMs };
  }
  throw new Error(`Unknown step: ${step}`);
}

let out;
try {
  out = { ok: true, ...(await run()) };
} catch (err) {
  out = { ok: false, error: String(err?.message ?? err), code: err?.code ?? null };
  process.exitCode = 1;
}
writeFileSync(request.result, JSON.stringify(out));
