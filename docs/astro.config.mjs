// @ts-check
import { defineConfig } from "astro/config";
import tailwindcss from "@tailwindcss/vite";
import press from "@fumapress/astro";
import { examplesPlugin } from "./adapters/fumapress/examples.ts";

export default defineConfig({
  site: "https://dmunish.github.io",
  base: "/notecharts",
  // Old guide URLs, so links into the docs from before the rewrite keep working (docs/REWRITE.md §6.5).
  redirects: {
    "/docs/installation": "/notecharts/docs",
    "/docs/how-it-works": "/notecharts/docs/how-a-chart-is-built",
    "/docs/colour": "/notecharts/docs/colours",
    "/docs/templates": "/notecharts/docs/choose-a-chart",
    "/docs/exporting": "/notecharts/docs/images",
    "/docs/echarts-options": "/notecharts/docs/echarts-examples",
  },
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
