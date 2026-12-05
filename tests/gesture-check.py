"""Simulated-hand checks for Ki Blast VFX's aiming and moves (no camera needed).
Start the preview server (python serve.py --port 8765 --no-open), then: python tests/gesture-check.py"""
import json, math, sys
from playwright.sync_api import sync_playwright
BASE = 'http://127.0.0.1:8765'
import os
HELPER = open(os.path.join(os.path.dirname(__file__), 'synthetic-hands.js')).read()
results = []
def check(name, ok, detail=''):
    results.append(ok); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail else ''), flush=True)

SCENARIOS = r'''
(() => {
  const out = {};
  const J = 0.003; // landmark jitter, about what a webcam gives
  const fresh = (move) => { const e = new GestureEngine(); e.setMove(move); return [e, new HandReader()]; };
  const rep = (n, fn) => Array.from({ length: n }, (_, i) => fn(i));
  const ang = (d) => d ? Math.atan2(d.y, d.x) * 180 / Math.PI : null;

  // Finger beam: point right, hold still -> fires to the right
  let [e, r] = fresh('finger');
  let log = runFrames(e, r, rep(30, () => [makeHand({ cx: .4, cy: .5, f: { x: 1, y: 0, z: -.15 }, ext: [1, 0, 0, 0], jitter: J })]));
  let fi = log.findIndex(l => l.fired);
  out.fingerRight = { firedAt: fi, angle: ang(log[fi] && log[fi].dir), headOn: log[fi] && log[fi].headOn };

  // Finger beam: point up-left diagonal
  [e, r] = fresh('finger');
  log = runFrames(e, r, rep(30, () => [makeHand({ cx: .6, cy: .6, f: { x: -1, y: -1, z: 0 }, ext: [1, 0, 0, 0], jitter: J })]));
  fi = log.findIndex(l => l.fired);
  out.fingerDiag = { firedAt: fi, angle: ang(log[fi] && log[fi].dir) };

  // Finger beam: point at the camera -> head-on
  [e, r] = fresh('finger');
  log = runFrames(e, r, rep(30, () => [makeHand({ cx: .5, cy: .5, f: { x: .1, y: .05, z: -1 }, ext: [1, 0, 0, 0], jitter: J })]));
  fi = log.findIndex(l => l.fired);
  out.fingerCamera = { firedAt: fi, headOn: log[fi] && log[fi].headOn };

  // Webcam is mirrored: pointing to the camera image's right shows up as left on screen
  [e, r] = fresh('finger');
  log = runFrames(e, r, rep(30, () => [makeHand({ cx: .4, cy: .5, f: { x: 1, y: 0, z: 0 }, ext: [1, 0, 0, 0], jitter: J })]), { mirrored: true });
  fi = log.findIndex(l => l.fired);
  out.fingerMirrored = { firedAt: fi, angle: ang(log[fi] && log[fi].dir) };

  // Finger beam steers with the finger while firing (right, then turn to point down)
  [e, r] = fresh('finger');
  log = runFrames(e, r, rep(20, () => [makeHand({ cx: .4, cy: .5, f: { x: 1, y: 0, z: 0 }, ext: [1, 0, 0, 0], jitter: J })])
      .concat(rep(10, () => [makeHand({ cx: .4, cy: .5, f: { x: 0, y: 1, z: 0 }, ext: [1, 0, 0, 0], jitter: J })])));
  const firing = log.filter(l => l.state === 'FIRING');
  out.fingerSteer = { first: ang(firing[0] && firing[0].dir), last: ang(firing[firing.length - 1] && firing[firing.length - 1].dir) };

  // Open hand does NOT trigger the finger beam
  [e, r] = fresh('finger');
  log = runFrames(e, r, rep(40, () => [makeHand({ cx: .4, cy: .5, f: { x: 1, y: 0, z: 0 }, ext: [1, 1, 1, 1], jitter: J })]));
  out.fingerOpenHandIgnored = { fired: log.some(l => l.fired), maxCharge: Math.max(...log.map(l => l.charge)) };

  // Wave: cup hands, then push out with fingers pointing right -> beam right, steady while firing
  [e, r] = fresh('wave');
  const cup = (i) => [makeHand({ cx: .47, cy: .6, f: { x: .2, y: -1, z: -.3 }, ext: [0, 0, 0, 0], jitter: J }),
                      makeHand({ cx: .53, cy: .6, f: { x: -.2, y: -1, z: -.3 }, ext: [0, 0, 0, 0], jitter: J, flip: true })];
  const push = (i) => { const p = Math.min(1, i / 4); const cx = .5 + p * .22;
    return [makeHand({ cx: cx - .03, cy: .58, f: { x: 1, y: -.1, z: -.25 }, ext: [1, 1, 1, 1], jitter: J }),
            makeHand({ cx: cx + .03, cy: .6, f: { x: 1, y: .1, z: -.25 }, ext: [1, 1, 1, 1], jitter: J, flip: true })]; };
  log = runFrames(e, r, rep(18, cup).concat(rep(60, push)));
  fi = log.findIndex(l => l.fired);
  const beam = log.slice(fi).filter(l => l.state === 'FIRING').map(l => ang(l.dir)).filter(a => a !== null);
  const settled = beam.slice(6);
  out.waveRight = { chargedBeforeFire: fi > 0 && log[fi - 1].charge > .2, firedAt: fi, firstAngle: beam[0],
    minAngle: Math.min(...settled), maxAngle: Math.max(...settled), headOnFrames: log.slice(fi).filter(l => l.state === 'FIRING' && l.headOn).length };

  // Wave, classic pose: palms at the camera, one hand's fingers up and the other's down -> head-on
  [e, r] = fresh('wave');
  const classic = (i) => { const g = Math.min(1, i / 4);
    return [makeHand({ cx: .49, cy: .55, f: { x: 0, y: -1, z: 0 }, ext: [1, 1, 1, 1], jitter: J, K: 2.2 + g * 1.0 }),
            makeHand({ cx: .51, cy: .62, f: { x: 0, y: 1, z: 0 }, ext: [1, 1, 1, 1], jitter: J, K: 2.2 + g * 1.0 })]; };
  log = runFrames(e, r, rep(18, cup).concat(rep(20, classic)));
  fi = log.findIndex(l => l.fired);
  out.waveClassic = { firedAt: fi, headOn: fi >= 0 && log[fi].headOn };

  // Ki blast: open palm, then push it left -> thrown left
  [e, r] = fresh('blast');
  log = runFrames(e, r, rep(10, () => [makeHand({ cx: .6, cy: .5, f: { x: 0, y: -1, z: 0 }, ext: [1, 1, 1, 1], jitter: J })])
      .concat(rep(8, (i) => [makeHand({ cx: .6 - (i + 1) * .045, cy: .5, f: { x: 0, y: -1, z: 0 }, ext: [1, 1, 1, 1], jitter: J })])));
  fi = log.findIndex(l => l.fired);
  out.blastLeft = { firedAt: fi, angle: ang(log[fi] && log[fi].dir), headOn: log[fi] && log[fi].headOn };

  // Ki blast: push the palm at the camera (it grows fast) -> head-on
  [e, r] = fresh('blast');
  log = runFrames(e, r, rep(10, () => [makeHand({ cx: .5, cy: .5, f: { x: 0, y: -1, z: 0 }, ext: [1, 1, 1, 1], jitter: J })])
      .concat(rep(8, (i) => [makeHand({ cx: .5, cy: .5, f: { x: 0, y: -1, z: 0 }, ext: [1, 1, 1, 1], jitter: J, K: 2.2 * (1 + (i + 1) * .12) })])));
  fi = log.findIndex(l => l.fired);
  out.blastCamera = { firedAt: fi, headOn: fi >= 0 && log[fi].headOn };

  // Ki blast: a still open palm never throws by itself
  [e, r] = fresh('blast');
  log = runFrames(e, r, rep(60, () => [makeHand({ cx: .5, cy: .5, f: { x: 0, y: -1, z: 0 }, ext: [1, 1, 1, 1], jitter: J })]));
  out.blastStill = { fired: log.some(l => l.fired) };
  return out;
})()
'''

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(BASE + '/ki-blast'); page.wait_for_timeout(500)
    page.add_script_tag(content=HELPER)
    o = page.evaluate(SCENARIOS)
    print(json.dumps(o, indent=1))
    near = lambda a, target, tol=15: a is not None and abs(((a - target + 180) % 360) - 180) <= tol
    f = o['fingerRight'];   check('finger beam: pointing right fires right', f['firedAt'] >= 0 and near(f['angle'], 0) and not f['headOn'], str(f))
    f = o['fingerDiag'];    check('finger beam: pointing up-left fires up-left', f['firedAt'] >= 0 and near(f['angle'], -135), str(f))
    f = o['fingerCamera'];  check('finger beam: pointing at the camera fires head-on', f['firedAt'] >= 0 and f['headOn'], str(f))
    f = o['fingerMirrored'];check('finger beam: mirrored webcam flips correctly', f['firedAt'] >= 0 and near(f['angle'], 180), str(f))
    f = o['fingerSteer'];   check('finger beam: steers with the finger', near(f['first'], 0, 20) and near(f['last'], 90, 25), str(f))
    f = o['fingerOpenHandIgnored']; check('finger beam: an open hand does not trigger it', not f['fired'] and f['maxCharge'] == 0, str(f))
    f = o['waveRight'];     check('wave: cup then push out, fingers right -> fires right', f['chargedBeforeFire'] and near(f['firstAngle'], 0, 25), str(f))
    check('wave: beam holds steady with jittery hands (within ±8°)', f['maxAngle'] - f['minAngle'] <= 16 and near(f['minAngle'], 0, 12) and near(f['maxAngle'], 0, 12) and f['headOnFrames'] == 0, str(f))
    f = o['waveClassic'];   check('wave: classic palms-to-camera pose fires head-on', f['firedAt'] >= 0 and f['headOn'], str(f))
    f = o['blastLeft'];     check('ki blast: push palm left -> thrown left', f['firedAt'] >= 0 and near(f['angle'], 180, 20) and not f['headOn'], str(f))
    f = o['blastCamera'];   check('ki blast: push palm at the camera -> head-on', f['firedAt'] >= 0 and f['headOn'], str(f))
    check('ki blast: a still palm never throws', not o['blastStill']['fired'])
    check('no page errors', not errs, '; '.join(errs[:3]))
    b.close()
print(f"\n{sum(results)} passed, {len(results) - sum(results)} failed")
sys.exit(0 if all(results) else 1)
