"""Browser checks for the free tools and the Free Tools tab. Start the preview server first:
   python serve.py --port 8765 --no-open
then: TEST_VIDEO=some-clip.webm python tests/tools-check.py"""
import os, sys, time
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:8765'
VIDEO = os.environ.get('TEST_VIDEO', 'test.webm')  # any short clip with sound
OUT = os.environ.get('SHOTS', 'shots')
os.makedirs(OUT, exist_ok=True)
results = []

def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail else ''), flush=True)

def watch(page):
    errs = []
    page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    page.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    return errs

ARGS = ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
        '--autoplay-policy=no-user-gesture-required', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']

with sync_playwright() as p:
    browser = p.chromium.launch(args=ARGS)

    # ---------------- hub: Free Tools tab ----------------
    ctx = browser.new_context(viewport={'width': 1280, 'height': 900})
    page = ctx.new_page(); errs = watch(page)
    page.goto(BASE + '/#tools'); page.wait_for_timeout(500)
    check('hub: #tools opens the Free Tools panel', page.is_visible('#tab-tools') and not page.is_visible('#tab-news'))
    here = page.locator('[data-tools="here"] .project')
    pc = page.locator('[data-tools="pheasantcouch"] .project')
    check('hub: 3 local tool cards', here.count() == 3, str(here.count()))
    check('hub: 5 pheasantcouch tool cards', pc.count() == 5, str(pc.count()))
    hrefs = page.eval_on_selector_all('[data-tools] a.project-btn', 'els => els.map(e => e.getAttribute("href"))')
    check('hub: tool links', hrefs[:3] == ['/crt-glitch-studio', '/ki-blast', '/aether-tube'] and all(h.startswith('https://pheasantcouch.com/') for h in hrefs[3:]), ', '.join(hrefs))
    page.goto(BASE + '/'); page.wait_for_timeout(300)
    page.click('.tabs a[data-tab="tools"]'); page.wait_for_timeout(200)
    check('hub: clicking the tab shows tools', page.is_visible('#tab-tools') and page.url.endswith('#tools'))
    page.click('.gates a[href="#tools"]'); page.wait_for_timeout(200)
    check('hub: sidebar Free tools link works', page.is_visible('#tab-tools'))
    page.screenshot(path=f'{OUT}/hub-tools.png', full_page=False)
    check('hub: no console errors', not errs, '; '.join(errs[:3]))
    ctx.close()

    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    page = ctx.new_page(); errs = watch(page)
    page.goto(BASE + '/#tools'); page.wait_for_timeout(400)
    boxes = page.eval_on_selector_all('.tabs a', 'els => els.map(e => Math.round(e.getBoundingClientRect().width))')
    nav_w = page.eval_on_selector('.tabs', 'e => e.clientWidth')
    check('hub mobile: 5th tab spans the full row', boxes[4] > boxes[0] * 1.8, f'{boxes} nav {nav_w}')
    overflow = page.evaluate('document.documentElement.scrollWidth > window.innerWidth')
    check('hub mobile: no sideways scroll', not overflow)
    page.screenshot(path=f'{OUT}/hub-tools-mobile.png', full_page=False)
    ctx.close()

    # ---------------- CRT Glitch Studio ----------------
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900}, accept_downloads=True)
    page = ctx.new_page(); errs = watch(page)
    external = []
    page.on('request', lambda r: external.append(r.url) if not r.url.startswith(BASE) and not r.url.startswith('blob:') and not r.url.startswith('data:') else None)
    page.goto(BASE + '/crt-glitch-studio'); page.wait_for_timeout(1500)
    check('crt: no requests to other sites', not external, ', '.join(external[:3]))
    check('crt: trademark label gone', 'TRINITRON' not in page.content())
    bg = page.eval_on_selector('header', 'e => getComputedStyle(e).backgroundColor')
    check('crt: compiled Tailwind styles applied', 'rgba(22, 26, 35' in bg or 'rgb(22, 26, 35' in bg, bg)
    fonts = page.evaluate('async () => { await document.fonts.ready; return [document.fonts.check("12px Inter"), document.fonts.check("12px \\"JetBrains Mono\\"")]; }')
    check('crt: self-hosted fonts load', all(fonts), str(fonts))
    fps1 = page.text_content('#fpsCounter'); page.wait_for_timeout(1200); fps2 = page.text_content('#fpsCounter')
    check('crt: render loop running', fps2 and 'HZ' in fps2, f'{fps1} -> {fps2}')
    # Space on a focused button presses that button instead of firing a glitch
    page.evaluate('window.__clicks = 0; document.getElementById("triggerGlitchBtn").addEventListener("click", () => window.__clicks++)')
    page.focus('#triggerGlitchBtn'); page.keyboard.press('Space'); page.wait_for_timeout(100)
    check('crt: Space on a focused button clicks it', page.evaluate('window.__clicks') == 1)
    page.set_input_files('#videoUpload' if page.locator('#videoUpload').count() else 'input[type=file]', VIDEO)
    page.wait_for_timeout(1500)
    check('crt: uploaded video enables full export', page.is_enabled('#exportFullBtn'))
    page.screenshot(path=f'{OUT}/crt.png')
    with page.expect_download(timeout=20000) as dl:
        page.click('#recordClipBtn'); page.wait_for_timeout(2000); page.click('#recordClipBtn')
    d = dl.value; path = f'{OUT}/crt-clip-' + d.suggested_filename; d.save_as(path)
    check('crt: recording downloads a file', os.path.getsize(path) > 5000, f'{d.suggested_filename} {os.path.getsize(path)} bytes')
    check('crt: no console errors', not errs, '; '.join(errs[:3]))
    ctx.close()

    # ---------------- Ki Blast VFX ----------------
    ctx = browser.new_context(viewport={'width': 1280, 'height': 860}, device_scale_factor=2, accept_downloads=True)
    page = ctx.new_page(); errs = watch(page)
    external = []
    page.on('request', lambda r: external.append(r.url) if not r.url.startswith(BASE) and not r.url.startswith('blob:') and not r.url.startswith('data:') else None)
    page.route('**/cdn.jsdelivr.net/**', lambda route: route.abort())  # simulate the CDN being unreachable
    page.goto(BASE + '/ki-blast'); page.wait_for_timeout(800)
    html = page.content()
    desc = page.get_attribute('meta[name="description"]', 'content')
    buttons = ' '.join(page.eval_on_selector_all('.move-btn', 'els => els.map(e => e.textContent)'))
    check('ki: search text names the moves people look for; buttons stay generic', 'Kamehameha' in desc and 'Death Beam' in desc and 'kamehameha' not in buttons.lower(), buttons)
    check('ki: zoom allowed', 'user-scalable' not in html)
    check('ki: nothing loaded from other sites at start', not external, ', '.join(external[:3]))
    page.click('#quickDemoBtn'); page.wait_for_timeout(300)
    check('ki: demo hides the welcome overlay', not page.is_visible('#welcomeOverlay'))
    dims = page.evaluate('(() => { const c = document.getElementById("vfxCanvas"); const r = c.getBoundingClientRect(); return [c.width, c.height, Math.round(r.width), Math.round(r.height)]; })()')
    check('ki: canvas is sharp on a 2x screen (before any slow-device step-down)', dims[0] >= dims[2] * 2 - 2 and dims[0] % 2 == 0 and dims[1] % 2 == 0, str(dims))
    check('ki: demo mode does not load MediaPipe', not any('jsdelivr' in u for u in external))

    label = lambda: page.text_content('#poseStateLabel').strip()
    def wait_ready(ms=6000):
        try:
            page.wait_for_function('document.getElementById("poseStateLabel").textContent.trim().startsWith("READY")', timeout=ms)
            return True
        except Exception:
            return False
    pct = lambda: int(page.text_content('#kiPercentLabel').split()[1].rstrip('%'))
    box = page.locator('#vfxCanvas').bounding_box()
    cx, cy = box['x'] + box['width'] * 0.35, box['y'] + box['height'] * 0.55
    page.mouse.move(cx, cy); page.mouse.down(); page.wait_for_timeout(250)
    page.mouse.move(cx + 260, cy - 80, steps=6); page.wait_for_timeout(250)
    check('ki: press and hold charges', ('GATHERING' in label() or 'FULL POWER' in label()) and pct() > 5, f'{label()} {pct()}%')
    page.wait_for_timeout(1200)
    check('ki: a long hold waits at full power instead of firing', 'FULL POWER' in label() and pct() == 100, f'{label()} {pct()}%')
    page.screenshot(path=f'{OUT}/ki-aim.png')
    page.mouse.up(); page.wait_for_timeout(120)
    check('ki: letting go fires', label() == 'HAAAAAA!!', label())
    aim = page.evaluate('[kiBlastApp.gesture.aim.x, kiBlastApp.gesture.aim.y]')
    check('ki: drag sets the aim (right and up)', aim[0] > 0.8 and aim[1] < 0, str(aim))
    page.wait_for_timeout(250); page.screenshot(path=f'{OUT}/ki-beam.png')
    check('ki: beam ends and returns to ready', wait_ready(), label())

    # Space bar on the page: hold, release, fire
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.down('Space'); page.wait_for_timeout(300)
    charging = 'GATHERING' in label() or 'FULL POWER' in label()
    page.keyboard.up('Space'); page.wait_for_timeout(80)
    check('ki: Space holds and fires', charging and label() == 'HAAAAAA!!', label())
    scrolled = page.evaluate('window.scrollY')
    check('ki: Space does not scroll the page', scrolled == 0, str(scrolled))
    # Pressing during a beam doesn't cut it short; it charges after
    btn = page.locator('#manualTriggerBtn').bounding_box()
    page.mouse.move(btn['x'] + btn['width'] / 2, btn['y'] + btn['height'] / 2); page.mouse.down()
    page.wait_for_timeout(150)
    check('ki: pressing mid-beam keeps the beam going', label() == 'HAAAAAA!!', label())
    try:
        page.wait_for_function('/GATHERING|FULL POWER/.test(document.getElementById("poseStateLabel").textContent)', timeout=6000)
    except Exception:
        pass
    check('ki: still holding after the beam starts a new charge', 'GATHERING' in label() or 'FULL POWER' in label(), label())
    page.mouse.up(); page.wait_for_timeout(80)
    check('ki: releasing the button fires', label() == 'HAAAAAA!!', label())
    wait_ready()
    page.wait_for_timeout(800)  # let leftover charge drain

    # Space while a different button is focused: that button acts, no charge
    page.focus('#btnDemoMode'); page.keyboard.down('Space'); page.wait_for_timeout(300)
    during = f'{label()} {pct()}% focus={page.evaluate("document.activeElement.id")}'
    no_charge = pct() == 0 and label().startswith('READY')
    page.keyboard.up('Space'); page.wait_for_timeout(100)
    check('ki: Space on another button does not charge', no_charge, during)

    # Same charge per second at 60 Hz and 120 Hz
    same = page.evaluate('''(() => {
        const a = new GestureEngine(), b = new GestureEngine();
        a.manualCharging = b.manualCharging = true;
        for (let i = 0; i < 20; i++) a.update(null, 1, 1/60);
        for (let i = 0; i < 40; i++) b.update(null, 0.5, 1/120);
        const fa = new GestureEngine(), fb = new GestureEngine();
        fa.fire(); fb.fire();
        for (let i = 0; i < 30; i++) fa.update(null, 1, 1/60);
        for (let i = 0; i < 60; i++) fb.update(null, 0.5, 1/120);
        return [a.chargeLevel, b.chargeLevel, fa.fireProgress, fb.fireProgress];
    })()''')
    check('ki: speed is the same at 60 and 120 Hz', abs(same[0] - same[1]) < 1e-9 and abs(same[2] - same[3]) < 1e-9, str([round(x, 4) for x in same]))

    # Move picker and the other two moves in mouse/touch mode
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.press('2'); page.wait_for_timeout(150)
    check('ki: key 2 picks Finger Beam', label() == 'READY • FINGER BEAM' and page.get_attribute('[data-move="finger"]', 'aria-pressed') == 'true', label())
    page.mouse.move(cx, cy); page.mouse.down(); page.wait_for_timeout(200)
    page.mouse.move(cx - 200, cy + 120, steps=5); page.wait_for_timeout(200)
    focusing = label()
    page.mouse.up(); page.wait_for_timeout(60)
    check('ki: finger beam charges and fires', ('FOCUSING' in focusing or 'FULL POWER' in focusing) and label() == 'ZAP!', f'{focusing} -> {label()}')
    page.wait_for_timeout(120); page.screenshot(path=f'{OUT}/ki-finger.png')
    wait_ready()
    page.click('[data-move="blast"]'); page.wait_for_timeout(150)
    check('ki: clicking Ki Blast picks it', label() == 'READY • KI BLAST', label())
    page.mouse.move(cx, cy); page.mouse.down(); page.mouse.move(cx + 220, cy - 30, steps=3); page.mouse.up(); page.wait_for_timeout(60)
    n_blasts = page.evaluate('kiBlastApp.vfx.blasts.length')
    check('ki: a tap throws a ki blast', n_blasts >= 1, str(n_blasts))
    page.wait_for_timeout(120); page.screenshot(path=f'{OUT}/ki-blast-throw.png')
    page.wait_for_timeout(500)
    page.mouse.click(cx, cy); page.wait_for_timeout(450); page.screenshot(path=f'{OUT}/ki-blast-headon.png')
    page.wait_for_timeout(800)
    check('ki: ki blasts clear away after flying off', page.evaluate('kiBlastApp.vfx.blasts.length') == 0)
    page.keyboard.press('1'); page.wait_for_timeout(150)
    check('ki: key 1 goes back to Wave Beam', label() == 'READY • WAVE BEAM', label())
    # head-on wave screenshot
    page.mouse.click(cx, cy); page.wait_for_timeout(350); page.screenshot(path=f'{OUT}/ki-wave-headon.png')
    wait_ready()

    # Recording in demo mode (with sound on)
    page.click('#soundToggleBtn'); page.wait_for_timeout(100)
    with page.expect_download(timeout=20000) as dl:
        page.click('#recordExportBtn'); page.wait_for_timeout(400)
        page.evaluate('document.activeElement && document.activeElement.blur()')
        page.keyboard.down('Space'); page.wait_for_timeout(400); page.keyboard.up('Space'); page.wait_for_timeout(900)
        page.click('#recordExportBtn')
    d = dl.value; path = f'{OUT}/ki-clip-' + d.suggested_filename; d.save_as(path)
    check('ki: recording downloads a file', os.path.getsize(path) > 5000, f'{d.suggested_filename} {os.path.getsize(path)} bytes')
    tracks = os.popen(f'ffprobe -v error -show_entries stream=codec_type,codec_name -of csv=p=0 "{path}"').read().split()
    check('ki: recording has video and audio', any('video' in t for t in tracks) and any('audio' in t for t in tracks), ' '.join(tracks))

    # Upload with the CDN blocked: graceful fallback, manual fire still works
    page.set_input_files('#videoFileInput', VIDEO)
    for _ in range(40):
        page.wait_for_timeout(250)
        status = page.text_content('#trackerStatusText')
        if 'No hand tracking' in status: break
    check('ki: upload opens the clip editor', page.is_visible('#editPanel'))
    check('ki: blocked hand tracking falls back politely', 'No hand tracking' in status, status)
    page.evaluate('document.activeElement && document.activeElement.blur()')
    page.keyboard.down('Space'); page.wait_for_timeout(300); page.keyboard.up('Space'); page.wait_for_timeout(500)
    check('ki: without hand tracking, Space adds a shot over the uploaded video', label() == 'HAAAAAA!!' and page.evaluate('kiBlastApp.editor.shots.length') == 1, label())
    page.wait_for_timeout(200); page.screenshot(path=f'{OUT}/ki-upload.png')
    check('ki: MediaPipe URL is the pinned version', any('@mediapipe/hands@0.4.1675469240/hands.js' in u for u in external), ', '.join(u for u in external if 'jsdelivr' in u))
    real_errs = [e for e in errs if 'jsdelivr' not in e and 'ERR_FAILED' not in e and 'net::' not in e]
    check('ki: no console errors (besides the blocked CDN)', not real_errs, '; '.join(real_errs[:3]))
    ctx.close()

    # Phone-sized layout
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, has_touch=True, is_mobile=True)
    page = ctx.new_page(); errs = watch(page)
    page.goto(BASE + '/ki-blast'); page.wait_for_timeout(600)
    check('ki mobile: no sideways scroll', not page.evaluate('document.documentElement.scrollWidth > window.innerWidth'))
    page.screenshot(path=f'{OUT}/ki-mobile.png')
    page.goto(BASE + '/crt-glitch-studio'); page.wait_for_timeout(800)
    check('crt mobile: no sideways scroll', not page.evaluate('document.documentElement.scrollWidth > window.innerWidth'))
    page.screenshot(path=f'{OUT}/crt-mobile.png')
    ctx.close()
    browser.close()

failed = [r for r in results if not r[1]]
print(f'\n{len(results) - len(failed)} passed, {len(failed)} failed')
sys.exit(1 if failed else 0)
