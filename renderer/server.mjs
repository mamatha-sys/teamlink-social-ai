// Draws pictures and videos from the templates. Only our own worker talks to it: it listens
// inside the app, keeps nothing, and has no keys and no access to the database.
import { openBrowser, renderMedia, renderStill, selectComposition } from "@remotion/renderer";
import { randomUUID } from "node:crypto";
import { createReadStream, createWriteStream, existsSync } from "node:fs";
import { mkdir, mkdtemp, readdir, rm, stat } from "node:fs/promises";
import { createServer } from "node:http";
import { availableParallelism, tmpdir } from "node:os";
import path from "node:path";
import { pipeline } from "node:stream/promises";

import { addSound, joinVoice, report } from "./media.mjs";

const PORT = Number(process.env.RENDERER_PORT ?? 4100);
const HOST = process.env.RENDERER_HOST ?? "127.0.0.1";
const SITE = path.join(import.meta.dirname, "dist");
// Installed with the app. Remotion would otherwise download one in the middle of a render.
const browserExecutable = process.env.RENDERER_BROWSER ?? "";
const licenseKey = process.env.REMOTION_LICENSE_KEY || null;
// Half of the processor, so the computer stays usable while a video is made.
const concurrency = Math.max(1, Math.min(4, Math.floor(availableParallelism() / 2)));
const chromiumOptions = { gl: process.env.RENDERER_GL || "swangle" };
const ID = /^[0-9a-f-]{36}$/;
const NAME = /^[a-z0-9_-]{1,40}\.[a-z0-9]{2,4}$/;
const TYPES = { ".jpg": "image/jpeg", ".png": "image/png", ".webp": "image/webp", ".mp4": "video/mp4", ".wav": "audio/wav", ".mp3": "audio/mpeg" };
const MAX_FILE = 400 * 1024 * 1024;
const JOB_HOURS = 3;

if (!existsSync(path.join(SITE, "index.html"))) throw new Error("Run 'npm run build' first");
if (!existsSync(browserExecutable)) throw new Error("RENDERER_BROWSER does not name a browser");
// A page that fails late must not stop the renderer; the render itself still reports its error.
process.on("unhandledRejection", (error) => console.error(error));
const work = await mkdtemp(path.join(tmpdir(), "teamlink-render-"));

let browser = null;
async function getBrowser() {
  browser ??= openBrowser("chrome", { browserExecutable, chromiumOptions, logLevel: "error" });
  try {
    return await browser;
  } catch (error) {
    browser = null;
    throw error;
  }
}

async function render(id, { template, props }) {
  const folder = path.join(work, id);
  const inputProps = { ...props, files: `http://127.0.0.1:${PORT}/jobs/${id}` };
  const puppeteerInstance = await getBrowser();
  const common = { serveUrl: SITE, inputProps, puppeteerInstance, browserExecutable, chromiumOptions, logLevel: "error" };
  const composition = await selectComposition({ ...common, id: template });
  const cover = path.join(folder, "cover.jpg");
  const picture = { ...common, composition, output: cover, imageFormat: "jpeg", jpegQuality: 90, overwrite: true };
  if (template === "slide") {
    await renderStill({ ...picture, frame: 0 });
    return { files: ["cover.jpg"], width: composition.width, height: composition.height };
  }
  const [silent, voice, video] = ["silent.mp4", "voice.wav", "video.mp4"].map((n) => path.join(folder, n));
  // The hook is on the screen half a second into the first scene.
  await renderStill({ ...picture, frame: 15 });
  await renderMedia({
    ...common, composition, outputLocation: silent, codec: "h264", crf: 20, pixelFormat: "yuv420p", colorSpace: "bt709",
    muted: true, concurrency, licenseKey, overwrite: true, x264Preset: "medium",
  });
  await joinVoice(
    props.voices.map((n) => path.join(folder, n)), props.scenes.map((s) => s.seconds), props.endSeconds, voice,
  );
  await addSound(silent, voice, video);
  return { files: ["video.mp4", "cover.jpg"], ...(await report(video)) };
}

