"""Small, independently refreshed summaries for the Intelligence home."""
import json
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / 'intelligence'


def panel(key, stamp, summary, payload=None, issues=(), *, standalone=False):
    meta = dict(date=stamp, summary=summary, issues=list(issues))
    (DIR/key/'pulse.json').write_text(json.dumps(meta, ensure_ascii=False)+'\n', encoding='utf8')
    label = 'Checked ' + stamp[:10] + (' · Partial coverage' if issues else '')
    html = f'<link rel="stylesheet" href="/intelligence/notes.css"><div class="iq"><a class="iq-date" href="/intelligence/#checks">Intelligence / {escape(label)}</a>'
    if issues:
        html += '<p>Previous records retained where available. Check pending for '+escape(', '.join(issues))+'.</p>'
    if payload is not None:
        body = (ROOT/'scripts'/('iq_'+key+'.html')).read_text(encoding='utf8')
        content = body.replace('__DATA__', json.dumps(payload, ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c'))
        if standalone:
            return content
        html += content
    return html+'</div>'
