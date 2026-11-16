import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true }, // the backend's CORS_ORIGINS allows localhost:5173
  test: { environment: "node" },
});
