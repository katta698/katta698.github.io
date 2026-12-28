"""Check the published stages, then mount retained components in the test tab only."""
import io
import json
import os
from build_colophon import (ROOT, STYLE, VIEWBOX, SCENES, STOPS, ARCHITECTURE,
                            IC_PLAY, IC_REPLAY, IC_PAUSE, IC_SOUND, IC_MUTED,
                            IC_EXPAND, IC_SHRINK, fill, esc)
from colophon_player_js import PLAYER_JS


def mount_walkthrough(page):
    page.wait_for_selector('.ribbon a[aria-current="step"]')
    stages = page.evaluate("""() => [...document.querySelectorAll('.ribbon a')].map(a =>
        [a.hash, !!document.getElementById(a.hash.slice(1))])""")
    assert len(stages) >= 5 and all(valid for _, valid in stages), stages
    assert page.locator('svg.drawing .ink-layer').count() == len(stages)
    # Preserve the original player, music, geometry and contrast regressions
    # against the actual component sources without publishing a second player.
    b = ['<div class="cf-wrap">']
    b.append('<div class="cf-player" data-stage>')
    b.append('<div class="cf-scene">')
    b.append('<svg viewBox="%s" preserveAspectRatio="xMidYMid meet" '
             'aria-hidden="true" focusable="false">%s</svg>'
             % (VIEWBOX, fill("".join(SCENES[i] for i in sorted(SCENES)))))
    b.append('<button type="button" class="cf-big" data-journey-big '
             'aria-label="Play">%s</button>' % IC_PLAY)
    b.append('<div class="cf-bar">')
    b.append('<button type="button" class="cf-play" data-journey-play '
             'aria-label="Play">%s</button>' % IC_PLAY)
    total = 0
    try:
        _cp = os.path.join(ROOT, "blog", "assets", "audio", "walkthrough",
                           "cues.json")
        total = int(json.load(io.open(_cp, encoding="utf-8")).get("duration")
                    or 0)
    except Exception:
        total = 0
    ticks = ""
    try:
        _lines = json.load(io.open(_cp, encoding="utf-8")).get("lines") or []
        stops_pct = [100.0 * (ln.get("start") or 0) / total
                     for ln in _lines[1:] if total]
        parts, at = [], 0.0
        for pct in stops_pct:
            parts.append("transparent %.3f%% %.3f%%" % (at, pct))
            parts.append("var(--cf-notch) %.3f%% %.3f%%" % (pct, pct + 0.45))
            at = pct + 0.45
        parts.append("transparent %.3f%% 100%%" % at)
        ticks = "linear-gradient(to right, %s)" % ", ".join(parts)
    except Exception:
        ticks = ""
    b.append('<input type="range" class="cf-seek" data-seek min="0" max="%d" '
             'value="0" step="200" style="--cf-ticks: %s" '
             'aria-label="Position in the walkthrough">'
             % (total or (len(STOPS) - 1), ticks or "none"))
    b.append('<span class="cf-time" data-time>0:00<span class="cf-of">/'
             '%d:%02d</span></span>' % (total // 60000, (total // 1000) % 60))
    b.append('<span class="cf-chap" data-chap>%s</span>' % esc(STOPS[0][1]))
    b.append('<script type="application/json" data-chapters>%s</script>'
             % json.dumps([st[1] for st in STOPS], ensure_ascii=False))
    b.append('<button type="button" class="cf-icon cf-cc" data-journey-cc '
             'aria-pressed="false" aria-label="Turn subtitles on" '
             'title="Subtitles">CC</button>')
    b.append('<button type="button" class="cf-icon" data-journey-mute '
             'aria-pressed="false" aria-label="Mute">%s</button>' % IC_SOUND)
    b.append('<button type="button" class="cf-icon" data-journey-replay '
             'aria-label="Start again" title="Start again">%s</button>'
             % IC_REPLAY)
    b.append('<button type="button" class="cf-icon" data-journey-zoom '
             'aria-label="Expand" title="Expand">%s</button>' % IC_EXPAND)
    b.append("</div>")          # .cf-bar
    b.append('<p class="cf-cap" data-caption></p>')
    b.append("</div>")          # .cf-scene
    cues_path = os.path.join(ROOT, "blog", "assets", "audio",
                             "walkthrough", "cues.json")
    cues = {"lines": []}
    if os.path.exists(cues_path):
        try:
            cues = json.load(io.open(cues_path, encoding="utf-8"))
        except ValueError:
            cues = {"lines": []}
    b.append('<script type="application/json" data-cues>%s</script>'
             % json.dumps(cues, ensure_ascii=False, separators=(",", ":")))
    b.append('<script type="application/json" data-icons>%s</script>'
             % json.dumps({"play": IC_PLAY, "pause": IC_PAUSE,
                           "sound": IC_SOUND, "muted": IC_MUTED,
                           "expand": IC_EXPAND, "shrink": IC_SHRINK}))
    b.append("</div>")
    b.append(fill(ARCHITECTURE))
    b.append('</div>')
    page.add_style_tag(content=STYLE.split('<style>')[1].split('</style>')[0])
    page.evaluate("""html => document.body.insertAdjacentHTML('afterbegin', html)""", ''.join(b))
    page.add_script_tag(content=PLAYER_JS.split('<script>')[1].split('</script>')[0])
