import { lerp, seg, swissEase, snap } from './ease.js';
import {
  W, H, PAL, FONT, colX, spanW,
  drawGridLines, drawRevealText, drawKnifeCutElement,
  drawCaptionBlock, drawGridWall, drawWhyThumbnail,
} from './swiss_ui.js';
import { DUR, VOICE_CUES } from './timeline.js';

export { W, H };

// Sound cue events exported to events.json -> mix.py
export function buildEvents() {
  const ev = [];
  const add = (t, type, extra = {}) => ev.push({ t: +t.toFixed(4), type, ...extra });

  add(0.0, 'ruling', { dur: 0.6 });
  add(1.0, 'snap', { pitch: 'C4' });
  add(1.5, 'snap', { pitch: 'G4' });
  add(7.0, 'paper');
  add(8.0, 'thump', { pitch: 'C3' });
  add(9.5, 'snap', { pitch: 'G4' });
  add(14.0, 'paper');
  add(17.0, 'knife');
  add(17.5, 'snap', { pitch: 'A4' });
  add(22.0, 'glide', { dur: 2.5, f0: 220, f1: 523.25 });
  add(24.5, 'thump', { pitch: 'C2' });
  add(29.5, 'paper');
  add(31.5, 'snap', { pitch: 'E5' });
  return ev.sort((a, b) => a.t - b.t);
}

