import { getCollection } from "astro:content";
import { toFumadocsSource } from "@fumadocs/astro/source";
import { createPress } from "@fumapress/astro/config";
import { linkValidationPlugin } from "@fumapress/astro/plugins/link-validation";
import { url } from "./components/url";

const fonts = "https://fonts.googleapis.com/css2?family=Google+Sans:wght@400..700&family=Google+Sans+Code:wght@400..700&display=swap";

export const app = createPress({
  docs: toFumadocsSource(await getCollection("docs"), await getCollection("meta"), { baseDir: "docs" }),
}).plugins(linkValidationPlugin());

export default app.config({
  site: {
    name: "notecharts",
    git: { user: "dmunish", repo: "notecharts", branch: "main" },
  },
  head: [
    { tag: "link", attrs: { rel: "icon", type: "image/svg+xml", href: url("/favicon.svg") } },
    { tag: "link", attrs: { rel: "preconnect", href: "https://fonts.googleapis.com" } },
    { tag: "link", attrs: { rel: "preconnect", href: "https://fonts.gstatic.com", crossorigin: "" } },
    { tag: "link", attrs: { rel: "stylesheet", href: fonts } },
    { tag: "script", attrs: { src: url("/nc/charts.js"), type: "module" } },
    { tag: "script", attrs: { src: url("/nc/prefetch.js"), type: "module" } },
  ],
  ui: {
    renderPage: ({ renderDefault }) => renderDefault({ layout: "notebook", layoutProps: { tabs: false } }),
    layoutProps: {
      nav: { title: <span className="nc-logo">notecharts</span> },
      links: [
        { url: "/docs", text: "Docs", active: "nested-url" },
        { url: "/docs/reference", text: "Reference", active: "nested-url" },
        { url: "/showcase", text: "Showcase" },
        { url: "/why", text: "Why notecharts" },
        { url: "/playground", text: "Playground" },
      ],
    },
  },
});
