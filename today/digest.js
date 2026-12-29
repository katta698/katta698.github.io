(() => {
  'use strict';
  const home = document.getElementById('daily');
  const el = id => document.getElementById(home ? 'daily-'+id : id);
  if (home) {
    el('toggle').onclick = () => {
      const expanded = home.classList.toggle('expanded');
      el('extra').hidden = !expanded;
      el('toggle').setAttribute('aria-expanded', String(expanded));
      el('toggle').textContent = expanded ? 'Show less ↑' : 'Explore all updates ↓';
      if (!expanded && home.getBoundingClientRect().top < 0) home.scrollIntoView();
    };
  }
  const central = () => new Date().toLocaleDateString('sv-SE', {timeZone:'America/Chicago'});
  let requested = home ? null : new URLSearchParams(location.search).get('date');
  const iso = d => d.toISOString().slice(0,10);
  const format = (date, options) => new Date(date).toLocaleDateString('en-US', {timeZone:'UTC', ...options});
  const valid = () => /^\d{4}-\d\d-\d\d$/.test(requested) && isFinite(Date.parse(requested)) && iso(new Date(requested)) === requested;
  function link(parent, href, text) {
    const a = document.createElement('a');
    a.href = href;
    a.textContent = text;
    parent.append(a);
    return a;
  }
  function row(parent, href, label, title) {
    const a = link(parent, href, '');
    a.innerHTML = '<div><small></small><strong></strong></div><span aria-hidden="true">›</span>';
    a.querySelector('small').textContent = label;
    a.querySelector('strong').textContent = title;
  }
  async function read(path, key) {
    try {
      const r = await fetch(path, {cache:'no-cache'});
      if (!r.ok) return null;
      const data = await r.json();
      const list = key ? data[key] : data;
      return Array.isArray(list) ? list : null;
    } catch { return null; }
  }
  let busy = false;
  let latest;
  async function refresh(fromLink = false) {
    if (busy || document.hidden) return;
    busy = true;
    try {
      const now = central();
      const date = valid() && requested < now ? requested : now;
      const past = date !== now;
      const shift = n => iso(new Date(Date.parse(date) + n*86400000));
      el('day').textContent = format(date,{weekday:'long',month:'short',day:'numeric',year:'numeric'});
      const nav = el('dates');
      nav.replaceChildren();
      if (home) {
        if (past) link(nav, './', 'Back to today →');
        else link(nav, '?date='+shift(-1), '← Read yesterday’s updates');
      } else {
        link(nav, '?date='+shift(-1), past ? '← Previous' : '← Yesterday');
        if (past) {
          nav.append(' · ');
          link(nav,shift(1) === now ? './' : '?date='+shift(1),shift(1) === now ? 'Today →' : 'Next →');
        }
      }
      if (home) {
        el('title').innerHTML = (past ? (shift(1) === now ? 'Yesterday' : 'Earlier') : 'Today') + ' <em>on</em> Jayanth Katta';
        el('day').dateTime = date;
        el('share').href = '/today/' + (past ? '?date='+date : '');
        for (const a of nav.children) {
          const target = new URL(a.href).searchParams.get('date');
          a.href = '/today/' + (target ? '?date='+target : '');
          a.onclick = event => {
            if (event.ctrlKey || event.metaKey || event.shiftKey) return;
            event.preventDefault();
            if (busy) return;
            if (home.classList.contains('expanded')) el('toggle').click();
            requested = target;
            refresh(true);
          };
        }
      } else el('heading').textContent = past ? 'Published that day' : 'Published today';
      const [cards,cloud,ai] = fromLink === true && latest ? latest : await Promise.all([
        read('/blog/cards.json'), read('/intelligence/news.json','items'), read('/intelligence/ai.json','releases')
      ]);
      // The portfolio's weekly count uses the same feed as the daily digest.
      const weekly = home && document.getElementById('wnh-counts');
      if (weekly && cloud) {
        const cutoff = new Date(Date.now() - 7 * 86400000).toISOString().slice(0,10);
        const count = cloud.filter(row => row.d >= cutoff && ['aws','azure','gcp'].includes(row.c)).length;
        weekly.textContent = count ? '· ' + count + ' in the past 7 days.' : '';
      }
      latest = cards && cloud && ai ? [cards,cloud,ai] : null;
      if (fromLink === true && home) {
        nav.firstElementChild.focus({preventScroll:true});
        if (home.getBoundingClientRect().top < 65) home.scrollIntoView();
      }
      const posts = el('posts'), feeds = el('feeds');
      const summary = [];
      posts.replaceChildren();
      feeds.replaceChildren();
      const items = (cards || []).filter(x => x.date === date);
      if (!cards || !items.length) {
        link(posts,'/blog/',cards ? 'No posts for this date. Browse all posts →' : 'Posts unavailable. Open the blog →');
      }
      summary.push(cards ? items.length + (items.length === 1 ? ' post' : ' posts') : 'Posts unavailable');
      for (const item of items) {
        const parts = item.title.split(' — ');
        const series = parts.length > 1 && parts[0].length < 48 ? parts.shift() : item.tag1 || 'Blog';
        row(posts, '/blog/'+encodeURIComponent(item.slug)+'/', series+' · '+item.read_time+' min', parts.join(' — '));
      }
      function group(list, name, key, title, url, page, noun) {
        const entries = (list || []).filter(x => x[key] && x[key] <= date)
          .sort((a,b) => b[key].localeCompare(a[key]));
        const matches = entries.filter(x => x[key] === date);
        summary.push(!list ? name+' feed unavailable' : matches.length+' '+noun+(matches.length === 1 ? '' : 's'));
        if (!entries.length) {
          link(feeds,page,list ? 'No '+name+' entries in this feed for this period →' : name+' feed unavailable →');
          return;
        }
        const add = x => row(feeds, /^https:\/\//.test(x[url]) ? x[url] : page,
          name+' · '+format(x[key],{month:'short',day:'numeric'}),x[title]);
        add(entries[0]);
        if (matches.length > 1) {
          const more = document.createElement('details');
          const toggle = document.createElement('summary');
          toggle.textContent = 'Show '+(matches.length-1)+' more';
          more.append(toggle);
          toggle.style.cssText = 'cursor:pointer;padding:12px 0';
          more.addEventListener('toggle', () => {
            if (more.open && !more.querySelector('a')) {
              for (const x of matches.slice(1)) row(more, /^https:\/\//.test(x[url]) ? x[url] : page, name, x[title]);
            }
          });
          feeds.append(more);
        }
      }
      group(cloud,'Cloud','d','t','u','/intelligence/whats-new/','cloud update');
      group(ai,'AI','date','title','url','/intelligence/ai/','AI release');
      if (home) {
        const quiet = cards && cloud && ai && !items.length &&
          !cloud.some(x => x.d === date) && !ai.some(x => x.date === date);
        home.classList.toggle('quiet', Boolean(quiet));
        el('toggle').hidden = false;
        if (quiet) {
          posts.replaceChildren();
          el('extra').hidden = true;
          home.classList.remove('expanded');
          el('toggle').setAttribute('aria-expanded', 'false');
          el('toggle').textContent = 'Explore all updates ↓';
          el('brief').textContent = past ? 'No posts or updates for this date.' : 'No new posts or updates yet today.';
          return;
        }
      }
      el('brief').textContent = summary.join(' · ')+'.';
    } finally { busy = false; }
  }
  function start() {
    refresh();
    document.addEventListener('visibilitychange', refresh);
    setInterval(refresh, 300000);
  }
  if (home && 'IntersectionObserver' in window) {
    // A visible digest starts immediately. Speculative work below the fold
    // waits for the hero, unless the reader scrolls there first.
    let started = false;
    function begin() {
      if (started) return;
      started = true;
      observer.disconnect();
      start();
    }
    const observer = new IntersectionObserver(entries => {
      if (!entries.some(entry => entry.isIntersecting)) return;
      if (document.readyState === 'complete' ||
          entries.some(entry => entry.isIntersecting && entry.boundingClientRect.top < innerHeight)) {
        begin();
      } else {
        window.addEventListener('load', begin, {once:true});
      }
    }, {rootMargin:'300px', threshold:[0,0.1]});
    observer.observe(home);
    // A deep link can skip Today and land directly on Writing.
    const weekly = document.getElementById('wnh-counts');
    if (weekly) observer.observe(weekly.parentElement);
  } else start();
})();
