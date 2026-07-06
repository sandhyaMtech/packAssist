/**
 * Vite configuration.
 *
 * The FastAPI backend ships without CORS middleware, so in dev we proxy the API
 * routes to it. All backend calls use relative paths (`/chat`, `/health`,
 * `/fleet/...`, `/maintenance/...`, `/chatroom/...`), forwarded to
 * `VITE_PROXY_TARGET` (default http://localhost:8000). In production, set
 * `VITE_API_BASE_URL` and serve the built assets behind the same origin.
 */
import path from "node:path";
import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const target = env.VITE_PROXY_TARGET || "http://localhost:8000";
  const proxy = { target, changeOrigin: true };

  return {
    plugins: [react()],
    resolve: {
      alias: { "@": path.resolve(__dirname, "./src") },
    },
    server: {
      port: 5173,
      proxy: {
        "/chat": proxy,
        "/health": proxy,
        "/fleet": proxy,
        "/maintenance": proxy,
        "/chatroom": proxy,
      },
    },
  };
});
