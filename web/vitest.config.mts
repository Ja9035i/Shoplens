import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// Tests run in "jsdom", a fake browser inside Node, so no real browser is needed.
export default defineConfig({
  plugins: [react()],
  resolve: { tsconfigPaths: true },
  test: {
    environment: "jsdom",
    globals: true,
  },
});
