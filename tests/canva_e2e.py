"""Add from Canva (Pro · beta): the whole flow with Canva and our server mocked — runs offline in CI.
Nothing changes for people who didn't opt in (tile stays "SOON"); signed out → sign-in; connect → designs → slides / video → cues;
paid-element and expired-link errors explain themselves."""
import asyncio, os, re, json
from playwright.async_api import async_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FIX = os.environ.get('CUEY_FIXTURES') or os.path.join(ROOT, 'tests', 'fixtures')
res = []
def ok(n, c, extra=''):
    res.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + (('  -> ' + str(extra)[:300]) if extra and not c else ''))
PNG = open(os.path.join(FIX, 'red.png'), 'rb').read()
CF = os.path.join(ROOT, 'tests', 'fixtures')
PAGES = ['still', 'enter', 'exit', 'breath', 'sound']  # the pages of the made-up design 'Opening slides'
SESS = "saveSess({at:'tk',rt:'rt',exp:Date.now()+3600e3,email:'t@cuey.live',id:'u1'});freshSess&&freshSess();0"

async def setup(b, lang, state):
    ctx = await b.new_context(); calls = []
    async def fn(route):
        req = route.request
        if req.method == 'OPTIONS': return await route.fulfill(status=204, headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'})
        body = json.loads(req.post_data or '{}'); a = body.get('action'); calls.append(a)
        H = {'Access-Control-Allow-Origin': '*'}
        def js(d, s=200): return route.fulfill(status=s, headers=H, content_type='application/json', body=json.dumps(d))
        if a == 'status': return await js({'connected': state['connected']})
        if a == 'start':
            state['st'] = 'S' * 32 + (('.' + str(body['port'])) if body.get('port') else ''); return await js({'url': 'https://www.canva.com/api/oauth/authorize?x=1&state=' + state['st']})
        if a == 'finish':
            state['finished'] = body
            if body.get('state') != state.get('st'): return await js({'error': 'expired'}, 410)
            state['connected'] = True; return await js({'ok': True})
        if a == 'list':
            if state.get('list401'): return await js({'error': 'not_connected'}, 401)
            return await js({'items': [{'id': 'DAF1', 'title': 'Opening slides', 'pages': 5, 'thumb': 'https://document-export.canva.com/t1.png'}, {'id': 'DAF2', 'title': 'Promo clip', 'pages': 1, 'thumb': ''}, {'id': 'DAF3', 'title': '', 'pages': 8, 'thumb': ''}], 'continuation': None})
        if a == 'export':
            if body.get('design_id') == 'DAF2' and state.get('lic'): return await js({'job': {'id': 'J9', 'status': 'failed', 'error': {'code': 'license_required'}}})
            
            if body.get('kind') == 'mp4':
                pg_ = body.get('page'); state.setdefault('asked', []).append(pg_)
                if pg_ == 2 and not state.get('busy1'): state['busy1'] = True; state['asked'].pop(); return await js({'error': 'too many'}, 429)
                if state.get('novid') == pg_: return await js({'job': {'id': 'JX', 'status': 'failed', 'error': {'code': 'internal_failure'}}})
                return await js({'job': {'id': f"V{pg_}", 'status': 'in_progress'}})
            state['n'] = 1 if body.get('design_id') == 'DAF2' else 5; return await js({'job': {'id': 'J1', 'status': 'in_progress'}})
        if a == 'job':
            if body['id'][0] == 'V': return await js({'job': {'id': body['id'], 'status': 'success', 'urls': [f"https://export-download.canva.com/{PAGES[int(body['id'][1:]) - 1] if state['n'] > 1 else 'breath'}.mp4"]}})
            return await js({'job': {'id': 'J1', 'status': 'success', 'urls': [f'https://export-download.canva.com/{x}.png' for x in (PAGES if state['n'] > 1 else ['breath'])]}})
        if a == 'thumb': state['thumbs'] = state.get('thumbs', 0) + 1; return await js({'url': 'https://document-export.canva.com/page1.jpg'})
        if a == 'disconnect': state['connected'] = False; return await js({'ok': True})
        return await js({'error': 'action'}, 400)
    await ctx.route(re.compile(r'.*/functions/v1/canva$'), fn)
    async def dl(r):
        nm, ext = r.request.url.split('/')[-1].split('.'); await r.fulfill(status=200, headers={'Access-Control-Allow-Origin': '*'}, body=open(os.path.join(CF, f"canva_{nm}.{'webm' if ext == 'mp4' else 'png'}"), 'rb').read(), content_type='video/webm' if ext == 'mp4' else 'image/png')
    await ctx.route(re.compile(r'^https://export-download\.canva\.com/.*'), dl)
    await ctx.route(re.compile(r'^https://document-export\.canva\.com/.*'), lambda r: r.fulfill(status=200, body=PNG, content_type='image/png'))
    await ctx.route(re.compile(r'^https://(www\.)?canva\.com/.*'), lambda r: r.fulfill(status=200, body='<html>canva</html>', content_type='text/html'))
    pg = await ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    return ctx, pg, errs, calls

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--allow-file-access-from-files'])
        URL = 'file://' + ROOT + '/app/cuey.html?nosplash&notour&lang='
        ctx0 = await b.new_context(); pg0 = await ctx0.new_page()
        await pg0.goto(URL + 'en&utm_source=canva'); await pg0.wait_for_timeout(600)
        ok("arriving from Canva's listing (?utm_source=canva) turns the tile on", await pg0.evaluate("!$('#adCv').disabled"))
        await ctx0.close()
        # 1. nobody opted in: exactly as before
        ctx, pg, errs, calls = await setup(b, 'en', {'connected': False})
        await pg.goto(URL + 'en'); await pg.wait_for_timeout(700)
        ok('not opted in: Canva tile still disabled with "SOON"', await pg.evaluate("$('#adCv').disabled&&/SOON/.test($('#adCv').innerText)"))
        ok('not opted in: no calls to the Canva server', not calls, calls)
        await pg.evaluate("saveSess({at:'tk',rt:'rt',exp:Date.now()+3600e3,email:'someone@school.org',id:'u2'});acctUI()")
        ok('signed in as anyone else: still "SOON"', await pg.evaluate("$('#adCv').disabled"))
        await pg.evaluate("saveSess({at:'tk',rt:'rt',exp:Date.now()+3600e3,email:'hello@cuey.live',id:'u1'});acctUI()")
        ok('our own account (also the desktop app): tile is on without ?canva=1', await pg.evaluate("!$('#adCv').disabled"))
        await ctx.close()
        for lang in ('en', 'he'):
            L = f'[{lang}] '; st = {'connected': False}
            ctx, pg, errs, calls = await setup(b, lang, st)
            await pg.goto(URL + lang + '&canva=1'); await pg.wait_for_timeout(700)
            ok(L + 'opted in: tile is on (PRO · BETA)', await pg.evaluate("!$('#adCv').disabled&&/BETA/.test($('#adCv').innerText)"))
            # signed out → sign-in window
            await pg.evaluate("$('#addBtn').click()"); await pg.click('#adCv'); await pg.wait_for_timeout(300)
            ok(L + 'signed out: asks to sign in', await pg.evaluate("!$('#acctDlg').hidden&&$('#cvDlg').hidden"))
            await pg.evaluate("$('#acctDlg').hidden=true;" + SESS)
            # not connected → connect screen
            await pg.evaluate("openCanva()"); await pg.wait_for_timeout(400)
            ok(L + 'not connected yet: "Connect Canva" screen', await pg.evaluate("!$('#cvConn').hidden&&$('#cvPick').hidden"))
            async with pg.expect_popup() as pop:
                await pg.click('#cvGo')
            popup = await pop.value
            ok(L + 'Connect opens Canva in its own window', 'canva.com/api/oauth/authorize' in popup.url, popup.url)
            ok(L + '…and says to finish there', await pg.evaluate("!$('#cvWait').hidden"))
            await popup.close()
            # a Canva answer with somebody else's state (an approval link started from another Cuey account) is ignored
            await pg.evaluate("{const b=new BroadcastChannel('cuey-canva');b.postMessage({cueyCanva:'code',code:'EVIL',state:'X'.repeat(32)})}"); await pg.wait_for_timeout(500)
            ok(L + 'security: an answer for a state Cuey did not start is ignored (never sent to the server)', 'finished' not in st and await pg.evaluate("!$('#cvConn').hidden"), st.get('finished'))
            # the real answer (from canva-callback.html in another window) → Cuey finishes with its own session
            await pg.evaluate("{const b=new BroadcastChannel('cuey-canva');b.postMessage({cueyCanva:'code',code:'GOOD',state:'" + 'S' * 32 + "'})}"); await pg.wait_for_timeout(800)
            ok(L + 'security: Cuey finishes only its own state, signed in (server checks the same user)', st.get('finished', {}).get('code') == 'GOOD')
            ok(L + 'after connecting, Cuey continues by itself to the designs', await pg.evaluate("!$('#cvPick').hidden&&document.querySelectorAll('#cvGrid .cvd').length===3"))
            await pg.wait_for_timeout(600)
            ok(L + 'designs Canva sent no preview for get one (page 1)', await pg.evaluate("document.querySelectorAll('#cvGrid .cvd img').length===3&&!document.querySelector('#cvGrid .cvd i')"))
            un = await pg.evaluate("document.querySelectorAll('#cvGrid .cvd b')[2].textContent")
            ok(L + 'an untitled design is called "Untitled design", not "Canva"', un in ('Untitled design', 'עיצוב ללא שם'), un)
            ok(L + 'nothing chosen yet: the bring-in buttons wait', await pg.evaluate("$('#cvImg').disabled&&!$('#cvVid')"))
            # a design comes in as it is in Canva: one press, every page decides for itself
            DONE = "$('#cvDlg').hidden||$('#cvErr').textContent!==''"
            n0 = await pg.evaluate("items.length"); await pg.click('#cvGrid .cvd >> nth=0'); await pg.click('#cvImg'); await pg.wait_for_function(DONE, timeout=90000)
            r = await pg.evaluate(f"items.slice({n0}).map(x=>[x.type,x.name.split(' · ')[1],!!x.loop,x.out||0])")
            ok(L + 'every page is its own cue, in order', [x[1] for x in r] == ['1', '2', '3', '4', '5'], r)
            ok(L + 'a page that does not move and has no sound: a picture', r[0][0] == 'image', r[0])
            ok(L + 'a page with an entrance: a video that plays once and stays on its last frame', r[1] == ['video', '2', False, 0] and await pg.evaluate(f"items[{n0}+1].onEnd!=='next'"), r[1])
            ok(L + 'a page that empties at its end stops while it is still full', r[2][0] == 'video' and 1.5 < r[2][3] < 2.62, r[2])
            ok(L + 'a page that breathes and ends where it began: loops by itself', r[3][:3] == ['video', '4', True], r[3])
            ok(L + 'a still page with sound stays a video', r[4][:3] == ['video', '5', False] or r[4][:2] == ['video', '5'], r[4])
            ok(L + 'every page was asked for once, also when Canva said "too many" for a moment', sorted(st['asked']) == [1, 2, 3, 4, 5], st['asked'])
            kept = await pg.evaluate(f"Promise.all(items.slice({n0}).map(x=>idbGet('gen:'+x.file.name).then(f=>!!f)))")
            ok(L + 'kept with the show (opens again without Canva)', all(kept), kept)
            # one page, and it breathes
            await pg.evaluate("openCanva()"); await pg.wait_for_timeout(500); n1 = await pg.evaluate("items.length")
            await pg.click('#cvGrid .cvd >> nth=1'); await pg.click('#cvImg'); await pg.wait_for_function(DONE, timeout=60000)
            r = await pg.evaluate(f"items.slice({n1}).map(x=>[x.type,x.name,!!x.loop])"); ok(L + 'a one-page animated design: one video cue, looping', r == [['video', 'Promo clip', True]], r)
            # Canva cannot make a video of one page: that page still comes in, as a picture, and Cuey says so
            st['novid'] = 3; await pg.evaluate("window.__f=[];window.__fl=flash;flash=m=>{__f.push(m);__fl(m)};openCanva()"); await pg.wait_for_timeout(500); n2 = await pg.evaluate("items.length")
            await pg.click('#cvGrid .cvd >> nth=0'); await pg.click('#cvImg'); await pg.wait_for_function(DONE, timeout=90000); r = await pg.evaluate(f"items.slice({n2}).map(x=>x.type)"); m = await pg.evaluate("__f.join('|')")
            ok(L + 'no video for one page: it comes in as a picture, and Cuey says so', r == ['image', 'video', 'image', 'video', 'video'] and ('still picture' in m or 'נכנסו כתמונה' in m), [r, m])
            # paid elements
            st['lic'] = True; await pg.evaluate("openCanva()"); await pg.wait_for_timeout(500)
            await pg.click('#cvGrid .cvd >> nth=1'); await pg.click('#cvImg'); await pg.wait_for_timeout(800)
            msg = await pg.evaluate("$('#cvErr').textContent")
            ok(L + 'paid Canva elements: says so (not a vague error)', ('paid' in msg) or ('בתשלום' in msg), msg)
            ok(L + '…and the dialog stays open to pick another', await pg.evaluate("!$('#cvDlg').hidden&&!$('#cvImg').disabled"))
            # link to Canva gone → connect again
            st['list401'] = True; await pg.evaluate("$('#cvDlg').hidden=true;openCanva()"); await pg.wait_for_timeout(600)
            ok(L + 'Canva link expired: back to "Connect Canva"', await pg.evaluate("!$('#cvConn').hidden"))
            st['list401'] = False
            # disconnect
            await pg.evaluate("openCanva()"); await pg.wait_for_timeout(500); await pg.click('#cvOut'); await pg.wait_for_timeout(300)
            ok(L + 'Disconnect Canva: forgets the link', 'disconnect' in calls and await pg.evaluate("!$('#cvConn').hidden"))
            rtl = await pg.evaluate("getComputedStyle($('#cvDlg .dbox')).direction")
            if lang == 'he': ok(L + 'Hebrew dialog is right-to-left', rtl == 'rtl', rtl)
            ok(L + 'no page errors', not errs, errs)
            await ctx.close()
        # the callback page never links anything itself; desktop answers go to the app's local listener
        ctx = await b.new_context(); hits = []; fn_calls = []
        async def fnr(r): fn_calls.append(r.request.url); await r.abort()
        async def lo(r): hits.append(r.request.url); await r.fulfill(status=200, body='ok')
        await ctx.route(re.compile(r'.*/functions/v1/.*'), fnr)
        await ctx.route(re.compile(r'^http://127\.0\.0\.1:5555/.*'), lo)
        pg = await ctx.new_page()
        await pg.goto('file://' + ROOT + '/docs/app/canva-callback.html?code=C1&state=' + 'A' * 32 + '.5555'); await pg.wait_for_timeout(800)
        ok('callback (desktop): forwards to the app on 127.0.0.1 with code + state', hits and 'code=C1' in hits[0] and 'state=' + 'A' * 32 in hits[0], hits)
        pg = await ctx.new_page()
        await pg.goto('file://' + ROOT + '/docs/app/canva-callback.html?code=C2&state=' + 'B' * 32); await pg.wait_for_timeout(800)
        ok('callback (browser): does not call the server by itself', not fn_calls, fn_calls)
        ok('callback: the one-time code is removed from the address bar', 'code=' not in pg.url, pg.url)
        # no Cuey window answers (closed / an older version open): the page finishes with this browser's own Cuey sign-in
        ctx2 = await b.new_context(); fin = []
        async def fnr2(r):
            fin.append((r.request.headers.get('authorization'), r.request.post_data)); await r.fulfill(status=200, headers={'Access-Control-Allow-Origin': '*'}, content_type='application/json', body='{"ok":true}')
        await ctx2.route(re.compile(r'.*/functions/v1/canva$'), fnr2)
        await ctx2.add_init_script("try{localStorage.setItem('cuey.sess',JSON.stringify({at:'MYTOKEN',rt:'r',exp:Date.now()+3600e3,email:'a@b.c',id:'u1'}))}catch(e){}")
        pg2 = await ctx2.new_page()
        await pg2.goto('file://' + ROOT + '/docs/app/canva-callback.html?code=C3&state=' + 'D' * 32); await pg2.wait_for_timeout(4000)
        ok('callback: no Cuey window answered → finishes with this browser\'s own sign-in', fin and fin[0][0] == 'Bearer MYTOKEN' and '"C3"' in fin[0][1], fin)
        ok('…and shows "connected"', await pg2.evaluate("document.getElementById('ic').textContent==='✓'"))
        await ctx2.close()
        await pg.goto('file://' + ROOT + '/docs/app/canva-callback.html?error=access_denied'); await pg.wait_for_timeout(300)
        ok('callback: "Not allowed" when the person said no in Canva', await pg.evaluate("document.getElementById('ic').textContent==='✋'"))
        await ctx.close()
        await b.close()
    print(f'\n{sum(res)}/{len(res)} passed')
asyncio.run(main())
