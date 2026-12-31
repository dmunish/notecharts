// The charts the landing page draws, each fetched when a reader comes near it. A template's tab shows its code too.

export const templates = [
  { name: "bar", id: "groups-finished" },
  { name: "line", id: "landing-line" },
  { name: "scatter", id: "scatter-finished" },
  { name: "histogram", id: "landing-histogram" },
  { name: "boxplot", id: "dist-finished" },
  { name: "heatmap", id: "heatmap-finished" },
  { name: "pie", id: "pie-finished" },
  { name: "radar", id: "landing-radar" },
];
/** The README's kind of chart, in the brand's colours, all drawn at one size. */
export const gallery = [
  { id: "landing-bars", name: "Amazon's share price, 2000 to 2010" },
  { id: "landing-network", name: "Who meets whom in Les Misérables" },
  { id: "landing-map", name: "Where people live in Hong Kong" },
  { id: "landing-cube", name: "A cloud of 68,921 points in 3D" },
];
export const others = ["landing-looks", "landing-stars", "landing-sizes"];

interface Example { title: string; code: string; chart: unknown; dark?: unknown }
const files = import.meta.glob<{ default: Example }>("../../generated/examples/*.json");
export const example = async (id: string) => (await files[`../../generated/examples/${id}.json`]()).default;

/** The lines that draw an example's chart, without the ones that load its data. */
export const call = ({ code }: Example) => code.trimEnd().split("\n\n").at(-1)!;
