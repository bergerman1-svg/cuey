"""Music on a slide plays once; the loop button on the row makes it go round (Avi, 29.12). Shows saved before the button existed keep looping."""
import asyncio, io, json, math, os, struct, sys, wave
from playwright.async_api import async_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); FX = os.path.join(ROOT, 'tests', 'fixtures')
res = []
def ok(n, c, extra=''):
    res.append(bool(c)); print(('PASS ' if c else 'FAIL ') + n + (f'  -> {str(extra)[:300]}' if extra != '' and not c else ''))
def tone(sec):
    b = io.BytesIO(); w = wave.open(b, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000)
    w.writeframes(b''.join(struct.pack('<h', int(9000 * math.sin(i / 4))) for i in range(int(8000 * sec)))); w.close(); return b.getvalue()
S = "[slideAudio.loop,slideAudio.paused,slideAudio.ended,cur]"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--allow-file-access-from-files', '--autoplay-policy=no-user-gesture-required'])
        for lang in ('en', 'he'):
            L = f'[{lang}] '; pg = await (await b.new_context(viewport={'width': 1440, 'height': 900})).new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto('file://' + ROOT + f'/app/cuey.html?nosplash&notour&lang={lang}'); await pg.set_input_files('#fileIn', [os.path.join(FX, n) for n in ('red.png', 'green.png')]); await pg.wait_for_timeout(900)
            await pg.evaluate("a=>{window.__f=new File([new Uint8Array(a)],'bed.wav',{type:'audio/wav'})}", list(tone(1.5)))
            B = "document.querySelectorAll('#list .item')[0].querySelector('[data-k=aloop]')"
            ok(L + 'no loop button on a slide without music', await pg.evaluate(f"!{B}"))
            await pg.evaluate("setAudio(items[0],__f)"); ok(L + 'a slide with music has the button, off', await pg.evaluate(f"{B}&&{B}.getAttribute('aria-pressed')==='false'&&{B}.offsetWidth>0"))
            await pg.evaluate("show(0)"); await pg.wait_for_timeout(500); r1 = await pg.evaluate(S); await pg.wait_for_timeout(1800); r2 = await pg.evaluate(S)
            ok(L + 'the music plays once and stops; the slide stays', not r1[0] and not r1[1] and r2[2] and r2[3] == 0, [r1, r2])
            await pg.evaluate("toggleFreeze()"); await pg.wait_for_timeout(200); r = await pg.evaluate(S + ".concat(frozen)"); await pg.evaluate("toggleFreeze()"); await pg.wait_for_timeout(200); q = await pg.evaluate(S + ".concat(frozen)")
            ok(L + 'FREEZE after the music is over never starts it again', r[1] and r[4] and q[1] and not q[4], [r, q])
            await pg.evaluate(f"{B}.click()"); await pg.evaluate("show(0,true)"); await pg.wait_for_timeout(2300); r = await pg.evaluate(S)
            ok(L + 'button on: it goes round', r[0] and not r[1] and await pg.evaluate(f"{B}.getAttribute('aria-pressed')==='true'"), r)
            await pg.evaluate(f"{B}.click()"); await pg.wait_for_timeout(1900); r = await pg.evaluate(S); ok(L + 'switched off while it plays: it ends at the end of this round', r[2], r)
            # faded out in Music mode and run out: PLAY is heard
            await pg.evaluate("mmSet(true);show(0,true)"); await pg.wait_for_timeout(700); await pg.click('#mmFade'); await pg.wait_for_function("slideAudio.ended||slideAudio.paused", timeout=6000); await pg.wait_for_timeout(300)
            r = await pg.evaluate("[slideAudio.ended,$('#mmFade').classList.contains('off')]"); await pg.click('#pp'); await pg.wait_for_timeout(500); v = await pg.evaluate("[slideAudio.paused,slideAudio.volume]")
            ok(L + 'music that ran out in the middle of a fade out: the button is dimmed, PLAY is heard at full level', r == [True, True] and not v[0] and v[1] > .95, [r, v]); await pg.evaluate("mmSet(false)")
            # Edit has the same switch
            await pg.evaluate("items[0].aloop=false;openEdit(items[0])"); await pg.wait_for_timeout(200); await pg.click('#edBox input[data-f=aloop]'); await pg.click('#edOk'); r = [await pg.evaluate("items[0].aloop"), await pg.evaluate(f"{B}.getAttribute('aria-pressed')")]; ok(L + 'the same switch in Edit', r == [True, 'true'], r)
            # saved with the show; an old show keeps looping
            await pg.evaluate("items[0].aloop=false"); d = await pg.evaluate("JSON.stringify(showData0().cues.map(c=>[c.audio,c.aloop]))"); await pg.evaluate("items[0].aloop=true"); d2 = await pg.evaluate("showData0().cues[0].aloop")
            ok(L + 'the switch is saved with the show', json.loads(d)[0] == ['bed.wav', False] and d2 is True, [d, d2])
            await pg.evaluate("(async()=>{for(const i of items)await keepGen(i.file);await keepGen(__f)})()")
            for name, val, want in (('off', 'false', False), ('on', 'true', True), ('old show, no switch', 'undefined', True)):
                r = await pg.evaluate("async v=>{const d=showData0();d.cues[0].aloop=v==='undefined'?undefined:v==='true';savedFp=showFp();await loadShowFromText(JSON.stringify(d));await new Promise(r=>setTimeout(r,500));return items[0].aloop}", val)
                ok(L + f'opened again: {name}', r is want, r)
            ok(L + 'no page errors', not errs, errs[:3]); await pg.close()
        await b.close()
    print(f'\n{sum(res)}/{len(res)} passed'); sys.exit(0 if all(res) else 1)
asyncio.run(main())
