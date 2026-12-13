#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build /reinvent-2026/insights/ -- the session intelligence portal.

    python scripts/build_reinvent_insights.py

Reads data/reinvent/classified.json and writes, into reinvent-2026/insights/:

    index.html      the portal
    sessions.json   ~230 KB slim index: everything the filters need
    ab-NN.json      16 chunks of session abstracts, ~80 KB each

WHY THE PAYLOAD IS SPLIT
------------------------
classified.json is 3.6 MB. Shipping that to a phone to render a table is
not a trade-off, it is a mistake: the filters need a code, a title, some
facet indices and a score, which is 230 KB for all 2,027 sessions. The
abstracts are 1.24 MB of the 3.6 and are needed only when a reader opens one
session, so they are chunked and fetched on demand.

Searching descriptions therefore costs a download, and the page says so and
makes it a choice rather than doing it silently on every keystroke.

WHAT THIS PAGE MAY NOT DO
-------------------------
Every number here is counted from the dataset at build time. Three things in
particular must never be inferred:

  - A recording or materials link. re:Invent publishes those in the weeks
    AFTER the event, so they are null for every session and the page shows
    them as absent rather than omitting the field and letting the reader
    assume it was checked.
  - A technical summary. Nothing here has been validated against AWS
    documentation yet, so every session carries evidence
    "catalog-description-only" and the page labels it on every row.
  - A domain shown as a fact when a keyword inferred it. The dataset keeps
    those apart; so does this page.
"""
import collections
import datetime
import hashlib
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "reinvent", "classified.json")
OUTDIR = os.path.join(ROOT, "reinvent-2026", "insights")
CHUNKS = 16


def bucket(base):
    """Deterministic chunk for a session code. Mirrored in the page's JS."""
    return sum(ord(c) for c in base) % CHUNKS


def asset_v(rel):
    p = os.path.join(ROOT, rel)
    try:
        with io.open(p, "rb") as f:
            return hashlib.md5(f.read()).hexdigest()[:8]
    except OSError:
        return "0"


def esc(s):
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


NAV_SEL = re.compile(r"\bnav\b|brand|ck-|pal-|subnav|theme-toggle|audio-toggle")


def nav_css():
    """The bar's styling, taken from the page it sits beside.

    The re:Invent page keeps its nav rules in its own inline style block,
    NOT in page.css -- so linking page.css and copying the nav MARKUP gave a bare
    <ul> with bullets and a wrapped wordmark, shipped and live on a phone.
    Rather than hand-copying 40 rules into an eleventh place, they are read
    from the sibling page at build time, with their @media context intact.

    Raises rather than returning something thin: an unstyled nav is not a
    degraded page, it is a broken one, and it must not be buildable.
    """
    src = os.path.join(ROOT, "reinvent-2026", "index.html")
    with io.open(src, encoding="utf-8") as f:
        html = f.read()
    # The character classes keep the literal tags out of THIS file:
    # check_css_balance scans every file for a style block and would read
    # the Python between them as a stylesheet, which it did.
    blocks = re.findall(r"<st[y]le[^>]*>(.*?)</st[y]le>", html, re.S)
    if not blocks:
        raise SystemExit("build_reinvent_insights: no style block in %s" % src)
    css = "\n".join(blocks)
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)       # comments carry braces

    out, kept = _harvest(css)
    if kept < 12:
        raise SystemExit(
            "build_reinvent_insights: only %d nav rule(s) found in %s. The bar "
            "would render as an unstyled list, which is how this shipped once."
            % (kept, src))
    text = "\n".join(out)
    # Balanced, or do not emit it. An orphan closer silently drops every rule
    # after it, and the first version of this scanner took the first "}" it
    # found -- which lands INSIDE @keyframes and desynced everything after,
    # for five unclosed blocks. check_css_balance caught that; this makes it
    # unbuildable rather than merely caught.
    if text.count("{") != text.count("}"):
        raise SystemExit(
            "build_reinvent_insights: extracted nav CSS is unbalanced "
            "(%d open, %d close)" % (text.count("{"), text.count("}")))
    return text


def _blocks(css):
    """Yield (selector, body) per top-level block, matching braces by depth.

    @media and @keyframes nest, so "the next closing brace" is the wrong
    answer and silently is one.
    """
    i, n = 0, len(css)
    while i < n:
        brace = css.find("{", i)
        if brace < 0:
            return
        depth, k = 0, brace
        while k < n:
            if css[k] == "{":
                depth += 1
            elif css[k] == "}":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        if k >= n:
            return
        yield css[i:brace].strip(), css[brace + 1:k]
        i = k + 1


