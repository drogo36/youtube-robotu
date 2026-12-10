// =====================================================================
//  SCENES — How a snowflake is born. World 1080x1920; text from TXT (src/lang.js).
//  The hero: a speck of dust -> an ice hexagon -> a six-armed snowflake, with a face the whole way.
// =====================================================================
const L = (k) => (typeof TXT !== 'undefined' && TXT[k] != null ? TXT[k] : k);
const SNOWC = '#f6fafc';
const faceS = (b) => b / 33.3;          // face scale for a body of radius b (the spark's proportions)
// bigger captions than the kit's capStrip (phone-readable), shrunk only when a language's line is long
const fitSize = (str, size, maxW) => Math.min(size, maxW / (handW(str, 100) / 100 + 0.9));
const capBig = (str) => { const f = () => tag(str, CX, H - SAFE.bottom - 75, fitSize(str, 70, 800), { rot: 0.012, tape: false, frac: ev(E0 + 0.45, 0.6) }); if (DEFER) DEFER.push(f); else f(); };

function sky(c0, c1, key, extra) {
  cut(rect(-30, -30, W + 60, H + 60, 0), c0, {
    key, shadow: false, tear: 0, shade: false, grain: 0.6,
    pat: (bb) => {
      const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, c0); g.addColorStop(1, c1);
      ctx.fillStyle = g; ctx.fillRect(bb.x0, bb.y0, bb.x1 - bb.x0, bb.y1 - bb.y0);
      if (extra) extra(bb);
    },
  });
}
function hexPts(x, y, r, a = -Math.PI / 2) {
  const P = []; for (let i = 0; i < 6; i++) { const t = a + i / 6 * TAU; P.push([x + Math.cos(t) * r, y + Math.sin(t) * r]); }
  return resample(P, true, Math.max(6, r / 6));
}
function cloudCut(x, y, s, c, key) {
  [[0, 0, 120, 60], [-95, 22, 80, 46], [98, 20, 90, 50], [-25, -42, 82, 56], [52, -32, 72, 48]]
    .forEach(([dx, dy, rx, ry], i) => cut(ellipsePts(x + dx * s, y + dy * s, rx * s, ry * s, 0, 24), c, { key: key + i, sb: 8, sy: 5, grain: 0.5 }));
}
function starStars(key, n, ymax, al = 0.75) {
  const R = RNG(key);
  for (let i = 0; i < n; i++) sparkle(R.r(0, W), R.r(0, ymax), R.r(3, 7) * (0.6 + 0.4 * ((B + i) % 2)), `rgba(255,248,220,${al})`);
}
// the snowflake: a hexagonal plate, six arms (grow 0..1) and side branches (br 0..1)
function flake(x, y, r, o = {}) {
  const key = o.key ?? 'fl', g = o.grow ?? 1, br = o.br ?? 1, R = RNG('flk', o.seed ?? 0);
  const rot = (o.rot ?? 0) - Math.PI / 2, col = o.c ?? SNOWC, w = r * (o.w ?? 0.085);
  const bp = [R.r(0.36, 0.48), R.r(0.6, 0.74)], bl = [R.r(0.24, 0.38), R.r(0.14, 0.24)], ba = R.r(0.85, 1.1);
  const sh = 'rgba(10,20,45,0.35)';
  for (let i = 0; i < 6; i++) {
    const a = rot + i * TAU / 6, Lr = r * g, ca = Math.cos(a), sa = Math.sin(a);
    if (Lr > r * 0.25) cut(capsulePts(x + ca * r * 0.15, y + sa * r * 0.15, x + ca * Lr, y + sa * Lr, w), col, { key: key + 'a' + i, sb: 6, sy: 4, tear: 0.4, grain: false, shc: sh });
    if (br > 0.01) for (let k = 0; k < 2; k++) {
      const d = r * bp[k]; if (d > Lr - w) continue;
      const bx = x + ca * d, by = y + sa * d, bL = r * bl[k] * br;
      for (const s of [-1, 1]) { const b = a + s * ba; cut(capsulePts(bx, by, bx + Math.cos(b) * bL, by + Math.sin(b) * bL, w * 0.78), col, { key: key + 'b' + i + k + s, sb: 4, sy: 3, tear: 0.3, grain: false, shc: sh }); }
    }
  }
  const rp = r * (o.plate ?? 0.3);
  cut(hexPts(x, y, rp, rot), PAL.ice, { key: key + 'p', crayon: '#7fa7c4', crAl: 0.3, sb: 6, shc: sh });
  cut(hexPts(x, y, rp * 0.7, rot), '#dcebf4', { key: key + 'pi', shadow: false, grain: false });
  if (o.face) face(x, y + rp * 0.06, faceS(rp * 0.62), o.face);
}

