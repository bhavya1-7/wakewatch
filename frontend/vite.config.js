import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// `npm run build` writes the finished dashboard into ../server/static,
// which Flask already serves. Lab PCs and the server never need Node.
export default defineConfig(({ command }) => ({
  plugins: [react()],
  base: command === "build" ? "/static/" : "/",
  build: { outDir: "../server/static", emptyOutDir: true },
  server: { proxy: { "/api": "http://127.0.0.1:5000" } },
}));
