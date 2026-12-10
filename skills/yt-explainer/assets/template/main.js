import { DUR } from './timeline.js';
import { W, H, createRenderer, buildEvents } from './film.js';

const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');

const probeCanvas = document.createElement('canvas');
probeCanvas.width = W;
probeCanvas.height = H;
const probeCtx = probeCanvas.getContext('2d');

async function init() {
  await Promise.all([
    document.fonts.load('500 24px Inter'),
    document.fonts.load('600 28px Inter'),
    document.fonts.load('700 44px Inter'),
    document.fonts.load('800 44px Inter'),
    document.fonts.load('900 180px Inter'),
  ]);
  await document.fonts.ready;

  let wordsMap = {};
  try {
    const resp = await fetch('./out/voices/words.json');
    if (resp.ok) wordsMap = await resp.json();
  } catch {
    // Fallback to uniform word pacing before TTS is generated
  }

  const { drawFrame, drawThumbnail } = createRenderer(wordsMap);
  const isThumb = new URLSearchParams(window.location.search).has('thumb');

  window.DUR = DUR;
  window.EV = buildEvents();
  window.render = (t) => {
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, W, H);
    if (isThumb) drawThumbnail(ctx);
    else drawFrame(ctx, t, false);
  };
  window.TEXTS = (t) => {
    probeCtx.setTransform(1, 0, 0, 1, 0, 0);
    return drawFrame(probeCtx, t, true) || [];
  };

  window.render(0);
  window.READY = true;
}

init();