// ---- 0–4: a speck of dust drifts into a freezing cloud
function sCloud() {
  sky('#1a2350', '#3b4f86', 'skyC', () => starStars('stC', 24, 650));
  [[190, 560, 1.25, '#8d98b8'], [880, 760, 1.05, '#7c88aa'], [170, 1330, 1.3, '#6f7ca0'], [900, 1480, 1.15, '#8592b4']]
    .forEach(([x, y, s, c], i) => cloudCut(x + Math.sin(TT * 0.6 + i) * 25 + (i % 2 ? -1 : 1) * TT * 10, y, s, c, 'cl' + i));
  const R = RNG('drops');
  for (let i = 0; i < 18; i++) {
    const x = R.r(70, 1000), y = R.r(320, 1480) + mod(TT * R.r(25, 60), 160) - 80;
    cut(ellipsePts(x, y, 7, 9, 0, 10), 'rgba(190,220,245,0.9)', { key: 'dr' + i, sb: 3, sy: 2, tear: 0.2, grain: false });
  }
  const u = EZ.io(seg(TT, 0.2, TIMELINE.cues.arrive)), wob = Math.sin(TT * 3) * 10 * (1 - u);
  const x = lerp(260, 540, u) + wob, y = lerp(1260, 960, u);
  cut(ellipsePts(x, y, 54, 50, 0, 24), '#8a6a4a', { key: 'dust', crayon: '#5c4430', crAl: 0.5, sb: 6 });
  face(x, y + 3, faceS(46), TT < TIMELINE.cues.arrive ? 'smile' : 'wow');
  if (TT >= TIMELINE.cues.arrive) [[470, 900], [612, 910], [590, 1030]].forEach(([sx, sy], i) => sparkle(sx, sy, 12 * (0.6 + 0.4 * ((B + i) % 2)), '#e8f6ff'));
  if (TT < 3.4) tag(L('hook'), W / 2 - 40, 610, fitSize(L('hook'), 72, 860), { rot: -0.02, s: popS(0.05) });
  yearTag(L('t0'));
  capBig(L('c0'));
}

// ---- 4–8: water vapour freezes onto it as a hexagon; six molecules show why
function sFreeze() {
  sky('#16204a', '#2b3f78', 'skyF', pat.dots('rgba(200,230,255,0.08)', 4, 60));
  const cx = 540, cy = 960, rp = lerp(120, 150, EZ.o3(ev(TIMELINE.cues.hex, 1.0)));
  for (let i = 0; i < 16; i++) {          // vapour streams in and vanishes into the ice
    const a = i / 16 * TAU + 0.3, p = mod(TT * 0.55 + i * 0.37, 1), rr = lerp(560, rp + 10, p);
    dot(cx + Math.cos(a) * rr, cy + Math.sin(a) * rr, 11 * (1 - p * 0.6), `rgba(205,232,255,${0.85 * (1 - p * 0.5)})`);
  }
  const ring = rp + 95;
  for (let i = 0; i < 6; i++) {           // the hexagonal lattice: six water molecules hold hands
    const a = -Math.PI / 2 + i / 6 * TAU, k = popS(TIMELINE.cues.mol + i * 0.15); if (k <= 0) continue;
    const mx = cx + Math.cos(a) * ring, my = cy + Math.sin(a) * ring, a2 = a + TAU / 6;
    ink([[mx, my], [cx + Math.cos(a2) * ring, cy + Math.sin(a2) * ring]], { w: 4, color: 'rgba(200,230,255,0.5)', amt: 0.4, key: 'bond' + i, frac: ev(TIMELINE.cues.mol + 0.9 + i * 0.1, 0.3) });
    ctx.save(); ctx.translate(mx, my); ctx.scale(k, k);
    cut(ellipsePts(0, 0, 24, 24, 0, 16), '#e2584a', { key: 'O' + i, sb: 5, grain: false });
    [-0.95, 0.95].forEach((d, j) => cut(ellipsePts(Math.cos(a + Math.PI + d) * 26, Math.sin(a + Math.PI + d) * 26, 14, 14, 0, 12), '#ffffff', { key: 'H' + i + j, sb: 4, grain: false }));
    ctx.restore();
  }
  cut(hexPts(cx, cy, rp), PAL.ice, { key: 'hexO', crayon: '#7fa7c4', crAl: 0.35, shc: 'rgba(10,20,45,0.4)' });
  cut(hexPts(cx, cy, rp * 0.72), '#dcebf4', { key: 'hexI', shadow: false, grain: false });
  face(cx, cy + 6, faceS(rp * 0.6), TT < TIMELINE.cues.hex + 0.4 ? 'wow' : 'smile');
  yearTag(L('t1'));
  capBig(L('c1'));
}

