import sys; sys.path.insert(0,__file__.rsplit('/',1)[0])
import rating_email as tpl
from playwright.sync_api import sync_playwright
D='/home/claude/siteclean/docs/'; t='11111111-1111-4111-8111-111111111111'
calls=[]
def h(r):
    u=r.request.url
    if u.startswith('https://cuey.live/'):
        p=u[18:].split('#')[0]; p=p+'index.html' if p.endswith('/') else p
        return r.fulfill(path=D+p)
    if '/rpc/' in u:
        calls.append((u.split('/')[-1],r.request.post_data)); 
        return r.fulfill(status=mode['s'],body='"%s"'%mode['r'],content_type='application/json',headers={'access-control-allow-origin':'*','access-control-allow-headers':'*'})
    r.abort()
mode={'s':200,'r':'ok'}
with sync_playwright() as p:
    b=p.chromium.launch()
    for n,w in (('m',320),('d',760)):
        c=b.new_context(viewport={'width':w,'height':800},device_scale_factor=1.5); c.route('**/*',h); g=c.new_page()
        g.set_content(tpl.H.replace('{{T}}',t)); g.wait_for_timeout(400); print(n,'overflow',g.evaluate('document.documentElement.scrollWidth')-w)
        g.screenshot(path=f'/tmp/g/e_{n}.png',full_page=True)
        if n=='m':
            href=g.eval_on_selector_all('td.c a','a=>a.map(x=>x.href)'); c.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>false})"); g2=c.new_page()
            g2.goto(href[1]); g2.wait_for_function("document.getElementById('h').textContent.includes('saved')"); assert len(calls)==1 and '"s":2' in calls[0][1]
            g2.screenshot(path='/tmp/g/r1.png'); print('overflow',g2.evaluate('document.documentElement.scrollWidth')-w)
            g2.click('#stars button:nth-child(4)'); g2.wait_for_timeout(200); assert '"s":4' in calls[-1][1]
            mode['s']=500; g2.fill('#note','hello'); g2.click('#send'); g2.wait_for_selector('#err:visible'); mode['s']=200
            g2.click('#send'); g2.wait_for_selector('#done:visible'); assert 'hello' in calls[-1][1]; g2.screenshot(path='/tmp/g/r2.png')
            g3=c.new_page(); g3.goto('https://cuey.live/rate/#t='+t+'&off=1'); g3.screenshot(path='/tmp/g/r3.png'); g3.click('#offGo'); g3.wait_for_selector('#done:visible')
            g4=c.new_page(); g4.goto('https://cuey.live/rate/'); assert g4.is_visible('#bad'); print(calls)
    b.close()
from PIL import Image
f=[Image.open(f'/tmp/g/{x}.png') for x in ('e_m','e_d','r1','r2','r3')]
W=sum(i.width for i in f)+80; c=Image.new('RGB',(W,max(i.height for i in f)),'#777'); x=0
for i in f: c.paste(i,(x,0)); x+=i.width+20
c.save('/tmp/g/all.png')
