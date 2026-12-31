// A landing page chart as <nc-chart data-src> takes it.
import { example, gallery, others, templates } from "../../../components/landing/charts";

export const getStaticPaths = () => [...templates, ...gallery].map(({ id }) => id).concat(others).map((id) => ({ params: { id } }));

export const GET = async ({ params }: { params: { id: string } }) => {
  const { chart, dark } = await example(params.id);
  return new Response(JSON.stringify({ chart, dark }), { headers: { "Content-Type": "application/json" } });
};
