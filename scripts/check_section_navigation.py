"""Touch regression test. Serve the site locally, then pass its base URL."""
import sys
from playwright.sync_api import sync_playwright, expect


def check(page, base):
    for path, selector in [
        ('intelligence/ai', '#models tbody tr:visible'),
        ('data', '#pn-list > a'),
        ('intelligence/whats-new', '#list .item'),
        ('intelligence/clouds', None),
        ('intelligence', None),
    ]:
        page.goto(f'{base}/{path}/', wait_until='domcontentloaded', timeout=60000)
        page.add_style_tag(content='html {scroll-behavior:auto!important}')
        nav = page.locator('.section-strip a')
        expect(nav.first).to_be_visible()
        if selector:
            expect(page.locator(selector)).to_have_count(5)
        if path.endswith('/ai'):
            expect(page.locator('#shipped li:visible')).to_have_count(5)
            page.locator('#model-more button').tap()
            assert page.locator(selector).count() > 5
            page.locator('#model-more button').tap()
            expect(page.locator(selector)).to_have_count(5)
            page.locator('.ai-pill[data-v=OpenAI]').tap()
            page.locator('#ai-q').fill('openai')
        if path == 'data':
            page.locator('#pn-more').tap()
            expect(page.locator(selector)).to_have_count(20)
            page.locator('#pn-form [name=sort]').select_option('old')
            page.locator('#pn-form [name=query]').fill('data')
        if path.endswith('whats-new'):
            page.locator('#more').tap()
            expect(page.locator(selector)).to_have_count(30)
            nav.first.tap()
            expect(page.locator('#news-filters')).to_be_visible()
            page.locator('#f-cloud').select_option('azure')
            page.locator('#news-filters .filter-title button').tap()
            page.locator('#q').fill('azure')
        query = page.evaluate('location.search')
        if selector:
            assert query
        # Check ordinary taps with motion enabled as well as the reduced-motion
        # disclosure checks below. A full-page transition would include the bar.
        page.emulate_media(reduced_motion="no-preference")
        page.evaluate("""() => {
            window.stripTransitions = 0;
            if (document.startViewTransition) {
                const start = document.startViewTransition.bind(document);
                document.startViewTransition = (...args) => {
                    window.stripTransitions++;
                    return start(...args);
                };
            }
        }""")
        for link in reversed(nav.all()):
            link.tap()
            if link.get_attribute('href') == '#filters':
                expect(page.locator('#news-filters')).to_be_visible()
                expect(page.locator('#f-cloud')).to_have_value('azure')
                page.keyboard.press('Escape')
                expect(page.locator('#news-filters')).to_be_hidden()
                continue
            expect(link).to_have_attribute("aria-current", "location")
            offset = link.evaluate("""el => {
                const bar = el.parentElement;
                return bar.getBoundingClientRect().top - parseFloat(getComputedStyle(bar).top);
            }""")
            assert abs(offset) < 2, (path, link.text_content(), offset)
        assert page.evaluate("window.stripTransitions") == 0
        page.emulate_media(reduced_motion="reduce")
        for a in nav.all():
            a.tap()
            target = a.get_attribute('href')
            if target == '#filters':
                expect(page.locator('#news-filters')).to_be_visible()
                page.locator('#news-filters .filter-title button').tap()
                assert page.evaluate('location.search') == query
                continue
            button = page.locator(target+' .section-toggle').first
            if target == "#jump-sources":
                assert page.locator(target).evaluate("el=>el.open")
            if button.count():
                button.tap()
                expect(button).to_have_attribute('aria-expanded','false')
                a.tap()
                expect(button).to_have_attribute('aria-expanded','true')
            assert page.evaluate('location.search') == query
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        if path.endswith('/ai'):
            expect(page.locator('.ai-pill[data-v=OpenAI]')).to_have_attribute('aria-pressed','true')
            expect(page.locator('#ai-q')).to_have_value('openai')
        if path == 'data':
            expect(page.locator('#pn-form [name=sort]')).to_have_value('old')
        if path.endswith('whats-new'):
            expect(page.locator('#f-cloud')).to_have_value('azure')
        print(path, 'passed', flush=True)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        base = sys.argv[1].rstrip('/')
    else:
        from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
        from pathlib import Path
        from threading import Thread
        class Handler(SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass
        root = Path(__file__).resolve().parents[1]
        server = ThreadingHTTPServer(('127.0.0.1', 0),
                                     lambda *args: Handler(*args, directory=str(root)))
        Thread(target=server.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{server.server_port}'
    with sync_playwright() as pw:
        for engine, width in [(pw.webkit,390),(pw.chromium,360)]:
            print(engine.name, width, flush=True)
            browser = engine.launch()
            page = browser.new_page(viewport={'width':width,'height':810},
                                    has_touch=True,is_mobile=True,reduced_motion='reduce')
            page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base+'/')
                       and r.request.resource_type not in ('media','image') else r.abort())
            page.set_default_timeout(10000)
            check(page, base)
            browser.close()
