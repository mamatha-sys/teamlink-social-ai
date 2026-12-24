import type { Metadata } from "next";
import type { ReactNode } from "react";

import { m } from "@/lib/messages";

import "./globals.css";

export const metadata: Metadata = { title: m.appName, robots: { index: false } };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
