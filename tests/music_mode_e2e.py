"""Music mode: a second way to draw the SAME cue list. The heart of it: switching back and forth never changes the show and never touches what plays."""
import asyncio, os, json
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = 'file://' + os.path.join(ROOT, 'app', 'cuey.html') + '?nosplash&notour'
FX = os.path.join(ROOT, 'tests', 'fixtures')
import wave, struct, math, tempfile
TMP = tempfile.mkdtemp()
def tone(name, sec, f=330):
    p = os.path.join(TMP, name); w = wave.open(p, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
    w.writeframes(b''.join(struct.pack('<h', int(12000 * math.sin(i * f * 6.283 / 8000) * (.3 + .7 * abs(math.sin(i / 9000))))) for i in range(int(sec * 8000)))); w.close(); return p
fails = []; n = [0]
def ok(name, cond, extra=''):
    n[0] += 1; print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else '  ' + str(extra)[:300]))
    if not cond: fails.append(name)
SNAP = "JSON.stringify([showData0(),cur,Object.keys(groups).length])".replace('showData0()', "(()=>{const d=showData0();delete d.saved;return d})()")

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        for lang in ('en', 'he'):
            L = f'[{lang}] '
            ctx = await b.new_context(viewport={'width': 1440, 'height': 860}); pg = await ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(APP); await pg.wait_for_timeout(500); await pg.evaluate(f"setLang('{lang}')")
            for f in (os.path.join(FX, 'red.png'), tone('dance1.wav', 20), tone('dance2.wav', 12, 440), os.path.join(FX, 'v.webm'), os.path.join(FX, 'blue.png')):
                await pg.set_input_files('#fileIn', f); await pg.wait_for_timeout(450)
            ok(L + 'the regular view is the default and has no sound tools on the rows', await pg.evaluate("!mm&&!document.querySelector('.mmx')&&getComputedStyle($('#mmFade')).display==='none'"))
            ok(L + 'five cues in the list', await pg.evaluate("items.length") == 5)
            base = await pg.evaluate(SNAP); dirty0 = await pg.evaluate("isDirty()")
            await pg.click('#mmBtn'); await pg.wait_for_timeout(300)
            ok(L + 'Music mode on: the same show, not one field different', await pg.evaluate(SNAP) == base and await pg.evaluate("mm"))
            await pg.wait_for_function("items.filter(mmCan).every(i=>mmInfo(i)&&mmInfo(i).st==='done')", timeout=30000)
            r = await pg.evaluate("[...document.querySelectorAll('#list .item')].map(d=>[!!d.querySelector('.mmx'),d.querySelectorAll('.mmf input').length])")
            ok(L + 'songs and the video get the sound tools, slides stay simple rows', r == [[False, 0], [True, 4], [True, 4], [True, 4], [False, 0]], r)
            r = await pg.evaluate("[!!mmInfo(items[1]).peaks,!!mmInfo(items[1]).frames,!!mmInfo(items[3]).frames,Math.round(mmDur(items[1]))]")
            ok(L + 'a song shows its real sound, a video shows frames', r == [True, False, True, 20], r)
            r = await pg.evaluate("(()=>{const l=$('#list').getBoundingClientRect(),g=$('#go').getBoundingClientRect(),v=$('#pvNow').getBoundingClientRect(),ids=['take','back','go','frz','mmFade','mvol','pp','seek','openOut'];return [l.width>1300,g.bottom<=innerHeight,v.width>150&&v.width<300,getComputedStyle($('#pvNext')).display,ids.every(i=>{const q=$('#'+i).getBoundingClientRect();return q.width>5&&q.left>=0&&q.right<=innerWidth&&q.bottom<=innerHeight})]})()")
            ok(L + 'wide list, small PROGRAM, every control still there', r == [True, True, True, 'none', True], r)
            # typing times
            f = lambda i, k: f"#list .item:nth-child({i + 1}) [data-m={k}]"
            await pg.fill(f(1, 'in'), '0:03'); await pg.keyboard.press('Enter'); await pg.fill(f(1, 'out'), '15.5'); await pg.keyboard.press('Enter'); await pg.fill(f(1, 'fi'), '2'); await pg.keyboard.press('Enter'); await pg.fill(f(1, 'fo'), '3'); await pg.keyboard.press('Enter')
            r = await pg.evaluate("[items[1].in,items[1].out,items[1].fi,items[1].fo,cur]"); ok(L + 'typed IN, OUT, fade in and fade out are kept, and nothing went live', r == [3, 15.5, 2, 3, -1], r)
            r = await pg.input_value(f(1, 'out')); ok(L + 'the field shows the time nicely', r == '00:15.5', r)
            await pg.fill(f(1, 'in'), 'abc'); await pg.keyboard.press('Enter'); ok(L + 'nonsense in a field changes nothing', await pg.evaluate("items[1].in") == 3 and await pg.input_value(f(1, 'in')) == '00:03')
            await pg.fill(f(1, 'in'), '99'); await pg.keyboard.press('Enter'); r = await pg.evaluate("[items[1].in,items[1].out]"); ok(L + 'IN can never pass OUT', r[0] < r[1], r); await pg.evaluate("items[1].in=3;mmSync(items[1])")
            await pg.fill(f(1, 'in'), '7'); await pg.keyboard.press('Escape'); ok(L + 'Esc in a field cancels', await pg.evaluate("items[1].in") == 3)
            # dragging an edge
            async def drag(i, h, frac):
                q = await pg.evaluate(f"(()=>{{const d=document.querySelectorAll('#list .item')[{i}],a=d.querySelector('.mmh.{h}').getBoundingClientRect(),x=d.querySelector('.mmx').getBoundingClientRect();return [a.left+a.width/2,a.top+20,x.left,x.width]}})()")
                await pg.mouse.move(q[0], q[1]); await pg.mouse.down(); await pg.mouse.move(q[2] + q[3] * frac, q[1], steps=6); await pg.mouse.up()
            await drag(2, 'out', .5); r = await pg.evaluate("[items[2].out,cur,items.map(i=>i.name).join()]"); ok(L + 'dragging the right edge trims OUT; the cue does not go live and does not move', abs(r[0] - 6) < .3 and r[1] == -1, r)
            await drag(2, 'in', .25); r = await pg.evaluate("items[2].in"); ok(L + 'dragging the left edge trims IN', abs(r - 3) < .3, r)
            q = await pg.evaluate("(()=>{const x=document.querySelectorAll('#list .item')[2].querySelector('.mmx').getBoundingClientRect();return [x.left+x.width*.4,x.top+25]})()")
            await pg.mouse.click(*q); await pg.wait_for_timeout(150); ok(L + 'a click on the sound picture of a waiting cue does not start it', await pg.evaluate("cur") == -1)
            # playing, fades by themselves
            await pg.evaluate("show(1)"); v0 = await pg.evaluate("slideAudio.volume"); await pg.wait_for_timeout(1000); v1 = await pg.evaluate("slideAudio.volume"); await pg.wait_for_timeout(1700); v2 = await pg.evaluate("slideAudio.volume")
            ok(L + 'fade in: silent at IN, rising, then full', v0 < .05 and v0 < v1 < .9 and v2 > .98, [v0, v1, v2])
            # the switch, in the middle of a song
            st = "[cur,slideAudio.paused,slideAudio.src,+slideAudio.volume.toFixed(2)]"; a = await pg.evaluate(st); t0 = await pg.evaluate("slideAudio.currentTime"); s0 = await pg.evaluate(SNAP); await pg.evaluate("window.__a=slideAudio")
            jumps = 0
            for _ in range(10):
                await pg.click('#mmBtn'); await pg.wait_for_timeout(120)
            t1 = await pg.evaluate("slideAudio.currentTime")
            ok(L + 'ten switches while a song plays: the same player, still playing, no jump', await pg.evaluate(st) == a and await pg.evaluate("window.__a===slideAudio") and 0.8 < t1 - t0 < 4, [a, t0, t1])
            ok(L + '…and the show is exactly the same', await pg.evaluate(SNAP) == s0)
            await pg.evaluate("slideAudio.currentTime=14"); await pg.wait_for_timeout(300); v = await pg.evaluate("slideAudio.volume"); ok(L + 'fade out: the sound is on its way down before OUT', .02 < v < .6, v)
            await pg.wait_for_function("slideAudio.paused", timeout=6000); ok(L + 'the song stops at OUT and waits for GO', await pg.evaluate("cur===1&&slideAudio.currentTime>=15.4"))
            await pg.keyboard.press('Space'); await pg.wait_for_timeout(500); r = await pg.evaluate("[cur,slideAudio.volume,Math.abs(slideAudio.currentTime-items[2].in)<1.5]"); ok(L + 'GO: the next song starts at its IN, at full level', r[0] == 2 and r[1] > .98 and r[2], r)
            ok(L + 'a song shows black on the screen, not a picture', await pg.evaluate("[...document.querySelectorAll('#nowStage .ly img')].some(i=>i.src===BLACK_PNG)"))
            r = await pg.evaluate("[...document.querySelectorAll('#list .fdb')].filter(b=>b.offsetParent).length"); ok(L + 'one fade button only: the rows have none here', r == 0, r)
            await pg.evaluate("window.__o=items[2].out;items[2].out=undefined;items[2].fo=1"); await pg.click('#mmFade'); await pg.wait_for_timeout(500); a1 = await pg.evaluate("slideAudio.volume"); await pg.wait_for_timeout(900); a2 = await pg.evaluate("slideAudio.volume")
            ok(L + 'FADE OUT takes the playing song down, in the time set on its row', .02 < a1 < .95 and a2 < .01, [a1, a2])
            F = "[slideAudio.paused,+slideAudio.volume.toFixed(2),+slideAudio.currentTime.toFixed(1),$('#mmFade').textContent,cur]"; r = await pg.evaluate(F); T = await pg.evaluate("[t('mm_fade'),t('mm_down')]"); ok(L + '…and stops it there; the button turns to FADE IN', r[0] and r[3] == T[1] and r[4] == 2, r)
            await pg.wait_for_timeout(1200); await pg.click('#mmFade'); await pg.wait_for_timeout(350); b1 = await pg.evaluate(F); await pg.wait_for_timeout(1300); b2 = await pg.evaluate(F)
            ok(L + 'FADE IN goes on from the same point and comes up to full level', not b1[0] and abs(b1[2] - r[2]) < 1 and b1[1] < .8 and b2[1] > .95 and b2[3] == T[0], [r, b1, b2])
            await pg.click('#mmFade'); await pg.wait_for_timeout(500); c1 = await pg.evaluate(F); await pg.click('#mmFade'); await pg.wait_for_timeout(1300); c2 = await pg.evaluate(F); ok(L + 'a press in the middle turns the fade round, the song never stops', not c1[0] and c1[1] < .9 and not c2[0] and c2[1] > .95, [c1, c2])
            await pg.evaluate("slideAudio.currentTime=3"); await pg.click('#mmFade'); await pg.wait_for_timeout(450); a1 = await pg.evaluate(F + ".concat($('#mmFade').classList.contains('mv'))"); await pg.wait_for_timeout(1100); a2 = await pg.evaluate(F + ".concat($('#mmFade').classList.contains('mv'))"); await pg.click('#mmFade'); await pg.wait_for_timeout(400); a3 = await pg.evaluate(F + ".concat($('#mmFade').classList.contains('mv'))"); await pg.wait_for_timeout(1200); a4 = await pg.evaluate(F + ".concat($('#mmFade').classList.contains('mv'))")
            ok(L + 'the name changes only when the fade is over, both ways', [a1[3], a1[5], a2[3], a2[5], a3[3], a3[5], a4[3], a4[5]] == [T[0], True, T[1], False, T[1], True, T[0], False], [a1, a2, a3, a4])
            await pg.click('#mmFade'); await pg.wait_for_timeout(1500); await pg.click('#pp'); await pg.wait_for_timeout(1200); r = await pg.evaluate(F); ok(L + 'PLAY after a fade out: back to full level within a second, never silent', not r[0] and r[1] > .95 and r[3] == T[0], r)
            await pg.evaluate("slideAudio.currentTime=4"); await pg.click('#mmFade'); await pg.wait_for_timeout(1500); await pg.click('#mmBtn'); await pg.wait_for_timeout(200); r1 = await pg.evaluate(F); await pg.click('#pp'); await pg.wait_for_timeout(1200); r2 = await pg.evaluate(F); await pg.click('#mmBtn'); ok(L + 'faded out, back to the regular view, PLAY: the sound is there', r1[0] and not r2[0] and r2[1] > .95, [r1, r2])
            await pg.evaluate("items[2].onEnd='next';slideAudio.currentTime=4"); await pg.wait_for_timeout(200); await pg.click('#mmFade'); await pg.wait_for_timeout(1500); await pg.wait_for_timeout(1500); r = await pg.evaluate(F); ok(L + 'faded out with "next by itself" on: it waits', r[0] and r[4] == 2, r); await pg.evaluate("show(2)"); await pg.wait_for_timeout(300); await pg.evaluate("slideAudio.currentTime=slideAudio.duration-.7"); await pg.wait_for_timeout(100); await pg.click('#mmFade'); await pg.wait_for_timeout(1800); r = await pg.evaluate(F); ok(L + 'the song runs out in the middle of the fade out: the next one waits for GO', r[4] == 2 and r[3] == T[0], r); await pg.evaluate("items[2].onEnd='hold';items[2].out=window.__o;items[2].fo=undefined;show(2)"); await pg.wait_for_timeout(300); r = await pg.evaluate(F); ok(L + 'a new start is always at full level', not r[0] and r[1] > .95 and r[3] == T[0], r)
            await pg.evaluate("slideAudio.currentTime=3"); await pg.click('#pp'); await pg.wait_for_timeout(400); r1 = await pg.evaluate(F); await pg.evaluate("items[2].fi=1"); await pg.click('#mmFade'); await pg.wait_for_timeout(250); r2 = await pg.evaluate(F); await pg.wait_for_timeout(1200); r3 = await pg.evaluate(F); await pg.evaluate("items[2].fi=undefined"); ok(L + 'stopped with PLAY: the button says FADE IN, and brings it back with a fade', r1[0] and r1[3] == T[1] and not r2[0] and r2[1] < .8 and r3[1] > .95 and r3[3] == T[0], [r1, r2, r3])
            await pg.evaluate("items[2].out=0;items[2].fo=5;show(2)"); await pg.wait_for_timeout(300); await pg.evaluate("slideAudio.currentTime=6.5"); await pg.click('#mmFade'); await pg.wait_for_function("slideAudio.paused", timeout=8000); await pg.evaluate("slideAudio.currentTime=8"); await pg.click('#mmFade'); mx = 0
            for _ in range(20): await pg.wait_for_timeout(100); mx = max(mx, await pg.evaluate("slideAudio.volume"))
            ok(L + "FADE IN inside the song's own fade-out tail: the song is really heard", mx > .9, mx); await pg.evaluate("items[2].fo=undefined;show(2)"); await pg.wait_for_timeout(200)
            await pg.click('#mmFade'); await pg.wait_for_function("slideAudio.paused", timeout=8000); await pg.click('#mmBtn'); await pg.evaluate("document.querySelectorAll('#list .item')[2].querySelector('[data-k=fade]').click()"); await pg.wait_for_timeout(3400); r = await pg.evaluate(F); await pg.click('#mmBtn'); ok(L + "faded out, then the regular view: the cue's own fade button brings it back", not r[0] and r[1] > .95, r)
            ok(L + 'nothing to fade: the button is dimmed', await pg.evaluate("(()=>{const a=$('#mmFade').classList.contains('off');cueDone=true;fadeUI();const b=$('#mmFade').classList.contains('off');cueDone=false;fadeUI();return !a&&b})()"))
            r = await pg.evaluate("(()=>{const d=()=>getComputedStyle($('#blk')).display,a=d();setBlack(true);const b=d();setBlack(false);return [a,b,d()]})()"); ok(L + 'no BLACK here; if black is on, the button is there to lift it', r[0] == 'none' and r[1] != 'none' and r[2] == 'none', r)
            # OUT on the cue that plays
            await pg.evaluate("items[2].out=0;items[2].in=0;show(2)"); await pg.wait_for_timeout(300); await pg.evaluate("slideAudio.currentTime=6"); await pg.wait_for_timeout(200); await drag(2, 'out', .1); await pg.wait_for_timeout(100)
            r = await pg.evaluate("[items[2].out>slideAudio.currentTime,slideAudio.paused,cur]"); ok(L + 'dragging OUT behind the playing point does not cut the song off', r == [True, False, 2], r)
            await pg.evaluate("items[2].out=0;mmSync(items[2])"); q = await pg.evaluate("(()=>{const x=document.querySelectorAll('#list .item')[2].querySelector('.mmx').getBoundingClientRect();return [x.left+x.width*.75,x.top+25]})()")
            t0 = await pg.evaluate("slideAudio.currentTime"); await pg.mouse.click(*q); await pg.wait_for_timeout(500); r = await pg.evaluate("[cur,slideAudio.currentTime]"); ok(L + 'one click on the picture of the playing song does not throw it anywhere', r[0] == 2 and 0 <= r[1] - t0 < 1.5, [t0, r])
            await pg.mouse.dblclick(*q); await pg.wait_for_timeout(150); r = await pg.evaluate("[cur,slideAudio.currentTime]"); ok(L + 'a double click jumps there', r[0] == 2 and 8.5 < r[1] < 10, r)
            # what the blind tester found, 28.12
            for sel in ('.mmf', '.ctl'):
                q2 = await pg.evaluate("(s=>{const d=document.querySelectorAll('#list .item')[1],a=d.querySelector(s).getBoundingClientRect(),b=d.getBoundingClientRect();return [a.left+a.width*.6,b.bottom-3]})('" + sel + "')"); await pg.mouse.click(*q2); await pg.wait_for_timeout(350); ok(L + 'a miss under the controls (' + sel + ') of another row starts nothing', await pg.evaluate("cur") == 2)
            r = await pg.evaluate("(()=>{const it=items[1],s=[it.in,it.out,it.fi,it.fo];it.in=0;it.out=0;const D=mmDur(it);mmType(it,'in',String(D+60));const a=it.in;it.in=5;mmType(it,'out','2');const b=it.out;mmType(it,'in','3');const c=it.in;[it.in,it.out,it.fi,it.fo]=s;mmSync(it);return [a,b,c]})()"); ok(L + 'IN after the end / OUT before IN are refused, a good value is taken', r == [0, 0, 3], r)
            r = await pg.evaluate("[envLen({fi:10,fo:10},6),envLen({fi:2,fo:3},20),envLen({},9)]"); ok(L + 'fades longer than the cue are shortened to fit', r == [[3, 3], [2, 3], [0, 0]], r)
            r = await pg.evaluate("(()=>{const n=$('#nudge');n.hidden=false;const a=n.getBoundingClientRect(),b=document.querySelector('section').getBoundingClientRect();n.hidden=true;return a.bottom<=b.top+1})()"); ok(L + 'the account message never covers the show buttons', r)
            # leaving a field by pressing GO
            await pg.click(f(3, 'fo')); await pg.keyboard.type('1'); await pg.click('#go'); await pg.wait_for_timeout(500); r = await pg.evaluate("[cur,items[3].fo]"); ok(L + 'typing and then pressing GO: the value is kept and GO works on the first press', r == [3, 1], r)
            # typing survives a redraw
            await pg.click(f(1, 'fo')); await pg.keyboard.type('5'); await pg.evaluate("render()"); await pg.keyboard.type('.5'); await pg.keyboard.press('Enter'); r = await pg.evaluate("items[1].fo"); ok(L + 'a redraw in the middle of typing loses nothing', r == 5.5, r)
            # video cue: switch while it plays
            await pg.evaluate("items[3].fo=undefined;items[3].loop=true;show(3)"); await pg.wait_for_timeout(500); await pg.evaluate("window.__m=pvStage.media"); 
            for _ in range(6): await pg.click('#mmBtn'); await pg.wait_for_timeout(120)
            r = await pg.evaluate("[pvStage.media===window.__m,window.__m.paused,cur]"); ok(L + 'six switches while a video plays: the same video keeps playing', r == [True, False, 3], r)
            # BLACK, FREEZE, TAKE, ticks, slide show, right click, order
            await pg.keyboard.press('b'); x = await pg.evaluate("blackOn"); await pg.click('#mmBtn'); y = await pg.evaluate("blackOn"); await pg.click('#mmBtn'); z = await pg.evaluate("[blackOn,mm]"); ok(L + 'BLACK stays on through the switch', x and y and z == [True, True], [x, y, z]); await pg.keyboard.press('b')
            await pg.evaluate("sel.add(items[0].id);sel.add(items[4].id);render()"); await pg.click('#mmBtn'); r = await pg.evaluate("sel.size"); await pg.click('#mmBtn'); ok(L + 'ticked cues stay ticked', r == 2 and await pg.evaluate("sel.size") == 2)
            await pg.click('#ssMake'); await pg.wait_for_timeout(300); r = await pg.evaluate("[Object.keys(groups).length,mm,document.querySelectorAll('#list .item.grpc').length]"); ok(L + 'a slide show can be made here too', r == [1, True, 1], r)
            s1 = await pg.evaluate(SNAP); await pg.click('#mmBtn'); await pg.click('#mmBtn'); ok(L + '…and it survives the switch', await pg.evaluate(SNAP) == s1)
            await pg.click('#list .item.mmav .name', button='right'); await pg.wait_for_timeout(200); ok(L + 'the right-click menu opens on a wide row', await pg.evaluate("[...document.querySelectorAll('body *')].some(e=>e.offsetParent&&/^(Duplicate cue|שכפול קיו|שכפל קיו)/.test(e.textContent.trim())&&e.children.length<3)")); await pg.keyboard.press('Escape'); await pg.mouse.click(5, 300)
            # save → open, in the other view
            d = await pg.evaluate("JSON.stringify(showData0())"); c = [q for q in json.loads(d)['cues'] if q['file'].startswith('dance1')][0]; ok(L + 'the fades are saved with the show', c.get('fi') == 2 and c.get('fo') == 5.5, c.get('fi'))
            c = [q for q in json.loads(d)['cues'] if q['file'].startswith('dance2')][0]; ok(L + 'a cue without fades is saved as before (older versions read the file)', 'fi' not in c and 'fo' not in c)
            r = await pg.evaluate("(()=>{const i=items.find(x=>x.fi);const c=cloneCue(i);return [c.fi,c.fo]})()"); ok(L + 'a copy of a cue keeps its fades', r == [2, 5.5], r)
            r = await pg.evaluate("(async()=>{const d=showData0(),fs=items.map(i=>i.file);const c=d.cues.find(q=>q.fi);return [c.fi,c.fo,/fi:c\\.fi/.test([...document.scripts].map(s=>s.textContent).join(''))]})()"); ok(L + 'opening a show reads the fades back', r == [2, 5.5, True], r)
            # always opens in the regular view, also for someone whose older version remembered Music mode
            await pg.evaluate("localStorage.setItem('cuey.mm','1')"); await pg.reload(); await pg.wait_for_timeout(600); r = await pg.evaluate("[mm,document.body.classList.contains('mm'),$('#mmBtn').getAttribute('aria-pressed')]"); ok(L + 'opened again: the regular view', r == [False, False, 'false'], r)
            ok(L + 'the regular view keeps its own fade button', await pg.evaluate("getComputedStyle($('#mmFade')).display==='none'"))
            await pg.set_viewport_size({'width': 1100, 'height': 700}); await pg.set_input_files('#fileIn', [os.path.join(TMP, 'dance1.wav')]); await pg.click('#mmBtn'); await pg.wait_for_timeout(700)
            r = await pg.evaluate("(()=>{const d=document.querySelector('#list .item'),c=d.querySelector('.ctl').getBoundingClientRect(),x=d.querySelector('.mmx').getBoundingClientRect(),m=$('#mvol').getBoundingClientRect();return [x.width>=110,[...d.querySelectorAll('.ctl button')].every(b=>b.getBoundingClientRect().right<=innerWidth-8),m.right<=innerWidth,d.scrollWidth<=d.clientWidth+1]})()"); ok(L + 'the smallest window: nothing runs off the edge', all(r), r)
            ok(L + 'no page errors', not errs, errs[:3]); await ctx.close()
        await b.close()
    print(f'\n{n[0] - len(fails)}/{n[0]} passed')
asyncio.run(main())
