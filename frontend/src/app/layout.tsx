import type { Metadata } from "next";
import type { ReactNode } from "react";

import { Frame } from "@/components/shell";
import { m } from "@/lib/messages";

import "./globals.css";

export const metadata: Metadata = { title: m.appName, robots: { index: false } };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Frame>{children}</Frame>
      </body>
    </html>
  );
}
