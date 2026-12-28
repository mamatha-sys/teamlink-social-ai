import { m } from "@/lib/messages";

import logo from "./logo.png";

/** The company logo without a background. Its dark letters are white here, for the dark menu. */
export function Logo() {
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img className="app-logo" src={logo.src} width={logo.width} height={logo.height} alt={m.company} />
  );
}
