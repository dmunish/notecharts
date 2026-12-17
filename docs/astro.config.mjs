// @ts-check
import { defineConfig } from "astro/config";
import tailwindcss from "@tailwindcss/vite";
import press from "@fumapress/astro";
import { examplesPlugin } from "./adapters/fumapress/examples.ts";

export default defineConfig({
  site: "https://dmunish.github.io",
  base: "/notecharts",
  integrations: [
    press({
      collections: { docs: { dir: "content/docs" } },
      components: "./adapters/fumapress/mdx.tsx",
      mdastPlugins: [examplesPlugin],
      lastModified: true,
    }),
  ],
  vite: { plugins: [tailwindcss()] },
});
