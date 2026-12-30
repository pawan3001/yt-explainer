// Are a Short's captions inside the platform's safe area?
//   node safe_area_check.mjs <film-dir> [--zone shorts|reels|tiktok] [--size 1080x1920] [--step 0.25] [--strict] [--json]
// 1. Opens the Lemo-Opuscar film with Lemo's own page helper and reads it only: nothing is written into the film folder.
// 2. Measures the caption boxes the film really draws: window.CAPTIONS(t) -> [{text,x0,y0,x1,y1}] when the film has it,
//    otherwise every canvas fillText call, keeping the lettering style that carries the narration cues.
// 3. Hands those boxes to HyperFrames (`hyperframes check --safe-zone`), whose limits and geometry decide.
// Exit: 0 inside (or only side/top warnings) · 1 captions too low (--strict: any edge) · 2 not measured, which is not a pass.
import fs from 'fs'; import os from 'os'; import path from 'path'; import { spawnSync } from 'child_process'; import { pathToFileURL } from 'url';
const args = process.argv.slice(2), has = k => args.includes(k), opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const dir = args[0], ZONE = opt('--zone', 'shorts'), STEP = +opt('--step', .25), SIZE = opt('--size', '1080x1920'), m = /^(\d+)x(\d+)$/.exec(SIZE);
const stop = (why, code = 2) => { console.error(`safe-area: NOT CHECKED - ${why} This is not a pass.`); process.exit(code); };
if (!dir || dir.startsWith('--') || !fs.existsSync(path.join(dir, 'index.html'))) stop('usage: safe_area_check.mjs <folder with the film\'s index.html> [--zone shorts|reels|tiktok].');
if (!['shorts', 'reels', 'tiktok'].includes(ZONE)) stop(`unknown --zone "${ZONE}".`);
if (!m || !(STEP > 0)) stop('bad --size or --step.');
const [W, H] = [+m[1], +m[2]];
if (Math.abs(W / H - 9 / 16) > .01) stop('social safe areas only describe 9:16 frames.');
const LIB = process.env.LIB || process.env.LEMO_OPUSCAR_HOME || path.join(os.homedir(), 'lemo-opuscar');
const TOOLS = process.env.YT_EXPLAINER_TOOLS || path.join(os.homedir(), '.local/share/yt-explainer-tools');
const HF = path.join(TOOLS, 'node/node_modules/.bin/hyperframes');
if (!fs.existsSync(HF)) stop(`HyperFrames is not installed: sh ${path.join(import.meta.dirname, 'setup_tools.sh')}.`);

// narration cues: written by build.sh (out/cues.json) or an .srt beside the film
const cueFile = path.join(dir, 'out/cues.json'), srt = path.join(dir, 'subtitles_en.srt');
const sec = s => { const [h, mi, r] = s.trim().replace(',', '.').split(':'); return +h * 3600 + +mi * 60 + +r; };
const cues = fs.existsSync(cueFile) ? JSON.parse(fs.readFileSync(cueFile, 'utf8')) : fs.existsSync(srt)
  ? fs.readFileSync(srt, 'utf8').replace(/\r/g, '').split(/\n\n+/).map(b => b.split('\n')).filter(b => / --> /.test(b[1] || '')).map(b => { const [a, z] = b[1].split(' --> '); return { t0: sec(a), t1: sec(z), text: b.slice(2).join(' ') }; }) : [];
if (!cues.length) stop('no out/cues.json or subtitles_en.srt in the film folder.');

