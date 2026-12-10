// Swiss Motion Graphics timing & easing curves.
// Two curves only: cubic-bezier(.7, 0, .2, 1) for snaps, linear for lines/exceptions.

export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const lerp = (a, b, u) => a + (b - a) * u;
export const seg = (t, a, b) => (b <= a ? (t >= b ? 1 : 0) : clamp((t - a) / (b - a)));

// Newton-Raphson solver for cubic-bezier(0.7, 0.0, 0.2, 1.0)
export function swissEase(x) {
  x = clamp(x, 0, 1);
  if (x <= 0 || x >= 1) return x;
  const x1 = 0.7, y1 = 0.0, x2 = 0.2, y2 = 1.0;
  let t = x;
  for (let i = 0; i < 6; i++) {
    const mt = 1 - t;
    const bx = 3 * mt * mt * t * x1 + 3 * mt * t * t * x2 + t * t * t - x;
    const dx = 3 * mt * mt * x1 + 6 * mt * t * (x2 - x1) + 3 * t * t * (1 - x2);
    if (Math.abs(dx) < 1e-6) break;
    t = clamp(t - bx / dx, 0, 1);
  }
  const mt = 1 - t;
  return 3 * mt * mt * t * y1 + 3 * mt * t * t * y2 + t * t * t;
}

// Starts `dur` seconds before `tArrive`, lands cleanly on `tArrive`
export function snap(t, tArrive, dur = 0.25) {
  return swissEase(seg(t, tArrive - dur, tArrive));
}

// Discrete eased steps (e.g. climbing numerals one module at a time)
export function stepped(t, a, b, n) {
  const u = seg(t, a, b);
  return Math.min(n, Math.floor(u * n + 1e-6)) / n;
}

// Piecewise keyframed camera track: keys = [[t, cx, cy, scale, rotDeg], ...]
export function trackCamera(t, keys) {
  if (t <= keys[0][0]) return keys[0].slice(1);
  for (let i = 1; i < keys.length; i++) {
    const [t1, cx1, cy1, s1, r1] = keys[i];
    if (t <= t1) {
      const [t0, cx0, cy0, s0, r0] = keys[i - 1];
      const u = swissEase(seg(t, t0, t1));
      return [
        lerp(cx0, cx1, u),
        lerp(cy0, cy1, u),
        lerp(s0, s1, u),
        lerp(r0, r1, u),
      ];
    }
  }
  return keys[keys.length - 1].slice(1);
}
