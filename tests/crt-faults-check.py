"""Pixel-level checks for CRT Glitch Studio's test card and old-TV faults.
Start the preview server first (python serve.py --port 8765 --no-open), then:
   python tests/crt-faults-check.py
"""
import os, sys, json
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:8765'
OUT = os.environ.get('SHOTS', 'shots')
VIDEO = os.environ.get('TEST_VIDEO', 'test.webm')
os.makedirs(OUT, exist_ok=True)
results = []

def check(name, ok, detail=''):
    results.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail else ''), flush=True)

# Reads the WebGL canvas into a small grid of average colours (rows x cols)
GRID_JS = '''([rows, cols]) => {
  const c = document.getElementById('crtCanvas');
  const t = document.createElement('canvas'); t.width = 160; t.height = 90;
  const x = t.getContext('2d'); x.drawImage(c, 0, 0, 160, 90);
  const d = x.getImageData(0, 0, 160, 90).data;
  const out = [];
  for (let r = 0; r < rows; r++) for (let q = 0; q < cols; q++) {
    let R = 0, G = 0, B = 0, n = 0;
    for (let y = Math.floor(r * 90 / rows); y < Math.floor((r + 1) * 90 / rows); y++)
      for (let xx = Math.floor(q * 160 / cols); xx < Math.floor((q + 1) * 160 / cols); xx++) {
        const i = (y * 160 + xx) * 4; R += d[i]; G += d[i + 1]; B += d[i + 2]; n++;
      }
    out.push([R / n, G / n, B / n]);
  }
  return out;
}'''
FULL_JS = '''() => {
  const c = document.getElementById('crtCanvas');
  const t = document.createElement('canvas'); t.width = 320; t.height = 180;
  const x = t.getContext('2d'); x.drawImage(c, 0, 0, 320, 180);
  return Array.from(x.getImageData(0, 0, 320, 180).data);
}'''
CLEAN = '''() => {
  const s = window.__crt.state;
  Object.assign(s, { curvature: 0, scanlineIntensity: 0, phosphorMask: 0, bloom: 0, vignette: 0, rgbShift: 0, glitchFreq: 0,
    tearIntensity: 0, staticNoise: 0, vsyncSpeed: 0, vsyncOpacity: 0, flicker: 0,
    dotCrawl: 0, rainbow: 0, chromaSmear: 0, breathing: 0, magnet: 0, solder: 0, scramble: 0, isPlaying: false });
  Object.assign(window.__crt.tv, { solderBroken: false, solderLevel: 0, jolt: 0, degauss: 0 });
}'''

def diff(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)

def region_diff(full_a, full_b, x0, x1, y0, y1):
    tot, n = 0, 0
    for y in range(int(y0 * 180), int(y1 * 180)):
        for x in range(int(x0 * 320), int(x1 * 320)):
            i = (y * 320 + x) * 4
            tot += abs(full_a[i] - full_b[i]) + abs(full_a[i + 1] - full_b[i + 1]) + abs(full_a[i + 2] - full_b[i + 2])
            n += 3
    return tot / max(1, n)

def saturation(full, y0, y1):
    tot, n = 0, 0
    for y in range(int(y0 * 180), int(y1 * 180)):
        for x in range(320):
            i = (y * 320 + x) * 4
            r, g, b = full[i], full[i + 1], full[i + 2]
            tot += max(r, g, b) - min(r, g, b); n += 1
    return tot / n

