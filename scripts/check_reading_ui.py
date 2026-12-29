"""Exercise shared reading controls and compare rendered theme samples offline."""
import sys
from contextlib import nullcontext
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
VIEWS = [(320, 680), (390, 844), (834, 1194), (1194, 834), (1440, 900)]


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def reading(page, base, width):
    for path in ('blog/', 'blog/aws-architecture-iceberg-table-formats/', 'data/'):
        page.goto(base + path, wait_until='domcontentloaded')
        button = page.locator('.subnav-btn').first
        button.wait_for()
        for change in (False, True):
            if change:
                page.locator('.theme-toggle').first.click()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), path
            if path == 'blog/':
                assert 'hours of reading' in page.locator('.hero-stats').inner_text().lower()
                page.locator('.archive-news summary').click()
                assert page.locator('.archive-news').evaluate('e=>e.open')
                page.locator('.archive-news summary').click()
                button.tap() if width < 1300 else button.click()
                field = page.locator('.sub-panel .subnav-input')
                field.wait_for()
                assert field.evaluate('e=>parseFloat(getComputedStyle(e).fontSize)>=16')
                if width == 390 and change and page.context.browser.browser_type.name == 'chromium':
                    point = page.locator('.sub-head').bounding_box()
                    session = page.context.new_cdp_session(page)
                    for event, dy in [('touchStart', 0), ('touchMove', 67), ('touchEnd', None)]:
                        points = [] if dy is None else [dict(x=point['x']+20,y=point['y']+20+dy)]
                        session.send('Input.dispatchTouchEvent', dict(type=event,touchPoints=points))
                    session.detach()
                else:
                    page.locator('.sub-close').click()
                field.wait_for(state='hidden')
            elif path == 'data/':
                links = page.locator('.section-strip a')
                if links.first.is_visible():
                    assert links.count() == 6
                    assert links.evaluate_all("""links=>links.every(e=>{
                      const r=e.getBoundingClientRect();
                      return r.left>=-1 && r.right<=innerWidth+1 && e.scrollWidth<=e.clientWidth+1;
                    })"""), width
            else:
                more = page.locator('.article-more')
                more.locator('summary').click()
                more.locator('.pa-line').wait_for()
                copy = more.get_by_text('Copy link', exact=True).first
                copy.wait_for()
                page.locator('.ask-launcher').first.wait_for()
                copy.evaluate('e=>scrollBy(0,e.getBoundingClientRect().top-innerHeight+130)')
                page.wait_for_timeout(250)
                assert copy.evaluate("""e=>{
                  const a=e.getBoundingClientRect(),b=document.querySelector('.ask-launcher').getBoundingClientRect();
                  return a.right<=b.left || a.left>=b.right || a.top>=b.bottom || a.bottom<=b.top;
                }"""), width
                more.locator('summary').click()
                if width == 390:
                    page.evaluate('scrollTo(0,innerHeight*3)')
                    page.locator('#section-jumps').get_by_text('Share', exact=True).click()
                    more.locator('.jk-share').wait_for()
                    more.locator('summary').click()
                page.evaluate('scrollTo(0,0)')


def samples(page, base):
    page.goto(base, wait_until='domcontentloaded')
    for change in (False, True):
        if change:
            page.locator('.theme-toggle').first.click()
        page.locator('.pal-nav-btn').click()
        choices = page.locator('#theme-ribbon .strip button')
        choices.first.wait_for()
        assert choices.count() == 28
        clips = set()
        for choice in choices.all():
            choice.evaluate('e=>e.click()')
            page.wait_for_timeout(60)
            clips.add(page.screenshot(clip=page.locator('.pal-nav-btn').bounding_box()))
        assert len(clips) == 28, len(clips)
        page.locator('#theme-ribbon .line button').last.click()


