"""The real thing, no stand-ins: do the phone remote and screen sharing connect through the real services right now?
Why: on 17.12.2026 the free service that introduced the phone to the computer closed its door to web pages. Every test here used a stand-in, stayed green,
and the remote was dead for 12 days. This one needs the open internet, so it runs on GitHub: every morning on the published site (live), and before every release on the code itself (repo).
Usage: python tests/live_connect.py repo|live"""
import asyncio, functools, http.server, os, sys, threading
from playwright.async_api import async_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); FX = os.path.join(ROOT, 'tests', 'fixtures')
MODE = sys.argv[1] if len(sys.argv) > 1 else 'repo'
res = []
def ok(n, c, extra=''):
    res.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + (f'  -> {str(extra)[:400]}' if extra and not c else ''), flush=True)
async def until(pg, js, sec):
    for _ in range(int(sec * 4)):
        try:
            if await pg.evaluate(js): return True
        except Exception: pass
        await pg.wait_for_timeout(250)
    return False
async def main():
    if MODE == 'live': APP, SITE = 'https://cuey.live/app/?nosplash&notour&lang=en', 'https://cuey.live'
    else:
        class H(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8799), functools.partial(H, directory=os.path.join(ROOT, 'docs'))); threading.Thread(target=srv.serve_forever, daemon=True).start()
        APP, SITE = 'file://' + ROOT + '/app/cuey.html?nosplash&notour&lang=en', 'http://127.0.0.1:8799'   # the installed app opens from a file too
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required'])
        # two separate browsers profiles = two devices; not counted in the visitor numbers
        A, B = await b.new_context(), await b.new_context()
        for c in (A, B): await c.route('**/*goatcounter*/**', lambda r: r.abort())
        app = await A.new_page(); log = []; app.on('console', lambda m: log.append(m.text)); errs = []; app.on('pageerror', lambda e: errs.append(str(e)))
        await app.goto(APP); await app.wait_for_timeout(1500)
        print('version', await app.evaluate("document.querySelector('.ver')&&document.querySelector('.ver').textContent"))
        await app.set_input_files('#fileIn', [os.path.join(FX, n) for n in ('red.png', 'green.png')]); await app.wait_for_timeout(1200)
        await app.click('#rmBtn'); await app.wait_for_timeout(1500); code = await app.evaluate('rmCode')
        ok('Cuey reaches the meeting point', await until(app, "rmWs&&rmWs.up&&rmWs.up()", 12), log[-4:])
        ph = await B.new_page(); await ph.goto(f'{SITE}/r/?c={code}&l=en')
        ok('phone remote connects', await until(ph, "document.getElementById('conn').classList.contains('ok')", 25), await ph.evaluate("document.getElementById('msg').textContent"))
        await ph.dispatch_event('#go', 'pointerdown'); ok('GO on the phone runs the cue', await until(app, 'cur===0', 5))
        ok('the phone shows what is live', await until(ph, "document.getElementById('lnm').textContent==='red'", 5))
        # no direct line between the devices (some venue networks): the presses go through the meeting point
        await ph.evaluate("Object.defineProperty(RTCDataChannel.prototype,'readyState',{get:()=>'closed'})"); await ph.wait_for_timeout(500)
        await ph.dispatch_event('#go', 'pointerdown'); ok('no direct line: GO still arrives through the meeting point', await until(app, 'cur===1', 8))
        await app.evaluate("$('#rmDlg').hidden=true;sess={email:'check@example.com',id:'00000000-0000-0000-0000-000000000000'};licensed=true;startShare()"); await app.wait_for_timeout(1500); sc = await app.evaluate('shCode')
        s = await B.new_page(); await s.goto(f'{SITE}/s/?c={sc}')
        ok('screen sharing connects and the picture arrives', await until(s, "rtcOn&&document.getElementById('rtc').videoWidth>0", 30), await s.evaluate("document.getElementById('msg').textContent"))
        ok('no page errors', not errs, errs[:3])
        # the other outside services Cuey leans on: do they still answer Cuey's own pages?
        async def web(n, url, good=lambda st: st == 200):
            st = await app.evaluate("u=>fetch(u).then(r=>r.status).catch(e=>String(e))", url); ok(n, good(st), st)
        await web('YouTube / Vimeo names and pictures (noembed)', 'https://noembed.com/embed?url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3DaqzKNRtPd0s'.replace('zK', 'z-K'))
        await web('fonts', 'https://fonts.googleapis.com/css2?family=Heebo:wght@400')
        await web('update check (GitHub)', 'https://api.github.com/repos/bergerman1-svg/cuey/releases/latest', lambda st: st in (200, 403, 429))  # 403 / 429 = GitHub's hourly limit on this machine, not a fault
        for f in ('ai-director', 'build-event', 'build-scene', 'canva', 'pixabay', 'send-link'):  # only asks "may I?" (OPTIONS): starts nothing, costs nothing
            r = await A.request.fetch(f'https://lgemvnntlgasxhrpsdww.supabase.co/functions/v1/{f}', method='OPTIONS', headers={'Origin': 'https://cuey.live', 'Access-Control-Request-Method': 'POST'})
            ok(f'our server: {f}', r.status < 300, r.status)
        for f in ('Cuey-mac-arm64.dmg', 'Cuey-mac-x64.dmg', 'Cuey-mac-universal.dmg', 'Cuey-windows.exe'):
            r = await A.request.fetch(f'https://github.com/bergerman1-svg/cuey/releases/latest/download/{f}', method='HEAD', max_redirects=5)
            ok(f'download: {f}', r.status == 200, r.status)
        await app.evaluate('stopShare();stopRemote()'); await app.wait_for_timeout(500)
        print(f'\n{sum(res)}/{len(res)} passed ({MODE})', flush=True); await b.close()
    sys.exit(0 if all(res) else 1)
asyncio.run(main())
