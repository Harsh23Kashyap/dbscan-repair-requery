import { defineConfig } from "vite";

// SITE_BASE is the path served by the host.
export default defineConfig({
  base: process.env.SITE_BASE ?? "./",
  build: { outDir: "dist", emptyOutDir: true, assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", notfound: "404.html" } } },
});
