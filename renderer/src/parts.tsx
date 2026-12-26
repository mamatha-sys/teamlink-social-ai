import "@fontsource-variable/noto-sans-telugu";

import { type CSSProperties, type ReactNode, useLayoutEffect, useRef, useState } from "react";
import {
  AbsoluteFill,
  cancelRender,
  continueRender,
  delayRender,
  getInputProps,
  Img,
} from "remotion";

import { type Brand, FONT, palette } from "./design";

/** Files of this job. The renderer serves them on its own local address. */
export const file = (name: string) => `${String(getInputProps().files)}/${name}`;

/** Waits for the real Telugu font. Without it the browser would draw a different one. */
export function useFont(): boolean {
  const [ready, setReady] = useState(false);
  const [handle] = useState(() => delayRender("font"));
  useLayoutEffect(() => {
    Promise.all(
      ["400", "700", "800"].map((w) => document.fonts.load(`${w} 40px ${FONT}`, "తెలుగు Aa ₹")),
    )
      .then((loaded) => {
        if (loaded.some((faces) => faces.length === 0)) throw new Error("FONT_MISSING");
        setReady(true);
        continueRender(handle);
      })
      .catch((e: unknown) => cancelRender(e));
  }, [handle]);
  return ready;
}

/** Text that shrinks until it fits its box. Text that would be unreadably small is an error. */
export function Fit({
  children,
  max,
  min,
  height,
  style,
  lang,
}: {
  children: string;
  max: number;
  min: number;
  height: number;
  style?: CSSProperties;
  lang: string;
}) {
  const box = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const el = box.current;
    if (!el) return;
    let size = max;
    el.style.fontSize = `${size}px`;
    while ((el.scrollHeight > height + 1 || el.scrollWidth > el.clientWidth + 1) && size > min) {
      size -= 2;
      el.style.fontSize = `${size}px`;
    }
    if (el.scrollHeight > height + 1 || el.scrollWidth > el.clientWidth + 1) {
      cancelRender(new Error("TEXT_TOO_LONG"));
    }
  }, [children, max, min, height]);
  return (
    <div ref={box} lang={lang} style={{ lineHeight: 1.4, overflowWrap: "normal", ...style }}>
      {children}
    </div>
  );
}

export function Page({ children, background }: { children: ReactNode; background: string }) {
  return (
    <AbsoluteFill style={{ background, fontFamily: `${FONT}, sans-serif` }}>{children}</AbsoluteFill>
  );
}

export function Logo({ brand, size }: { brand: Brand; size: number }) {
  const { main, onMain } = palette(brand);
  return brand.logo ? (
    <div style={{ background: "#fff", borderRadius: size / 5, padding: size / 8, display: "flex" }}>
      <Img src={file(brand.logo)} style={{ height: size, maxWidth: size * 3, objectFit: "contain" }} />
    </div>
  ) : (
    <div
      style={{
        background: main,
        color: onMain,
        borderRadius: size / 5,
        padding: `${size / 6}px ${size / 3}px`,
        fontSize: size / 2.4,
        fontWeight: 800,
        maxWidth: 620,
      }}
    >
      {brand.name}
    </div>
  );
}

export function AiLabel({ text }: { text: string }) {
  return (
    <div
      style={{
        background: "#101820",
        color: "#fff",
        borderRadius: 10,
        padding: "8px 18px",
        fontSize: 28,
        fontWeight: 700,
      }}
    >
      {text}
    </div>
  );
}

/** Drawn over everything made from sample media, so it can never pass for a real post. */
export function MockBand({ top }: { top: string }) {
  return (
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "flex-start", top }}>
      <div
        style={{
          background: "#ffe9a8",
          color: "#4d3800",
          fontSize: 64,
          fontWeight: 800,
          padding: "10px 60px",
          transform: "rotate(-8deg)",
        }}
      >
        MOCK · SAMPLE
      </div>
    </AbsoluteFill>
  );
}