const { openDemo, closeServer } = await import(pathToFileURL(path.join(LIB, 'core/render/page.mjs')));
const { browser, page } = await openDemo(dir, { w: W, h: H });
const got = await page.evaluate(({ cues, STEP, W, H }) => {
  const norm = s => String(s).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim(), own = typeof window.CAPTIONS === 'function';
  let calls = []; const P = CanvasRenderingContext2D.prototype, real = P.fillText;
  P.fillText = function (s, x, y, ...r) {
    if (String(s).trim() && this.globalAlpha > .05) {
      const k = this.measureText(s), M = this.getTransform(), c = this.canvas, R = c.isConnected ? c.getBoundingClientRect() : { left: 0, top: 0, width: W, height: H };
      const q = [[-k.actualBoundingBoxLeft, -k.actualBoundingBoxAscent], [k.actualBoundingBoxRight, -k.actualBoundingBoxAscent], [-k.actualBoundingBoxLeft, k.actualBoundingBoxDescent], [k.actualBoundingBoxRight, k.actualBoundingBoxDescent]]
        .map(([a, b]) => new DOMPoint(x + a, y + b).matrixTransform(M)).map(p => [R.left + p.x * R.width / c.width, R.top + p.y * R.height / c.height]);
      const X = q.map(p => p[0]), Y = q.map(p => p[1]), px = Math.round(parseFloat(/([\d.]+)px/.exec(this.font)?.[1]) * Math.hypot(M.a, M.b) * R.width / c.width);
      calls.push({ text: String(s), font: this.font.replace(/[\d.]+px/, '#'), px, base: Math.round(R.top + new DOMPoint(x, y).matrixTransform(M).y * R.height / c.height), x0: Math.min(...X), y0: Math.min(...Y), x1: Math.max(...X), y1: Math.max(...Y) });
    }
    return real.call(this, s, x, y, ...r);
  };
  const out = [];
  cues.forEach((c, i) => { for (let t = c.t0 + Math.min(.3, (c.t1 - c.t0) / 2); t < c.t1; t += STEP) {
    const at = t => { calls = []; window.render(t); return own ? window.CAPTIONS(t) || [] : calls; }, next = at(t + .05), cue = ` ${norm(c.text)} `;
    // settled lettering only: a word still sliding or popping in is not where the viewer reads it
    for (const b of at(t).filter(b => next.some(q => q.text === b.text && Math.abs(q.x0 - b.x0) + Math.abs(q.y1 - b.y1) < 1.5))) { const n = norm(b.text); if (own || (n && cue.includes(` ${n} `))) out.push({ i, t: +t.toFixed(3), sig: own ? 'own' : `${b.font}|${b.px}`, ...b, n }); }
  } });
  P.fillText = real; return { own, out };
}, { cues, STEP, W, H });
await browser.close(); closeServer();

// the caption lettering = the style that covers the most cue words over the whole film (a map label may share a word or two)
const words = s => new Set(s.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim().split(' ')), cover = {};
for (const b of got.out) for (const w of (b.n ?? '').split(' ')) (cover[b.sig] ??= new Set()).add(b.i + ':' + w);
const total = cues.reduce((s, c) => s + words(c.text).size, 0), rank = Object.entries(cover).sort((a, b) => b[1].size - a[1].size);
const share = rank.length ? rank[0][1].size / total : 0;
if (!got.own && share < .6) stop(`the film's captions could not be recognised (best match covers ${Math.round(share * 100)}% of the narration). Drawn as strokes, DOM or a texture? Add window.CAPTIONS = t => [{text, x0, y0, x1, y1}] to the film.`);
if (!got.out.length) stop('window.CAPTIONS(t) never returned a caption.');
// words on the same line at the same moment -> one line box; then only the fullest version of each line is kept (captions that build up word by word)
const lines = [], L = [];
for (const b of got.out.filter(b => got.own || b.sig === rank[0][0])) {
  const y = b.base ?? b.y1; let l = lines.find(l => l.t === b.t && l.i === b.i && Math.abs(l.y - y) < 24);
  if (!l) lines.push(l = { t: b.t, i: b.i, y, x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9, w: [] });
  l.x0 = Math.min(l.x0, b.x0); l.y0 = Math.min(l.y0, b.y0); l.x1 = Math.max(l.x1, b.x1); l.y1 = Math.max(l.y1, b.y1); if (!l.w.some(q => Math.abs(q[0] - b.x0) < 2)) l.w.push([b.x0, b.text.trim()]);
}
for (const l of lines) l.text = l.w.sort((a, b) => a[0] - b[0]).map(q => q[1]).join(' ');
for (const l of lines.sort((a, b) => b.text.length - a.text.length)) if (!L.some(k => k.i === l.i && k.text.includes(l.text) && (Math.abs(k.y - l.y) < 24 || lines.some(j => j.t === l.t && j !== l && j.text.length > l.text.length && j.text.includes(l.text))))) L.push(l);   // the second test drops a label that repeats a word of the caption on screen
L.sort((a, b) => a.t - b.t || a.y - b.y);