let last = Promise.resolve();
/** One at a time: two videos together would take all the memory. */
function inTurn(job) {
  const result = last.then(job, job);
  last = result.catch(() => {});
  return result;
}

function send(res, status, body) {
  res.writeHead(status, { "content-type": "application/json" });
  res.end(JSON.stringify(body));
}

async function sendFile(req, res, name) {
  const { size } = await stat(name);
  const [, from, to] = /^bytes=(\d+)-(\d*)$/.exec(req.headers.range ?? "") ?? [];
  const start = Number(from ?? 0);
  const end = to ? Math.min(Number(to), size - 1) : size - 1;
  if (start > end) return send(res, 416, { error: "range" });
  res.writeHead(from === undefined ? 200 : 206, {
    "content-type": TYPES[path.extname(name)] ?? "application/octet-stream",
    "content-length": end - start + 1,
    "accept-ranges": "bytes",
    "access-control-allow-origin": "*",
    ...(from === undefined ? {} : { "content-range": `bytes ${start}-${end}/${size}` }),
  });
  await pipeline(createReadStream(name, { start, end }), res);
}

async function readJson(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > 1024 * 1024) throw new Error("too large");
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf8"));
}

async function forgetOldJobs() {
  for (const id of await readdir(work)) {
    const { mtimeMs } = await stat(path.join(work, id));
    if (Date.now() - mtimeMs > JOB_HOURS * 3600_000) await rm(path.join(work, id), { recursive: true, force: true });
  }
}

async function handle(req, res) {
  const [, area, id, name, ...rest] = new URL(req.url, "http://renderer").pathname.split("/");
  const { method } = req;
  if (method === "GET" && area === "health") return send(res, 200, { ok: true });
  if (area !== "jobs" || rest.length) return send(res, 404, { error: "not_found" });
  const folder = id && ID.test(id) ? path.join(work, id) : null;
  if (method === "GET" && folder && NAME.test(name ?? "")) {
    const file = path.join(folder, name);
    return existsSync(file) ? sendFile(req, res, file) : send(res, 404, { error: "not_found" });
  }
  // A web page cannot send this header to another address without being allowed to.
  if (req.headers["x-teamlink"] !== "renderer") return send(res, 403, { error: "forbidden" });
  if (method === "POST" && !id) {
    await forgetOldJobs();
    const made = randomUUID();
    await mkdir(path.join(work, made));
    return send(res, 201, { id: made });
  }
  if (!folder || !existsSync(folder)) return send(res, 404, { error: "not_found" });
  if (method === "PUT" && NAME.test(name ?? "")) {
    if (Number(req.headers["content-length"] ?? Infinity) > MAX_FILE) return send(res, 413, { error: "too_large" });
    await pipeline(req, createWriteStream(path.join(folder, name)));
    return send(res, 201, {});
  }
  if (method === "POST" && name === "render") {
    const body = await readJson(req);
    if (!["slide", "video"].includes(body.template)) return send(res, 422, { error: "template" });
    return send(res, 200, await inTurn(() => render(id, body)));
  }
  if (method === "DELETE" && !name) {
    await rm(folder, { recursive: true, force: true });
    return send(res, 200, {});
  }
  return send(res, 405, { error: "method" });
}

const server = createServer((req, res) => {
  handle(req, res).catch((error) => {
    const text = String(error?.message ?? error);
    const known = ["TEXT_TOO_LONG", "FONT_MISSING"].find((code) => text.includes(code));
    if (!known) console.error(error);
    if (res.headersSent) res.destroy();
    else send(res, known ? 422 : 500, { error: known ?? "render_failed", detail: text.slice(0, 500) });
  });
});
server.requestTimeout = 0;
server.listen(PORT, HOST, () => console.log(`renderer started on ${HOST}:${PORT}`));

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, async () => {
    await rm(work, { recursive: true, force: true });
    process.exit(0);
  });
}
