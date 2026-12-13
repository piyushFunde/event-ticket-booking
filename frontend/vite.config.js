import { defineConfig } from "vitest/config";
import tailwind from "@tailwindcss/vite";
const requireApiOrigin = {
  name: "require-api-origin",
  apply: "build",
  configResolved({ env }) {
    const origin = env.VITE_API_ORIGIN;
    if (!origin?.startsWith("https://") || new URL(origin).origin !== origin)
      throw new Error("Set VITE_API_ORIGIN to the HTTPS API origin without a trailing slash");
  },
};
export default defineConfig({
  plugins: [tailwind(), requireApiOrigin],
  server: {
    proxy: { "/api/": process.env.API_TARGET || "http://127.0.0.1:8000" },
  },
  test: { environment: "jsdom" },
});