// one second per line in a throw-away HyperFrames project; the box is the measured one. The second half repeats every line at mid-height:
// side limits only apply inside the safe band, so this tells whether a line that sits too low would also be too wide once raised
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'safe-area-')), S = [...L, ...L.map(l => ({ ...l, y0: H * .55, y1: H * .55 + l.y1 - l.y0 }))], esc = s => s.replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
fs.writeFileSync(path.join(tmp, 'index.html'), `<!doctype html><html lang="en"><head><meta charset="utf-8"><title>caption boxes</title><style>html,body{margin:0;background:#000}#root{position:relative;width:${W}px;height:${H}px;overflow:hidden}
.clip{position:absolute;color:#fff;font:40px sans-serif;white-space:nowrap;transform-origin:0 0}</style></head><body><div id="root" data-composition-id="main" data-no-timeline data-start="0" data-duration="${S.length}" data-width="${W}" data-height="${H}">
${S.map((l, i) => `<div class="clip" id="L${i}" data-start="${i}" data-duration="1" data-track-index="0" data-box="${[l.x0, l.y0, l.x1, l.y1].map(v => v.toFixed(1))}">${esc(l.text)}</div>`).join('\n')}
</div><script>for(const e of document.querySelectorAll('.clip')){const [a,b,c,d]=e.dataset.box.split(',').map(Number),r=document.createRange();r.selectNodeContents(e);const q=r.getBoundingClientRect(),X=(c-a)/q.width,Y=(d-b)/q.height;
e.style.left=a-(q.left)*X+'px';e.style.top=b-(q.top)*Y+'px';e.style.transform='scale('+X+','+Y+')'}</script></body></html>`);
const env = { ...process.env, HYPERFRAMES_NO_TELEMETRY: '1', DO_NOT_TRACK: '1', HYPERFRAMES_NO_UPDATE_CHECK: '1', HYPERFRAMES_SKIP_SKILLS: '1', HYPERFRAMES_NO_AUTO_INSTALL: '1' };
const run = spawnSync(HF, ['check', tmp, '--json', '--safe-zone', ZONE, '--no-contrast', '--no-craft', '--no-faces', '--no-cache', '--no-collapse-static', '--max-issues', '5000', '--at', S.map((_, i) => i + .5).join(',')], { env, encoding: 'utf8', maxBuffer: 1 << 28 });
if (has('--debug')) console.error(`kept: ${tmp}`); else fs.rmSync(tmp, { recursive: true, force: true });
let rep; try { rep = JSON.parse(run.stdout); } catch { stop(`HyperFrames gave no report: ${(run.stderr || run.stdout).trim().slice(-400)}`); }
if (rep.browserSkipped || !rep.layout) stop('HyperFrames did not open its browser.');
const seen = {}; for (const f of rep.layout.findings) { const i = +/^#L(\d+)$/.exec(f.selector || '')?.[1]; if (!Number.isInteger(i)) continue; const r = f.rect, l = S[i];
  if (r && Math.max(Math.abs(r.left - l.x0), Math.abs(r.top - l.y0), Math.abs(r.right - l.x1), Math.abs(r.bottom - l.y1)) > 3) stop(`the stand-in box for "${l.text}" does not match the film.`);
  if (f.code === 'outside_safe_zone') seen[i] = /\((.*?) edges?\)/.exec(f.message)[1].split(' and '); }
const raised = L.filter((_, i) => (seen[i] || []).includes('bottom') && (seen[i + L.length] || []).some(e => e === 'left' || e === 'right')).length;
for (const i in seen) if (+i >= L.length) delete seen[i];
const n = e => Object.values(seen).filter(x => x.includes(e)).length, low = n('bottom'), R = Math.round;
const res = { film: path.resolve(dir), zone: ZONE, size: SIZE, captionLines: L.length, tooLow: low, tooWideRight: n('right'), tooWideLeft: n('left'), tooHigh: n('top'), tooWideOnceRaised: raised, box: { x0: R(Math.min(...L.map(l => l.x0))), y0: R(Math.min(...L.map(l => l.y0))), x1: R(Math.max(...L.map(l => l.x1))), y1: R(Math.max(...L.map(l => l.y1))) },
  coverage: got.own ? 1 : +share.toFixed(3), lines: L.map((l, i) => ({ t: l.t, text: l.text, box: [l.x0, l.y0, l.x1, l.y1].map(R), crosses: seen[i] || [] })) };
const bad = low > 0 || (has('--strict') && Object.keys(seen).length > 0); res.status = bad ? 'FAIL' : Object.keys(seen).length ? 'WARN' : 'PASS';
if (has('--json')) console.log(JSON.stringify(res, null, 1)); else {
  const row = (ok, name, k) => console.log(`  ${ok ? 'PASS' : name === 'bottom' || has('--strict') ? 'FAIL' : 'WARN'} ${name.padEnd(7)} ${k} of ${L.length} caption lines cross it`);
  console.log(`${path.basename(path.resolve(dir))} - HyperFrames safe area "${ZONE}", captions occupy x ${res.box.x0}-${res.box.x1}, y ${res.box.y0}-${res.box.y1}`);
  for (const e of ['bottom', 'right', 'left', 'top']) row(!n(e), e, n(e));
  if (raised) console.log(`  NOTE ${raised} of the low lines would also be too wide at the sides once moved up: re-wrap them, don't only shift them`);
  for (const l of res.lines.filter(l => l.crosses.length).slice(0, has('--all') ? 1e9 : 5)) console.log(`       ${l.t.toFixed(1)}s  x ${l.box[0]}-${l.box[2]}, y ${l.box[1]}-${l.box[3]}  ${l.crosses.join('+')}  "${l.text.slice(0, 44)}"`);
  console.log(`  ${res.status}`); }
process.exit(bad ? 1 : 0);
