// Turns the templates into files the browser can open. Done once, when the app is installed.
import { bundle } from "@remotion/bundler";
import { rm } from "node:fs/promises";
import path from "node:path";

const here = import.meta.dirname;
const outDir = path.join(here, "dist");
await rm(outDir, { recursive: true, force: true });
await bundle({ entryPoint: path.join(here, "src", "index.tsx"), outDir, enableCaching: false });
console.log("templates ready");
