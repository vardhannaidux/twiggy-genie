// Production build that talks to the test backend. Works the same on Windows, macOS and Linux.
import { spawnSync } from "node:child_process";

const { status } = spawnSync(process.execPath, ["node_modules/next/dist/bin/next", "build"], {
  stdio: "inherit",
  env: { ...process.env, NEXT_PUBLIC_API_URL: "http://127.0.0.1:8010", NEXT_PUBLIC_PREVIEW_UNAPPROVED_IMAGES: "1" },
});
process.exit(status ?? 1);
