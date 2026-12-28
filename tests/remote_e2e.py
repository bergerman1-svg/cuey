"""Cuey Remote (Avi, 31.10): the phone is the clicker. App → "Remote" → QR → phone page /r/?c=CODE connects (WebRTC data channel,
signalling through a local stand-in, relay_mock.py) → GO / BACK / FREEZE / BLACK from the phone run the show; the phone shows LIVE / NEXT.
Also: the relay fallback when the data channel is down, one press = one command, disconnect makes a new code, the screen-share code is separate."""
import asyncio, json, os, re
from playwright.async_api import async_playwright
from relay_mock import Relay
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FIX = os.environ.get('CUEY_FIXTURES') or os.path.join(ROOT, 'tests', 'fixtures')
APP = 'file://' + ROOT + '/app/cuey.html?nosplash&notour&lang='
PHONE = 'file://' + ROOT + '/docs/r/index.html'
res = []
def ok(n, c, extra=''):
    res.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + (('  -> ' + str(extra)[:300]) if extra and not c else ''), flush=True)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required'])
        ctx = await b.new_context()
        relay = Relay(); await relay.attach(ctx)
        app = await ctx.new_page(); errs = []
        app.on('pageerror', lambda e: errs.append(str(e)))
        await app.goto(APP + 'he'); await app.wait_for_timeout(800)
        ok('[he] header button "שלט" with a phone icon', await app.evaluate("$('#rmT').textContent==='שלט'&&!!$('#rmBtn svg')"))
        # English
        en = await ctx.new_page(); await en.goto(APP + 'en'); await en.wait_for_timeout(600)
        ok('[en] header button "Remote"', await en.evaluate("$('#rmT').textContent") == 'Remote')
        ph2 = await ctx.new_page(); await ph2.goto(PHONE + '?c=ABC'); await ph2.wait_for_timeout(300)
        ok('[en] phone page in English, waiting screen until Cuey answers', await ph2.evaluate("document.getElementById('msg').textContent") == 'Connecting to Cuey…')
        ph3 = await ctx.new_page(); await ph3.goto(PHONE); await ph3.wait_for_timeout(200)
        ok('opened from the home screen (no code in the link): uses the code this phone had last time', (await ph3.evaluate("location.search")).startswith('?c=ABC'))
        await ph3.evaluate("localStorage.removeItem('cuey.remote')"); await ph3.goto(PHONE); await ph3.wait_for_timeout(200)
        ok('never scanned: explains to press 📱 Remote in Cuey', 'Remote' in await ph3.evaluate("document.getElementById('msg').textContent"))
        ok('Chrome: the install file is there (one-tap Install)', await ph2.evaluate("!!document.querySelector('link[rel=manifest]')"))
        sam = await b.new_context(user_agent='Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/26.0 Chrome/122.0 Mobile Safari/537.36')
        sp = await sam.new_page(); await sp.goto(PHONE + '?c=ABC'); await sp.wait_for_timeout(200)
        ok('Samsung browser: no install file (its app gets blocked by Play Protect) — menu steps instead', await sp.evaluate("!document.querySelector('link[rel=manifest]')"))
        await sam.close()
        for pg_ in (en, ph2, ph3): await pg_.close()
        await app.set_input_files('#fileIn', [os.path.join(FIX, n) for n in ('red.png', 'green.png', 'blue.png')]); await app.wait_for_timeout(1200)
        await app.click('#rmBtn'); await app.wait_for_timeout(300)
        code = await app.evaluate("rmCode"); link = await app.evaluate("$('#rmLink').textContent")
        ok('Remote window: QR + link with a 12-char code (+ the app language)', bool(re.fullmatch(r'[A-HJKMNP-Z2-9]{12}', code or '')) and link == 'https://cuey.live/r/?c=' + code + '&l=he' and await app.evaluate("!!$('#rmQr svg')"), link)
        ok('…says it is waiting for a phone', 'מחכה לטלפון' in await app.evaluate("$('#rmStat').textContent"))
        ok('the code is kept on this computer for next time', await app.evaluate("localStorage.getItem('cuey.rm')") == code)

        ph = await ctx.new_page(); perrs = []
        ph.on('pageerror', lambda e: perrs.append(str(e)))
        await ph.set_viewport_size({'width': 390, 'height': 844})
        await ph.goto(PHONE + '?c=' + code.lower() + '&l=he')
        con = False
        for _ in range(40):
            await ph.wait_for_timeout(250)
            if await ph.evaluate("document.getElementById('conn').classList.contains('ok')"): con = True; break
        ok('phone connects (data channel open) and says "מחובר"', con and await ph.evaluate("document.getElementById('connT').textContent") == 'מחובר')
        await app.wait_for_timeout(300)
        ok('app: "● טלפון אחד מחובר" and the button turns on', 'טלפון אחד מחובר' in await app.evaluate("$('#rmStat').textContent") and await app.evaluate("$('#rmBtn').classList.contains('on')"))
        ok('phone page: Hebrew, right to left', await ph.evaluate("document.body.dir") == 'rtl' and await ph.evaluate("document.querySelector('#back span').textContent") == 'אחורה')
        await app.click('#rmDone')

        async def wait_app(js, ms=3000):
            for _ in range(ms // 100):
                if await app.evaluate(js): return True
                await app.wait_for_timeout(100)
            return False
        async def wait_ph(js, ms=3000):
            for _ in range(ms // 100):
                if await ph.evaluate(js): return True
                await ph.wait_for_timeout(100)
            return False
        ok('labels follow Cuey: PROGRAM / NEXT, אחורה / הקפאה / מסך שחור', (await ph.evaluate("[...document.querySelectorAll('.lb')].map(e=>e.textContent.trim()).join('|')")).startswith('PROGRAM') and await ph.evaluate("document.querySelector('#blk span').textContent") == 'מסך שחור')
        await app.evaluate("lang='en';applyLang()"); 
        ok('Cuey switched to English → the phone follows', await wait_ph("document.querySelector('#back span').textContent==='BACK'&&document.body.dir==='ltr'"))
        await app.evaluate("lang='he';applyLang()")
        ok('…and back to Hebrew', await wait_ph("document.querySelector('#back span').textContent==='אחורה'&&document.body.dir==='rtl'"))
        ok('before GO: phone shows NEXT = the first cue', await wait_ph("document.getElementById('nnm').textContent==='red'"))
        await ph.dispatch_event('#go', 'pointerdown');
        ok('GO on the phone → cue 1 is live in Cuey', await wait_app("cur===0"))
        ok('phone shows LIVE red / NEXT green, with pictures', await wait_ph("document.getElementById('lnm').textContent==='red'&&document.getElementById('nnm').textContent==='green'&&getComputedStyle(document.getElementById('lth')).backgroundImage.startsWith('url(')"))
        await ph.wait_for_timeout(300); await ph.dispatch_event('#go', 'pointerdown')
        ok('GO again → cue 2', await wait_app("cur===1"))
        await ph.wait_for_timeout(300); await ph.dispatch_event('#back', 'pointerdown')
        ok('BACK → cue 1', await wait_app("cur===0"))
        await ph.wait_for_timeout(300); await ph.dispatch_event('#blk', 'pointerdown')
        ok('BLACK → Cuey goes to black', await wait_app("blackOn===true"))
        ok('…and the phone shows BLACK lit + a tag', await wait_ph("document.getElementById('blk').classList.contains('on')&&document.getElementById('tags').textContent.includes('שחור')"))
        await ph.wait_for_timeout(300); await ph.dispatch_event('#blk', 'pointerdown')
        ok('BLACK again → back to the picture', await wait_app("blackOn===false"))
        # a double tap inside 250 ms is one press
        await ph.wait_for_timeout(300); await ph.dispatch_event('#go', 'pointerdown'); await ph.dispatch_event('#go', 'pointerdown')
        await app.wait_for_timeout(700)
        ok('two taps within 250 ms = one GO', await app.evaluate("cur") == 1)
        # a real phone tap = pointerdown + the browser's click (detail 0 on Samsung): must be ONE command (Avi, 31.10: GO jumped 2, BLACK on+off)
        async def tap(sel):
            await ph.dispatch_event(sel, 'pointerdown'); await ph.dispatch_event(sel, 'pointerup'); await ph.evaluate(f"document.querySelector('{sel}').dispatchEvent(new MouseEvent('click',{{bubbles:true,detail:0}}))")
        c0 = await app.evaluate("cur"); await ph.wait_for_timeout(400); await tap('#back'); await app.wait_for_timeout(800)
        ok('tap BACK (pointerdown + click) = one cue back', await app.evaluate("cur") == c0 - 1, await app.evaluate("cur"))
        await ph.wait_for_timeout(400); await tap('#go'); await app.wait_for_timeout(800)
        ok('tap GO (pointerdown + click) = one cue forward', await app.evaluate("cur") == c0, await app.evaluate("cur"))
        await ph.wait_for_timeout(400); await tap('#blk'); await app.wait_for_timeout(800)
        ok('tap BLACK = black stays on', await app.evaluate("blackOn") is True)
        await ph.wait_for_timeout(400); await tap('#blk'); await app.wait_for_timeout(800)
        ok('tap BLACK again = picture back', await app.evaluate("blackOn") is False)
        # keyboard / switch access still works (a click with no touch before it)
        await ph.wait_for_timeout(1600); await ph.evaluate("document.querySelector('#blk').dispatchEvent(new MouseEvent('click',{bubbles:true,detail:0}))"); await app.wait_for_timeout(800)
        ok('keyboard press (click only) still works, once', await app.evaluate("blackOn") is True)
        await ph.wait_for_timeout(400); await ph.dispatch_event('#blk', 'pointerdown'); await app.wait_for_timeout(600)
        # fallback through the relay (no data channel): the same command id twice runs once
        n0 = await app.evaluate("cur")
        relay.post('cuey-r1-' + code, {'t': 'cmd', 'id': 'zz1', 'c': 'back', 's': 7})
        relay.post('cuey-r1-' + code, {'t': 'cmd', 'id': 'zz1', 'c': 'back', 's': 7})
        await app.wait_for_timeout(700)
        ok('fallback path (through the internet relay) works, and a repeated press runs once', await app.evaluate("cur") == n0 - 1, await app.evaluate("cur"))
        # unknown command does nothing
        relay.post('cuey-r1-' + code, {'t': 'cmd', 'id': 'zz1', 'c': 'delete-all', 's': 8}); await app.wait_for_timeout(400)
        ok('an unknown command does nothing', await app.evaluate("items.length") == 3)
        # remote and screen share never share a topic
        await app.evaluate("sess={email:'t@e.com',id:'00000000-0000-0000-0000-000000000000'};licensed=true;startShare()"); await app.wait_for_timeout(300)
        ok('screen-share code is different from the remote code', await app.evaluate("shCode!==rmCode"))
        await app.evaluate("stopShare()")
        ok('remote still connected after screen share stops', await ph.evaluate("document.getElementById('conn').classList.contains('ok')"))
        # the line to the meeting point drops in the middle of the show: buttons go on working, and a phone that arrives later still finds Cuey
        relay.cut(); await app.wait_for_timeout(300); c0 = await app.evaluate("cur"); await tap('#go' if c0 < 2 else '#back'); await app.wait_for_timeout(600)
        ok('meeting point drops: the connected phone goes on working', await app.evaluate("cur") != c0)
        await app.wait_for_timeout(2500); p2 = await ctx.new_page(); await p2.goto(PHONE + '?c=' + code + '&l=he'); two = False
        for _ in range(60):
            await p2.wait_for_timeout(250)
            if await p2.evaluate("document.getElementById('conn').classList.contains('ok')"): two = True; break
        ok('…and a second phone still connects after it came back', two); await p2.close()
        # disconnect phones → phone told, new code next time
        await app.click('#rmBtn'); await app.click('#rmStop'); await ph.wait_for_timeout(800)
        ok('Disconnect phones: phone says it was disconnected', 'נותק' in await ph.evaluate("document.getElementById('msg').textContent") and not await ph.evaluate("document.getElementById('conn').classList.contains('ok')"))
        ok('…the saved code is gone', await app.evaluate("localStorage.getItem('cuey.rm')") is None)
        await app.click('#rmBtn'); await app.wait_for_timeout(200)
        ok('…and the next Remote has a new code', await app.evaluate("rmCode") != code)
        # the phone page was opened first, Remote is pressed in Cuey only later: connects at once
        await app.evaluate("stopRemote()"); await app.evaluate("localStorage.setItem('cuey.rm','ABCDEFGH2345')")
        p3 = await ctx.new_page(); await p3.goto(PHONE + '?c=ABCDEFGH2345&l=he'); await p3.wait_for_timeout(1500); await app.click('#rmBtn'); late = False
        for _ in range(14):
            await p3.wait_for_timeout(250)
            if await p3.evaluate("document.getElementById('conn').classList.contains('ok')"): late = True; break
        ok('phone first, Remote pressed later: connected within 3.5 s', late); await p3.close()
        await app.evaluate("stopRemote()")
        # Cuey is closed (or its computer sleeps): the phone says so, and a press that arrives nowhere is reported
        ap2 = await ctx.new_page(); await ap2.goto(APP + 'he'); await ap2.set_input_files('#fileIn', [os.path.join(FIX, 'red.png')]); await ap2.wait_for_timeout(900); await ap2.click('#rmBtn'); await ap2.wait_for_timeout(500); c4 = await ap2.evaluate('rmCode')
        p4 = await ctx.new_page(); await p4.goto(PHONE + '?c=' + c4 + '&l=he'); OKC = "document.getElementById('conn').classList.contains('ok')"
        async def till(pg_, js, n):
            for _ in range(n):
                if await pg_.evaluate(js): return True
                await pg_.wait_for_timeout(250)
            return False
        con4 = await till(p4, OKC, 40); await ap2.evaluate("window.__s=rmSend;rmSend=()=>{};window.__c=rmCmd;rmCmd=()=>{}")  # frozen computer: the line is open, nobody speaks
        ok('silent computer: the phone stops saying "connected" within 8 s', con4 and await till(p4, '!(' + OKC + ')', 34)); await ap2.evaluate("rmSend=__s;rmCmd=__c")
        ok('…and connects again by itself when it is back', await till(p4, OKC, 60))
        await ap2.close(run_before_unload=False); ok('Cuey closed: the phone says there is no contact, within 8 s', await till(p4, "!(" + OKC + ")&&document.getElementById('msg').textContent.includes('אין קשר עם המחשב')", 34))
        await p4.dispatch_event('#go', 'pointerdown'); ok('…a press then says it did not arrive', await till(p4, "document.getElementById('toast').classList.contains('on')&&document.getElementById('toast').textContent.includes('לא הגיעה')", 20)); await p4.close()
        # no way to the server: Cuey says so instead of waiting for a phone for ever
        relay.refuse = True; await app.evaluate("$('#rmDlg').hidden=true"); await app.click('#rmBtn'); await app.wait_for_timeout(5600)
        ok('server not reachable: Cuey says so', 'אין חיבור לשרת' in await app.evaluate("$('#rmStat').textContent"), await app.evaluate("$('#rmStat').textContent"))
        p5 = await ctx.new_page(); await p5.goto(PHONE + '?c=ABCDEFGH2345&l=he'); ok('…and so does the phone', await till(p5, "document.getElementById('tip').textContent.includes('אין חיבור לשרת')", 40)); await p5.close()
        relay.refuse = False; back = False
        for _ in range(48):
            await app.wait_for_timeout(250)
            if 'מחכה לטלפון' in await app.evaluate("$('#rmStat').textContent"): back = True; break
        ok('…and it comes back by itself', back)
        await app.evaluate("stopRemote()")
        ok('no page errors (app)', not errs, errs[:3]); ok('no page errors (phone)', not perrs, perrs[:3])
        print(f'\n{sum(res)}/{len(res)} passed', flush=True)  # before closing: playwright's websocket stand-in can trip while pages close
        try: await asyncio.wait_for(b.close(), 10)
        except Exception: pass
asyncio.run(main())
