// Fumapress (Sätteri) wrapper of tooling/examples.ts: wraps each ```python run block in <Example>.
import { fileURLToPath } from "node:url";
import { defineMdastPlugin } from "satteri";
import { exampleFor, isRunBlock, stripRun } from "../../tooling/examples.ts";

export const examplesPlugin = defineMdastPlugin({
  name: "notecharts-examples",
  code(node, ctx) {
    if (!isRunBlock(node.lang, node.meta) || !ctx.fileURL) return;
    const data = exampleFor(fileURLToPath(ctx.fileURL), node.value);
    ctx.setProperty(node, "meta", stripRun(node.meta));
    ctx.wrapNode(node, {
      type: "mdxJsxFlowElement",
      name: "Example",
      attributes: [{ type: "mdxJsxAttribute", name: "data", value: JSON.stringify(data) }],
      children: [],
    });
  },
});
