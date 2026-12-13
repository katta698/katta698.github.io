"""Render saved article markup with its styles. Check inline light-mode anchors."""

import os
from pathlib import Path
import re
import sys
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
MEASURE = """() => {
 const luminance = rgb => rgb.map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4)
   .reduce((v,x,i)=>v+x*[.2126,.7152,.0722][i],0);
 const rgb = s=>s.match(/[.0-9]+/g).map(Number);
 const over = (top,base,a=top[3]??1)=>base.map((v,i)=>v*(1-a)+top[i]*a);
 let count=0,bad=[];
 for(const el of document.querySelectorAll('.post-body a[href]:not([role=button])')){
   if(!el.textContent.trim() || !el.getClientRects().length)continue;
   let bg=[255,255,255], stack=[];
   for(let n=el;n;n=n.parentElement)stack.unshift(getComputedStyle(n));
   for(const s of stack) bg=over(rgb(s.backgroundColor),bg);
   const fg=over(rgb(getComputedStyle(el).color),bg);
   let a=luminance(bg)+.05,b=luminance(fg)+.05;
   const ratio=Math.max(a,b)/Math.min(a,b);
   count++;
   if(ratio<4.5)bad.push([el.textContent.trim().slice(0,45),ratio.toFixed(2)]);
 }
 return [count,bad];
}"""


def main():
    paths = sorted((ROOT / "blog").glob("*/index.html"))
    if sys.argv[1:]:
        paths = [ROOT / "blog" / s / "index.html" for s in sys.argv[1:]]
    pages = total = failed = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.route("**/*", lambda r: r.abort())
        css = "\n".join(
            (ROOT / "blog/assets" / f).read_text(encoding="utf8")
            for f in ("blog.css", "site-footer.css")
        )
        for path in paths:
            html = path.read_text(encoding="utf8")
            if "post-body" not in html:
                continue
            pages += 1
            html = re.sub(
                r"<script\b.*?</script>|<link\b[^>]*>", "", html, flags=re.S | re.I
            )
            page.set_content(
                html.replace("</head>", "<style>" + css + "</style></head>"),
                wait_until="domcontentloaded",
            )
            page.evaluate("document.body.classList.remove('dark')")
            n, bad = page.evaluate(MEASURE)
            total += n
            if bad:
                print(path.parent.name, bad[:2])
                failed += 1
        browser.close()
    print(f"{pages} pages, {total} light-mode article links, {failed} failing pages")
    return int(not total or failed > 0)


if __name__ == "__main__":
    sys.exit(main())
