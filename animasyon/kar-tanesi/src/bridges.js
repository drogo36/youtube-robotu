// ERAS, CAMERAS, BRIDGES — read by kit/morph.js. Each bridge: the hero at the end of one era morphs into the hero
// at the start of the next (speck -> hexagon -> small hexagon -> big flake -> one of many -> the falling flake).
const ERA_BG = ['#26315f', '#1f2c5e', '#6f93b8', '#26315f', '#dbeaf3', '#1a2350'];
function pieceCam(era, t) { return null; }
const BRIDGES = [
  { tc: 4.0, d: 0.4, A: () => ({ P: ellipsePts(540, 960, 34, 32, 0, 64), c: '#8a6a4a' }), B: () => ({ P: hexPts(540, 960, 120), c: PAL.ice }) },
  { tc: 8.0, d: 0.4, A: () => ({ P: hexPts(540, 960, 150), c: PAL.ice }), B: () => ({ P: hexPts(540, 760, 66), c: PAL.ice }) },
  { tc: 12.0, d: 0.4, A: () => ({ P: starPts(540, 980, 220, 6), c: SNOWC }), B: () => ({ P: starPts(540, 900, 300, 6), c: SNOWC }) },
  { tc: 16.0, d: 0.4, A: () => ({ P: starPts(540, 900, 300, 6, -Math.PI / 2 + 0.6), c: SNOWC }), B: () => ({ P: starPts(540, 940, 130, 6), c: SNOWC }) },
  { tc: 20.0, d: 0.4, A: () => ({ P: starPts(540, 940, 130, 6), c: SNOWC }), B: () => ({ P: starPts(540, 1000, 90, 6), c: SNOWC }) },
];
