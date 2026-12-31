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
/** The Showcase's charts, at the size each was laid out for. */
export const gallery = [
  { id: "seattle-day-by-day", name: "A year of weather, day by day", width: 720, height: 740 },
  { id: "hours-of-daylight", name: "Hours of daylight in Edinburgh", width: 760, height: 640 },
  { id: "fuel-economy-ridges", name: "Fuel economy, as ridges", width: 720, height: 640 },
  { id: "dependency-network", name: "The Python data stack, as a network", width: 760, height: 700 },
  { id: "where-the-money-goes", name: "Where a company's money goes, as a sankey", width: 800, height: 500 },
  { id: "seats-in-parliament", name: "Seats in a parliament", width: 720, height: 480 },
];
export const others = ["landing-looks", "landing-zipcodes", "landing-sizes"];

interface Example { title: string; code: string; chart: unknown; dark?: unknown }
const files = import.meta.glob<{ default: Example }>("../../generated/examples/*.json");
export const example = async (id: string) => (await files[`../../generated/examples/${id}.json`]()).default;

/** The lines that draw an example's chart, without the ones that load its data. */
export const call = ({ code }: Example) => code.trimEnd().split("\n\n").at(-1)!;
