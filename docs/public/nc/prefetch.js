// Fills the HTTP cache with what the playground downloads, once a page is idle, so opening it later starts from
// the cache. Python itself isn't started here: every page loads afresh, so a running interpreter would be lost on the
// next one. Skipped on Save-Data and 2G, and on the playground, which loads them itself.
const connection = navigator.connection || {};
if (!connection.saveData && !/2g/.test(connection.effectiveType || '') && !location.pathname.endsWith('/playground/')
    && !sessionStorage.getItem('nc-prefetched')) {
  (window.requestIdleCallback || setTimeout)(async () => {
    const files = new URL('playground.json', import.meta.url);
    const { prefetch } = await (await fetch(files)).json();
    // The same CORS requests the worker makes, so they find these in the cache.
    await Promise.all(prefetch.map((file) => fetch(new URL(file, files), { priority: 'low' }).then((r) => r.arrayBuffer())));
    sessionStorage.setItem('nc-prefetched', '1');
  });
}
