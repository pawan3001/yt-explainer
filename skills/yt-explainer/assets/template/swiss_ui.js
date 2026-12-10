import { clamp, lerp, seg, swissEase, snap } from './ease.js';

export const W = 1920;
export const H = 1080;

// 12-column Swiss frame grid: 96px margins, 24px gutters, 122px columns
export const MARGIN_X = 96;
export const MARGIN_Y = 72;
export const GUTTER = 24;
export const COL_W = 122;
export const BASELINE = 24;
export const colX = (c) => MARGIN_X + c * (COL_W + GUTTER);
export const spanW = (n) => n * COL_W + (n - 1) * GUTTER;

// Channel brand palette (change `signal` per episode or keep consistent channel identity)
export const PAL = {
  page: '#F2F0EA',
  paper: '#FFFFFF',
  ink: '#111111',
  gridPage: '#D4D0C7',
  gridPaper: '#E5E2DA',
  sec: '#8A867D',
  secBar: '#CFCBC2',
  signal: '#FF5A00',
};

export const FONT = 'Inter, sans-serif';

export function drawGridLines(ctx, color, cols = 12, x0 = 0, y0 = 0, w = W, h = H, stepX = null, stepY = 72) {
  ctx.strokeStyle = color;
  ctx.lineWidth = 1;
  ctx.beginPath();
  if (stepX) {
    for (let x = x0; x <= x0 + w + 0.5; x += stepX) {
      ctx.moveTo(x, y0);
      ctx.lineTo(x, y0 + h);
    }
  } else {
    for (let c = 0; c < cols; c++) {
      const lx = colX(c);
      ctx.moveTo(lx, y0);
      ctx.lineTo(lx, y0 + h);
      ctx.moveTo(lx + COL_W, y0);
      ctx.lineTo(lx + COL_W, y0 + h);
    }
  }
  if (stepY > 0) {
    for (let y = y0; y <= y0 + h + 0.5; y += stepY) {
      ctx.moveTo(x0, y);
      ctx.lineTo(x0 + w, y);
    }
  }
  ctx.stroke();
}

export function drawRevealText(ctx, text, x, y, uReveal, uExit = 0, align = 'left') {
  if (uReveal <= 0 || uExit >= 1) return;
  const m = ctx.measureText(text);
  const ascent = m.actualBoundingBoxAscent || 40;
  const descent = m.actualBoundingBoxDescent || 12;
  const boxH = ascent + descent + 16;
  const w = m.width + 16;
  const bx = align === 'right' ? x - m.width - 8 : align === 'center' ? x - w / 2 : x - 8;

  ctx.save();
  ctx.beginPath();
  ctx.rect(bx, y - ascent - 8, w, boxH);
  ctx.clip();
  const dy = (1 - uReveal) * (ascent + 14) - uExit * (ascent + 14);
  ctx.fillText(text, x, y + dy);
  ctx.restore();
}

export function drawKnifeCutElement(ctx, x, y, w, h, cutTime, t, drawContent) {
  const uLine = seg(t, cutTime - 0.125, cutTime);
  const uCollapse = swissEase(seg(t, cutTime, cutTime + 0.25));
  if (uCollapse < 1) {
    ctx.save();
    const cy = y + h / 2;
    ctx.translate(0, cy);
    ctx.scale(1, Math.max(0.001, 1 - uCollapse));
    ctx.translate(0, -cy);
    drawContent();
    ctx.restore();
  }
  if (uLine > 0 && uCollapse < 1) {
    ctx.fillStyle = PAL.signal;
    ctx.fillRect(x - 10, y + h / 2 - 1, (w + 20) * uLine, 3);
  }
}