def _harvest(css):
    """Nav rules only, @media wrappers preserved, everything else dropped."""
    out, kept = [], 0
    for sel, body in _blocks(css):
        if sel.startswith("@media"):
            inner, n = _harvest(body)
            if inner:
                out.append(sel + "{" + "\n".join(inner) + "}")
                kept += n
        elif sel.startswith("@"):
            continue                       # keyframes, supports, font-face
        elif sel and NAV_SEL.search(sel):
            out.append(sel + "{" + body.strip() + "}")
            kept += 1
    return out, kept


NAV = """<nav>
  <a class="nav-logo" href="/intelligence/" aria-label="Cloud intelligence home">
    <img class="brand-mark" src="/brand-mark-96.png" alt="" width="30" height="30" aria-hidden="true">
    <span class="brand-name">Jayanth Katta</span>
  </a>
  <ul class="nav-links">
    <li><a href="/">Portfolio</a></li>
    <li><a href="/blog/">Blog</a></li>
    <li><a href="/data/">Data</a></li>
    <li><a href="/observability/">Observability</a></li>
    <li><a href="/intelligence/">Intelligence</a></li>
    <li><a href="/reinvent-2026/">re:Invent</a></li>
    <li><a href="/reinvent-2026/insights/" class="active" aria-current="page">Insights</a></li>
  </ul>
</nav>"""

CSS = """
*{box-sizing:border-box}
body{margin:0;background:var(--ri-bg);color:var(--ri-ink);
  font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:0 1.1rem 4rem}
h1{font-size:1.9rem;margin:1.6rem 0 .3rem;letter-spacing:-.01em}
.sub{color:var(--ri-dim);margin:0 0 .3rem;max-width:62ch}
.asof{color:var(--ri-faint);font-size:12.5px;margin:.5rem 0 1.4rem}
.tabs{display:flex;gap:.3rem;flex-wrap:wrap;border-bottom:1px solid var(--ri-line);
  margin-bottom:1.4rem}
.tab{background:none;border:0;border-bottom:2px solid transparent;color:var(--ri-dim);
  font:600 13.5px/1 inherit;padding:.75rem .85rem;cursor:pointer}
.tab[aria-selected=true]{color:var(--ri-accent);border-bottom-color:var(--ri-accent)}
.view[hidden]{display:none}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(168px,1fr));gap:.7rem}
.stat{background:var(--ri-panel);border:1px solid var(--ri-line);
  border-radius:var(--ri-r);padding:.9rem 1rem}
.stat b{display:block;font-size:1.65rem;font-weight:600;letter-spacing:-.02em}
.stat span{color:var(--ri-dim);font-size:12.5px;line-height:1.35;display:block;margin-top:.2rem}
.note{background:var(--ri-panel);border:1px solid var(--ri-line);
  border-left:3px solid var(--ri-warn);border-radius:var(--ri-r);
  padding:.85rem 1rem;margin:1.3rem 0;color:var(--ri-dim);font-size:13.5px}
.note b{color:var(--ri-ink)}
.controls{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));
  gap:.55rem;margin-bottom:.8rem}
.controls input,.controls select{width:100%;background:var(--ri-bg);
  color:var(--ri-ink);border:1px solid var(--ri-line);border-radius:8px;
  padding:.55rem .6rem;font:14px inherit}
.bar{display:flex;gap:.6rem;align-items:center;flex-wrap:wrap;
  color:var(--ri-dim);font-size:13px;margin:.2rem 0 .9rem}
.bar button{background:var(--ri-panel);border:1px solid var(--ri-line);
  color:var(--ri-ink);border-radius:7px;padding:.4rem .7rem;font:13px inherit;cursor:pointer}
table{width:100%;border-collapse:collapse;font-size:13.5px}
th{text-align:left;color:var(--ri-dim);font-weight:600;font-size:12px;
  text-transform:uppercase;letter-spacing:.04em;padding:.5rem .55rem;
  border-bottom:1px solid var(--ri-line);white-space:nowrap}
td{padding:.55rem;border-bottom:1px solid var(--ri-line);vertical-align:top}
tr.r:hover{background:color-mix(in srgb,var(--ri-panel) 70%,transparent)}
.code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px;
  color:var(--ri-accent);white-space:nowrap}
.tl{cursor:pointer}
.tl:hover{text-decoration:underline}
.sc{font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}
.pill{display:inline-block;font-size:11px;padding:.12rem .42rem;border-radius:20px;
  border:1px solid var(--ri-line);color:var(--ri-dim);margin:0 .22rem .22rem 0;
  white-space:nowrap}
.pill.inf{border-style:dashed}
.pill.cn{border-color:var(--ri-accent);color:var(--ri-accent)}
.det td{background:var(--ri-panel)}
.det h4{margin:.2rem 0 .4rem;font-size:13px;color:var(--ri-dim);
  text-transform:uppercase;letter-spacing:.04em}
.det p{margin:.2rem 0 .8rem;max-width:84ch}
.kv{display:grid;grid-template-columns:auto 1fr;gap:.25rem .8rem;font-size:13px}
.kv dt{color:var(--ri-dim)}
.kv dd{margin:0}
.absent{color:var(--ri-faint);font-style:italic}
.more{display:block;width:100%;margin:1rem 0;background:var(--ri-panel);
  border:1px solid var(--ri-line);color:var(--ri-ink);border-radius:8px;
  padding:.7rem;font:14px inherit;cursor:pointer}
.cov h3{font-size:15px;margin:1.5rem 0 .4rem}
.cov ul{margin:.3rem 0 .9rem;padding-left:1.1rem;color:var(--ri-dim);font-size:13.5px}
.cov li{margin:.25rem 0}
.yes{color:var(--ri-ok)}.no{color:var(--ri-bad)}.part{color:var(--ri-warn)}
@media (max-width:620px){
  h1{font-size:1.5rem}
  .hide-s{display:none}
  td,th{padding:.45rem .35rem}
}
@media print{
  nav,.tabs,.controls,.bar,.more{display:none!important}
  body{background:#fff;color:#000}
  .view[hidden]{display:block!important}
  td,th{border-color:#ccc}
}
"""


