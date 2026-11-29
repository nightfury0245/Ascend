import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  // API_PROXY points the dev server at another backend (e.g. a demo stack tunnel); default is a local API
  server: { port: 5173, proxy: { "/api": process.env.API_PROXY ?? "http://127.0.0.1:8000" } },
  build: { outDir: "dist", sourcemap: false, chunkSizeWarningLimit: 600 },
  test: { environment: "jsdom", include: ["src/**/*.test.ts", "src/**/*.test.tsx"] },
} as never);
