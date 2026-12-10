// Single source of truth for episode timing, voice cues, and silences.
// 120 BPM: 1 beat = 0.50 s (12 frames @ 24 fps), 1 bar = 2.00 s (48 frames).
// After generating TTS (dur.json), update `dur` and `holdEnd` (>= max(1.8, dur + 0.6)).

export const BPM = 120;
export const BEAT = 0.5;
export const BAR = 2.0;
export const DUR = 36.0;

export const VOICE_CUES = [
  { id: 'l01', t0: 1.0,  dur: 3.135, holdEnd: 6.5,  sub: 'Hook: two rival systems side by side on one grid.' },
  { id: 'l02', t0: 7.0,  dur: 2.498, holdEnd: 13.5, sub: '01 Origin: how the classic naming rule began.' },
  { id: 'l03', t0: 14.0, dur: 3.387, holdEnd: 21.0, sub: 'Myth busted: cut the popular rumor, show the real fact.' },
  { id: 'l04', t0: 22.0, dur: 2.917, holdEnd: 28.5, sub: 'The exception breaks the grid, then the wall fills out.' },
  { id: 'l05', t0: 29.5, dur: 3.272, holdEnd: 36.0, sub: 'One slot remains. After that, a new system awaits.' },
];

// Hard digital silence windows (keep >= 0.5-1.0 s before major reveals)
export const SILENCES = [
  { t0: 21.0, t1: 22.0 },
  { t0: 28.5, t1: 29.5 },
];
