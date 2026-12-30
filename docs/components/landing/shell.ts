/** The logo's shell: a rose of 11 slices that shrink by the golden ratio every half turn (examples/ammonite-logo.ipynb). */
export const slices = 11;
export const reach = (i: number) => Math.pow(0.9162, i);
