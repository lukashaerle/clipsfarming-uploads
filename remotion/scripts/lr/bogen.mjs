// Contact sheet of an LR video for the director's pass: the cover (frame 0) and one still per scene, taken just after
// the key word has landed, side by side on one sheet with scene number, sentence and graphic kind.
//   node scripts/lr/bogen.mjs <spec.json> [timeline.json] <out folder>
// Writes <out>/bogen.jpg (and the single stills). Without a timeline the scenes get an estimated length, as in
// safezone.mjs. Look at the sheet, name the three weakest scenes and improve them before the full render
// (lebensrechnung/SKRIPTE.md, "Regie-Durchgang").
import fs from 'node:fs';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {bundle} from '@remotion/bundler';
import {openBrowser, renderStill, selectComposition} from '@remotion/renderer';

const args = process.argv.slice(2);
const specPath = args[0];
const tlPath = args.length > 2 ? args[1] : null;
const out = args[args.length - 1];
const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));
let timeline;
if (tlPath) timeline = JSON.parse(fs.readFileSync(tlPath, 'utf8'));
else {
  let t = 0.3;
  const scenes = spec.scenes.map((s) => {
    const d = Math.max(2.5, s.vo.length / 14 + 0.8);
    const r = {start: t, end: t + d};
    t += d;
    return r;
  });
  timeline = {length: t + 1.7, scenes, audio: ''};
}
const inputProps = {spec, timeline};
const serveUrl = await bundle({entryPoint: path.join(process.cwd(), 'src/index.ts'), outDir: path.join(process.cwd(), '.bundle')});
const cloudChrome = '/opt/pw-browsers/chromium';
const browser = await openBrowser('chrome', {
  chromiumOptions: {gl: process.platform === 'darwin' ? 'angle' : 'swangle'},
  ...(fs.existsSync(cloudChrome) ? {browserExecutable: cloudChrome, chromeMode: 'chrome-for-testing'} : {}),
});
const composition = await selectComposition({serveUrl, id: 'LR', puppeteerInstance: browser, inputProps});
fs.mkdirSync(out, {recursive: true});
const shots = [{file: 'cover.png', frame: 0, label: 'Cover (Bild 1)'}];
for (const [i, s] of timeline.scenes.entries()) {
  const next = timeline.scenes[i + 1]?.start ?? timeline.length - 1;
  // with word times: 0.6 s after the key word (the last number, or `key`); otherwise 60 % into the scene
  const tok = s.tok || [];
  const key = spec.scenes[i].key;
  let kt = key ? tok.find((w) => w.t.toLowerCase().startsWith(key.toLowerCase()))?.s : undefined;
  if (kt === undefined) kt = [...tok].reverse().find((w) => /\d/.test(w.t))?.s;
  const t = kt !== undefined ? Math.min(next - 0.1, kt + 0.6) : s.start + (next - s.start) * 0.6;
  const frame = Math.min(composition.durationInFrames - 1, Math.round(t * 60));
  const g = spec.scenes[i].graphic.kind + (spec.scenes[i].stamp ? ' + Stempel' : '') + (spec.scenes[i].drop ? ' + Drop' : '');
  shots.push({file: `s${String(i + 1).padStart(2, '0')}.png`, frame, label: `${i + 1} · ${g} · ${spec.scenes[i].vo}`});
}
for (const sh of shots) {
  await renderStill({composition, serveUrl, frame: sh.frame, output: path.join(out, sh.file), scale: 0.5, inputProps, puppeteerInstance: browser});
}
await browser.close({silent: true});
fs.writeFileSync(path.join(out, 'bogen.json'), JSON.stringify(shots, null, 1));
const py = fs.existsSync('.venv/bin/python') ? '.venv/bin/python' : 'python3';
execFileSync(py, ['-I', 'scripts/lr/bogen.py', out], {stdio: 'inherit'});