export function drawCaptionBlock(ctx, t, cue, wordsMap, x, y, maxW, textsOut) {
  if (!cue) return;
  const uIn = snap(t, cue.t0, 0.2);
  const uOut = seg(t, cue.holdEnd - 0.18, cue.holdEnd);
  if (uIn <= 0 || uOut >= 1) return;

  ctx.fillStyle = PAL.ink;
  ctx.fillRect(x, y - 28, Math.min(maxW, 420) * uIn, 2);

  ctx.font = `600 28px ${FONT}`;
  ctx.fillStyle = PAL.ink;
  ctx.textBaseline = 'alphabetic';

  const words = cue.sub.split(' ');
  const lines = [];
  let cur = '';
  for (const w of words) {
    const test = cur ? `${cur} ${w}` : w;
    if (ctx.measureText(test).width > maxW && cur) {
      lines.push(cur);
      cur = w;
    } else {
      cur = test;
    }
  }
  if (cur) lines.push(cur);

  // Format in words.json: [[word, start, end], ...]; first word can be padded to -0.6 s
  const wTimes = wordsMap?.[cue.id] || [];
  const totalWords = words.length;
  let wIdx = 0;
  lines.forEach((ln, li) => {
    const ly = y + li * 36;
    const lnWords = ln.split(' ');
    let cx = x;
    lnWords.forEach((word, wi) => {
      const mIdx = wTimes.length
        ? Math.min(wTimes.length - 1, Math.round((wIdx / Math.max(1, totalWords - 1)) * (wTimes.length - 1)))
        : -1;
      const wt = mIdx >= 0 ? cue.t0 + Math.max(0, Number(wTimes[mIdx][1]) || 0) : cue.t0 + wIdx * 0.22;
      const wu = snap(t, wt + 0.08, 0.14);
      const disp = wi < lnWords.length - 1 ? `${word} ` : word;
      if (wu > 0) drawRevealText(ctx, disp, cx, ly, wu, uOut);
      cx += ctx.measureText(disp).width;
      wIdx++;
    });
  });

  if (textsOut) {
    textsOut.push({
      id: `sub_${cue.id}`,
      text: cue.sub,
      x0: x,
      y0: y - 24,
      x1: x + maxW,
      y1: y + lines.length * 36,
      pass: true,
    });
  }
}

// Reusable 2-card grid wall (e.g. 4x2 or 5x2 slots)
export function drawGridWall(ctx, t, opts) {
  const { items, cols = 5, startT = 0, stepT = 0.22, cellW = 310, cellH = 260, gap = 24, wallX = colX(0) + 40, wallY = 180, finalIndex = items.length - 1, finalDelay = 2.5, regText } = opts;
  items.forEach((item, idx) => {
    const c = idx % cols;
    const r = Math.floor(idx / cols);
    const bx = wallX + c * (cellW + gap);
    const by = wallY + r * (cellH + gap);
    const isLast = idx === finalIndex;

    if (!isLast) {
      const u = snap(t, startT + idx * stepT, 0.2);
      if (u <= 0) return;
      ctx.fillStyle = PAL.paper;
      ctx.fillRect(bx, by, cellW, cellH * u);
      ctx.fillStyle = PAL.ink;
      ctx.font = `900 96px ${FONT}`;
      drawRevealText(ctx, item.code, bx + 22, by + 148, u, 0);
      ctx.font = `600 17px ${FONT}`;
      ctx.fillStyle = PAL.sec;
      drawRevealText(ctx, item.note || '', bx + 22, by + 206, u, 0);
      if (regText) regText(`w_${idx}`, `${item.code} ${item.note || ''}`, bx, by, bx + cellW, by + cellH, true);
    } else if (t >= startT + finalDelay) {
      const uLast = snap(t, startT + finalDelay + 0.4, 0.3);
      ctx.fillStyle = PAL.signal;
      ctx.fillRect(bx, by, cellW, cellH * uLast);
      ctx.fillStyle = PAL.ink;
      ctx.font = `900 100px ${FONT}`;
      drawRevealText(ctx, item.code, bx + 22, by + 148, uLast, 0);
      ctx.font = `800 18px ${FONT}`;
      drawRevealText(ctx, item.note || 'FINAL SLOT', bx + 22, by + 206, uLast, 0);
      if (regText) regText(`w_final`, `${item.code} ${item.note || ''}`, bx, by, bx + cellW, by + cellH);
    }
  });
}

