  // SCORE — a cold D minor that resolves to D major on the payoff. Silence 19.5–20.0, the loudest hit at 20.0.
  const T = TIMELINE, cu = T.cues;
  to = 'm';
  pad(0.0, 4.1, ['D3', 'A3', 'F4'], 0.03, { type: 'triangle', cut: 900, att: 0.3, rel: 0.2 });
  [['A4', 0], ['D5', E8], ['F5', BEAT]].forEach(([n, dt], i) => pluck(cu.arrive + dt, nz(n), 0.18, -0.2 + i * 0.2, 0.6, 2800, 0.4));
  pad(4.0, 8.1, ['Bb2', 'F3', 'D4'], 0.035, { cut: 1000, att: 0.3, rel: 0.2 });
  for (let i = 0; i < 6; i++) chime(cu.mol + i * 0.15, [nz(['D5', 'F5', 'A5', 'C6', 'D6', 'F6'][i])], 0.05, -0.5 + i * 0.2);
  pad(8.0, 12.1, ['F3', 'C4', 'A4'], 0.035, { cut: 1300, att: 0.3, rel: 0.2 });
  for (let i = 0; i < 8; i++) pluck(8.5 + i * BEAT * 0.75, nz(['F4', 'A4', 'C5', 'E5', 'F5', 'A5', 'C6', 'E6'][i]), 0.12, (i % 2 ? 0.3 : -0.3), 0.4, 3600, 0.35);
  pad(12.0, 16.1, ['G3', 'D4', 'Bb4'], 0.035, { cut: 1100, att: 0.3, rel: 0.2 });
  for (let i = 0; i < 6; i++) pluck(cu.glow + i * 0.25, nz('D5'), 0.16, -0.5 + i * 0.2, 0.5, 3000, 0.4);   // the same note six times
  chime(14.4, [nz('D5'), nz('G5'), nz('Bb5')], 0.07);
  pad(16.0, 19.5, ['D3', 'A3', 'F4'], 0.035, { cut: 1200, att: 0.3, rel: 0.15 });
  for (let i = 0; i < 5; i++) pluck(cu.flakes + i * 0.35, nz(['E5', 'G5', 'C6', 'A5', 'D6'][i]), 0.11, -0.4 + i * 0.2, 0.45, 4000, 0.35);
  // silence from 19.5, then the payoff
  chime(cu.payoff, [nz('D4'), nz('Fs4'), nz('A4'), nz('D5')], 0.16);
  pad(20.0, 24.05, ['D3', 'A3', 'Fs4', 'D5'], 0.055, { cut: 1600, att: 0.05, rel: 0.4, send: 0.5 });
  [['Fs5', 22.5], ['A5', 22.5 + E8], ['D6', 22.5 + BEAT]].forEach(([n, t], i) => pluck(t, nz(n), 0.12, -0.2 + i * 0.2, 0.7, 3000, 0.5));
  to = 's';
  [4.0, 8.0, 12.0, 16.0].forEach((tc) => sweep(tc - 0.35, tc + 0.05, 0.012, 500, 2600, 0));
  riser(18.4, 19.45, 0.03);
  sub(cu.payoff, 0.5);
  noiseHit(cu.payoff, 0.4, 'highpass', 5000, 0.7, 0.05, 0, 0.5);
  blip(cu.land, 1400, 900, 0.12, 0.05);
