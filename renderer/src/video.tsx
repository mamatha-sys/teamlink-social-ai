import {
  AbsoluteFill,
  Img,
  interpolate,
  OffthreadVideo,
  Sequence,
  useCurrentFrame,
} from "remotion";

import { frames, palette, type SceneProps, type VideoProps } from "./design";
import { AiLabel, file, Fit, Logo, MockBand, Page, useFont } from "./parts";

/** Apps draw their own buttons over the top 14%, the bottom 35% and the sides, so all text stays
 * between these lines of a 1080 x 1920 picture. */
const TOP = 280;
const BOTTOM = 1240;
const SIDE = 80;

function Background({ scene, index }: { scene: SceneProps; index: number }) {
  const frame = useCurrentFrame();
  const length = frames(scene.seconds);
  if (scene.kind === "video") {
    return (
      <OffthreadVideo
        muted
        src={file(scene.file)}
        style={{ width: "100%", height: "100%", objectFit: "cover" }}
      />
    );
  }
  const zoom = interpolate(frame, [0, length], index % 2 ? [1.12, 1] : [1, 1.12]);
  return (
    <Img
      src={file(scene.file)}
      style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${zoom})` }}
    />
  );
}

function Scene({ scene, index, props }: { scene: SceneProps; index: number; props: VideoProps }) {
  const frame = useCurrentFrame();
  const c = palette(props.brand);
  const cue = scene.cues.find((q) => frame >= frames(q.from) && frame < frames(q.to));
  return (
    <AbsoluteFill>
      <Background scene={scene} index={index} />
      {scene.onScreen && (
        <div
          style={{
            position: "absolute",
            top: TOP + 150,
            left: SIDE,
            right: SIDE,
            background: c.main,
            color: c.onMain,
            borderLeft: `16px solid ${c.accent}`,
            borderRadius: 18,
            padding: "24px 36px",
            opacity: interpolate(frame, [0, 8], [0, 1], { extrapolateRight: "clamp" }),
          }}
        >
          <Fit lang={props.language} max={76} min={40} height={330} style={{ fontWeight: 800 }}>
            {scene.onScreen}
          </Fit>
        </div>
      )}
      {cue && (
        <div style={{ position: "absolute", bottom: 1920 - BOTTOM, left: SIDE, right: SIDE, textAlign: "center" }}>
          <div
            style={{
              display: "inline-block",
              background: "#101820",
              color: "#fff",
              borderRadius: 16,
              padding: "14px 30px",
            }}
          >
            <Fit lang={props.language} max={50} min={34} height={150} style={{ fontWeight: 700 }}>
              {cue.text}
            </Fit>
          </div>
        </div>
      )}
    </AbsoluteFill>
  );
}

function EndCard({ props }: { props: VideoProps }) {
  const { brand } = props;
  const c = palette(brand);
  return (
    <AbsoluteFill style={{ background: c.main, color: c.onMain, textAlign: "center" }}>
      <div
        style={{
          position: "absolute",
          top: TOP + 120,
          left: SIDE,
          right: SIDE,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 50,
        }}
      >
        <Logo brand={brand} size={200} />
        {brand.callToAction && (
          <div style={{ background: c.accent, color: c.onAccent, borderRadius: 30, padding: "20px 50px", width: "100%" }}>
            <Fit lang={props.language} max={70} min={36} height={210} style={{ fontWeight: 800 }}>
              {brand.callToAction}
            </Fit>
          </div>
        )}
        <div style={{ fontSize: 50, fontWeight: 700 }}>{brand.phone}</div>
        <div style={{ fontSize: 40 }}>{brand.website}</div>
      </div>
    </AbsoluteFill>
  );
}

export function videoFrames(props: VideoProps): number {
  return props.scenes.reduce((n, s) => n + frames(s.seconds), 0) + frames(props.endSeconds);
}

export function Video(props: VideoProps) {
  const ready = useFont();
  const total = videoFrames(props);
  if (!ready) return null;
  let at = 0;
  return (
    <Page background="#000">
      {props.scenes.map((scene, i) => {
        const from = at;
        at += frames(scene.seconds);
        return (
          <Sequence key={i} from={from} durationInFrames={frames(scene.seconds)}>
            <Scene scene={scene} index={i} props={props} />
          </Sequence>
        );
      })}
      <Sequence from={at} durationInFrames={frames(props.endSeconds)}>
        <EndCard props={props} />
      </Sequence>
      <Sequence durationInFrames={total - frames(props.endSeconds)}>
        <div style={{ position: "absolute", top: TOP, left: SIDE }}>
          <Logo brand={props.brand} size={80} />
        </div>
      </Sequence>
      <div style={{ position: "absolute", top: TOP, right: SIDE }}>
        <AiLabel text={props.aiLabel} />
      </div>
      {props.mock && <MockBand top="74%" />}
    </Page>
  );
}
