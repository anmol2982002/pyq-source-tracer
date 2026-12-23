/* Reads flowcharts as JSON [{title, lines}] on stdin and prints how each one is laid out on a phone.
   Used by test_phone_flowcharts.py. */
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const code = fs.readFileSync(path.join(__dirname, '..', 'frontend', 'summaries.js'), 'utf8');
const box = vm.createContext({ console, window: {}, document: { addEventListener() {} }, localStorage: { getItem: () => null, setItem() {} } });
vm.runInContext(code, box);

const charts = JSON.parse(fs.readFileSync(0, 'utf8'));
const out = charts.map(({ title, lines }) => {
  const f = box.smParseFlow(lines);
  return {
    title,
    boxes: f.nodes.map((n) => n.id),
    plans: box.smPhonePlans(f).map((p) => ({ cols: p.cols, at: Object.fromEntries(p.plan) })),
  };
});
process.stdout.write(JSON.stringify(out));
