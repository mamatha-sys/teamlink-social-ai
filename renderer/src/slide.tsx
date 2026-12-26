import { AbsoluteFill, Img } from "remotion";

import { palette, type SlideProps } from "./design";
import { AiLabel, file, Fit, Logo, MockBand, Page, useFont } from "./parts";

/** One picture of an image post or carousel, 1080 x 1350. Everything that matters stays inside
 * the middle 3:4, which is what the Instagram profile grid shows. */
export function Slide(props: SlideProps) {
  const { brand, heading, text, image, index, total, language, aiLabel, mock } = props;
  const c = palette(brand);
  const last = index === total - 1;
  const action = last ? brand.callToAction : "";
  const contact = last ? [brand.phone, brand.website].filter(Boolean).join("  ·  ") : "";
  if (!useFont()) return null;
  return (
    <Page background={c.main}>
      <AbsoluteFill style={{ height: 720 }}>
        <Img src={file(image)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
      </AbsoluteFill>
      <div style={{ position: "absolute", top: 50, left: 60 }}>
        <Logo brand={brand} size={96} />
      </div>
      <div style={{ position: "absolute", top: 640, right: 60 }}>
        <AiLabel text={aiLabel} />
      </div>
      <div style={{ position: "absolute", top: 720, left: 0, width: "100%", height: 14, background: c.accent }} />
      <div style={{ position: "absolute", top: 770, left: 70, right: 70, color: c.onMain }}>
        <Fit lang={language} max={74} min={38} height={215} style={{ fontWeight: 800, lineHeight: 1.35 }}>
          {heading}
        </Fit>
        {text && (
          <div style={{ marginTop: 14 }}>
            <Fit lang={language} max={42} min={26} height={action ? 150 : 230}>
              {text}
            </Fit>
          </div>
        )}
      </div>
      <div style={{ position: "absolute", bottom: 40, left: 70, right: 70, color: c.onMain }}>
        {action && (
          <div
            style={{
              background: c.accent,
              color: c.onAccent,
              borderRadius: 20,
              padding: "8px 34px",
              marginBottom: 14,
            }}
          >
            <Fit lang={language} max={36} min={22} height={52} style={{ fontWeight: 800 }}>
              {action}
            </Fit>
          </div>
        )}
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: 30, fontWeight: 700 }}>
          <span>{contact}</span>
          {total > 1 && (
            <span>
              {index + 1}/{total}
              {!last && "  →"}
            </span>
          )}
        </div>
      </div>
      {mock && <MockBand top="24%" />}
    </Page>
  );
}