with sync_playwright() as p:
    browser = p.chromium.launch(args=['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'])
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000}, accept_downloads=True)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    page.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    page.goto(BASE + '/crt-glitch-studio'); page.wait_for_timeout(1500)
    check('shader compiles, no errors on load', not errs, '; '.join(errs[:3]))
    check('header says ZMG TEST CARD', page.text_content('#sourceLabel').strip() == 'ZMG TEST CARD')

    page.evaluate(CLEAN); page.wait_for_timeout(300)
    page.locator('#crtCanvas').screenshot(path=f'{OUT}/crt-testcard-clean.png')
    base = page.evaluate(FULL_JS)
    # The first bar after the white one is electric violet #8f00ff
    grid = page.evaluate(GRID_JS, [4, 7])
    violet = grid[7 + 1]  # row 1, bar 2
    check('second bar is electric violet', abs(violet[0] - 143) < 30 and violet[1] < 40 and violet[2] > 215, str([round(v) for v in violet]))

    def with_effect(js, wait=350):
        page.evaluate(CLEAN)
        page.evaluate(js)
        page.wait_for_timeout(wait)
        return page.evaluate(FULL_JS)

    # Dot crawl: changes appear along the colour edges between bars
    # the dots are finer than our shrunken copy, so look at a few moments and take the strongest
    edges, flat = 0, 0
    for k in range(5):
        f = with_effect(f'() => {{ window.__crt.state.dotCrawl = 1; window.__crt.state.isPlaying = true; }}', 120 + k * 70)
        edges = max(edges, sum(region_diff(base, f, (i / 7) - 0.01, (i / 7) + 0.01, 0.05, 0.25) for i in range(1, 7)) / 6)
        flat = max(flat, region_diff(base, f, 0.03, 0.11, 0.05, 0.25))
    check('dot crawl: dots along color edges, not in flat color', edges > 6 and edges > flat * 3, f'edges {edges:.1f} flat {flat:.1f}')

    # Rainbowing: the fine black-and-white stripes pick up colour
    f = with_effect('() => { window.__crt.state.rainbow = 1; }')
    s0, s1 = saturation(base, 0.645, 0.71), saturation(f, 0.645, 0.71)
    check('rainbowing: fine stripes turn colorful', s1 > s0 + 15, f'saturation {s0:.1f} -> {s1:.1f}')

    # Chroma smear: colour moves right; brightness stays put
    f = with_effect('() => { window.__crt.state.chromaSmear = 1; }')
    d_smear = region_diff(base, f, 0.0, 1.0, 0.05, 0.5)
    check('chroma smear: changes the picture', d_smear > 3, f'{d_smear:.1f}')

    # Breathing: the bright card swells the raster
    f = with_effect('() => { window.__crt.state.breathing = 1; }', 900)
    apl = page.evaluate('window.__crt.tv.apl')
    d_breath = region_diff(base, f, 0.0, 1.0, 0.0, 1.0)
    check('breathing: brightness is measured and the picture changes size', apl > 0.15 and d_breath > 3, f'apl {apl:.2f} diff {d_breath:.1f}')

    # Magnet: stain near the magnet, nothing far away
    f = with_effect('() => { const t = window.__crt.tv; t.magnetX = 0.3; t.magnetY = 0.3; window.__crt.state.magnet = 1; }')
    near = region_diff(base, f, 0.25, 0.35, 0.25, 0.35)
    far = region_diff(base, f, 0.8, 0.95, 0.8, 0.95)
    check('magnet: stains the picture near it only', near > 20 and far < 3, f'near {near:.1f} far {far:.1f}')

    # Cold solder: greening and purpling
    def avg_rgb(full):
        n = len(full) // 4
        return [sum(full[i::4]) / n for i in range(3)]
    b_rgb = avg_rgb(base)
    f = with_effect('() => { Object.assign(window.__crt.tv, { solderBroken: true, solderMode: 0, fixedUntil: 0, crackleUntil: 0 }); window.__crt.state.solder = 1; Math.random = () => 0.999; }', 400)
    g_rgb = avg_rgb(f)
    check('cold solder: greening', g_rgb[1] > (g_rgb[0] + g_rgb[2]) / 2 * 1.8 and b_rgb[1] < (b_rgb[0] + b_rgb[2]) / 2 * 1.5,
          f'before {[round(v) for v in b_rgb]} after {[round(v) for v in g_rgb]}')
    page.evaluate('() => { window.__crt.tv.solderMode = 1; }'); page.wait_for_timeout(200)
    p_rgb = avg_rgb(page.evaluate(FULL_JS))
    check('cold solder: purpling', p_rgb[1] < min(p_rgb[0], p_rgb[2]) * 0.5, str([round(v) for v in p_rgb]))
    page.locator('#crtCanvas').screenshot(path=f'{OUT}/crt-purple.png')
    # Slap with luck on our side: it fixes the joint for a while
    page.evaluate('() => { Math.random = () => 0.1; }')
    page.locator('#crtCanvas').click(position={'x': 5, 'y': 5})
    page.keyboard.press('s'); page.wait_for_timeout(150)
    tvs = page.evaluate('window.__crt.tv')
    check('slap (S key): jolts the picture and fixes the joint for a while', not tvs['solderBroken'] and tvs['fixedUntil'] > 0, json.dumps({k: tvs[k] for k in ('jolt', 'solderBroken', 'fixedUntil')}))
    page.wait_for_timeout(300)
    lvl = page.evaluate('window.__crt.tv.solderLevel')
    check('slap: the color comes back', lvl < 0.05, f'{lvl:.3f}')
    page.reload(); page.wait_for_timeout(1200)  # restore Math.random

    # Sync suppression: blanking bars (near-black) slide into view and the picture keeps moving
    page.evaluate(CLEAN)
    page.evaluate('() => { window.__crt.state.scramble = 1; window.__crt.state.isPlaying = true; }')
    page.wait_for_timeout(700)
    a = page.evaluate(FULL_JS); page.wait_for_timeout(250); b = page.evaluate(FULL_JS)
    dark = sum(1 for i in range(0, len(a), 4) if a[i] + a[i + 1] + a[i + 2] < 30) / (len(a) / 4)
    dark0 = sum(1 for i in range(0, len(base), 4) if base[i] + base[i + 1] + base[i + 2] < 30) / (len(base) / 4)
    check('squiggly vision: the picture never settles', diff(a, b) > 8, f'{diff(a, b):.1f}')
    check('squiggly vision: blanking bars show up', dark > dark0 + 0.03, f'dark {dark0:.2f} -> {dark:.2f}')
    page.locator('#crtCanvas').screenshot(path=f'{OUT}/crt-scramble.png')

    # Magnet handle: appears with the slider and can be dragged
    page.evaluate(CLEAN); page.evaluate('() => { window.__crt.state.isPlaying = true; }')
    page.locator('#magnetSlider').fill('0.8'); page.wait_for_timeout(150)
    check('magnet handle appears when the slider is up', page.is_visible('#magnetHandle'))
    hb = page.locator('#magnetHandle').bounding_box(); cb = page.locator('#crtCanvas').bounding_box()
    page.mouse.move(hb['x'] + hb['width'] / 2, hb['y'] + hb['height'] / 2); page.mouse.down()
    page.mouse.move(cb['x'] + cb['width'] * 0.25, cb['y'] + cb['height'] * 0.7, steps=6); page.mouse.up()
    pos = page.evaluate('[window.__crt.tv.magnetX, window.__crt.tv.magnetY]')
    check('magnet can be dragged around the screen', abs(pos[0] - 0.25) < 0.04 and abs(pos[1] - 0.7) < 0.04, str([round(v, 3) for v in pos]))
    page.focus('#magnetHandle'); page.keyboard.press('ArrowRight')
    pos2 = page.evaluate('window.__crt.tv.magnetX')
    check('magnet moves with arrow keys too', pos2 > pos[0] + 0.02, f'{pos[0]:.3f} -> {pos2:.3f}')
    page.wait_for_timeout(200); page.locator('#monitorFrame').screenshot(path=f'{OUT}/crt-magnet.png')
    page.click('#degaussBtn'); page.wait_for_timeout(250)
    dg = page.evaluate('window.__crt.tv.degauss')
    page.wait_for_timeout(2200)
    check('degauss: wobbles, then clears the magnet', dg > 0.3 and page.evaluate('window.__crt.state.magnet') == 0 and not page.is_visible('#magnetHandle'), f'degauss {dg:.2f}')

    # Presets
    page.click('[data-preset="grandmasTv"]'); page.wait_for_timeout(100)
    st = page.evaluate('window.__crt.state')
    check("Grandma's TV preset turns the faults on", st['magnet'] > 0.5 and st['solder'] > 0.4 and st['dotCrawl'] > 0.5 and page.input_value('#magnetSlider') == '0.55')
    page.wait_for_timeout(600); page.locator('#monitorFrame').screenshot(path=f'{OUT}/crt-grandma.png')
    page.click('[data-preset="broadcast90s"]'); page.wait_for_timeout(100)
    st = page.evaluate('window.__crt.state')
    check('other presets switch the heavy faults back off', st['magnet'] == 0 and st['solder'] == 0 and st['scramble'] == 0 and not page.is_visible('#magnetHandle'))
    page.click('[data-preset="scrambledCable"]'); page.wait_for_timeout(700)
    page.locator('#monitorFrame').screenshot(path=f'{OUT}/crt-scrambled-preset.png')

    # Tone: on the test card it plays and goes into the recording
    page.click('[data-preset="broadcast90s"]')
    page.click('#toneToggleBtn'); page.wait_for_timeout(150)
    check('tone button turns the 1 kHz tone on', page.evaluate('window.__crt.tv.toneOn') and 'On' in page.text_content('#toneLabel'))
    with page.expect_download(timeout=20000) as dl:
        page.click('#recordClipBtn'); page.wait_for_timeout(1800); page.click('#recordClipBtn')
    d = dl.value; path = f'{OUT}/crt-tone-' + d.suggested_filename; d.save_as(path)
    streams = os.popen(f'ffprobe -v error -show_entries stream=codec_type -of csv=p=0 "{path}"').read().split()
    vol = os.popen(f'ffmpeg -hide_banner -i "{path}" -af volumedetect -f null - 2>&1 | grep mean_volume').read().strip()
    check('test card recording includes the tone', 'audio' in streams and 'mean_volume' in vol and float(vol.split(':')[1].split()[0]) > -35, f'{streams} {vol}')

    # Uploading a video hides the tone button (and silences the tone)
    page.set_input_files('#videoFileInput', VIDEO); page.wait_for_timeout(1500)
    check('video hides the tone button', not page.is_visible('#toneToggleBtn'))
    page.click('#resetSignalBtn'); page.wait_for_timeout(200)
    check('back on the test card the tone button returns', page.is_visible('#toneToggleBtn') and page.text_content('#sourceLabel').strip() == 'ZMG TEST CARD')
    check('no console errors through all of it', not errs, '; '.join(errs[:3]))
    ctx.close()

    # Phone layout
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page(); page.goto(BASE + '/crt-glitch-studio'); page.wait_for_timeout(1000)
    check('phone: no sideways scroll', not page.evaluate('document.documentElement.scrollWidth > window.innerWidth'))
    page.screenshot(path=f'{OUT}/crt-phone.png', full_page=True)
    ctx.close()
    browser.close()

print(f"\n{sum(results)} passed, {len(results) - sum(results)} failed")
sys.exit(0 if all(results) else 1)
