"""Browser checks for Aether-Tube VFX. Start the preview server first:
   python serve.py --port 8765 --no-open
then: TEST_IMAGE=some-photo.png python tests/aether-check.py   (needs ffmpeg for the audio check)
"""
import os, sys, subprocess
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:8765'
OUT = os.environ.get('SHOTS', 'shots')
IMAGE = os.environ.get('TEST_IMAGE', 'test.png')
os.makedirs(OUT, exist_ok=True)
results = []

def check(name, ok, detail=''):
    results.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail else ''), flush=True)

MEAN_JS = '''() => {
  const c = document.querySelector('#viewportContainer canvas');
  const t = document.createElement('canvas'); t.width = 160; t.height = 90;
  const x = t.getContext('2d'); x.drawImage(c, 0, 0, 160, 90);
  const d = x.getImageData(0, 0, 160, 90).data; let s = 0;
  for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2];
  return s / (160 * 90 * 3 * 255);
}'''
BRIGHT_JS = '''() => {
  const c = document.querySelector('#viewportContainer canvas');
  const t = document.createElement('canvas'); t.width = 160; t.height = 90;
  const x = t.getContext('2d'); x.drawImage(c, 0, 0, 160, 90);
  const d = x.getImageData(0, 0, 160, 90).data; let n = 0;
  for (let i = 0; i < d.length; i += 4) if (d[i] + d[i + 1] + d[i + 2] > 120) n++;
  return n / (160 * 90);
}'''