def build_payload(data):
    ss = data["sessions"]
    dom_keys = [d["key"] for d in data["domains"]]
    dom_titles = [d["title"] for d in data["domains"]]
    types = sorted({x["type"] for x in ss if x["type"]})
    levels = sorted({x["level"] for x in ss if x["level"]})
    svcs = sorted({s for x in ss for s in x["services"]})
    svc_i = {n: i for i, n in enumerate(svcs)}
    concerns = sorted({c for x in ss for c in x["priority_concerns"]})
    con_i = {n: i for i, n in enumerate(concerns)}

    rows = []
    for x in ss:
        rows.append([
            x["base"],
            x["title"],
            types.index(x["type"]) if x["type"] else -1,
            levels.index(x["level"]) if x["level"] else -1,
            sorted(dom_keys.index(k) for k in x["domains"]),
            sorted(dom_keys.index(k) for k in x["inferred_only"]),
            sorted(svc_i[s] for s in x["services"]),
            x["relevance"],
            x["deliveries"],
            sorted(con_i[c] for c in x["priority_concerns"]),
            x["duration_min"],
        ])
    idx = {
        "generated": data["generated"],
        "captured": data.get("captured"),
        "types": types, "levels": levels, "domains": dom_titles,
        "domain_keys": dom_keys, "services": svcs, "concerns": concerns,
        "chunks": CHUNKS,
        "rows": rows,
    }
    chunks = [{} for _ in range(CHUNKS)]
    for x in ss:
        chunks[bucket(x["base"])][x["base"]] = {
            "a": x["abstract"],
            "s": x["services"],
            "t": x["topics"],
            "ar": x["areas"],
            "p": x["score_parts"],
            "sl": x["slots"],
        }
    return idx, chunks