// Reusable WHY-hook YouTube thumbnail in the exact channel Swiss theme
export function drawWhyThumbnail(ctx, opts) {
  const {
    whyPrefix = 'WHY',
    headline = 'THESE CODES WORK LIKE THIS',
    badge = 'THE LAST SLOT?',
    leftCode = 'CODE A',
    leftTag = 'RULE 01',
    leftStrike = 'MYTH?',
    leftFooter = 'ORIGIN → LIMIT',
    rightCode = 'CODE B',
    rightTag = 'RULE 02',
    rightFooter = 'BREAK → DECODE',
    drawLeftGraphic,
    drawRightGraphic,
  } = opts;

  ctx.fillStyle = PAL.page;
  ctx.fillRect(0, 0, W, H);
  drawGridLines(ctx, PAL.gridPage, 12, 0, 0, W, H, null, 72);

  // Auto-fitted WHY headline so it never collides with right badge
  let hSize = 82;
  ctx.font = `900 ${hSize}px ${FONT}`;
  const maxHdrW = colX(9) - colX(0) - 16;
  while (ctx.measureText(whyPrefix).width + 58 + ctx.measureText(headline).width > maxHdrW && hSize > 48) {
    hSize -= 2;
    ctx.font = `900 ${hSize}px ${FONT}`;
  }
  ctx.textBaseline = 'alphabetic';
  const whyW = ctx.measureText(whyPrefix).width;
  ctx.fillStyle = PAL.signal;
  ctx.fillRect(colX(0), 68, whyW + 34, 108);
  ctx.fillStyle = PAL.ink;
  ctx.fillText(whyPrefix, colX(0) + 17, 148);
  ctx.fillText(headline, colX(0) + whyW + 52, 148);

  // Top-right curiosity badge
  ctx.fillStyle = PAL.ink;
  ctx.fillRect(colX(9) + 12, 68, spanW(3) - 12, 108);
  ctx.fillStyle = PAL.signal;
  ctx.font = `900 36px ${FONT}`;
  ctx.textAlign = 'center';
  ctx.fillText(badge, colX(9) + 12 + (spanW(3) - 12) / 2, 136);
  ctx.textAlign = 'left';

  ctx.fillStyle = PAL.ink;
  ctx.fillRect(colX(0), 196, spanW(12), 8);

  const lx = colX(0), lw = spanW(6);
  const rx = colX(6), rw = spanW(6);
  const cy = 224, ch = 784;

  // Left white card
  ctx.fillStyle = PAL.paper;
  ctx.fillRect(lx, cy, lw, ch);
  ctx.fillStyle = PAL.ink;
  ctx.font = `900 180px ${FONT}`;
  ctx.fillText(leftCode, lx + 34, cy + 200);
  ctx.fillStyle = PAL.signal;
  ctx.fillRect(lx + 34, cy + 220, Math.min(lw - 68, ctx.measureText(leftCode).width), 12);

  ctx.font = `900 32px ${FONT}`;
  const q1W = ctx.measureText(leftTag).width + 40;
  ctx.fillStyle = PAL.signal;
  ctx.fillRect(lx + 34, cy + 266, q1W, 58);
  ctx.fillStyle = PAL.ink;
  ctx.fillText(leftTag, lx + 54, cy + 306);

  if (leftStrike) {
    ctx.font = `800 24px ${FONT}`;
    const mw = ctx.measureText(leftStrike).width;
    ctx.fillStyle = PAL.sec;
    ctx.fillText(leftStrike, lx + lw - mw - 36, cy + 304);
    ctx.fillStyle = PAL.signal;
    ctx.fillRect(lx + lw - mw - 42, cy + 294, mw + 12, 4);
  }

  if (drawLeftGraphic) drawLeftGraphic(ctx, lx + lw * 0.54, cy + 515);

  ctx.fillStyle = PAL.ink;
  ctx.font = `800 34px ${FONT}`;
  ctx.fillText(leftFooter, lx + 34, cy + ch - 40);

  // Right signal card
  ctx.fillStyle = PAL.signal;
  ctx.fillRect(rx, cy, rw, ch);
  ctx.fillStyle = PAL.ink;
  ctx.font = `900 180px ${FONT}`;
  ctx.fillText(rightCode, rx + 34, cy + 200);
  ctx.fillStyle = PAL.paper;
  ctx.fillRect(rx + 34, cy + 220, Math.min(rw - 68, ctx.measureText(rightCode).width), 12);

  ctx.font = `900 32px ${FONT}`;
  const q2W = ctx.measureText(rightTag).width + 40;
  ctx.fillStyle = PAL.ink;
  ctx.fillRect(rx + 34, cy + 266, q2W, 58);
  ctx.fillStyle = PAL.paper;
  ctx.fillText(rightTag, rx + 54, cy + 306);

  if (drawRightGraphic) drawRightGraphic(ctx, rx + rw * 0.54, cy + 515);

  ctx.fillStyle = PAL.ink;
  ctx.font = `800 34px ${FONT}`;
  ctx.fillText(rightFooter, rx + 34, cy + ch - 40);

  // Center divider
  ctx.fillStyle = PAL.ink;
  ctx.fillRect(W / 2 - 5, cy, 10, ch);
}
