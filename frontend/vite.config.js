import { defineConfig } from "vitest/config";
import tailwind from "@tailwindcss/vite";
export default defineConfig({
  plugins: [tailwind()],
  server: {
    proxy: { "/api": process.env.API_TARGET || "http://127.0.0.1:8000" },
  },
  test: { environment: "jsdom" },
});
