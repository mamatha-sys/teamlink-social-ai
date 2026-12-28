import { m } from "@/lib/messages";

import logo from "./logo.png";

/** The company logo. Its letters are dark, so it always sits on white. */
export function Logo() {
  return (
    <span className="app-logo">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={logo.src} width={logo.width} height={logo.height} alt={m.company} />
    </span>
  );
}