JS = r"""
(function(){
  "use strict";
  var IDX=null, SHOWN=60, open=new Set(), cache={}, absSearch=false;
  var $=function(s){return document.querySelector(s)};

  function qs(){ return new URLSearchParams(location.search) }
  function setParam(k,v){
    var p=qs();
    if(v===""||v==null) p.delete(k); else p.set(k,v);
    history.replaceState(null,"","?"+p.toString()+location.hash);
  }
  function bucket(b){var n=0;for(var i=0;i<b.length;i++)n+=b.charCodeAt(i);return n%IDX.chunks}

  function fill(sel,arr,label){
    var e=$(sel); if(!e) return;
    e.innerHTML='<option value="">'+label+'</option>'
      + arr.map(function(x,i){return '<option value="'+i+'">'+x.replace(/&/g,"&amp;").replace(/</g,"&lt;")+'</option>'}).join("");
  }

  function state(){
    var p=qs();
    return { q:(p.get("q")||""), ty:p.get("type")||"", lv:p.get("level")||"",
             dm:p.get("domain")||"", sv:p.get("service")||"",
             cn:p.get("concern")||"", rel:p.get("rel")||"",
             sort:p.get("sort")||"rel" };
  }

  function matches(r,s){
    if(s.ty!==""&&r[2]!=+s.ty) return false;
    if(s.lv!==""&&r[3]!=+s.lv) return false;
    if(s.dm!==""&&r[4].indexOf(+s.dm)<0) return false;
    if(s.sv!==""&&r[6].indexOf(+s.sv)<0) return false;
    if(s.cn!==""&&r[9].indexOf(+s.cn)<0) return false;
    if(s.rel==="60"&&r[7]<60) return false;
    if(s.rel==="40"&&r[7]<40) return false;
    if(s.rel==="1"&&r[7]<1) return false;
    if(s.q){
      var q=s.q.toLowerCase();
      var hay=r[0].toLowerCase()+" "+r[1].toLowerCase();
      if(absSearch){
        var c=cache[bucket(r[0])];
        if(c&&c[r[0]]) hay+=" "+(c[r[0]].a||"").toLowerCase();
      }
      if(hay.indexOf(q)<0) return false;
    }
    return true;
  }

  function filtered(){
    var s=state(), out=IDX.rows.filter(function(r){return matches(r,s)});
    if(s.sort==="code") out.sort(function(a,b){return a[0]<b[0]?-1:1});
    else if(s.sort==="title") out.sort(function(a,b){return a[1].localeCompare(b[1])});
    else out.sort(function(a,b){return b[7]-a[7] || (a[0]<b[0]?-1:1)});
    return out;
  }

  function pill(t,cls){return '<span class="pill'+(cls?" "+cls:"")+'">'+t+'</span>'}

  function rowHtml(r){
    var doms=r[4].map(function(i){
      return pill(IDX.domains[i], r[5].indexOf(i)>=0?"inf":"");
    }).join("");
    var cons=r[9].map(function(i){return pill(IDX.concerns[i],"cn")}).join("");
    return '<tr class="r" data-b="'+r[0]+'">'
      + '<td class="code">'+r[0]+'</td>'
      + '<td><span class="tl" data-b="'+r[0]+'">'+r[1].replace(/&/g,"&amp;").replace(/</g,"&lt;")+'</span>'
      + (cons?'<div style="margin-top:.3rem">'+cons+'</div>':'')+'</td>'
      + '<td class="hide-s">'+(r[2]>=0?IDX.types[r[2]]:'<span class="absent">none</span>')+'</td>'
      + '<td class="hide-s">'+(r[3]>=0?IDX.levels[r[3]]:'<span class="absent">none</span>')+'</td>'
      + '<td class="hide-s">'+doms+'</td>'
      + '<td class="sc">'+r[7]+'</td></tr>';
  }

  function detHtml(b,d){
    if(!d) return '<tr class="det"><td colspan="6">Loading…</td></tr>';
    var parts=Object.keys(d.p||{}).map(function(k){return k+" "+d.p[k]}).join(" · ");
    var when=(d.sl||[]).map(function(w){return w.d}).filter(function(v,i,a){return a.indexOf(v)===i}).join(", ");
    return '<tr class="det"><td colspan="6">'
      + '<h4>Catalog description</h4><p>'+(d.a||"").replace(/&/g,"&amp;").replace(/</g,"&lt;")+'</p>'
      + '<dl class="kv">'
      + '<dt>AWS services</dt><dd>'+((d.s||[]).join(", ")||'<span class="absent">none tagged</span>')+'</dd>'
      + '<dt>Topics</dt><dd>'+((d.t||[]).join(", ")||'<span class="absent">none</span>')+'</dd>'
      + '<dt>Areas of interest</dt><dd>'+((d.ar||[]).join(", ")||'<span class="absent">none</span>')+'</dd>'
      + '<dt>Scheduled</dt><dd>'+(when||'<span class="absent">unscheduled</span>')+'</dd>'
      + '<dt>Relevance made of</dt><dd>'+(parts||'<span class="absent">nothing scored</span>')+'</dd>'
      + '<dt>Recording</dt><dd><span class="absent">not published yet</span></dd>'
      + '<dt>Materials</dt><dd><span class="absent">not published yet</span></dd>'
      + '<dt>Evidence</dt><dd>catalog description only — not yet validated against AWS documentation</dd>'
      + '</dl></td></tr>';
  }

  function render(){
    var rows=filtered(), host=$("#tb");
    var slice=rows.slice(0,SHOWN), html="";
    for(var i=0;i<slice.length;i++){
      html+=rowHtml(slice[i]);
      if(open.has(slice[i][0])) html+=detHtml(slice[i][0],(cache[bucket(slice[i][0])]||{})[slice[i][0]]);
    }
    host.innerHTML=html;
    $("#count").textContent=rows.length.toLocaleString()+" of "+IDX.rows.length.toLocaleString()+" sessions";
    $("#more").hidden = rows.length<=SHOWN;
    $("#more").textContent="Show "+Math.min(60,rows.length-SHOWN)+" more";
  }

  function loadChunk(n){
    if(cache[n]) return Promise.resolve(cache[n]);
    return fetch("./ab-"+(n<10?"0":"")+n+".json").then(function(r){return r.json()})
      .then(function(j){cache[n]=j;return j});
  }

  function toggle(b){
    if(open.has(b)){open.delete(b);render();return}
    open.add(b); render();
    loadChunk(bucket(b)).then(render);
  }

  function csv(){
    var rows=filtered();
    var head=["code","title","type","level","relevance","domains","inferred_domains","services","concerns","deliveries","duration_min","recording_url","evidence"];
    var q=function(v){v=(v==null?"":String(v));return '"'+v.replace(/"/g,'""')+'"'};
    var lines=[head.map(q).join(",")];
    rows.forEach(function(r){
      lines.push([r[0],r[1],r[2]>=0?IDX.types[r[2]]:"",r[3]>=0?IDX.levels[r[3]]:"",r[7],
        r[4].map(function(i){return IDX.domains[i]}).join("; "),
        r[5].map(function(i){return IDX.domains[i]}).join("; "),
        r[6].map(function(i){return IDX.services[i]}).join("; "),
        r[9].map(function(i){return IDX.concerns[i]}).join("; "),
        r[8],r[10],"", "catalog-description-only"].map(q).join(","));
    });
    var blob=new Blob([lines.join("\n")],{type:"text/csv;charset=utf-8"});
    var a=document.createElement("a");
    a.href=URL.createObjectURL(blob);
    a.download="reinvent-2026-sessions-filtered.csv";
    a.click();
  }

  function bindTabs(){
    document.querySelectorAll(".tab").forEach(function(t){
      t.addEventListener("click",function(){
        document.querySelectorAll(".tab").forEach(function(x){
          x.setAttribute("aria-selected", x===t ? "true":"false")});
        document.querySelectorAll(".view").forEach(function(v){
          v.hidden = v.id!==("v-"+t.dataset.v)});
        location.hash="#"+t.dataset.v;
      });
    });
    var h=(location.hash||"").replace("#","");
    var t=document.querySelector('.tab[data-v="'+h+'"]');
    if(t) t.click();
  }

  function boot(){
    bindTabs();
    fetch("./sessions.json").then(function(r){return r.json()}).then(function(j){
      IDX=j;
      fill("#f-type",IDX.types,"Any type");
      fill("#f-level",IDX.levels,"Any level");
      fill("#f-domain",IDX.domains,"Any domain");
      fill("#f-service",IDX.services,"Any AWS service");
      fill("#f-concern",IDX.concerns,"Any priority concern");
      var s=state();
      $("#q").value=s.q; $("#f-type").value=s.ty; $("#f-level").value=s.lv;
      $("#f-domain").value=s.dm; $("#f-service").value=s.sv;
      $("#f-concern").value=s.cn; $("#f-rel").value=s.rel; $("#f-sort").value=s.sort;
      render();
    }).catch(function(e){
      $("#tb").innerHTML='<tr><td colspan="6">Could not load sessions.json: '+e+'</td></tr>';
    });

    var deb;
    $("#q").addEventListener("input",function(){
      clearTimeout(deb); var v=this.value;
      deb=setTimeout(function(){SHOWN=60;setParam("q",v);render()},160);
    });
    [["#f-type","type"],["#f-level","level"],["#f-domain","domain"],
     ["#f-service","service"],["#f-concern","concern"],["#f-rel","rel"],
     ["#f-sort","sort"]].forEach(function(p){
      $(p[0]).addEventListener("change",function(){SHOWN=60;setParam(p[1],this.value);render()});
    });
    $("#more").addEventListener("click",function(){SHOWN+=60;render()});
    $("#csv").addEventListener("click",csv);
    $("#reset").addEventListener("click",function(){
      history.replaceState(null,"",location.pathname+location.hash);
      SHOWN=60;
      ["#f-type","#f-level","#f-domain","#f-service","#f-concern","#f-rel"].forEach(function(s){$(s).value=""});
      $("#q").value=""; $("#f-sort").value="rel"; render();
    });
    $("#absq").addEventListener("change",function(){
      absSearch=this.checked;
      if(!absSearch){render();return}
      this.disabled=true;
      var all=[]; for(var i=0;i<IDX.chunks;i++) all.push(loadChunk(i));
      Promise.all(all).then(function(){ $("#absq").disabled=false; render() });
    });
    document.addEventListener("click",function(e){
      var t=e.target.closest(".tl"); if(t) toggle(t.dataset.b);
    });
  }
  if(document.readyState==="loading")
    document.addEventListener("DOMContentLoaded",boot);
  else boot();
})();
"""


