// Vite αντικαθιστά το CRA + craco. Μένουν αμετάβλητα όσα βλέπει το deploy:
//  - φάκελος εξόδου `build/` (Dockerfile, nginx, .gitignore),
//  - μεταβλητή `REACT_APP_BACKEND_URL` (docker-compose build arg, CI),
//  - θύρα 3000 στο dev (το CORS του backend τη δέχεται).
import { fileURLToPath } from "url";
import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  // Διαβάζει REACT_APP_* από το περιβάλλον και από αρχεία .env, όπως το CRA.
  const env = { ...loadEnv(mode, process.cwd(), "REACT_APP_"), ...process.env };
  // Κενό = ίδιο origin (το nginx προωθεί το /api). Το CRA έδινε «undefined/api» αν έλειπε.
  // Στα tests: απόλυτη διεύθυνση, ώστε να ταιριάζουν καθαρά οι handlers του MSW.
  const backendUrl = mode === "test" ? "http://localhost:8001" : (env.REACT_APP_BACKEND_URL ?? "");

  return {
    plugins: [react()],
    resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
    // Ο κώδικας χτίζει το API ως `${process.env.REACT_APP_BACKEND_URL}/api`.
    define: { "process.env.REACT_APP_BACKEND_URL": JSON.stringify(backendUrl) },
    server: { port: 3000, host: true },
    preview: { port: 3000 },
    build: { outDir: "build", sourcemap: false },
    test: {
      environment: "jsdom",
      globals: true,
      setupFiles: ["./src/setupTests.js"],
      include: ["src/**/*.test.{js,jsx}"],
    },
  };
});