export function createRenderer(wordsMap = {}) {
  function drawFrame(ctx, t, collectTexts = false) {
    const texts = collectTexts ? [] : null;
    const regText = (id, text, x0, y0, x1, y1, pass = false) => {
      if (texts) texts.push({ id, text, x0, y0, x1, y1, pass });
    };

    const activeCue = VOICE_CUES.find((c) => t >= c.t0 - 0.25 && t <= c.holdEnd);

    ctx.fillStyle = PAL.page;
    ctx.fillRect(0, 0, W, H);
    drawGridLines(ctx, PAL.gridPage, 12, 0, 0, W, H, null, 72);

    // 1. HOOK SPLIT SPREAD (0 - 7 s)
    if (t < 7.2) {
      const uGrid = seg(t, 0.0, 0.6);
      const uL = snap(t, 1.0, 0.25);
      const uR = snap(t, 1.5, 0.25);
      const uExit = seg(t, 6.7, 7.2);

      ctx.save();
      ctx.translate(-swissEase(uExit) * W, 0);

      const lx = colX(0), lw = spanW(6);
      const rx = colX(6), rw = spanW(6);
      ctx.fillStyle = PAL.paper;
      ctx.fillRect(lx, 120, lw, 696 * uGrid);
      ctx.fillStyle = PAL.signal;
      ctx.fillRect(rx, 120, rw, 696 * uGrid);

      ctx.fillStyle = PAL.ink;
      ctx.font = `700 32px ${FONT}`;
      drawRevealText(ctx, 'EPISODE HOOK: TWO RIVAL SYSTEMS', colX(0), 96, snap(t, 0.5, 0.3), 0);
      regText('hook_title', 'EPISODE HOOK: TWO RIVAL SYSTEMS', colX(0), 60, colX(7), 106);

      if (uL > 0) {
        ctx.font = `900 160px ${FONT}`;
        drawRevealText(ctx, 'SYS A', lx + 32, 340, uL, 0);
        regText('hook_a', 'SYS A', lx + 32, 180, lx + lw - 20, 350);
      }
      if (uR > 0) {
        ctx.font = `900 160px ${FONT}`;
        drawRevealText(ctx, 'SYS B', rx + 32, 340, uR, 0);
        regText('hook_b', 'SYS B', rx + 32, 180, rx + rw - 20, 350);
      }
      ctx.restore();
    }

    // 2. ORIGIN BLOCKS (7 - 14 s)
    if (t >= 6.8 && t < 14.2) {
      const uEnter = snap(t, 7.2, 0.35);
      const uExit = seg(t, 13.7, 14.2);
      ctx.save();
      ctx.translate((1 - uEnter) * W - swissEase(uExit) * W, 0);

      ctx.fillStyle = PAL.ink;
      ctx.font = `900 320px ${FONT}`;
      drawRevealText(ctx, '01', colX(0) - 18, 420, snap(t, 7.5, 0.25), 0);
      regText('sec1_num', '01', colX(0), 140, colX(4), 430, true);

      ctx.font = `700 42px ${FONT}`;
      drawRevealText(ctx, 'THE ORIGIN RULE', colX(0), 490, snap(t, 7.8, 0.25), 0);
      regText('sec1_h', 'THE ORIGIN RULE', colX(0), 445, colX(5), 505);

      const px = colX(6), pw = spanW(6);
      ctx.fillStyle = PAL.paper;
      ctx.fillRect(px, 120, pw, 696);
      const blocks = [
        { code: '100', label: 'CATEGORY A', tOn: 8.0, sig: false },
        { code: '200', label: 'CATEGORY B', tOn: 9.0, sig: false },
        { code: '300', label: 'TARGET SYSTEM', tOn: 10.0, sig: true },
      ];
      blocks.forEach((b, i) => {
        const u = snap(t, b.tOn, 0.25);
        if (u <= 0) return;
        const by = 620 - i * 210;
        ctx.fillStyle = b.sig ? PAL.signal : PAL.ink;
        ctx.fillRect(px + 32, by, (pw - 64) * u, 170);
        if (u > 0.3) {
          ctx.fillStyle = PAL.paper;
          ctx.font = `900 76px ${FONT}`;
          ctx.fillText(b.code, px + 56, by + 98);
          ctx.font = `700 22px ${FONT}`;
          ctx.fillText(b.label, px + 56, by + 138);
          regText(`blk_${b.code}`, `${b.code} ${b.label}`, px + 56, by + 20, px + pw - 32, by + 150);
        }
      });
      ctx.restore();
    }

    // 3. MYTH VS FACT KNIFE CUT (14 - 22 s)
    if (t >= 13.8 && t < 22.2) {
      const uEnter = snap(t, 14.2, 0.35);
      const uExit = seg(t, 21.7, 22.2);
      ctx.save();
      ctx.translate((1 - uEnter) * W - swissEase(uExit) * W, 0);

      const px = colX(2), pw = spanW(8);
      ctx.fillStyle = PAL.paper;
      ctx.fillRect(px, 140, pw, 640);

      ctx.fillStyle = PAL.ink;
      ctx.font = `700 32px ${FONT}`;
      drawRevealText(ctx, '02 / MYTH VS FACT', px + 48, 220, snap(t, 14.5, 0.25), 0);
      regText('sec2_h', '02 / MYTH VS FACT', px + 48, 185, px + pw, 235);

      drawKnifeCutElement(ctx, px + 44, 300, 620, 96, 17.0, t, () => {
        ctx.fillStyle = PAL.signal;
        ctx.font = `900 68px ${FONT}`;
        ctx.fillText('MYTH: POPULAR RUMOR', px + 48, 376);
      });
      regText('myth_txt', 'MYTH: POPULAR RUMOR', px + 48, 300, px + 700, 400);

      if (t >= 17.3) {
        const uFact = snap(t, 17.5, 0.25);
        ctx.fillStyle = PAL.ink;
        ctx.font = `900 68px ${FONT}`;
        drawRevealText(ctx, 'FACT: REAL MECHANISM', px + 48, 520, uFact, 0);
        regText('fact_txt', 'FACT: REAL MECHANISM', px + 48, 445, px + pw - 48, 540);
      }
      ctx.restore();
    }

    // 4. CLOSING WALL & CLIFFHANGER (22 - 36 s)
    if (t >= 21.8) {
      const uPanOff = swissEase(seg(t, 29.0, 30.2));
      ctx.save();
      ctx.translate(-uPanOff * W, 0);

      const items = [
        { code: '01', note: 'SLOT 01 / 10' }, { code: '02', note: 'SLOT 02 / 10' },
        { code: '03', note: 'SLOT 03 / 10' }, { code: '04', note: 'SLOT 04 / 10' },
        { code: '05', note: 'SLOT 05 / 10' }, { code: '06', note: 'SLOT 06 / 10' },
        { code: '07', note: 'SLOT 07 / 10' }, { code: '08', note: 'SLOT 08 / 10' },
        { code: '09', note: 'SLOT 09 / 10' }, { code: '10', note: 'FINAL SLOT' },
      ];
      drawGridWall(ctx, t, { items, cols: 5, startT: 22.2, stepT: 0.2, finalDelay: 2.3, regText });

      ctx.save();
      ctx.translate(W, 0);
      const uNext = snap(t, 30.5, 0.3);
      ctx.fillStyle = PAL.ink;
      ctx.font = `900 210px ${FONT}`;
      drawRevealText(ctx, 'NEXT: ???', colX(0), 460, uNext, 0);
      regText('end_next', 'NEXT: ???', colX(0), 260, colX(10), 480);

      const nw = ctx.measureText('NEXT: ???').width;
      ctx.fillStyle = PAL.signal;
      ctx.fillRect(colX(0), 500, nw * uNext, 10);

      ctx.fillStyle = PAL.ink;
      ctx.font = `700 30px ${FONT}`;
      drawRevealText(ctx, '9 OF 10 SLOTS FILLED. WHAT COMES NEXT?', colX(0), 570, snap(t, 31.0, 0.25), 0);
      regText('end_sub', '9 OF 10 SLOTS FILLED.', colX(0), 540, colX(10), 585);
      ctx.restore();

      ctx.restore();
    }

    // Integrated Swiss caption row (no top-right counter clutter)
    const showSubs = typeof window !== 'undefined' ? !new URLSearchParams(window.location.search).has('nosub') : true;
    if (showSubs && activeCue && t < 29.0) {
      drawCaptionBlock(ctx, t, activeCue, wordsMap, colX(0), 936, spanW(7), texts);
    }
    return texts;
  }

  function drawThumbnail(ctx) {
    drawWhyThumbnail(ctx, {
      whyPrefix: 'WHY',
      headline: 'THESE CODES WORK LIKE THIS',
      badge: '1 SLOT LEFT?',
      leftCode: 'SYS A',
      leftTag: 'ORIGIN RULE',
      leftStrike: 'MYTH?',
      leftFooter: '01 → 10   ·   DECODED',
      rightCode: 'SYS B',
      rightTag: 'THE EXCEPTION',
      rightFooter: 'WHY IT BREAKS',
    });
  }

  return { drawFrame, drawThumbnail };
}