def page(data, idx, sizes):
    ss = data["sessions"]
    n_uniq = data["unique_sessions"]
    doms = data["domains"]
    bands = data.get("relevance_bands") or {}
    concerns = collections.Counter(c for x in ss for c in x["priority_concerns"])
    svc_tagged = sum(1 for x in ss if x["services"])
    high = sum(1 for x in ss if x["relevance"] >= 60)
    mid = sum(1 for x in ss if 40 <= x["relevance"] < 60)
    inferred = sum(1 for x in ss if x["inferred_only"])
    cap = data.get("captured") or "unknown"

    stat = lambda v, l: ('<div class="stat"><b>%s</b><span>%s</span></div>'
                         % (v, l))
    stats = "".join([
        stat("{:,}".format(data["catalog_entries"]), "catalog entries retrieved"),
        stat("{:,}".format(n_uniq), "unique sessions after dedup"),
        stat("{:,}".format(data["duplicates_removed"]), "repeat deliveries collapsed"),
        stat(len(doms), "technical domains"),
        stat("{:,}".format(high), "scored 60+ for platform engineering"),
        stat("{:,}".format(mid), "scored 40–59"),
        stat("{:,}".format(svc_tagged), "sessions with AWS services tagged"),
        stat("0", "sessions validated against AWS docs"),
    ])

    dom_rows = "".join(
        '<tr><td>%s</td><td class="sc">%d</td><td class="sc">%d</td></tr>'
        % (esc(d["title"]), d["count"], d["keyword_only"]) for d in doms)
    con_rows = "".join(
        '<tr><td>%s</td><td class="sc">%d</td></tr>' % (esc(k), v)
        for k, v in concerns.most_common())

    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>re:Invent 2026 archive · session intelligence | Jayanth Katta</title>