// ---- 8–12: falling, it grows six arms
function sFall() {
  sky('#3a5a8a', '#9cc1dc', 'skyL');
  for (let i = 0; i < 5; i++) {          // clouds rush upward: we are falling
    const y = mod(1950 - (TT - 8) * 420 - i * 470, 2350) - 220, x = [160, 900, 300, 820, 540][i];
    cloudCut(x, y, 0.55, 'rgba(255,255,255,0.6)', 'up' + i);
  }
  const R = RNG('bgfl');
  for (let i = 0; i < 26; i++) { const x = R.r(40, 1040), y = mod(R.r(0, 1920) - (TT - 8) * R.r(160, 320), 1920); sparkle(x, y, R.r(5, 10), 'rgba(255,255,255,0.75)'); }
  const u = EZ.io(seg(TT, 8.0, 12.0)), y = lerp(760, 980, u);
  const x = 540 + Math.sin(TT * 1.7) * 40 * (1 - seg(TT, 10.8, 11.8)) * seg(TT, 8.0, 8.6);
  const g = EZ.o3(seg(TT, TIMELINE.cues.arms, 11.3)), br = EZ.o3(seg(TT, TIMELINE.cues.branches, 11.6));
  flake(x, y, 220, { grow: 0.25 + 0.75 * g, br, key: 'hero', face: TT < 10.5 ? 'wow' : 'happy' });
  yearTag(L('t2'));
  capBig(L('c2'));
}

// ---- 12–16: every arm feels the same air, so all six match
function sSame() {
  sky('#1f2a5c', '#34488a', 'skyS', pat.dots('rgba(255,255,255,0.06)', 4, 70));
  const cx = 540, cy = 900, rot = (TT - 12) * 0.15;
  for (let i = 0; i < 6; i++) {          // six identical gusts, one per arm
    const a0 = -Math.PI / 2 + i * TAU / 6 + rot + 0.5, P = [];
    for (let k = 0; k <= 16; k++) { const a = a0 + k * 0.06, rr = 470 - k * 6; P.push([cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]); }
    ink(P, { w: 7, color: 'rgba(200,230,255,0.55)', amt: 0.6, key: 'gust' + i, frac: ev(12.3, 0.6) });
  }
  flake(cx, cy, 300, { rot, key: 'hero', face: TT < 14.4 ? 'smile' : 'happy' });
  const all = ev(14.4, 0.15) * (1 - ev(15.3, 0.4));
  for (let i = 0; i < 6; i++) {          // the arms light up one by one with the same note, then together
    const t0 = TIMELINE.cues.glow + i * 0.25, k = Math.max(ev(t0, 0.1) * (1 - ev(t0 + 0.45, 0.25)), all);
    if (k <= 0.01) continue;
    const a = rot - Math.PI / 2 + i * TAU / 6;
    ink([[cx + Math.cos(a) * 110, cy + Math.sin(a) * 110], [cx + Math.cos(a) * 290, cy + Math.sin(a) * 290]], { w: 30, color: `rgba(246,207,85,${0.75 * k})`, amt: 0.3, key: 'glow' + i });
  }
  yearTag(L('t3'));
  capBig(L('c3'));
}

