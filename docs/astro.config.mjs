// @ts-check
import { defineConfig } from "astro/config";
import tailwindcss from "@tailwindcss/vite";
import press from "@fumapress/astro";
import { examplesPlugin } from "./adapters/fumapress/examples.ts";

// The dev branch's docs are built under /notecharts/dev (.github/workflows/docs.yaml).
const base = process.env.DOCS_BASE ?? "/notecharts";

export default defineConfig({
  site: "https://dmunish.github.io",
  base,
  // Old guide URLs, so links into the docs from before the rewrite keep working (docs/REWRITE.md §6.5).
  redirects: {
    "/docs/installation": `${base}/docs`,
    "/docs/how-it-works": `${base}/docs/how-a-chart-is-built`,
    "/docs/colour": `${base}/docs/colours`,
    "/docs/templates": `${base}/docs/choose-a-chart`,
    "/docs/exporting": `${base}/docs/images`,
    "/docs/echarts-options": `${base}/docs/echarts-examples`,
    "/showcase": `${base}/examples`,
  },
  integrations: [
    {
      name: "playground-ahead",
      hooks: { "astro:config:setup": ({ injectScript }) => injectScript("page", 'import "/components/playground/ahead.ts";') },
    },
    press({
      collections: { docs: { dir: "content/docs" } },
      components: "./adapters/fumapress/mdx.tsx",
      mdastPlugins: [examplesPlugin],
      lastModified: true,
      rehypeCodeOptions: { themes: { light: "light-plus", dark: "dark-plus" } },
    }),
  ],
  // the README's cards, in assets/
  vite: { plugins: [tailwindcss()], server: { fs: { allow: [".."] } } },
});
