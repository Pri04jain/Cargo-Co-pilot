import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  worker: {
    format: "es",
  },
  optimizeDeps: {
    include: ["pdfjs-dist"],
    exclude: ["pdfjs-dist/build/pdf.worker.min.js"],
  },
  server: {
    host: "0.0.0.0",
    port: 5173,
    historyApiFallback: true,
    proxy: {
      "/api": {
        // VITE_PROXY_TARGET is set in docker-compose to http://api:8000
        // so the Vite dev server inside Docker can reach the API container.
        // When running locally (npm run dev), it falls back to localhost:8000.
        target: process.env.VITE_PROXY_TARGET || "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