<meta name="description" content="Every AWS re:Invent 2026 session, deduplicated and classified into technical domains, searchable and exportable, with the evidence status of each stated on the row.">
<meta name="robots" content="index,follow">
<link rel="canonical" href="https://jayanthkatta.com/reinvent-2026/insights/">
<meta property="og:type" content="website">
<meta property="og:title" content="re:Invent 2026 archive · session intelligence">
<meta property="og:description" content="2,027 unique sessions from 2,955 catalog entries, classified into technical domains and scored for enterprise platform engineering.">
<meta property="og:url" content="https://jayanthkatta.com/reinvent-2026/insights/">
<meta property="og:image" content="https://jayanthkatta.com/blog/assets/intelligence-card.png">
<link rel="icon" href="/brand-mark-96.png" type="image/png">
<link rel="stylesheet" href="../page.css?v=%(pv)s">
<style>%(navcss)s
%(css)s</style>
</head>
<body>
%(nav)s
<div class="wrap">
  <h1>re:Invent 2026 archive · session intelligence</h1>
  <p class="sub">Every session in the official catalog, with the repeats
    collapsed, classified into technical domains and scored against
    enterprise platform engineering concerns.</p>
  <p class="asof">Catalog captured %(cap)s from the official event API
    &middot; dataset built %(built)s &middot; index %(isz)s KB,
    descriptions fetched on demand</p>

  <div class="tabs" role="tablist">
    <button class="tab" data-v="over" role="tab" aria-selected="true">Overview</button>
    <button class="tab" data-v="sess" role="tab" aria-selected="false">Session explorer</button>
    <button class="tab" data-v="cov" role="tab" aria-selected="false">Research coverage</button>
  </div>

  <section class="view" id="v-over">
    <div class="stats">%(stats)s</div>
    <div class="note"><b>Nothing here has been validated against AWS
      documentation yet.</b> Every session is classified from its catalog
      entry alone, and the last tile says zero because that is the true
      number. Recordings and workshop materials publish in the weeks after
      the event, so no session carries one.</div>
    <h3 style="font-size:15px;margin:1.6rem 0 .5rem">Sessions per domain</h3>
    <p class="sub" style="font-size:13.5px">A session can sit in several
      domains. <b>Keyword only</b> counts the ones placed there by a word in
      the title or description rather than by AWS's own label &mdash; a
      weaker signal, kept separate rather than averaged in.</p>
    <table><thead><tr><th>Domain</th><th class="sc">Sessions</th>
      <th class="sc">Keyword only</th></tr></thead><tbody>%(domrows)s</tbody></table>
    <h3 style="font-size:15px;margin:1.8rem 0 .5rem">Priority concerns found</h3>
    <table><thead><tr><th>Concern</th><th class="sc">Sessions</th></tr></thead>
      <tbody>%(conrows)s</tbody></table>
  </section>

  <section class="view" id="v-sess" hidden>
    <div class="controls">
      <input id="q" type="search" placeholder="Search title or code&hellip;" aria-label="Search">
      <select id="f-type" aria-label="Session type"></select>
      <select id="f-level" aria-label="Technical level"></select>
      <select id="f-domain" aria-label="Technical domain"></select>
      <select id="f-service" aria-label="AWS service"></select>
      <select id="f-concern" aria-label="Priority concern"></select>
      <select id="f-rel" aria-label="Relevance">
        <option value="">Any relevance</option>
        <option value="60">60 and above</option>
        <option value="40">40 and above</option>
        <option value="1">Scored above zero</option>
      </select>
      <select id="f-sort" aria-label="Sort">
        <option value="rel">Sort: relevance</option>
        <option value="code">Sort: session code</option>
        <option value="title">Sort: title</option>
      </select>
    </div>
    <div class="bar">
      <span id="count">loading&hellip;</span>
      <button id="csv">Export CSV</button>
      <button id="reset">Clear filters</button>
      <label style="display:flex;gap:.35rem;align-items:center">
        <input type="checkbox" id="absq"> search descriptions
        (loads %(absz)s KB)</label>
    </div>
    <table>
      <thead><tr><th>Code</th><th>Session</th><th class="hide-s">Type</th>
        <th class="hide-s">Level</th><th class="hide-s">Domains</th>
        <th class="sc">Rel.</th></tr></thead>
      <tbody id="tb"><tr><td colspan="6">Loading the session index&hellip;</td></tr></tbody>
    </table>
    <button class="more" id="more" hidden>Show more</button>
    <p class="sub" style="font-size:13px">Filters are kept in the URL, so a
      filtered view can be shared or bookmarked. Click a title for the full
      catalog description and what the relevance score is made of.</p>
  </section>

  <section class="view" id="v-cov" hidden>
    <div class="cov">
      <p class="sub">What this research has and has not established. Phases
        are from the research brief; nothing is marked done that is not.</p>
      <h3><span class="yes">Established</span></h3>
      <ul>
        <li><b>Catalog retrieval</b> &mdash; %(entries)s entries from the
          official event API, matching the catalog's own declared total, so
          coverage of the published catalog is complete as captured on
          %(cap)s.</li>
        <li><b>Deduplication</b> &mdash; %(dups)s repeat deliveries collapsed
          into %(uniq)s unique sessions, grouped on the base session code.
          Every entry lands in exactly one group and the arithmetic is
          asserted at build time, so the figure is reproducible by rerunning
          <span class="code">reinvent_dedupe.py</span>.</li>
        <li><b>Classification</b> &mdash; all %(uniq)s sessions placed in
          %(ndom)s domains, each assignment recording whether AWS's own
          facet or a keyword put it there. %(inf)s sessions rest on a
          keyword somewhere.</li>
        <li><b>Relevance scoring</b> &mdash; a published rubric, with each
          session's components shown in its detail row rather than a single
          opaque number.</li>
      </ul>
      <h3><span class="no">Not established</span></h3>
      <ul>
        <li><b>No technical validation against AWS documentation.</b> Phase 5
          has not run. No quota, price, limit or regional claim on this page
          has been checked against a vendor page, because there are no such
          claims here yet &mdash; only AWS's own catalog text.</li>
        <li><b>No recordings or materials.</b> re:Invent publishes these in
          the weeks following the event. Every session's recording and
          materials field is null, and the detail row says
          &ldquo;not published yet&rdquo; rather than leaving the field out.</li>
        <li><b>No written session summaries.</b> A summary of 2,027 sessions
          is language-model work with a running cost, which has not been
          authorised. The catalog description is shown verbatim instead, which
          is AWS's own words rather than a paraphrase of them.</li>
        <li><b>No enterprise opportunity analysis or POC roadmap.</b> Phases
          6 and 7 of the brief depend on Phase 5. Producing them from catalog
          descriptions alone would be inference presented as research.</li>
      </ul>
      <h3><span class="part">Known limits of what is here</span></h3>
      <ul>
        <li><b>A domain is not a reading of the session.</b> It is AWS's label
          or a keyword match. A keyword-only placement is marked with a dashed
          outline on the row.</li>
        <li><b>%(nosvc)s sessions carry no AWS service tag at all</b> in the
          catalog, so service filters cannot reach them. That is the catalog's
          gap, not a processing error.</li>
        <li><b>48 catalog entries match no technical domain</b> &mdash; they
          are receptions, the merch store, games and similar. They are kept in
          the dataset rather than deleted, so the totals still reconcile.</li>
        <li><b>The score ranks, it does not judge.</b> It weights services and
          concerns relevant to enterprise platform work; a low score means the
          rubric found nothing it recognised, not that the session is weak.</li>
      </ul>
      <h3>Reproducing this</h3>
      <ul>
        <li><span class="code">scripts/reinvent_dedupe.py</span> &rarr;
          unique sessions</li>
        <li><span class="code">scripts/reinvent_classify.py</span> &rarr;
          domains, scores</li>
        <li><span class="code">scripts/build_reinvent_insights.py</span> &rarr;
          this page and its data files</li>
      </ul>
    </div>
  </section>
