import type { ComponentType } from "react";
import { Composition, registerRoot } from "remotion";

import { FPS, type SlideProps, type VideoProps } from "./design";
import { Slide } from "./slide";
import { Video, videoFrames } from "./video";

type Loose = ComponentType<Record<string, unknown>>;

function Root() {
  return (
    <>
      <Composition id="slide" component={Slide as unknown as Loose} defaultProps={{}} width={1080} height={1350} fps={FPS} durationInFrames={1} />
      <Composition
        id="video"
        component={Video as unknown as Loose}
        defaultProps={{}}
        width={1080}
        height={1920}
        fps={FPS}
        durationInFrames={1}
        calculateMetadata={({ props }) => ({
          durationInFrames: videoFrames(props as unknown as VideoProps),
        })}
      />
    </>
  );
}

export type { SlideProps };
registerRoot(Root);
