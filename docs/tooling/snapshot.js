// Run in a worker by tooling/playground.py: a started Python's memory, holding every standard module that a full start
// imports. numpy and pandas can't be in it, since Pyodide restores memory but not the compiled libraries beside it.
self.onmessage = async ({ data: { pyodide: indexURL, packages, site, archives, runtime } }) => {
  try {
    const { loadPyodide } = await import(`${indexURL}pyodide.mjs`);
    const full = await loadPyodide({ indexURL });
    await full.loadPackage(packages, { messageCallback() {} });
    for (const archive of archives) full.unpackArchive(Uint8Array.from(atob(archive), (c) => c.charCodeAt(0)), "zip", { extractDir: site });
    full.runPython(runtime);
    const modules = JSON.parse(full.runPython(`
import json, sys
json.dumps([name for name, module in list(sys.modules.items()) if name != "__main__"
            and name.split(".")[0] in sys.stdlib_module_names
            and not str(getattr(module, "__file__", "")).endswith(".so")])`));
    const bare = await loadPyodide({ indexURL, _makeSnapshot: true });
    for (const name of modules) bare.runPython(`import ${name}`);
    const packed = new Blob([bare.makeMemorySnapshot()]).stream().pipeThrough(new CompressionStream("gzip"));
    const reader = new FileReader();
    reader.onload = () => self.postMessage({ modules, snapshot: reader.result.split(",")[1] });
    reader.readAsDataURL(await new Response(packed).blob());
  } catch (error) {
    self.postMessage({ error: String(error) });
  }
};