// ---- 16–20: billions of flakes, each fell its own way: none alike
function sMany() {
  sky('#cfe2ee', '#eef6fb', 'skyM', pat.dots('rgba(76,111,181,0.10)', 4, 64));
  const others = [[230, 640, 95, 11, 0.09], [850, 640, 95, 23, 0.06], [540, 520, 80, 37, 0.12], [230, 1220, 95, 41, 0.07], [850, 1220, 95, 53, 0.1]];
  others.forEach(([x, y, r, seed, wd], i) => {
    const k = popS(TIMELINE.cues.flakes + i * 0.35); if (k <= 0) return;
    const R = RNG('var', seed);
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k);
    flake(0, 0, r, { seed, w: wd, plate: R.r(0.22, 0.5), br: R.r(0.4, 1.2), grow: R.r(0.75, 1), rot: (TT - 16) * R.r(-0.4, 0.4), c: i % 2 ? '#ffffff' : '#e8f3fb', key: 'v' + i });
    ctx.restore();
    if (TT >= 18.2) handText('≠', (x + 540) / 2 - 22, (y + 940) / 2 + 22, 64, PAL.orangeD, { key: 'ne' + i });
  });
  flake(540, 940, 130, { rot: Math.sin((TT - 16) * 1.2) * 0.05, key: 'hero', face: 'smile' });
  yearTag(L('t4'));
  capBig(L('c4'));
}

// ---- 20–24: one septillion fall every year; ours lands on a sleeping cat
function sTown() {
  sky('#141c40', '#2a3970', 'skyT', () => starStars('stT', 30, 820, 0.85));
  cut([[-40, 1260], [-40, 1060], [80, 960], [200, 1060], [200, 1010], [330, 1010], [330, 950], [430, 880], [530, 950], [530, 1260]], '#0f1533', { key: 'rf1' });
  cut([[470, 1260], [470, 1030], [620, 930], [770, 1030], [770, 990], [900, 990], [900, 910], [1000, 860], [1120, 910], [1120, 1260]], '#121a3d', { key: 'rf2' });
  [[110, 1100], [250, 1090], [400, 1000], [560, 1080], [690, 1070], [960, 1000]].forEach(([x, y], i) => cut(rect(x, y, 36, 46, 2), PAL.yellow, { key: 'tw' + i, shadow: false, grain: false }));
  cut([[-40, 1068], [80, 968], [200, 1068], [200, 1084], [80, 990], [-40, 1090]], SNOWC, { key: 'sn1', sb: 4 });
  cut([[470, 1038], [620, 938], [770, 1038], [770, 1056], [620, 962], [470, 1060]], SNOWC, { key: 'sn2', sb: 4 });
  cut(rect(-30, 1240, W + 60, 800, 0), SNOWC, { key: 'ground', tear: 0, sy: -5, pat: pat.dots('rgba(160,190,215,0.25)', 3, 40) });
  const cx = 660, cy = 1330, s = 1.35;
  cat(cx, cy, s, PAL.charcoal, 'catT');
  const R = RNG('snowfall');
  for (let i = 0; i < 60; i++) { const x = mod(R.r(0, W) + Math.sin(TT + i) * 20, W), y = mod(R.r(0, 1920) + (TT - 20) * R.r(80, 200), 1500); dot(x, y, R.r(3, 7), 'rgba(255,255,255,0.85)'); }
  const u = EZ.io(seg(TT, 20.4, TIMELINE.cues.land)), fx = lerp(540, cx - 70 * s, u), fy = lerp(1000, cy - 70 * s - 24, u);
  flake(fx, fy, lerp(90, 42, u), { rot: (1 - u) * 1.2, key: 'hero', face: TT < TIMELINE.cues.land ? 'wow' : 'happy' });
  tag(L('t5'), W / 2 - 40, 600, fitSize(L('t5'), 100, 860), { rot: -0.03, s: popS(TIMELINE.cues.payoff) });
  capBig(L('c5'));
}
