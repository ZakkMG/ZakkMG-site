// Builds a fake MediaPipe hand: 21 normalized landmarks + 21 world landmarks (metres).
// f = finger direction, ext = [index, middle, ring, pinky] straight (1) or curled (0).
window.makeHand = function ({ cx, cy, f, ext = [1, 1, 1, 1], K = 2.2, aspect = 16 / 9, jitter = 0, flip = false }) {
  const n3 = (v) => { const l = Math.hypot(v.x, v.y, v.z) || 1; return { x: v.x / l, y: v.y / l, z: v.z / l }; };
  const cr = (a, b) => ({ x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x });
  const ad = (...vs) => vs.reduce((a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z }), { x: 0, y: 0, z: 0 });
  const sc = (v, k) => ({ x: v.x * k, y: v.y * k, z: v.z * k });
  f = n3(f);
  let s = cr(f, { x: 0, y: 0, z: 1 });
  if (Math.hypot(s.x, s.y, s.z) < 0.3) s = cr(f, { x: 0, y: 1, z: 0 });
  s = n3(s);
  if (flip) s = sc(s, -1);
  const n = n3(cr(f, s));
  const W = new Array(21);
  W[0] = { x: 0, y: 0, z: 0 };
  for (let i = 1; i <= 4; i++) W[i] = ad(sc(s, 0.03 + 0.015 * i), sc(f, 0.02 * i));
  const mcps = [ad(sc(f, 0.085), sc(s, 0.03)), ad(sc(f, 0.09), sc(s, 0.01)), ad(sc(f, 0.085), sc(s, -0.01)), ad(sc(f, 0.075), sc(s, -0.03))];
  mcps.forEach((m, j) => {
    const b = 5 + j * 4;
    W[b] = m;
    if (ext[j]) {
      W[b + 1] = ad(m, sc(f, 0.04)); W[b + 2] = ad(m, sc(f, 0.065)); W[b + 3] = ad(m, sc(f, 0.087));
    } else {
      W[b + 1] = ad(m, sc(f, 0.03), sc(n, 0.01)); W[b + 2] = ad(m, sc(f, 0.015), sc(n, 0.03)); W[b + 3] = ad(m, sc(f, -0.005), sc(n, 0.025));
    }
  });
  const j = () => (Math.random() - 0.5) * 2 * jitter;
  const world = W.map((p) => ({ x: p.x + j() * 0.6, y: p.y + j() * 0.6, z: p.z + j() * 0.6 }));
  // place so the palm centre sits at (cx, cy)
  const pc = ad(W[0], W[5], W[9], W[17]);
  const ox = cx - (pc.x / 4) * K / aspect, oy = cy - (pc.y / 4) * K;
  const norm = W.map((p) => ({ x: ox + p.x * K / aspect + j(), y: oy + p.y * K + j(), z: p.z * K / aspect }));
  return { norm, world };
};
// Runs frames through HandReader + GestureEngine like the app does; returns a log.
window.runFrames = function (eng, reader, frames, { mirrored = false, aspect = 16 / 9, fps = 30 } = {}) {
  const dt = 1 / fps;
  window.__t = window.__t || 100;
  const log = [];
  for (const hands of frames) {
    window.__t += dt;
    const data = hands && hands.length ? reader.read(hands.map((h) => h.norm), hands.map((h) => h.world), mirrored, aspect, window.__t) : null;
    const st = eng.update(data, dt * 60, dt);
    log.push({ state: st.state, charge: st.chargeLevel, fired: st.justFired, aim: { ...eng.aim }, headOn: eng.headOn, dir: eng.screenDir(), origin: { ...eng.origin } });
  }
  return log;
};
