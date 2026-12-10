"""Ki Blast clip editor: scan, auto shots, editing, export. A fake hand tracker stands in for
MediaPipe and plays a scripted performance keyed to the video's own clock:
  0-0.6s no hands; 0.6-1.2s hands cupped at the centre, but the tracker loses them for 0.45s
  (0.75-1.2s, long enough that the live rules would cancel the charge); 1.2s: hands pushed out to
  the right and held there until 3.6s; then gone.
Start the preview server (python serve.py --port 8765 --no-open), then:
  TEST_VIDEO=clip.webm python tests/ki-edit-check.py      (any clip of 3s or more, with sound)"""
import os, sys, math
from playwright.sync_api import sync_playwright
BASE = 'http://127.0.0.1:8765'
VIDEO = os.environ.get('TEST_VIDEO', 'test.webm')
OUT = os.environ.get('SHOTS', 'shots')
HELPER = open(os.path.join(os.path.dirname(__file__), 'synthetic-hands.js')).read()
results = []
def check(name, ok, detail=''):
    results.append(ok); print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail else ''), flush=True)

FAKE_HANDS = HELPER + r'''
window.scriptedHands = function (t) {
  if (t < 0.6 || t >= 3.6) return [];
  if (t >= 0.75 && t < 1.2) return [];   // tracking dropout mid-charge
  if (t < 1.2) return [makeHand({ cx: .47, cy: .6, f: { x: .2, y: -1, z: -.3 }, ext: [0, 0, 0, 0] }),
                       makeHand({ cx: .53, cy: .6, f: { x: -.2, y: -1, z: -.3 }, ext: [0, 0, 0, 0], flip: true })];
  const p = Math.min(1, (t - 1.2) / (4 / 30)), cx = .5 + p * .22;
  return [makeHand({ cx: cx - .03, cy: .58, f: { x: 1, y: -.1, z: -.25 }, ext: [1, 1, 1, 1] }),
          makeHand({ cx: cx + .03, cy: .6, f: { x: 1, y: .1, z: -.25 }, ext: [1, 1, 1, 1], flip: true })];
};
window.Hands = class {
  constructor() { this.cb = null; window.__handsSent = 0; }
  setOptions() {}
  onResults(cb) { this.cb = cb; }
  initialize() { return Promise.resolve(); }
  reset() {}
  send({ image }) {
    window.__handsSent++;
    const hands = window.scriptedHands(image.currentTime);
    this.cb({ multiHandLandmarks: hands.map(h => h.norm), multiHandWorldLandmarks: hands.map(h => h.world) });
    return new Promise(r => setTimeout(r, 0));
  }
};
'''

SNAP_SETUP = '''(() => { ED.shots = []; const a = ED.addAt(1.5); a.chargeStart = 0.5; a.length = 0.8;
    const b = ED.addAt(3.0); b.chargeStart = 2.5; b.length = 0.5; ED.select(null); })()'''

