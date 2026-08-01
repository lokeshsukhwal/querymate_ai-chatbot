import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Built as a small embeddable bundle: the host shell mounts this into a
// container div/iframe inside its own page, so we keep the output simple
// (no server-side rendering, no routing framework needed for a single-view
// chat widget).
export default defineConfig({
  plugins: [react()],
  build: {
    outDir: "dist",
    sourcemap: true,
    rollupOptions: {
      output: {
        // Stable, unhashed filenames so a host page (or this project's demo
        // CRM, see docs/CRM_DEMO.md) can reference the built bundle by a
        // fixed path instead of having to look up a content-hashed name on
        // every build.
        entryFileNames: "assets/querymate-widget.js",
        assetFileNames: "assets/querymate-widget.[ext]",
      },
    },
  },
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
  },
});
