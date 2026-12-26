// Sound and measurements, with the FFmpeg that comes with Remotion.
import { RenderInternals } from "@remotion/renderer";

const LOUDNESS = "I=-14:TP=-1.5:LRA=11";

async function run(bin, args, options = {}) {
  return RenderInternals.callFf({
    bin,
    args,
    indent: false,
    logLevel: "error",
    binariesDirectory: null,
    cancelSignal: undefined,
    options,
  });
}

/** The measurement FFmpeg prints at the end of a loudnorm pass. */
async function loudness(input, before = "") {
  const { stderr } = await run("ffmpeg", [
    "-hide_banner", "-nostdin", "-i", input, "-vn",
    "-af", `${before}loudnorm=${LOUDNESS}:print_format=json`, "-f", "null", "-",
  ]);
  return JSON.parse(stderr.slice(stderr.lastIndexOf("{"), stderr.lastIndexOf("}") + 1));
}

/** Joins one voice file per scene. Each is padded with silence to the length of its scene. */
export async function joinVoice(files, seconds, endSeconds, output) {
  const parts = files.map(
    (_, i) =>
      `[${i}:a]aresample=48000,aformat=sample_fmts=s16:channel_layouts=mono,apad,atrim=0:${seconds[i]},asetpts=PTS-STARTPTS[a${i}]`,
  );
  const joined = files.map((_, i) => `[a${i}]`).join("");
  await run("ffmpeg", [
    "-y", "-nostdin", ...files.flatMap((f) => ["-i", f]),
    "-filter_complex",
    `${parts.join(";")};${joined}concat=n=${files.length}:v=0:a=1,apad=pad_dur=${endSeconds}[out]`,
    "-map", "[out]", "-c:a", "pcm_s16le", output,
  ]);
}

/** Adds the voice to the silent video, at the loudness the platforms use. */
export async function addSound(video, voice, output) {
  const m = await loudness(voice);
  // Silence (the mock voice) has no loudness to correct.
  const silent = !Number.isFinite(Number(m.input_i)) || Number(m.input_i) < -69;
  const filter = silent
    ? "anull"
    : `loudnorm=${LOUDNESS}:linear=true:measured_I=${m.input_i}:measured_TP=${m.input_tp}` +
      `:measured_LRA=${m.input_lra}:measured_thresh=${m.input_thresh}:offset=${m.target_offset}`;
  await run("ffmpeg", [
    "-y", "-nostdin", "-i", video, "-i", voice, "-map", "0:v", "-map", "1:a",
    "-c:v", "copy", ...(silent ? [] : ["-af", filter]), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
    "-shortest", "-movflags", "+faststart", output,
  ]);
}

const W = 32;
const H = 56;

/** Longest black and longest unchanging stretch, from two small pictures of every second. */
async function pictureProblems(input) {
  const { stdout } = await run(
    "ffmpeg",
    ["-nostdin", "-i", input, "-an", "-r", "2", "-vf", `scale=${W}:${H}`, "-pix_fmt", "gray", "-c:v", "rawvideo", "-f", "image2pipe", "-"],
    { encoding: null, maxBuffer: 64 * 1024 * 1024 },
  );
  const size = W * H;
  let black = 0, still = 0, blackest = 0, stillest = 0;
  for (let at = 0; at + size <= stdout.length; at += size) {
    const picture = stdout.subarray(at, at + size);
    let sum = 0, moved = 0;
    for (let i = 0; i < size; i++) {
      sum += picture[i];
      if (at > 0) moved += Math.abs(picture[i] - stdout[at - size + i]);
    }
    black = sum / size < 20 ? black + 0.5 : 0;
    still = at > 0 && moved / size < 0.05 ? still + 0.5 : 0;
    blackest = Math.max(blackest, black);
    stillest = Math.max(stillest, still);
  }
  return { black_seconds: blackest, still_seconds: stillest };
}

export async function report(input) {
  const { stdout } = await run("ffprobe", [
    "-v", "error", "-show_streams", "-show_format", "-of", "json", input,
  ]);
  const { streams, format } = JSON.parse(stdout);
  const video = streams.find((s) => s.codec_type === "video");
  const audio = streams.find((s) => s.codec_type === "audio");
  const [frames, second] = video.r_frame_rate.split("/").map(Number);
  const sound = await loudness(input);
  const { stderr } = await run("ffmpeg", [
    "-hide_banner", "-nostdin", "-i", input, "-vn", "-af", "silencedetect=noise=-45dB:d=2", "-f", "null", "-",
  ]);
  const silences = [...stderr.matchAll(/silence_duration: ([\d.]+)/g)].map((m) => Number(m[1]));
  const number = (v) => (Number.isFinite(Number(v)) ? Number(v) : null);
  return {
    width: video.width,
    height: video.height,
    fps: frames / second,
    video_codec: video.codec_name,
    pixel_format: video.pix_fmt,
    audio_codec: audio?.codec_name ?? null,
    sample_rate: Number(audio?.sample_rate ?? 0),
    duration_ms: Math.round(Number(format.duration) * 1000),
    loudness: number(sound.input_i),
    true_peak: number(sound.input_tp),
    silence_seconds: Math.max(0, ...silences),
    ...(await pictureProblems(input)),
  };
}