with sync_playwright() as p:
    browser = p.chromium.launch(args=['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'])
    ctx = browser.new_context(viewport={'width': 1280, 'height': 900}, accept_downloads=True)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    page.route('**/hands.js', lambda r: r.fulfill(status=200, content_type='application/javascript', body=FAKE_HANDS))
    page.goto(BASE + '/ki-blast'); page.wait_for_timeout(600)
    ed = 'kiBlastApp.editor'

    check('GPU compositor is running', page.evaluate('!!kiBlastApp.comp'))
    page.set_input_files('#videoFileInput', VIDEO)
    page.wait_for_function(f'{ed}.track && !{ed}.scanning', timeout=120000)
    page.wait_for_timeout(400)
    dur = page.evaluate(f'{ed}.duration')
    nframes = page.evaluate(f'{ed}.track.frames.length')
    check('upload opens the editor and scans every frame', page.is_visible('#editPanel') and abs(nframes - (math.floor(dur * 30) + 1)) <= 1 and page.evaluate('window.__handsSent') >= nframes,
          f'{nframes} frames for {dur:.2f}s')
    shots = page.evaluate(f'{ed}.shots.map(s => ({{move: s.move, cs: s.chargeStart, fa: s.fireAt, angle: s.angle, headOn: s.headOn, follow: s.follow, auto: s.auto}}))')
    s0 = shots[0] if shots else {}
    check('scan finds the wave beam', len(shots) == 1 and s0['move'] == 'wave' and s0['auto'], str(shots))
    check('a tracking dropout mid-charge does not split it in two', len(shots) == 1 and 0.55 <= s0.get('cs', 9) <= 0.7, f"charge starts {s0.get('cs', 0):.2f}s")
    check('it fires right as the hands push out (not late)', bool(s0) and 1.15 <= s0['fa'] <= 1.45, f"fire {s0.get('fa', 0):.2f}s")
    end0 = page.evaluate(f'{ed}.endOf({ed}.shots[0])') if shots else 0
    check('the beam lasts as long as the pose is held', abs(end0 - 3.6) < 0.25, f'ends {end0:.2f}s (pose held to 3.60s)')
    check('it aims where the fingers point (right)', bool(s0) and not s0['headOn'] and (abs(s0['angle']) < 25 or abs(s0['angle'] - 360) < 25), f"{s0.get('angle', 0):.1f} deg")
    a_before = page.evaluate(f"{ed}.anchorAt('wave', 0.9)")
    a_after = page.evaluate(f"{ed}.anchorAt('wave', 1.6)")
    a_push = page.evaluate(f"{ed}.anchorAt('wave', 1.34)")
    check('the shot follows the hands with no lag', s0.get('follow') and abs(a_before['x'] - 0.5) < 0.02 and abs(a_after['x'] - 0.72) < 0.02 and a_push['x'] > 0.68,
          f"x at 0.9s {a_before['x']:.3f}, 1.34s {a_push['x']:.3f}, 1.6s {a_after['x']:.3f}")
    dims = page.evaluate('(() => { const c = document.getElementById("vfxCanvas"), v = kiBlastApp.uploadedVideo; return [c.width, c.height, v.videoWidth, v.videoHeight]; })()')
    check('canvas is the video\'s own shape (preview at screen sharpness)', abs(dims[0] / dims[1] - dims[2] / dims[3]) < 0.01 and dims[0] <= dims[2], str(dims))

    # Preview: the beam is drawn at the fire moment
    page.evaluate(f'(async () => {{ await {ed}.seekTo({s0["fa"]} + 0.35); }})()'); page.wait_for_timeout(600)
    check('scrubbing to the shot shows it firing', page.text_content('#poseStateLabel').strip() == 'HAAAAAA!!', page.text_content('#poseStateLabel'))
    page.locator('#stageContainer').screenshot(path=f'{OUT}/ki-edit-fire.png')
    page.evaluate(f'(async () => {{ await {ed}.seekTo(0.8); }})()'); page.wait_for_timeout(500)
    check('and charging just before', 'GATHERING' in page.text_content('#poseStateLabel'), page.text_content('#poseStateLabel'))

    # Playback: no resets while it plays, even through a stall
    page.evaluate(f'(async () => {{ await {ed}.seekTo(0.3); }})()'); page.wait_for_timeout(400)
    page.evaluate(f'{ed}.prerolls = 0')
    page.click('#edPlay')
    page.wait_for_function(f'{ed}.time() > 1.4', timeout=60000)
    page.evaluate('(() => { const t = performance.now(); while (performance.now() - t < 450) {} })()')  # the page freezes for a moment
    page.wait_for_function(f'{ed}.time() > 2.2', timeout=60000)
    page.click('#edPlay')
    resets = page.evaluate(f'{ed}.prerolls')
    check('playing through (and past a stall) never resets the effects', resets <= 1, f'{resets} rebuilds')
    page.wait_for_timeout(300)

    # Select it on the timeline
    tl = page.locator('#edTimeline').bounding_box()
    L = page.evaluate(f'(() => {{ const L = {ed}.tlLayout(); return [L.pad, L.W, L.laneY, L.laneH]; }})()')
    tx = lambda t: tl['x'] + L[0] + t / dur * (L[1] - 2 * L[0])
    lane_y = tl['y'] + L[2] + L[3] / 2
    page.mouse.click(tx((s0['cs'] + s0['fa']) / 2), lane_y); page.wait_for_timeout(200)
    check('clicking a shot on the timeline selects it', page.evaluate(f'{ed}.sel && {ed}.sel.move') == 'wave' and page.is_visible('#shotInspector'))
    page.locator('#shotAngle').fill('90'); page.wait_for_timeout(100)
    check('aim slider re-aims it (and marks it edited)', abs(page.evaluate(f'{ed}.sel.angle') - 90) < 0.5 and not page.evaluate(f'{ed}.sel.auto'))
    # drag the fire line later on the timeline
    fa0 = page.evaluate(f'{ed}.sel.fireAt')
    page.mouse.move(tx(fa0), lane_y); page.mouse.down(); page.mouse.move(tx(fa0 + 0.3), lane_y, steps=5); page.mouse.up(); page.wait_for_timeout(200)
    fa1 = page.evaluate(f'{ed}.sel.fireAt')
    check('dragging the white line retimes when it fires', abs((fa1 - fa0) - 0.3) < 0.08, f'{fa0:.2f} -> {fa1:.2f}')
    # drag the dot on the video
    page.evaluate(f'(async () => {{ await {ed}.seekTo({fa1} + 0.2); }})()'); page.wait_for_timeout(400)
    g = page.evaluate(f'''(() => {{ const app = kiBlastApp, r = app.canvas.getBoundingClientRect();
        const g = {ed}.handleGeom(p => ({{ x: app.drawRect.x + p.x * app.drawRect.w, y: app.drawRect.y + p.y * app.drawRect.h }}));
        return {{ x: r.left + g.o.x, y: r.top + g.o.y, w: app.drawRect.w, off: {ed}.sel.off.x }}; }})()''')
    page.mouse.move(g['x'], g['y']); page.mouse.down(); page.mouse.move(g['x'] - 80, g['y'], steps=6); page.mouse.up(); page.wait_for_timeout(200)
    off = page.evaluate(f'{ed}.sel.off.x')
    check('dragging the dot on the video moves the shot', abs((off - g['off']) + 80 / g['w']) < 0.01, f'offset {g["off"]:.3f} -> {off:.3f}')
    page.locator('#stageContainer').screenshot(path=f'{OUT}/ki-edit-handles.png')

    # Keyboard: frame step, deselect, change default move, add a shot at the playhead
    page.evaluate('document.activeElement && document.activeElement.blur()')
    t0 = page.evaluate(f'{ed}.time()')
    page.keyboard.press('ArrowRight'); page.wait_for_timeout(300)
    t1 = page.evaluate(f'{ed}.time()')
    check('Right arrow steps one frame', abs((t1 - t0) - 1 / 30) < 0.02, f'{t0:.3f} -> {t1:.3f}')
    page.keyboard.press('Escape'); page.keyboard.press('2'); page.wait_for_timeout(100)
    page.evaluate(f'(async () => {{ await {ed}.seekTo(2.6); }})()'); page.wait_for_timeout(300)
    page.click('#edAdd'); page.wait_for_timeout(200)
    new = page.evaluate(f'{ed}.sel && {{ move: {ed}.sel.move, fa: {ed}.sel.fireAt }}')
    check('+ Add shot adds the picked move at the playhead', new and new['move'] == 'finger' and abs(new['fa'] - 2.6) < 0.05 and page.evaluate(f'{ed}.shots.length') == 2, str(new))
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.press('Delete'); page.wait_for_timeout(100)
    check('Delete removes the selected shot', page.evaluate(f'{ed}.shots.length') == 1)

    # Perform one: hold Space while it plays
    page.keyboard.press('Escape'); page.keyboard.press('3')
    page.evaluate(f'(async () => {{ await {ed}.seekTo(2.0); }})()'); page.wait_for_timeout(200)
    page.click('#edPlay'); page.wait_for_timeout(200)
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.down('Space'); page.wait_for_timeout(500); page.keyboard.up('Space'); page.wait_for_timeout(150)
    page.click('#edPlay')
    live = page.evaluate(f'{ed}.sel && {{ move: {ed}.sel.move, cs: {ed}.sel.chargeStart, fa: {ed}.sel.fireAt }}')
    check('holding the button while it plays performs a shot', live and live['move'] == 'blast' and 0.25 < live['fa'] - live['cs'] < 1.2, str(live))

    # Limits: a shot can cover the whole clip, charge only, or fire the whole time
    page.evaluate(f'{ed}.select({ed}.shots[0])'); page.wait_for_timeout(100)
    page.fill('#shotStart', '0'); page.press('#shotStart', 'Enter')
    page.fill('#shotEnd', f'{dur:.2f}'); page.press('#shotEnd', 'Enter'); page.wait_for_timeout(150)
    s1 = page.evaluate(f'[{ed}.sel.chargeStart, {ed}.endOf({ed}.sel)]')
    check('a shot can run the whole clip (exact times typed in)', s1[0] < 0.01 and abs(s1[1] - dur) < 0.02, str([round(x, 2) for x in s1]))
    page.uncheck('#shotFires'); page.wait_for_timeout(150)
    co = page.evaluate(f'(() => {{ const s = {ed}.sel; return [s.fires, {ed}.stateAt(s, s.fireAt * 0.6).state, {ed}.fireTimes(s).length]; }})()')
    check('untick Fires: a charge that never fires', co == [False, 'CHARGING', 0], str(co))
    page.check('#shotFires'); page.wait_for_timeout(100)
    page.fill('#shotFire', '0'); page.press('#shotFire', 'Enter')
    page.fill('#shotEnd', f'{dur:.2f}'); page.press('#shotEnd', 'Enter'); page.wait_for_timeout(150)
    af = page.evaluate(f'(() => {{ const s = {ed}.sel; return [{ed}.stateAt(s, 0.02).state, {ed}.stateAt(s, {dur} - 0.1).state]; }})()')
    check('or fire from the first frame to the last', af == ['FIRING', 'FIRING'], str(af))
    env_mid = page.evaluate(f'kiBlastApp.beamEnvelope({dur} / 2, {dur}, 0)')
    check('a long beam holds at full strength (no slow fade)', env_mid > 0.9, f'{env_mid:.2f} halfway')
    # barrage
    page.evaluate(f'{ed}.select({ed}.addAt(1.0))'); page.wait_for_timeout(100)
    page.click('[data-shot-move="blast"]'); page.wait_for_timeout(100)
    page.fill('#shotEnd', '2.25'); page.press('#shotEnd', 'Enter'); page.wait_for_timeout(150)
    bz = page.evaluate(f'[{ed}.sel.move, {ed}.throwsOf({ed}.sel), {ed}.fireTimes({ed}.sel).length]')
    check('a Ki Blast stretched out becomes a barrage', bz[0] == 'blast' and bz[1] >= 6 and bz[1] == bz[2], str(bz))
    # snapping: two shots, drag the second's start close to the first's end
    page.evaluate(SNAP_SETUP.replace('ED', ed)); page.wait_for_timeout(200)
    page.locator('#edTimeline').scroll_into_view_if_needed(); page.wait_for_timeout(100)
    tl = page.locator('#edTimeline').bounding_box(); lane_y = tl['y'] + L[2] + L[3] / 2
    bcs = page.evaluate(f'{ed}.shots[1].chargeStart'); aend = page.evaluate(f'{ed}.endOf({ed}.shots[0])')
    page.mouse.move(tx(bcs), lane_y); page.mouse.down(); page.mouse.move(tx(aend + 0.012), lane_y, steps=6); page.mouse.up(); page.wait_for_timeout(150)
    snapped = page.evaluate(f'[{ed}.shots[1].chargeStart, {ed}.endOf({ed}.shots[0])]')
    check('edges snap together (no gap between shots)', abs(snapped[0] - snapped[1]) < 1e-6, str([round(x, 3) for x in snapped]))

    # Real light toggle
    page.uncheck('#cinematicCheck'); page.wait_for_timeout(100)
    off_state = page.evaluate('kiBlastApp.comp.cinematic')
    page.check('#cinematicCheck')
    check('Real light switches off and on', off_state is False and page.evaluate('kiBlastApp.comp.cinematic') is True)

    # Export
    page.click('#soundToggleBtn'); page.wait_for_timeout(100)
    with page.expect_download(timeout=int(dur * 1000) * 40 + 60000) as dl:
        page.click('#edExport')
    d = dl.value; path = f'{OUT}/ki-edit-export-' + d.suggested_filename; d.save_as(path)
    probe = os.popen(f'ffprobe -v error -show_entries format=duration:stream=codec_type,width,height -of compact "{path}"').read()
    got = [l for l in probe.splitlines()]
    vdur = float([l for l in got if l.startswith('format')][0].split('duration=')[1]) if any(l.startswith('format') for l in got) else 0
    nfr = os.popen(f'ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "{path}"').read().strip()
    expect = round(dur * 30)
    check('export renders every frame (no stutter, no gaps)', nfr.isdigit() and abs(int(nfr) - expect) <= 1 and not page.evaluate(f'{ed}.realtime'), f'{nfr} frames of {expect}')
    check('export saves the whole clip with sound', 'codec_type=video' in probe and 'codec_type=audio' in probe and abs(vdur - dur) < 0.2,
          f'{d.suggested_filename} {vdur:.2f}s of {dur:.2f}s')
    check('export is the clip\'s own size (no black bars)', f'width={min(1920, dims[2]) // 2 * 2}|height={round(min(1920, dims[2]) // 2 * 2 * dims[3] / dims[2] / 2) * 2}' in probe, probe.replace('\n', ' ')[:160])
    back = page.evaluate('[kiBlastApp.canvas.width, kiBlastApp.uploadedVideo.videoWidth]')
    check('and the preview goes back to screen size after', back[0] == dims[0], str(back))
    check('after export the editor is ready again', not page.evaluate(f'{ed}.exporting') and page.text_content('#edExport').strip() == 'Export video')
    check('no console errors', not errs, '; '.join(errs[:3]))
    browser.close()

print(f"\n{sum(results)} passed, {len(results) - sum(results)} failed")
sys.exit(0 if all(results) else 1)
