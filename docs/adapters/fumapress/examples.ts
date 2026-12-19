// Fumapress (Sätteri) wrapper of tooling/examples.ts. A ```python run block is wrapped in <Example>; an
// <Example id="..." /> becomes <Example> around the example file's code blocks, so Fumadocs highlights them.
import { fileURLToPath } from "node:url";
import { defineMdastPlugin } from "satteri";
import { exampleById, exampleFor, isRunBlock, stripRun } from "../../tooling/examples.ts";

const attribute = (name: string, value: string) => ({ type: "mdxJsxAttribute" as const, name, value });
const part = (name: string, lang: string, value: string) => ({
  type: "ncPart",
  data: { hName: "div", hProperties: { "data-part": name } },
  children: [{ type: "code", lang, meta: null, value }],
});

export const examplesPlugin = defineMdastPlugin({
  name: "notecharts-examples",
  code(node, ctx) {
    if (!isRunBlock(node.lang, node.meta) || !ctx.fileURL) return;
    const data = exampleFor(fileURLToPath(ctx.fileURL), node.value);
    ctx.setProperty(node, "meta", stripRun(node.meta));
    ctx.wrapNode(node, { type: "mdxJsxFlowElement", name: "Example", attributes: [attribute("data", JSON.stringify(data))], children: [] });
  },
  mdxJsxFlowElement(node, ctx) {
    const id = node.name === "Example" && node.attributes.find((a) => a.type === "mdxJsxAttribute" && a.name === "id");
    if (!id || typeof id.value !== "string") return;
    const { code, shown, options, ...data } = exampleById(id.value) as Record<string, string>;
    const parts = [part("shown", "python", shown)];
    if (data.partial) parts.push(part("code", "python", code.trimEnd()));
    if (options) parts.push(part("options", "python", options));
    ctx.replaceNode(node, {
      type: "mdxJsxFlowElement",
      name: "Example",
      attributes: [attribute("data", JSON.stringify(data))],
      children: parts,
    } as never);
  },
});
