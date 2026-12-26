/** What the Python worker sends. File names point at files it uploaded for this job. */
export type Brand = {
  name: string;
  logo: string | null;
  colours: string[];
  callToAction: string;
  phone: string;
  website: string;
};

type Common = {
  brand: Brand;
  language: "te" | "en";
  /** Text of the visible "made with AI" label. */
  aiLabel: string;
  /** Sample pictures or voice: the word MOCK is drawn across the result. */
  mock: boolean;
};

export type SlideProps = Common & {
  heading: string;
  text: string;
  image: string;
  index: number;
  total: number;
};

export type Cue = { text: string; from: number; to: number };
export type SceneProps = {
  file: string;
  kind: "image" | "video";
  /** Seconds. */
  seconds: number;
  onScreen: string;
  cues: Cue[];
};
export type VideoProps = Common & { scenes: SceneProps[]; endSeconds: number };

export const FPS = 30;
export const frames = (seconds: number) => Math.round(seconds * FPS);

/** Bundled with the app, so the letters are the same on every computer. */
export const FONT = '"Noto Sans Telugu Variable"';

function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((at) => {
    const c = parseInt(hex.slice(at, at + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export function contrast(a: string, b: string): number {
  const [low, high] = [luminance(a), luminance(b)].sort((x, y) => x - y);
  return (high + 0.05) / (low + 0.05);
}

const DARK = "#101820";
const LIGHT = "#ffffff";

/** One of the two always has a contrast of at least 4.5 against any colour. */
export function textOn(background: string): string {
  return contrast(LIGHT, background) >= 4.5 ? LIGHT : DARK;
}

export function palette(brand: Brand) {
  const main = brand.colours[0] ?? "#143a7b";
  const accent = brand.colours.find((c) => contrast(c, main) >= 1.8) ?? textOn(main);
  return { main, onMain: textOn(main), accent, onAccent: textOn(accent) };
}
