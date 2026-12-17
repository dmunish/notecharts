/** A site path under the base the site is served from (BASE_URL, set by `base` in astro.config.mjs). */
export const url = <T extends string | undefined>(path: T): T =>
  (path?.startsWith("/") && !path.startsWith("//") ? import.meta.env.BASE_URL.replace(/\/$/, "") + path : path) as T;
