// Runs simulator.py, unchanged, in the visitor's browser.
import { loadPyodide } from 'https://cdn.jsdelivr.net/npm/pyodide@314.0.8/pyodide.mjs';
let ready;
async function boot() {
  const py = await loadPyodide({ indexURL: 'https://cdn.jsdelivr.net/npm/pyodide@314.0.8/' });
  const src = await (await fetch('simulator.py')).text();
  py.FS.writeFile('/home/pyodide/simulator.py', src);
  py.runPython(`
import sys, json
sys.path.insert(0, '/home/pyodide')
import simulator as s
from collections import Counter
def batch(o, n):
    o = json.loads(o)
    pol = {**s.B, **({} if o['perfect'] else s.M), **o['pol']}
    cfg = {**s.CFG, **o['cfg']}
    return json.dumps(Counter(s.play(cfg, pol) for _ in range(n)))
`);
  return py;
}
onmessage = async e => {
  const { id, options, games } = e.data;
  try {
    ready = ready || boot();
    const py = await ready;
    const run = py.globals.get('batch'), sum = {};
    for (let done = 0; done < games;) {
      const part = JSON.parse(run(JSON.stringify(options), 50));
      for (const k in part) sum[k] = (sum[k] || 0) + part[k];
      done += 50;
      postMessage({ id, done, games, sum });
    }
  } catch (err) { ready = null; postMessage({ id, error: String(err) }); }
};