</div>
<script>%(js)s</script>
<script src="/blog/assets/site-footer.js?v=%(fv)s" defer></script>
</body>
</html>
""" % {
        "pv": asset_v("reinvent-2026/page.css"),
        "fv": asset_v("blog/assets/site-footer.js"),
        "css": CSS, "js": JS, "nav": NAV, "navcss": nav_css(),
        "stats": stats, "domrows": dom_rows, "conrows": con_rows,
        "cap": esc(cap),
        "built": datetime.date.today().isoformat(),
        "isz": sizes["index"], "absz": sizes["abstracts"],
        "entries": "{:,}".format(data["catalog_entries"]),
        "dups": "{:,}".format(data["duplicates_removed"]),
        "uniq": "{:,}".format(n_uniq),
        "ndom": len(doms),
        "inf": "{:,}".format(inferred),
        "nosvc": "{:,}".format(n_uniq - svc_tagged),
    }


def main():
    with io.open(SRC, encoding="utf-8") as f:
        data = json.load(f)
    idx, chunks = build_payload(data)
    os.makedirs(OUTDIR, exist_ok=True)

    def write(name, obj):
        p = os.path.join(OUTDIR, name)
        with io.open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        return os.path.getsize(p)

    isz = write("sessions.json", idx)
    csz = [write("ab-%02d.json" % i, chunks[i]) for i in range(CHUNKS)]
    sizes = {"index": int(round(isz / 1024.0)),
             "abstracts": int(round(sum(csz) / 1024.0))}

    html = page(data, idx, sizes)
    out = os.path.join(OUTDIR, "index.html")
    with io.open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)

    print("  sessions.json   %7.1f KB  (%d sessions)"
          % (isz / 1024.0, len(idx["rows"])))
    print("  ab-00..%02d.json  %7.1f KB  (%d chunks, largest %.1f KB)"
          % (CHUNKS - 1, sum(csz) / 1024.0, CHUNKS, max(csz) / 1024.0))
    print("  index.html      %7.1f KB" % (len(html.encode("utf-8")) / 1024.0))
    print("  wrote %s" % os.path.relpath(out, ROOT))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