with sync_playwright() as p:
    browser = p.chromium.launch(args=['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--use-fake-ui-for-media-stream',
                                      '--use-fake-device-for-media-stream', '--autoplay-policy=no-user-gesture-required'])
    ctx = browser.new_context(viewport={'width': 1440, 'height': 900}, accept_downloads=True)
    page = ctx.new_page()
    errs, external = [], []
    page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    page.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    page.on('request', lambda r: external.append(r.url) if not r.url.startswith(BASE) and not r.url.startswith(('data:', 'blob:')) else None)
    page.goto(BASE + '/aether-tube'); page.wait_for_timeout(2500)
    check('starts with no errors (the original crashed here)', not errs, '; '.join(errs[:3]))
    check('nothing loaded from other sites', not external, ', '.join(external[:3]))
    tc1 = page.text_content('#hudTimecode'); page.wait_for_timeout(600); tc2 = page.text_content('#hudTimecode')
    check('the scene is animating', tc1 != tc2, f'{tc1} -> {tc2}')
    lit = page.evaluate(BRIGHT_JS)
    check('the head and tube are actually drawn (not a dark empty panel)', lit > 0.03, f'{lit:.1%} of the view is lit')
    page.screenshot(path=f'{OUT}/aether-zordon.png')

    # Presets
    for key, label in [('oz', 'WIZARD OF OZ'), ('oracle', 'CYBER ORACLE'), ('cryo', 'AMBER CRYO'), ('lavalamp', 'LAVA LAMP')]:
        page.click(f'[data-preset="{key}"]'); page.wait_for_timeout(700)
        ok = page.text_content('#hudPresetLabel').strip() == f'PRESET: {label}'
        if key == 'lavalamp':
            ok = ok and page.evaluate('lavaMesh.visible')
        check(f'preset {label} applies', ok)
        page.screenshot(path=f'{OUT}/aether-{key}.png')
    page.click('[data-preset="zordon"]'); page.wait_for_timeout(300)
    check('presets turn the lava lamp back off', not page.evaluate('lavaMesh.visible'))

    # Cinematic finish is on
    check('cinematic glow (bloom) pipeline is running', page.evaluate('post.ok'))

    # Colour sliders
    page.click('[data-tab="holo"]'); page.wait_for_timeout(100)
    page.locator('#primaryHue').fill('300'); page.wait_for_timeout(200)
    hsl = page.evaluate('(() => { const o = {}; state.primaryColor.getHSL(o); return [Math.round(o.h * 360), o.s]; })()')
    picker = page.input_value('#primaryColor')
    check('Glow color slider changes the color (and the picker follows)', abs(hsl[0] - 300) <= 2 and hsl[1] > 0.3 and picker.lower() == '#' + page.evaluate("state.primaryColor.getHexString()"), f'hue {hsl[0]} picker {picker}')
    page.locator('#holoOpacity').scroll_into_view_if_needed()
    page.locator('aside').screenshot(path=f'{OUT}/aether-hue-panel.png')
    page.click('[data-preset="zordon"]'); page.wait_for_timeout(200)
    check('presets move the color sliders too', abs(int(page.input_value('#primaryHue')) - 187) <= 3, page.input_value('#primaryHue'))
    page.locator('#bloomAmt').fill('0'); page.locator('#grainAmt').fill('0'); page.locator('#fringeAmt').fill('0'); page.wait_for_timeout(300)
    plain = page.evaluate(MEAN_JS)
    page.locator('#bloomAmt').fill('100'); page.wait_for_timeout(600)
    glow = page.evaluate(MEAN_JS)
    check('Glow Bloom slider makes light spread', glow > plain * 1.04, f'mean brightness {plain:.3f} -> {glow:.3f}')
    page.click('[data-preset="zordon"]')

    # The face as a lava bubble
    page.click('[data-preset="lavalamp"]')
    page.wait_for_function('bubbleMix > 0.97', timeout=60000)
    y1 = page.evaluate('headGroup.position.y'); page.evaluate('bubblePhase += 1.2'); page.wait_for_timeout(300); y2 = page.evaluate('headGroup.position.y')
    check('lava lamp: the face becomes a wax bubble that rises and sinks',
          page.evaluate('bubbleMix') > 0.95 and page.evaluate('waxModeOn') and page.evaluate('lavaShaderMat.uniforms.uHeadOn.value') > 0.95 and abs(y2 - y1) > 0.3,
          f'y {y1:.2f} -> {y2:.2f}')
    page.screenshot(path=f'{OUT}/aether-face-bubble.png')
    page.click('[data-tab="lava"]'); page.uncheck('#toggleFaceBubble')
    try:
        page.wait_for_function('bubbleMix < 0.03', timeout=60000)
    except Exception:
        pass
    check('the face-bubble switch puts the face back in the middle', page.evaluate('bubbleMix') < 0.05 and not page.evaluate('waxModeOn'))
    page.check('#toggleFaceBubble')
    page.locator('#lavaWaxHue').fill('120'); page.wait_for_timeout(200)
    wax = page.evaluate('(() => { const o = {}; state.lavaWaxColor.getHSL(o); return Math.round(o.h * 360); })()')
    check('Wax color slider recolors the lava (and the face bubble)', abs(wax - 120) <= 2 and page.evaluate("holoShaderMat.uniforms.uWaxColor.value.getHexString() === state.lavaWaxColor.getHexString()"), str(wax))
    page.click('[data-tab="source"]'); page.click('[data-preset="zordon"]'); page.wait_for_timeout(300)

    # Sets: each preset picks its own, and the Set tab can override
    SETS = "({stage: state.stage, tube: tubeGlassMesh.visible, lamp: lampGroup.visible, throne: throneGroup.visible, lava: lavaMesh.visible, shape: lavaShaderMat.uniforms.uShape.value, hud: document.getElementById('hudSetName').textContent})"
    st = page.evaluate(SETS)
    check('Zordon uses the containment tube', st['stage'] == 'tube' and st['tube'] and not st['lamp'] and not st['throne'] and 'CONTAINMENT' in st['hud'], str(st))
    page.click('[data-preset="lavalamp"]'); page.wait_for_timeout(300); st = page.evaluate(SETS)
    check('Lava Lamp preset shows a real lava lamp (bottle-shaped wax, no tube)', st['stage'] == 'lamp' and st['lamp'] and not st['tube'] and st['lava'] and st['shape'] == 1 and 'LAVA LAMP' in st['hud'], str(st))
    page.click('[data-preset="oz"]'); page.wait_for_timeout(300); st = page.evaluate(SETS)
    check('Wizard of Oz preset uses the throne room (no tube, no lava)', st['stage'] == 'throne' and st['throne'] and not st['tube'] and not st['lamp'] and not st['lava'] and 'THRONE' in st['hud'], str(st))
    page.evaluate('state.smoothAudio = 0'); page.wait_for_timeout(400); calm = page.evaluate('flameLights[0].intensity')
    page.evaluate('state.smoothAudio = 1; state.audioLevel = 1'); page.wait_for_timeout(150); loud = page.evaluate('flameLights[0].intensity')
    check('throne room fire flares when the head speaks', loud > calm * 1.3, f'{calm:.2f} -> {loud:.2f}')
    page.click('[data-tab="tube"]'); page.click('[data-stage="lamp"]'); page.wait_for_timeout(300); st = page.evaluate(SETS)
    check('Set picker switches sets by hand', st['stage'] == 'lamp' and st['lamp'] and page.get_attribute('[data-stage="lamp"]', 'aria-pressed') == 'true', str(st))
    page.click('[data-stage="tube"]'); page.wait_for_timeout(300)
    page.click('[data-tab="source"]'); page.click('[data-preset="zordon"]'); page.wait_for_timeout(300)

    # Tabs
    page.click('[data-tab="lava"]'); page.wait_for_timeout(100)
    check('inspector tabs switch', page.is_visible('#tab-lava') and not page.is_visible('#tab-source'))
    page.click('[data-tab="source"]')

    # Hold to speak: button and Space bar
    btn = page.locator('#surgeBtn').bounding_box()
    page.mouse.move(btn['x'] + btn['width'] / 2, btn['y'] + btn['height'] / 2); page.mouse.down(); page.wait_for_timeout(500)
    surging = page.evaluate('[state.isSurging, state.smoothAudio]')
    page.screenshot(path=f'{OUT}/aether-speaking.png')
    page.mouse.up(); page.wait_for_timeout(600)
    check('holding Broadcast makes the head speak; letting go stops it', surging[0] and surging[1] > 0.4 and not page.evaluate('state.isSurging'), str(surging))
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.down('Space'); page.wait_for_timeout(250)
    key_surge = page.evaluate('state.isSurging')
    page.keyboard.up('Space'); page.wait_for_timeout(100)
    check('Space bar holds Broadcast too', key_surge and not page.evaluate('state.isSurging'))
    page.focus('[data-preset="oz"]'); page.keyboard.down('Space'); page.wait_for_timeout(200)
    other = page.evaluate('state.isSurging')
    page.keyboard.up('Space'); page.wait_for_timeout(200)
    check('Space on another button presses that button instead', not other and page.text_content('#hudPresetLabel').strip() == 'PRESET: WIZARD OF OZ')
    page.click('[data-preset="zordon"]')

    # Orbit
    vp = page.locator('#viewportContainer canvas').bounding_box()
    th0 = page.evaluate('state.targetTheta')
    page.mouse.move(vp['x'] + vp['width'] / 2, vp['y'] + vp['height'] / 2); page.mouse.down()
    page.mouse.move(vp['x'] + vp['width'] / 2 + 200, vp['y'] + vp['height'] / 2, steps=5); page.mouse.up()
    check('dragging orbits the camera', abs(page.evaluate('state.targetTheta') - th0) > 1)
    page.click('#resetCamBtn')

    # HUD toggle and snapshot
    page.click('#toggleHudBtn')
    check('HUD toggles off', page.evaluate("document.getElementById('hudOverlay').style.opacity") == '0' and page.text_content('#toggleHudBtn') == 'HUD: OFF')
    page.click('#toggleHudBtn')
    with page.expect_download() as dl:
        page.click('#snapshotBtn')
    d = dl.value; path = f'{OUT}/aether-' + d.suggested_filename; d.save_as(path)
    check('Snapshot saves a PNG', path.endswith('.png') and os.path.getsize(path) > 20000, f'{os.path.getsize(path)} bytes')

    # Photo upload (wide photo keeps its shape)
    page.click('[data-source="upload"]') if False else None
    page.set_input_files('#fileInput', IMAGE); page.wait_for_timeout(1200)
    sx = page.evaluate('mediaHeadMesh.scale.x')
    check('a photo becomes the hologram, at its real shape', page.evaluate('mediaHeadMesh.visible') and page.text_content('#hudSourceTag') == 'IMG_PROJ' and sx > 1.3, f'scale.x {sx:.2f}')
    page.screenshot(path=f'{OUT}/aether-photo.png')

    # Webcam (fake camera)
    page.click('[data-source="webcam"]'); page.wait_for_timeout(2000)
    check('webcam becomes the hologram', page.text_content('#hudSourceTag') == 'LIVE_CAM')
    page.click('[data-source="procedural"]'); page.wait_for_timeout(300)

    # Mic + recording with sound
    page.click('#micBtn'); page.wait_for_timeout(800)
    check('mic turns on', page.text_content('#micLabel') == 'Mic: Live')
    with page.expect_download(timeout=30000) as dl:
        page.click('#recordBtn'); page.wait_for_timeout(300)
        page.mouse.move(btn['x'] + btn['width'] / 2, btn['y'] + btn['height'] / 2); page.mouse.down(); page.wait_for_timeout(1500); page.mouse.up()
        page.wait_for_timeout(500)
        page.click('#recordBtn')
    d = dl.value; path = f'{OUT}/aether-' + d.suggested_filename; d.save_as(path)
    streams = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.split()
    vol = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True).stderr
    mean = next((float(l.split(':')[1].split()[0]) for l in vol.splitlines() if 'mean_volume' in l), None)
    check('recording saves a video with sound (broadcast drone + mic)', 'video' in streams and 'audio' in streams and mean is not None and mean > -45,
          f'{d.suggested_filename} {streams} mean {mean} dB')
    check('no console errors through all of it', not errs, '; '.join(errs[:3]))
    ctx.close()

    # Phone
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page(); page.goto(BASE + '/aether-tube'); page.wait_for_timeout(2000)
    check('phone: no sideways scroll', not page.evaluate('document.documentElement.scrollWidth > window.innerWidth'))
    page.screenshot(path=f'{OUT}/aether-phone.png')
    ctx.close()
    browser.close()

print(f"\n{sum(results)} passed, {len(results) - sum(results)} failed")
sys.exit(0 if all(results) else 1)
