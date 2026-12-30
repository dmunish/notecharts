/** Code in three tones, which are tokens: text, muted comments, and one colour for literals. Written twice, because
 * the pages in src/ are coloured by Shiki, by TextMate scopes, and the guides by Fumadocs' own highlighter. */
export const shiki = {
  name: "notecharts",
  type: "light" as const,
  fg: "var(--nc-ink)",
  bg: "var(--nc-tint)",
  settings: [
    { settings: { foreground: "var(--nc-ink)", background: "var(--nc-tint)" } },
    { scope: ["comment", "punctuation.definition.comment"], settings: { foreground: "var(--nc-muted)" } },
    { scope: ["string", "constant", "punctuation.definition.string"], settings: { foreground: "var(--nc-literal)" } },
  ],
};

// Plain text comes out as var(--nc-foreground), which is not set, so it takes the colour around it.
const literals = ["string", "number", "boolean", "constant", "text.literal"];
export const fumadocs = {
  name: "notecharts",
  appearance: "light",
  cssVariables: { prefix: "--nc-" },
  style: {
    "editor.background": "tint",
    "editor.foreground": "ink",
    syntax: { comment: { color: "muted" }, ...Object.fromEntries(literals.map((name) => [name, { color: "literal" }])) },
  },
};
