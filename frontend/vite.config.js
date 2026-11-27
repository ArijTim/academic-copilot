import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Configuration de Vite : le plugin React gère le JSX et le rechargement à chaud.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
});
