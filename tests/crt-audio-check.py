"""Checks for CRT Glitch Studio's Audio section: adjusting the sound and saving it separately.
Start the preview server first (python serve.py --port 8765 --no-open), then:
   TEST_VIDEO_LOWHIGH=clip-with-80Hz-and-8kHz.webm python tests/crt-audio-check.py
Needs ffmpeg and numpy.
"""
import os, sys, subprocess, wave
import numpy as np
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:8765'
OUT = os.environ.get('SHOTS', 'shots')
LOWHIGH = os.environ.get('TEST_VIDEO_LOWHIGH', 'test-lowhigh.webm')
os.makedirs(OUT, exist_ok=True)
results = []

def check(name, ok, detail=''):
    results.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + name + (f'  [{detail}]' if detail else ''), flush=True)

def mean_db(path):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True).stderr
    for line in out.splitlines():
        if 'mean_volume' in line:
            return float(line.split(':')[1].split()[0])
    return None

def streams(path):
    return subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.split()

def duration(path):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip() or 0)

def read_wav(path):
    with wave.open(path) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, w.getnchannels())
        return data[:, 0].astype(np.float64) / 32768, w.getframerate(), w.getnchannels(), w.getsampwidth()

with sync_playwright() as p:
    browser = p.chromium.launch(args=['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'])
    ctx = browser.new_context(viewport={'width': 1440, 'height': 1000}, accept_downloads=True)
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    page.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    downloads = []
    page.on('download', lambda d: downloads.append(d))
    page.goto(BASE + '/crt-glitch-studio'); page.wait_for_timeout(1200)
    check('page loads with the Audio section, no errors', page.is_visible('#volumeSlider') and page.is_visible('#saveWavCheck') and not errs, '; '.join(errs[:3]))
    # keep the picture's own random glitches out of the sound tests unless we want them
    page.evaluate('() => { Object.assign(window.__crt.state, { glitchFreq: 0, tearIntensity: 0, scramble: 0 }); }')

    def record(seconds, name):
        """Record a clip; return saved paths of everything downloaded."""
        downloads.clear()
        page.click('#recordClipBtn'); page.wait_for_timeout(int(seconds * 1000)); page.click('#recordClipBtn')
        page.wait_for_timeout(1500)
        paths = []
        for d in downloads:
            path = f'{OUT}/{name}-{d.suggested_filename}'
            d.save_as(path)
            paths.append(path)
        return paths

    def set_slider(key, value):
        page.locator(f'#{key}Slider').fill(str(value))

    # Tone at 100% and 200% volume
    page.click('#toneToggleBtn'); page.wait_for_timeout(200)
    page.wait_for_timeout(300)
    meter = page.evaluate("parseFloat(document.getElementById('audioMeter').style.width)")
    check('level meter moves with the tone', meter > 40, f'{meter:.0f}%')
    v1 = record(1.5, 'vol100')[0]
    set_slider('volume', 2)
    v2 = record(1.5, 'vol200')[0]
    d1, d2 = mean_db(v1), mean_db(v2)
    check('volume: 200% is about 6 dB louder in the export', d1 is not None and d2 is not None and 4.5 < d2 - d1 < 7.5, f'{d1} -> {d2} dB')
    set_slider('volume', 1)

    # Separate audio: WAV alongside the video, same length; video with no audio when asked
    page.check('#saveWavCheck'); page.wait_for_timeout(300)
    paths = record(2.5, 'sep')
    vids = [x for x in paths if not x.endswith('.wav')]
    wavs = [x for x in paths if x.endswith('.wav')]
    check('saving separately downloads the video and a .wav', len(vids) == 1 and len(wavs) == 1, str([os.path.basename(x) for x in paths]))
    if vids and wavs:
        samples, rate, ch, width = read_wav(wavs[0])
        wav_len = len(samples) / rate
        vid_len = duration(vids[0])
        check('the .wav is real 16-bit stereo audio', ch == 2 and width == 2 and rate >= 44100, f'{ch}ch {width * 8}-bit {rate} Hz')
        check('the .wav is the same length as the video (within 0.25 s)', abs(wav_len - vid_len) < 0.25, f'wav {wav_len:.2f}s video {vid_len:.2f}s')
        # the tone is in it, at the test-card level
        rms = np.sqrt(np.mean(samples[rate // 4:] ** 2))
        check('the .wav holds the 1 kHz tone at about -23 dB', -26 < 20 * np.log10(rms) < -20, f'{20 * np.log10(rms):.1f} dB')
        spec = np.abs(np.fft.rfft(samples[rate // 4: rate // 4 + rate]))
        peak_hz = np.argmax(spec) * rate / rate
        check('…and it really is 1 kHz', abs(peak_hz - 1000) < 5, f'{peak_hz:.0f} Hz')
    page.uncheck('#audioInVideoCheck')
    paths = record(1.5, 'novid')
    vids = [x for x in paths if not x.endswith('.wav')]
    check('unticking "include audio" gives a silent video file (no audio track)', vids and 'audio' not in streams(vids[0]) and any(x.endswith('.wav') for x in paths), str([streams(v) for v in vids]))
    page.check('#audioInVideoCheck')

    # Wow & flutter: the tone's pitch wobbles
    def pitch_track(path):
        x, rate, _, _ = read_wav(path)
        win = rate // 20
        freqs = []
        for i in range(rate // 4, len(x) - win, win):
            seg = x[i:i + win]
            zc = np.sum((seg[:-1] < 0) & (seg[1:] >= 0))
            freqs.append(zc * rate / win)
        return np.array(freqs)
    steady = pitch_track([x for x in record(2.5, 'steady') if x.endswith('.wav')][0])
    set_slider('wowFlutter', 1)
    wobbly = pitch_track([x for x in record(2.5, 'wow') if x.endswith('.wav')][0])
    set_slider('wowFlutter', 0)
    check('wow & flutter: the pitch wobbles', wobbly.std() > steady.std() + 4 and wobbly.std() > 6, f'pitch spread {steady.std():.1f} -> {wobbly.std():.1f} Hz')

    # Glitch sounds: crackles and dropouts land on the picture's glitches
    def dips(path):
        x, rate, _, _ = read_wav(path)
        win = rate // 100
        rms = np.array([np.sqrt(np.mean(x[i:i + win] ** 2)) for i in range(rate // 4, len(x) - win, win)])
        med = np.median(rms)
        return int(np.sum(rms < med * 0.5)), int(np.sum(rms > med * 1.6))
    page.evaluate('() => { Object.assign(window.__crt.state, { glitchFreq: 0.9, tearIntensity: 0.9 }); }')
    quiet = dips([x for x in record(2.5, 'noglitch') if x.endswith('.wav')][0])
    set_slider('glitchSounds', 1)
    loud = dips([x for x in record(2.5, 'glitch') if x.endswith('.wav')][0])
    check('glitch sounds: dropouts and crackles appear only when switched on', quiet == (0, 0) and loud[0] > 2 and loud[0] + loud[1] > 6, f'off {quiet} on {loud} (dips, spikes)')
    set_slider('glitchSounds', 0)
    page.evaluate('() => { Object.assign(window.__crt.state, { glitchFreq: 0, tearIntensity: 0 }); }')

    # Hum & hiss on a silent test card
    page.click('#toneToggleBtn'); page.wait_for_timeout(200)
    silent = mean_db([x for x in record(1.5, 'silent') if x.endswith('.wav')][0])
    set_slider('humHiss', 1)
    hum = mean_db([x for x in record(1.5, 'hum') if x.endswith('.wav')][0])
    set_slider('humHiss', 0)
    check('hum & hiss: adds a noise floor', hum is not None and hum > -45 and (silent is None or silent < -80), f'silent {silent} -> {hum} dB')

    # Old TV speaker on a clip that is all very low (80 Hz) and very high (8 kHz) sound
    page.set_input_files('#videoFileInput', LOWHIGH); page.wait_for_timeout(1500)
    full = mean_db([x for x in record(2.0, 'full') if x.endswith('.wav')][0])
    set_slider('tvSpeaker', 1)
    tinny = mean_db([x for x in record(2.0, 'tinny') if x.endswith('.wav')][0])
    check("old TV speaker: cuts the lows and highs a tiny speaker can't play", full is not None and tinny is not None and full - tinny > 10, f'{full} -> {tinny} dB')
    page.locator('aside').screenshot(path=f'{OUT}/crt-audio-panel.png')
    check('no console errors through all of it', not errs, '; '.join(errs[:3]))
    browser.close()

print(f"\n{sum(results)} passed, {len(results) - sum(results)} failed")
sys.exit(0 if all(results) else 1)