def connect(page, base, zoom):
    # Hold scene decoding so a cached texture must appear before the artwork.
    page.add_init_script("""const decode=Image.prototype.decode;
      const hold=new Promise(r=>window.releaseScene=r);
      Image.prototype.decode=async function(){await decode.call(this);
        if(this.src.includes('pine-study'))await hold};""")
    page.goto(base+'connect/',wait_until='domcontentloaded')
    for mode in ('light','dark'):
        page.evaluate("""t=>{
          localStorage.setItem('connect.theme',JSON.stringify({t,until:Date.now()+600000}));
          localStorage.setItem('connect.mural',JSON.stringify({index:4,day:connectMaterial.today()}));
        }""", mode)
        page.reload(wait_until='domcontentloaded')
        page.locator('.mural-grain').wait_for(state='attached')
        assert page.evaluate("""t=>document.documentElement.dataset.theme===t &&
          document.documentElement.classList.contains('mural-loading') &&
          getComputedStyle(document.documentElement).backgroundImage===
          getComputedStyle(document.querySelector('.mural-grain')).backgroundImage""",mode)
        page.evaluate('releaseScene()')
        page.wait_for_function("!document.documentElement.classList.contains('mural-loading')")
        if zoom:
            session = page.context.new_cdp_session(page)
            for scale in (2, 3, 1):
                session.send('Emulation.setPageScaleFactor',dict(pageScaleFactor=scale))
                page.wait_for_function("""s=>Math.abs(visualViewport.scale-s)<.01 &&
                  document.documentElement.classList.contains('card-zoom')===(s>1) &&
                  getComputedStyle(document.querySelector('.tarmac')).filter.includes('grayscale')""",arg=scale)
            session.detach()
            clips = set()
            flight = page.locator('.flight')
            for _ in range(10):
                old = flight.get_attribute('aria-label')
                flight.tap()
                page.wait_for_function("s=>document.querySelector('.flight').ariaLabel!==s",arg=old)
                clips.add(page.screenshot(clip=dict(x=5,y=300,width=110,height=110)))
            assert len(clips)==10, len(clips)


def loading(browser, base):
    # Hold the walking script and prove the mural can finish independently.
    page = browser.new_page(viewport=dict(width=390, height=844), has_touch=True,
                            is_mobile=True, service_workers='block', ignore_https_errors=True)
    page.set_default_timeout(12000)
    seen, held = [], []
    page.on('request', lambda req: seen.append(req.url.split('?')[0]))
    page.route('**/wednesday/meet.js*', lambda route: held.append(route))
    page.goto(base+'connect/', wait_until='commit')
    page.wait_for_function("""document.querySelector('.mural-grain') &&
        !document.documentElement.classList.contains('mural-loading')""")
    assert held, 'expected the deferred walking script'
    held[0].continue_()
    page.wait_for_load_state()
    for name in ('rear', 'robot'):
        assert base+'wednesday/'+name+'.png' not in seen, name
        assert base+'wednesday/'+name+'.webp' in seen, name
    assert seen.count(base+'connect/pine-study.webp') == 1
    page.close()

    for saver in (False, True):
        page = browser.new_page(viewport=dict(width=390, height=844), has_touch=True,
                                is_mobile=True, service_workers='block', ignore_https_errors=True)
        page.add_init_script("""Object.defineProperty(navigator,'connection',
          {value:{effectiveType:'4g',saveData:%s}});
          window.requestIdleCallback=fn=>setTimeout(fn,0);""" % str(saver).lower())
        with page.expect_request(base+'connect/pine-study.webp') if not saver else nullcontext():
            page.goto(base)
        page.wait_for_timeout(250)
        hints = page.locator('link[rel=prefetch][href="/connect/"]').count()
        assert hints == int(not saver), (saver, hints)
        page.close()


def run(base):
    with sync_playwright() as p:
        for engine in (p.chromium, p.webkit):
            browser = engine.launch()
            if engine == p.chromium:
                loading(browser, base)
            for width, height in VIEWS:
                print(engine.name, width, flush=True)
                page = browser.new_page(viewport=dict(width=width,height=height),
                    has_touch=width<1300,is_mobile=width<1300,reduced_motion='reduce',
                    service_workers='block',ignore_https_errors=True)
                page.set_default_timeout(12000)
                if '127.0.0.1' in base:
                    page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(base) else r.abort())
                reading(page,base,width)
                if width==390 and engine==p.chromium:
                    samples(page,base)
                if width in (390,834,1440):
                    page.unroute_all()
                    connect(page,base,width==390 and engine==p.chromium)
                page.close()
            browser.close()


if __name__ == '__main__':
    if '--live' in sys.argv:
        run('https://jayanthkatta.com/')
    else:
        with ThreadingHTTPServer(('127.0.0.1',0), partial(Handler,directory=str(ROOT))) as server:
            Thread(target=server.serve_forever,daemon=True).start()
            try:
                run('http://127.0.0.1:%d/' % server.server_port)
            finally:
                server.shutdown()
