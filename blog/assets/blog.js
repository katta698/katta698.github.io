/* Blog — nav dark mode + search, filter, back-to-top */

// ── Weekly palette rotation ────────────────────────
// Seven boho neutrals, one per weekday, repeating each week. Light mode only:
// the dark palette already sits close to its floor and there is no room to move
// it seven ways, so a reader in dark mode sees no rotation at all.
//
// This sets an attribute and nothing else -- every colour lives in blog.css,
// keyed on [data-palette] and guarded by body:not(.dark). Doing it in CSS keeps
// the values in one place and means a failure here leaves the default palette
// standing rather than an unstyled page.
//
// Runs first in this file on purpose. blog.js loads after </head>, so this is
// post-paint and can flash -- but the seven palettes are within ~10 RGB points
// of each other, where the existing light/dark flash spans the whole page.
// Overridable for testing: ?palette=wed, or localStorage.paletteDay.
(function () {
  var DAYS = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
  var pick;
  try {
    pick = new URLSearchParams(location.search).get('palette') ||
           localStorage.getItem('paletteDay');
  } catch (e) { pick = null; }
  if (DAYS.indexOf(pick) === -1) pick = DAYS[new Date().getDay()];
  document.documentElement.setAttribute('data-palette', pick);
})();

// ── Hero typer (homepage only) ─────────────────────
(function () {
  var el = document.getElementById('hero-typer-text');
  if (!el) return;
  /* Nothing is shown until the page has settled and the first word is down.
   *
   * This types one character every 70ms starting the moment the script runs,
   * so the first frames of a blog load carried "$ d|" -- a lone letter and a
   * cursor, arriving while the rest of the page was still assembling. On its
   * own it is an animation; in the middle of a load it reads as a glitch, and
   * it was reported as random characters flashing on the blog and on no other
   * page.
   *
   * Two changes, both about WHEN rather than what: the line stays invisible
   * until it holds a whole word, and it does not begin until the page has
   * finished loading. After that it is unmistakably deliberate.
   */
  var host = el.closest ? el.closest('.hero-typer') : null;
  if (host) host.style.visibility = 'hidden';
  /* The typed text goes in a span of its own, and the cursor rides a
     transform rather than sitting beside it in the flow. The outer
     #hero-typer-text reserves the widest line, so nothing reflows as
     characters arrive. Measured on a phone viewport: about 60 layout shifts
     per load before, 0 after, with the animation unchanged to look at.
     See the note in blog.css -- the reserved width is the length of the
     longest line below, so the two have to stay in step. */
  var inner = document.createElement('span');
  el.appendChild(inner);
  var cursor = host ? host.querySelector('.hero-typer-cursor') : null;
  if (cursor) el.appendChild(cursor);
  function show(text) {
    inner.textContent = text;
    if (cursor) {
      cursor.style.transform = 'translateX(' + inner.offsetWidth + 'px)';
    }
  }
  var lines = ['deploying ideas...', 'terraform apply --auto-approve', 'still debugging life, one day at a time'];
  var li = 0, ci = 0;
  function type() {
    var line = lines[li];
    if (ci <= line.length) {
      show(line.slice(0, ci));
      // Revealed once there is a word to read, not on the first letter.
      //
      // 'visible', not ''. Clearing the inline value hands the decision back to
      // the stylesheet, which now says hidden -- so the line never appeared at
      // all, on any speed of machine. The stylesheet hides it so that a bare
      // "$ |" is not sitting in the hero for the seconds before this script
      // runs; only an explicit value can undo that.
      if (host && ci >= 9) host.style.visibility = 'visible';
      ci++;
      setTimeout(type, 70);
    } else {
      setTimeout(erase, 1600);
    }
  }
  function erase() {
    var line = lines[li];
    if (ci > 0) {
      ci--;
      show(line.slice(0, ci));
      setTimeout(erase, 30);
    } else {
      li = (li + 1) % lines.length;
      setTimeout(type, 400);
    }
  }
  /* A beat after this script runs, not at the load event.
   *
   * Waiting for 'load' waits for the 2MB hero video, so the line first
   * appeared at 2.3s on a desktop, 7.9s on a phone and 13.2s on a slow one --
   * late enough that most readers would never see it, which is a strange way
   * to fix an animation. This script already runs at the end of the document,
   * so the page is parsed and painted by the time it does; 800ms after that is
   * enough that the typing reads as deliberate rather than as part of the
   * load. */
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
    show(lines[0]);
    if (host) host.style.visibility = "visible";
    return;
  }
  window.setTimeout(type, 800);
})();

// ── Dark mode ─────────────────────────────────────
(function () {
  // ── Disqus re-theme, deferred ───────────────────────
  // Disqus picks its theme when it loads, by sampling the page, and gets it
  // right -- which is why a refresh always looks correct. What it never does is
  // re-theme on a toggle, so after switching you get its light theme on a dark
  // page or the reverse, unreadable either way.
  //
  // DISQUS.reset() is the only way to re-theme an iframe we do not control, and
  // an earlier attempt called it immediately: correct colours, but the whole
  // widget visibly reloaded on every switch, which had always been seamless.
  //
  // So it is deferred. The comments are at the foot of the article, so if the
  // toggle happens anywhere above them the reset runs while they are off-screen
  // and is never seen. Only if they are already in view does it happen in front
  // of you -- and there it is unavoidable, because the alternative is leaving
  // unreadable text on screen.
  var _pendingScheme = null, _observer = null;
  function doReset() {
    if (!_pendingScheme || !window.DISQUS || typeof window.DISQUS.reset !== 'function') return;
    var page = {}, want = _pendingScheme;
    _pendingScheme = null;
    try {
      if (typeof window.disqus_config === 'function') window.disqus_config.call({ page: page, callbacks: {} });
    } catch (e) { return; }
    try {
      window.DISQUS.reset({ reload: true, config: function () {
        // The identifier must survive: a different one is a different thread,
        // and every existing comment would appear to vanish.
        if (page.url) this.page.url = page.url;
        if (page.identifier) this.page.identifier = page.identifier;
      }});
    } catch (e) {}
  }
  function scheduleDisqusReset(dark) {
    var el = document.getElementById('disqus_thread');
    if (!el || !window.DISQUS) return;         // nothing to re-theme
    _pendingScheme = dark ? 'dark' : 'light';
    var r = el.getBoundingClientRect();
    var onScreen = r.top < window.innerHeight && r.bottom > 0;
    if (onScreen) { doReset(); return; }       // already looking at it
    if (_observer) return;                     // already waiting
    if (!('IntersectionObserver' in window)) { doReset(); return; }
    _observer = new IntersectionObserver(function (entries) {
      if (entries.some(function (e) { return e.isIntersecting; })) {
        _observer.disconnect(); _observer = null; doReset();
      }
    }, { rootMargin: '200px' });               // fire just before it appears
    _observer.observe(el);
  }

  function applyTheme(dark) {
    document.body.classList.toggle('dark', dark);
    scheduleDisqusReset(dark);
    var e = dark ? '◑' : '◐', l = dark ? 'Light' : 'Dark';
    ['theme-icon-moon','theme-icon-moon-m'].forEach(function(id) {
      var el = document.getElementById(id); if (el) el.textContent = e;
    });
    ['theme-label-text','theme-label-text-m'].forEach(function(id) {
      var el = document.getElementById(id); if (el) el.textContent = l;
    });
  }
  function toggle() {
    var isDark = document.body.classList.toggle('dark');
    localStorage.setItem('theme', isDark ? 'dark' : 'light');
    applyTheme(isDark);
  }
  // Dark unless the reader has asked for light, which is what every other
  // page on the site does.
  //
  // This read `=== 'dark'`, so the blog was light until someone explicitly
  // chose dark while the portfolio and the three Intelligence pages were dark
  // until someone explicitly chose light. Both are defensible on their own;
  // together they meant a first-time reader moving from the front page to the
  // blog watched the site change colour, with no setting stored to explain
  // it. Once a preference exists the two agreed all along -- they share the
  // 'theme' key -- so this was only ever the default, and only ever visible
  // before anyone had touched the control.
  applyTheme(localStorage.getItem('theme') !== 'light');
  ['nav-theme-btn','nav-theme-btn-mobile'].forEach(function(id) {
    var btn = document.getElementById(id);
    if (btn) btn.addEventListener('click', function() {
      toggle();
      // Close hamburger menu after theme toggle on mobile
      if (id === 'nav-theme-btn-mobile') {
        var menu = document.getElementById('mobile-menu');
        var ham  = document.getElementById('hamburger-btn');
        if (menu) menu.classList.remove('open');
        if (ham)  ham.classList.remove('open');
      }
    });
  });
})();

// ── Hamburger menu ────────────────────────────────
(function () {
  var btn  = document.getElementById('hamburger-btn');
  var menu = document.getElementById('mobile-menu');
  if (!btn || !menu) return;
  btn.addEventListener('click', function () {
    var open = menu.classList.toggle('open');
    btn.classList.toggle('open', open);
  });
})();

// ── Search icon ───────────────────────────────────
(function () {
  var btn  = document.getElementById('nav-search-btn');
  var wrap = document.getElementById('search-bar-wrap');
  var inp  = document.getElementById('blog-search');
  var isPostPage = !wrap;

  if (!btn) return;

  btn.addEventListener('click', function () {
    if (wrap) {
      var isOpen = wrap.classList.toggle('open');
      if (isOpen && inp) setTimeout(function () { inp.focus(); }, 50);
    } else {
      // On post pages: show inline search bar in nav area
      var postSearch = document.getElementById('post-search-bar');
      if (postSearch) {
        postSearch.classList.toggle('open');
        var pi = document.getElementById('post-search-input');
        if (pi) setTimeout(function () { pi.focus(); }, 50);
      }
    }
  });

  // On blog index: pre-fill the search box from ?q=, set by the inline search
  // on post pages. Cosmetic only -- the filtering itself happens further down,
  // once the input listener exists.
  var params = new URLSearchParams(window.location.search);
  var q = params.get('q');
  if (q && inp && wrap) {
    wrap.classList.add('open');
    inp.value = q;
    inp.dispatchEvent(new Event('input'));
  }

  // Close on Escape
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      if (wrap && wrap.classList.contains('open')) {
        wrap.classList.remove('open');
        if (inp) inp.value = '';
      }
      var postSearch = document.getElementById('post-search-bar');
      if (postSearch && postSearch.classList.contains('open')) {
        postSearch.classList.remove('open');
      }
    }
  });
})();

// ── Mobile grid-2 stack ───────────────────────────
(function () {
  if (window.innerWidth > 640) return;
  var grids = document.querySelectorAll('#jk-post .grid-2, #jk-post .before-after');
  grids.forEach(function(el) {
    el.style.setProperty('grid-template-columns', '1fr', 'important');
  });
})();

// ── Post-page inline search ───────────────────────
(function () {
  var pi = document.getElementById('post-search-input');
  if (!pi) return;
  pi.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && pi.value.trim()) {
      window.location.href = '/blog/?q=' + encodeURIComponent(pi.value.trim());
    }
  });
})();

(function () {
  // The server now renders only the current page of cards, so this starts as a
  // slice and is topped up from blog/cards.json after first paint. Everything
  // downstream -- filters, search, year pills, sort -- reads this array, so it
  // must end up holding every post or a filter would silently only search the
  // page on screen.
  let cards = Array.from(document.querySelectorAll('.post-card'));
  /* Topic pills only -- NOT every .filter-pill on the page.
   *
   * Reported as: a single year cannot be picked, every year lights up at once.
   *
   * The year row uses the same .filter-pill class, so this query collected
   * those too, and further down every pill it holds is given a setTag()
   * handler. Clicking "2025" therefore ran both:
   *
   *     setYear('2025')     correct -- only 2025 active
   *     setTag(undefined)   because a year pill has no data-tag
   *
   * and setTag does `p.dataset.tag === tag`, which for a year pill is
   * undefined === undefined -- true for all four. Hence every year lit, the
   * topic row cleared, and a count reading "0 of 24 posts".
   *
   * It worked until the year row moved into the server-rendered HTML, to stop
   * it arriving after paint and shoving the post list down -- the "blog looks
   * like it reloads" fix. Before that it was built by script AFTER this line
   * ran, so this query could not see it. A fix for one reported problem
   * silently breaking another feature in a file it never touched.
   */
  const pills = Array.from(document.querySelectorAll(
    '.filters:not(.year-filters):not(.month-filters) .filter-pill'));

  /* Keep the chosen chip in sight.
   *
   * Below 1200px each filter row is a single line that scrolls sideways rather
   * than wrapping to three -- the pinned block was 318px on an iPad, 29% of the
   * screen, with the cards sliding under it. The cost of one line is that the
   * active chip can sit off to the right, so the row shows a set of filters
   * with none of them apparently chosen, which is worse than the height was.
   *
   * Called on load and after any filter changes. inline:'nearest' so a chip
   * already visible is left where it is instead of jumping to the middle.
   */
  function showActiveChip() {
    document.querySelectorAll('.filter-stack .filters').forEach(function (row) {
      if (row.scrollWidth <= row.clientWidth + 2) return;   // not scrolling
      const on = row.querySelector('.filter-pill.active');
      if (!on) return;
      const r = on.getBoundingClientRect(), b = row.getBoundingClientRect();
      if (r.left >= b.left && r.right <= b.right) return;   // already in view
      on.scrollIntoView({ inline: 'nearest', block: 'nearest' });
    });
  }
  window.__showActiveChip = showActiveChip;

  /* The topic and year controls are <select>s now, not pill rows.
   *
   * Twenty-one topic pills on one sideways-scrolling line showed two of them
   * at 390px; nineteen were off-screen with nothing saying so. The pill code
   * above still runs and simply finds nothing, which is why setTag's
   * pills.forEach is harmless rather than removed -- a page built before this
   * still has its pills and still works. */
  var topicSel = document.getElementById('f-topic');
  var yearSel  = document.getElementById('f-year');

  /* Hydrate FIRST, then filter.
   *
   * The click delegate below hydrates on `.filter-pill`, which these selects
   * are not -- so picking a topic filtered the 24 cards this page ships and
   * reported "5 of 24" where the archive holds 139. Exactly the defect that
   * delegate's own comment describes for calendar cells: a filter that does
   * not look like one. */
  var selFilter = function (fn) {
    return function () {
      var v = this.value;
      (typeof hydrate === 'function' ? hydrate() : Promise.resolve())
        .then(function () { fn(v); })
        .catch(function () { fn(v); });
    };
  };
  if (topicSel) topicSel.addEventListener('change', selFilter(function (v) { setTag(v); }));
  if (yearSel)  yearSel.addEventListener('change',  selFilter(function (v) { setYear(v); }));
  const sbTags = Array.from(document.querySelectorAll('.sb-tag'));
  let refreshRiver = () => {};
  const riverSearch = topicSel && yearSel && !document.getElementById('blog-search') ? document.createElement('input') : null;
  if (riverSearch) {
    riverSearch.id='blog-search';
    riverSearch.type='search';
    riverSearch.placeholder='Search articles…';
    riverSearch.setAttribute('aria-label','Search articles');
  }
  const searchInput = riverSearch || document.getElementById('blog-search');
  const countEl = document.getElementById('results-count');
  const grid = document.getElementById('posts-grid');
  const emptyEl = document.getElementById('empty-state');

  var MONTH_NAMES = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];

  // Slugs the server rendered onto this page, captured before hydration adds
  // the rest. Used to restore the paged view when filters are cleared.
  const serverSlugs = cards.map(c => c.dataset.slug || '');
  let hydrated = false;
  let totalPosts = cards.length;

  // Card markup, kept deliberately in step with the f-string in
  // build_index_page() in sync_blog.py. Two renderers is a real cost, but the
  // alternative -- shipping rendered HTML for every post in cards.json -- puts
  // the page weight straight back, since the two inline SVGs are most of a
  // card's bytes and are identical in all of them.
  const CLOCK_SVG = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>';
  const CHEV_SVG = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="9 18 15 12 9 6"/></svg>';

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function renderCard(c) {
    const a = document.createElement('a');
    a.href = '/blog/' + c.slug + '/';
    a.className = 'post-card' + (c.cloud ? ' ' + c.cloud : '');
    a.dataset.slug = c.slug;
    a.dataset.title = c.title;
    a.dataset.excerpt = c.excerpt;
    a.dataset.tags = c.tags;
    if (c.tagKeys) a.dataset.tagKeys = c.tagKeys;
    a.dataset.date = c.date;
    a.dataset.services = '|' + (c.services || '') + '|';
    a.dataset.topics = '|' + (c.topics || '') + '|';
    a.innerHTML =
      '<div class="post-card-body">' +
      '<div class="post-meta"><span class="tag-badge">' + esc(c.tag1) + '</span>' +
      '<span class="post-date">' + esc(c.date_fmt) + '</span></div>' +
      '<div class="post-title">' + esc(c.title) + '</div>' +
      '<div class="post-excerpt">' + esc(c.excerpt) + '</div>' +
      '<div class="post-footer">' +
      '<span class="read-time">' + CLOCK_SVG + ' ' + c.read_time + ' min read</span>' +
      '<span class="read-more">Read ' + CHEV_SVG + '</span>' +
      '</div></div>';
    return a;
  }

  // Only this page's cards are in the HTML, so a filter would otherwise search
  // 24 posts and quietly report that as the whole archive. Fetched after first
  // paint: landing on /blog/ and reading the newest posts costs nothing extra.
  let hydrating = null;
  function hydrate() {
    if (hydrated) return Promise.resolve();
    // One request, however many entry points ask.
    //
    // Focusing the search box and typing into it both call this, and so does
    // the click handler on any filter -- three calls inside a second, each
    // starting its own fetch and its own 199-card build. The flag was only set
    // on success, so it could not stop them.
    if (hydrating) return hydrating;
    hydrating = fetch('/blog/cards.json')
      .then(r => (r.ok ? r.json() : Promise.reject(new Error('HTTP ' + r.status))))
      .then(data => {
        const have = new Set(serverSlugs);
        const frag = document.createDocumentFragment();
        data.forEach(c => { if (!have.has(c.slug)) frag.appendChild(renderCard(c)); });
        if (emptyEl) grid.insertBefore(frag, emptyEl);
        else grid.appendChild(frag);
        cards = Array.from(grid.querySelectorAll('.post-card'));
        totalPosts = cards.length;
        hydrated = true;
        // The month row is built by scanning `cards`, and until this line
        // ran that meant the 24 posts the page ships -- which all fall in
        // the same month or two. rebuildMonthRow() then found fewer than two
        // months and hid itself, every time, for every year.
        //
        // So the month filter has never worked on the live site: the row is
        // in the HTML, it is display:none, and nothing says why. Picking a
        // year appeared to do nothing beyond the year. Found while checking
        // that a restored ?month= comes back -- a parameter that, before
        // this, no reader could ever have set.
        rebuildMonthRow();
        rebuildDayRow();
        applyFilters();
      })
      .catch(() => {
        // Leave the server-rendered page exactly as it is. Filtering then only
        // covers this page, which is worse than the whole archive but better
        // than an empty grid, and paging still works because it is plain links.
        hydrated = false;
        hydrating = null;
      });
    return hydrating;
  }

  let activeTag = 'all';
  let activeYear = 'all';
  let activeMonth = 'all';
  // A single day, as YYYY-MM-DD. 'all' when the reader has not picked one.
  let activeDay = 'all';
  let activeService = 'all';
  let activeTopic = 'all';
  let searchTerm = '';

  function normalize(s) {
    return s.toLowerCase().trim();
  }

  function matchSearch(card, term) {
    if (!term) return true;
    const haystack = [
      card.dataset.title || '',
      card.dataset.excerpt || '',
      card.dataset.tags || '',
      card.dataset.date || '',
    ].join(' ').toLowerCase();
    return term.split(/\s+/).every(w => haystack.includes(w));
  }

  // With no filter active the reader is browsing, and should see this page's
  // slice with the pagination nav. The moment anything is filtered the query
  // runs across every post, so paging by 24 would be meaningless -- the nav is
  // hidden and every match is shown.
  function filtersActive() {
    // Sorting oldest-first counts as a filter for this purpose. The paged view
    // shows the newest 24; re-ordering those and calling it "Oldest" showed the
    // oldest post *on page 1* -- 4 August -- while the archive goes back to
    // 2023. Any non-default view drops pagination and shows the whole set.
    return activeTag !== 'all' || activeYear !== 'all' || activeMonth !== 'all' || activeDay !== 'all' ||
           activeService !== 'all' || activeTopic !== 'all' || !!searchTerm ||
           sortAsc === true;
  }

  // Keep a single form and status card as the archive is filtered and sorted.
  const signup = grid && document.querySelector('.rail > .subscribe-card');
  const cloudStatus = grid && document.querySelector('.rail > .cloud-status-card');
  const subscribedKey = 'blog:hide-confirmed-signup';
  if (signup) {
    const fold = document.createElement('details');
    fold.className = 'letters';
    const toggle = document.createElement('summary');
    toggle.innerHTML = `<svg aria-hidden="true" viewBox="0 0 52 38" width="46" height="36">
      <path fill="#c59561" fill-opacity=".22" stroke="currentColor" d="M3 6L48 4L50 32L4 34Z"/>
      <path fill="none" stroke="currentColor" stroke-linecap="round" d="M4 7L26 22L48 5M5 33L20 18M49 31L32 18M7 9L25 21"/>
      <path fill="#a8472e" d="M22 19Q22 14 27 15Q32 15 31 20Q31 25 26 24Q21 24 22 19"/>
      <path fill="none" stroke="#f3d8ac" d="M25 21Q25 18 29 17Q29 21 25 21"/>
    </svg><span>A letter from Jay<small>Cloud, experiments and lessons learned.</small><small><u>Subscribe to my writing →</u></small></span>`;
    const dismiss = document.createElement('button');
    dismiss.type = 'button';
    dismiss.className = 'letters-dismiss';
    dismiss.textContent = 'Already subscribed? Hide on this device';
    dismiss.onclick = () => {
      try { localStorage.setItem(subscribedKey, '1'); } catch (_) {}
      signup.hidden = true;
      positionExtras();
    };
    try { signup.hidden = localStorage.getItem(subscribedKey) === '1'; } catch (_) {}
    signup.querySelector('.sidebar-title')?.remove();
    fold.append(toggle, ...Array.from(signup.childNodes), dismiss);
    signup.append(fold);
    (document.getElementById('pagination') || grid).after(signup);
  }

  function positionExtras() {
    if (!signup && !cloudStatus) return;
    // DOM order reflects the chosen sort. The cards array retains insertion order.
    const first = [];
    for (const child of grid.children) {
      if (child.classList.contains('post-card') && child.style.display !== 'none') first.push(child);
      if (first.length === 10) break;
    }
    const last = first[first.length - 1];
    if (cloudStatus) {
      cloudStatus.hidden = !first.length;
      if (first.length && last.nextElementSibling !== cloudStatus) last.after(cloudStatus);
    }
  }

  function applyFilters() {
    // Whatever changed the filters, the chosen chip should be the one you can
    // see. Cheap: it measures two boxes and usually returns immediately.
    setTimeout(showActiveChip, 0);
    const pager = document.getElementById('pagination');
    const browsing = !filtersActive();
    if (pager) pager.style.display = browsing ? '' : 'none';
    // Cards the server put on this page; the rest arrive via cards.json.
    const onThisPage = new Set(serverSlugs);
    let visible = 0;
    cards.forEach(card => {
      if (browsing && hydrated && !onThisPage.has(card.dataset.slug)) {
        card.style.display = 'none';
        return;
      }
      const tags = (card.dataset.tags || '').toLowerCase();
      const d = card.dataset.date || '';
      // Keep multi-word categories intact. Cached cards may predate tagKeys.
      const key = activeTag.toLowerCase();
      const tagMatch = key === 'all' || (card.dataset.tagKeys
        ? card.dataset.tagKeys.split('|').includes(key)
        : (' ' + tags + ' ').includes(' ' + key + ' '));
      // Delimited on both sides so "s3" cannot match inside "s3 express".
      const svcMatch = activeService === 'all' ||
        (card.dataset.services || '').includes('|' + activeService + '|');
      // Same delimited test for homepage topics. The badge count and this
      // filter read the same attribute, so they cannot drift apart -- they
      // used to be a title+tags count linking to a full-text search, and 17
      // of 36 topics disagreed.
      const topicMatch = activeTopic === 'all' ||
        (card.dataset.topics || '').includes('|' + activeTopic + '|');
      const yearMatch = activeYear === 'all' || d.startsWith(activeYear);
      const monthMatch = activeMonth === 'all' || d.slice(5, 7) === activeMonth;
      // A day is the whole date, so it stands on its own: picking one from
      // the Today pill does not require the year and month to be set too.
      const dayMatch = activeDay === 'all' || d.slice(0, 10) === activeDay;
      const searchMatch = matchSearch(card, normalize(searchTerm));
      const show = tagMatch && svcMatch && topicMatch && yearMatch
        && monthMatch && dayMatch && searchMatch;
      card.style.display = show ? '' : 'none';
      if (show) visible++;
    });
    if (countEl) {
      const total = hydrated ? cards.length : totalPosts;
      countEl.textContent = (browsing || visible === total)
        ? `${total} posts`
        : `${visible} of ${total} posts`;
    }
    if (emptyEl) emptyEl.style.display = visible === 0 ? '' : 'none';
    positionExtras();
    writeUrl();
    refreshRiver();
  }

  /* The filters live in the URL, so leaving the page does not clear them.
   *
   * Same behaviour as What's New and Cloud events, and for the same reason:
   * a post opens in a new tab, and "coming back" can mean a tab the browser
   * threw away and reloaded while the reader was reading. Held only in these
   * variables, a reader's tag, year, month, service, sort and search are gone
   * on return -- with nothing broken on screen to explain it.
   *
   * Written from applyFilters() rather than from each setter. Every control
   * on this page funnels through here, so there is one place to keep correct
   * instead of six; a seventh filter added later gets this for free, and
   * cannot be the one somebody forgot to wire.
   *
   * replaceState, not pushState: picking a year, then a month, then a sort
   * should not leave three entries for a reader to walk back out through.
   */
  var urlReady = false;
  function writeUrl() {
    if (!urlReady) return;     // the restore below is still running
    var q = [];
    if (activeTag !== 'all') q.push('tag=' + encodeURIComponent(activeTag));
    if (activeYear !== 'all') q.push('year=' + encodeURIComponent(activeYear));
    if (activeMonth !== 'all') q.push('month=' + encodeURIComponent(activeMonth));
    if (activeDay !== 'all') q.push('day=' + encodeURIComponent(activeDay));
    if (activeService && activeService !== 'all')
      q.push('service=' + encodeURIComponent(activeService));
    if (activeTopic !== 'all') q.push('topic=' + encodeURIComponent(activeTopic));
    if (sortAsc) q.push('sort=oldest');
    var term = searchInput ? searchInput.value.trim() : '';
    if (term) q.push('q=' + encodeURIComponent(term));
    try {
      history.replaceState(null, '',
        location.pathname + (q.length ? '?' + q.join('&') : '') + location.hash);
    } catch (e) {}
  }

  // Clicking a service in the sidebar answers "what have you written about
  // this?" without leaving the page.
  //
  // Clicking the same one twice used to toggle the filter off, so the post
  // list flipped between six posts and all ninety-four and looked like it was
  // changing at random. Selecting is now idempotent -- clicking S3 five times
  // shows the S3 posts five times -- and clearing is its own visible control.
  function setService(svc) {
    activeService = svc;
    document.querySelectorAll('.svc-row').forEach(function (row) {
      const btn = row.querySelector('.svc-name');
      row.classList.toggle('active',
        !!btn && btn.dataset.service === activeService);
    });
    const note = document.getElementById('svc-filter-note');
    if (note) {
      note.style.display = activeService === 'all' ? 'none' : '';
      if (activeService !== 'all') {
        note.textContent = '';
        const label = document.createElement('span');
        const btn = document.querySelector(
          '.svc-name[data-service="' + activeService.replace(/"/g, '') + '"]');
        label.textContent = 'Showing posts mentioning ' +
          (btn ? btn.textContent : activeService) + ' ';
        const clear = document.createElement('button');
        clear.type = 'button';
        clear.className = 'svc-clear';
        clear.textContent = 'Clear';
        clear.addEventListener('click', function () { setService('all'); });
        note.appendChild(label);
        note.appendChild(clear);
      }
    }
    applyFilters();
    // Deliberately does not scroll. It used to jump to the top of the grid,
    // which moved the sidebar out from under the pointer -- so the obvious
    // next click landed on the same service again and cleared the filter,
    // making it look like it took two clicks to work. The results count
    // updates in place and the grid is already alongside the list.
  }

  const services = document.getElementById('services-widget');
  if (services) {
    services.addEventListener('click', function (event) {
      const btn = event.target.closest('.svc-name');
      if (btn) setService(btn.dataset.service);
    });
    const expand = function (list) {
      const more = list.querySelector('template.svc-more');
      if (more) more.replaceWith(more.content);
    };
    const lists = services.querySelectorAll('.svc-list');
    if (!window.IntersectionObserver || new URLSearchParams(location.search).has('service')) {
      lists.forEach(expand);
    } else {
      const observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          observer.unobserve(entry.target);
          expand(entry.target);
        });
      }, {rootMargin: '300px'});
      lists.forEach(function (list) {
        observer.observe(list);
        list.addEventListener('focusin', function () { expand(list); }, {once:true});
      });
      window.addEventListener('beforeprint', function () { lists.forEach(expand); });
    }
  }

  // Three ways out, because one control the reader has to find is not a way
  // out: the Clear link in the note, Escape, and the "All" pill that already
  // reads as "show me everything" and previously left a service filter on --
  // which looked like the pill was broken.
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && activeService !== 'all') setService('all');
  });

  function setTag(tag) {
    // "All" means all. Leaving a service filter applied under it is how a
    // reader concludes the pill does nothing.
    if (tag === 'all' && activeService !== 'all') {
      setService('all');
    }
    activeTag = tag;
    if (topicSel) {
      topicSel.value = tag;
      if (topicSel.selectedIndex < 0) topicSel.value = 'all';
    }
    pills.forEach(p => p.classList.toggle('active', p.dataset.tag === tag));
    sbTags.forEach(t => t.classList.toggle('active', t.dataset.tag === tag));
    applyFilters();
  }

  function setYear(year) {
    if (activeDay !== 'all' && !activeDay.startsWith(year)) { activeDay = 'all'; }
    activeYear = year;
    if (yearSel) yearSel.value = year;
    activeMonth = 'all';
    yearPills.forEach(p => p.classList.toggle('active', p.dataset.year === year));
    rebuildMonthRow();
    rebuildDayRow();
    applyFilters();
  }

  function setDay(day) {
    activeDay = (activeDay === day && day !== 'all') ? 'all' : day;
    rebuildDayRow();
    applyFilters();
  }

  function setMonth(month) {
    activeMonth = month;
    // A day inside a month you have just left cannot stay chosen.
    if (activeDay !== 'all' && activeDay.slice(5, 7) !== month) {
      activeDay = 'all';
    }
    monthPills.forEach(p => p.classList.toggle('active', p.dataset.month === month));
    // The calendar is a calendar of the chosen month, so choosing one is
    // what brings it into existence.
    rebuildDayRow();
    applyFilters();
  }

  // Month row — rebuilt whenever year changes.
  // Reused from the page when it is there, for the same reason as the year
  // row above. It is empty and display:none until a year is picked, so it
  // costs no height either way; taking the server's one only avoids a second
  // element being inserted into the stack after paint.
  var monthRow = document.querySelector('.month-filters');
  if (!monthRow) {
    monthRow = document.createElement('div');
    monthRow.className = 'filters month-filters';
  }
  monthRow.style.display = 'none';
  var monthPills = [];

  function rebuildMonthRow() {
    monthRow.innerHTML = '';
    monthPills = [];
    if (activeYear === 'all') { monthRow.style.display = 'none'; return; }
    var months = [];
    var seenM = {};
    cards.forEach(function(c) {
      var d = c.dataset.date || '';
      if (!d.startsWith(activeYear)) return;
      var m = d.slice(5, 7);
      if (m && !seenM[m]) { seenM[m] = true; months.push(m); }
    });
    months.sort();
    // A month the chosen year does not have cannot stay selected. This is
    // the one place that knows which months exist, and it now runs twice --
    // once on the 24 cards the page ships and again on the full archive --
    // so it is also the right place to sanitise a restored or hand-edited
    // ?month=99. Without this the state survives as a lit pill over an empty
    // grid, which is worse than not restoring it at all.
    // ...but only once the full archive is here. Before hydration `cards`
    // is the 24 posts this page ships, which all fall in the newest month or
    // two -- so a perfectly valid restored ?month=03 was being thrown away
    // for not appearing among them, and the reader came back to the whole
    // year. Measured: ?year=2026&month=03 reloaded to 250 posts instead of
    // 13. Sanitise against the archive, never against a sample of it.
    if (hydrated && activeMonth !== 'all'
        && months.indexOf(activeMonth) === -1) {
      activeMonth = 'all';
    }
    if (months.length < 2) { monthRow.style.display = 'none'; return; }
    var allM = document.createElement('button');
    // Reflect the month that is actually set, rather than assuming "all".
    // This function now runs a second time when the archive arrives, and
    // hard-coding `active` here would light "All months" over a filtered
    // list -- the same shape as the year-pill bug: lit control, wrong list.
    allM.className = 'filter-pill' + (activeMonth === 'all' ? ' active' : '');
    allM.dataset.month = 'all';
    allM.textContent = 'All months';
    monthRow.appendChild(allM);
    months.forEach(function(m) {
      var btn = document.createElement('button');
      btn.className = 'filter-pill' + (activeMonth === m ? ' active' : '');
      btn.dataset.month = m;
      btn.textContent = MONTH_NAMES[parseInt(m, 10) - 1];
      monthRow.appendChild(btn);
    });
    monthPills = Array.from(monthRow.querySelectorAll('.filter-pill'));
    monthPills.forEach(function(p) { p.addEventListener('click', function() { setMonth(p.dataset.month); }); });
    monthRow.style.display = '';
  }

  /* The day row: Today and Yesterday always, a calendar once a month is
     chosen.
     -----------------------------------------------------------------------
     Counts come from the same `cards` the filters read, so the calendar and
     the list it filters cannot disagree. A day with nothing on it is not a
     button: a control whose only possible outcome is an empty page is a
     control that lies about what it does.

     Before the archive arrives `cards` is the 24 posts this page ships, so
     the counts would be wrong for anything but the newest week. The row is
     built then and rebuilt on hydration -- same as the month row above, and
     for the same reason. */
  var dayRow = document.querySelector('.day-filters');
  if (!dayRow) {
    dayRow = document.createElement('div');
    dayRow.className = 'filters day-filters';
  }

  function isoLocal(d) {
    return d.getFullYear() + '-'
      + String(d.getMonth() + 1).padStart(2, '0') + '-'
      + String(d.getDate()).padStart(2, '0');
  }

  /* Posts per day, from data-days on the grid.
     -----------------------------------------------------------------------
     Counted from `cards` this would be one page of posts until the archive
     fetch landed, so the calendar would show a short fortnight and the row
     blog.js rebuilt would disagree with the row the server rendered -- which
     arrives as a layout shift, not as a wrong number. The server counts
     every post and writes the result onto the grid, so the two agree at
     first paint and on every page. */
  /* The calendar's own month, independent of the year and month filter rows.
     null means it has not been opened; a 'YYYY-MM' string means it has. */
  var calMonth = null;
  var calOpen = false;
  var dayCountCache = null;
  function dayCounts() {
    if (dayCountCache) { return dayCountCache; }
    var n = {};
    var raw = grid && grid.dataset ? grid.dataset.days : '';
    if (raw) {
      raw.split(',').forEach(function (bit) {
        var i = bit.indexOf(':');
        if (i > 0) { n[bit.slice(0, i)] = parseInt(bit.slice(i + 1), 10) || 0; }
      });
      dayCountCache = n;
      return n;
    }
    /* No attribute: a page built before this existed. Scanning the cards is
       wrong for the archive and right for this page, which is the better of
       the two failures. */
    cards.forEach(function (c) {
      var d = (c.dataset.date || '').slice(0, 10);
      if (d) { n[d] = (n[d] || 0) + 1; }
    });
    return n;
  }

  var DAY_MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var MONTHS_FULL = ['January', 'February', 'March', 'April', 'May', 'June',
                     'July', 'August', 'September', 'October', 'November',
                     'December'];
  /* Relative where relative is true, a date otherwise. The server renders
     the same two labels against the build date; on any day the site was
     rebuilt they are identical, so the rebuild changes nothing visible. */
  function dayLabel(iso, today, yest) {
    if (iso === today) { return 'Today'; }
    if (iso === yest) { return 'Yesterday'; }
    var bits = iso.split('-');
    return parseInt(bits[2], 10) + ' ' + DAY_MON[parseInt(bits[1], 10) - 1];
  }

  function rebuildDayRow() {
    dayRow.innerHTML = '';
    /* The shortcuts live in their own full-width row so the calendar is
       always beneath them rather than beside them. A flex-basis of 100% on
       the calendar cannot achieve that -- its max-width clamps the size the
       flex line break is computed from, so on a wide screen it fitted on the
       same line and the two ended up vertically centred against each other. */
    var pillRow = document.createElement('div');
    pillRow.className = 'day-pills';
    var counts = dayCounts();
    var today = isoLocal(new Date());
    var yest = isoLocal(new Date(Date.now() - 86400000));

    /* The two most recent days that actually have posts -- not "today and
       yesterday" literally. A reader at 3am on a day with nothing published
       yet would get an empty row, and an empty row has no height, so filling
       it later moves the whole post list. The newest two days always exist.
       This is the same rule the server renders, deliberately. */
    var recent = Object.keys(counts).sort().reverse().slice(0, 2);
    recent.forEach(function (iso) {
      var b = document.createElement('button');
      b.className = 'filter-pill' + (activeDay === iso ? ' active' : '');
      b.dataset.day = iso;
      b.textContent = dayLabel(iso, today, yest) + ' (' + counts[iso] + ')';
      b.addEventListener('click', function () { setDay(iso); });
      pillRow.appendChild(b);
    });

    if (activeDay !== 'all') {
      var clear = document.createElement('button');
      clear.className = 'filter-pill day-clear';
      clear.textContent = 'Clear day';
      clear.addEventListener('click', function () { setDay('all'); });
      pillRow.appendChild(clear);
    }

    /* The calendar, once a month is actually chosen. A grid for a whole
       year would be a different thing -- useful, but not what "which posts
       went out on the 3rd" is asking. */
    /* The way in. Without it the calendar only ever appeared once a year
       and a month had both been chosen, which is two choices deep and was
       never found -- it was asked for as a new feature a week after it
       shipped. */
    var toggle = document.createElement('button');
    toggle.type = 'button';
    toggle.className = 'filter-pill day-cal-toggle' + (calOpen ? ' active' : '');
    toggle.setAttribute('aria-expanded', calOpen ? 'true' : 'false');
    toggle.textContent = calOpen ? 'Hide calendar' : 'Pick a day';
    toggle.addEventListener('click', function () {
      calOpen = !calOpen;
      if (calOpen && !calMonth) {
        /* The month of the newest post, not the current month. The question
           is "what went out", and on the 1st the current month is empty. */
        var newest = Object.keys(dayCounts()).sort().reverse()[0];
        calMonth = newest ? newest.slice(0, 7) : isoLocal(new Date()).slice(0, 7);
      }
      rebuildDayRow();
    });
    pillRow.appendChild(toggle);

    if (pillRow.children.length) { dayRow.appendChild(pillRow); }

    /* Either the reader opened it, or they narrowed to a single month by
       other means and showing that month is the obvious next thing. */
    var showCal = calOpen;
    if (activeYear !== 'all' && activeMonth !== 'all') {
      showCal = true;
      calMonth = activeYear + '-' + activeMonth;
    }

    if (showCal && calMonth) {
      var y = parseInt(calMonth.slice(0, 4), 10);
      var mo = parseInt(calMonth.slice(5, 7), 10);
      var first = new Date(y, mo - 1, 1);
      var days = new Date(y, mo, 0).getDate();
      /* Monday-first, which is what the rest of this site uses. */
      var lead = (first.getDay() + 6) % 7;
      /* The month, and a way out of it in both directions. Paging needs no
         fetch: data-days carries every day the site has published. */
      var head = document.createElement('div');
      head.className = 'post-cal-head';
      function step(delta) {
        var d = new Date(y, mo - 1 + delta, 1);
        calMonth = d.getFullYear() + '-'
          + String(d.getMonth() + 1).padStart(2, '0');
        /* Paging the calendar past the month the filter rows are pinned to
           would snap straight back on the next rebuild, so stepping clears
           them. The day itself, if one is chosen, is left alone. */
        if (activeMonth !== 'all') {
          activeMonth = 'all';
          monthPills.forEach(function (q) {
            q.classList.toggle('active', q.dataset.month === 'all');
          });
        }
        rebuildDayRow();
        applyFilters();
      }
      var prev = document.createElement('button');
      prev.type = 'button';
      prev.className = 'post-cal-nav';
      prev.setAttribute('aria-label', 'Previous month');
      prev.textContent = '\u2039';
      prev.addEventListener('click', function () { step(-1); });
      var label = document.createElement('span');
      label.className = 'post-cal-month';
      label.textContent = MONTHS_FULL[mo - 1] + ' ' + y;
      var next = document.createElement('button');
      next.type = 'button';
      next.className = 'post-cal-nav';
      next.setAttribute('aria-label', 'Next month');
      next.textContent = '\u203a';
      next.addEventListener('click', function () { step(1); });
      head.appendChild(prev);
      head.appendChild(label);
      head.appendChild(next);
      dayRow.appendChild(head);

      var cal = document.createElement('div');
      cal.className = 'post-cal';
      ['M', 'T', 'W', 'T', 'F', 'S', 'S'].forEach(function (d, i) {
        var h = document.createElement('span');
        h.className = 'post-cal-h';
        h.textContent = d;
        h.setAttribute('aria-hidden', 'true');
        cal.appendChild(h);
      });
      for (var i = 0; i < lead; i++) {
        var pad = document.createElement('span');
        pad.className = 'post-cal-pad';
        cal.appendChild(pad);
      }
      for (var dnum = 1; dnum <= days; dnum++) {
        var iso = calMonth + '-' + String(dnum).padStart(2, '0');
        var n2 = counts[iso] || 0;
        if (!n2) {
          var empty = document.createElement('span');
          empty.className = 'post-cal-d post-cal-none';
          empty.textContent = dnum;
          cal.appendChild(empty);
          continue;
        }
        var cell = document.createElement('button');
        cell.type = 'button';
        cell.className = 'post-cal-d has'
          + (n2 > 3 ? ' busy' : '') + (activeDay === iso ? ' on' : '');
        cell.dataset.day = iso;
        cell.textContent = dnum;
        cell.title = n2 + (n2 === 1 ? ' post' : ' posts') + ' on ' + iso;
        cell.setAttribute('aria-label',
          n2 + (n2 === 1 ? ' post' : ' posts') + ' on ' + iso);
        (function (d) {
          cell.addEventListener('click', function () { setDay(d); });
        })(iso);
        cal.appendChild(cell);
      }
      dayRow.appendChild(cal);
    }

    /* Never display:none while it has pills, and it always has pills: a row
       that appears after paint is the shift this was all written to avoid. */
    dayRow.style.display = dayRow.children.length ? '' : 'none';
  }

  // Year pills come from the server, not from the cards on screen: this runs
  // before cards.json arrives, so scanning the DOM would offer only the years
  // this page's 24 posts happen to cover. Falls back to the DOM scan for any
  // page built before that attribute existed.
  var years = ((grid && grid.dataset.years) || '').split(',').filter(Boolean);
  if (!years.length) {
    var seenYears = {};
    cards.forEach(function(c) {
      var y = (c.dataset.date || '').slice(0, 4);
      if (y && !seenYears[y]) { seenYears[y] = true; years.push(y); }
    });
  }
  years.sort(function(a, b) { return b - a; });

  // Reuse the row the page already shipped, and only build one if it is
  // missing. sync_blog.py now renders the year row server-side, because
  // creating it here meant a 102-183px block appeared a few hundred
  // milliseconds after paint and pushed the whole post list down -- reported
  // as the blog "getting refreshed" while every other page felt seamless.
  // Post pages and any index built before this still hit the fallback.
  var yearRow = document.querySelector('.year-filters');
  if (!yearRow) {
    yearRow = document.createElement('div');
    yearRow.className = 'filters year-filters';
    var allYearBtn = document.createElement('button');
    allYearBtn.className = 'filter-pill active';
    allYearBtn.dataset.year = 'all';
    allYearBtn.textContent = 'All years';
    yearRow.appendChild(allYearBtn);
    years.forEach(function(yr) {
      var btn = document.createElement('button');
      btn.className = 'filter-pill';
      btn.dataset.year = yr;
      btn.textContent = yr;
      yearRow.appendChild(btn);
    });
  }
  var filtersEl = document.querySelector('.filters');
  // Already wrapped by the server? Then there is nothing to move.
  if (filtersEl && years.length > 1 && !document.querySelector('.filter-stack')) {
    // All three rows are position:sticky with the same top offset, so as
    // siblings they pin to the same spot and overlap — the year row lands on
    // top of the topic row's lower half. Nesting them in one sticky wrapper
    // makes them stack normally and pin as a single block, which also keeps
    // working when the topic row wraps to two lines or the month row appears.
    var stack = document.createElement('div');
    stack.className = 'filter-stack';
    filtersEl.parentNode.insertBefore(stack, filtersEl);
    stack.appendChild(filtersEl);
    stack.appendChild(yearRow);
    stack.appendChild(monthRow);
    stack.appendChild(dayRow);
  }
  // The stack is usually the server's, in which case the block above never
  // runs. The month row is in that markup already; the day row is too, on
  // pages built since it existed -- but a page built before that has no
  // .day-filters to find, so put ours in rather than silently offering no
  // day filter on the older paged views.
  var builtStack = document.querySelector('.filter-stack');
  if (builtStack && dayRow.parentNode !== builtStack) {
    builtStack.appendChild(dayRow);
  }
  // Built now, not on first interaction. The month row is empty until a year
  // is picked so it needs no startup call; this one carries Today and
  // Yesterday from the moment the page loads, which is the whole question it
  // was added to answer. Omitting this shipped an empty, display:none row.
  rebuildDayRow();

  var yearPills = Array.from(yearRow.querySelectorAll('.filter-pill'));
  yearPills.forEach(function(p) { p.addEventListener('click', function() { setYear(p.dataset.year); }); });

  pills.forEach(p => p.addEventListener('click', () => setTag(p.dataset.tag)));
  sbTags.forEach(t => t.addEventListener('click', () => setTag(t.dataset.tag)));

  if (searchInput) {
    searchInput.addEventListener('input', e => {
      searchTerm = e.target.value;
      applyFilters();
    });

    // ?q= deep link. The caller is the inline search box on every post page,
    // which navigates to /blog/?q=<term> on Enter -- not the homepage topic
    // section, which used to link this way and now uses ?topic= instead,
    // because a full-text search could not reproduce the counts it displayed.
    //
    // Applied here, not where the box is pre-filled further up: that code runs
    // before this listener is registered, so the 'input' event it dispatches is
    // lost and the box ends up populated with nothing filtered.
    const qDeepLink = new URLSearchParams(window.location.search).get('q');
    if (qDeepLink) {
      searchInput.value = qDeepLink;
      searchTerm = qDeepLink;
      applyFilters();
    }
  }

  // ?service= deep link from the homepage AWS coverage section. Same filter
  // the sidebar click uses, so the number on the chip is the number shown.
  const svcLink = new URLSearchParams(window.location.search).get('service');
  if (svcLink) {
    activeService = svcLink.toLowerCase();
    document.querySelectorAll('.svc-row').forEach(function (row) {
      const b = row.querySelector('.svc-name');
      row.classList.toggle('active', !!b && b.dataset.service === activeService);
    });
    applyFilters();
  }

  // ?topic= deep link from the homepage "Tools I work with" section.
  const topicLink = new URLSearchParams(window.location.search).get('topic');
  if (topicLink) {
    activeTopic = topicLink.toLowerCase();
    const note = document.getElementById('results-count');
    applyFilters();
    if (note && !note.dataset.topicNoted) {
      note.dataset.topicNoted = '1';
      note.textContent += ' mentioning ' + topicLink;
    }
  }

  // Sort toggle — inject next to results count
  var sortAsc = false;
  // Reused from the page when present, built only as a fallback -- the same
  // reason as the year row above. Inserting a 27px control after paint pushed
  // the entire post list down by that much on every visit.
  var sortBtn = document.querySelector('.sort-btn');
  if (!sortBtn) {
    sortBtn = document.createElement('button');
    sortBtn.className = 'sort-btn';
    sortBtn.title = 'Toggle sort order';
    sortBtn.innerHTML = '<span class="sort-icon">↓</span> Newest';
    if (countEl) countEl.after(sortBtn);
  }

  function applySort() {
    var sorted = Array.from(grid.querySelectorAll('.post-card')).sort(function(a, b) {
      var da = a.dataset.date || '';
      var db = b.dataset.date || '';
      return sortAsc ? da.localeCompare(db) : db.localeCompare(da);
    });
    sorted.forEach(function(c) { grid.appendChild(c); });
  }

  sortBtn.addEventListener('click', function() {
    sortAsc = !sortAsc;
    sortBtn.innerHTML = sortAsc
      ? '<span class="sort-icon">↑</span> Oldest'
      : '<span class="sort-icon">↓</span> Newest';
    // Sorting needs the whole archive, not the 24 cards this page shipped.
    hydrate().then(function () { applySort(); applyFilters(); });
  });

  // Put the reader back where they were.
  //
  // ?tag= was already honoured here, because the portfolio links in with it.
  // Year, month and sort were not, so a reader who picked 2025 / March /
  // Oldest, opened a post and came back got the default view -- the same
  // complaint as What's New, on a page that already had half the machinery.
  //
  // Order matters: setYear() clears the month by design (a month without its
  // year is meaningless), so the month has to be restored after it. Sort is
  // applied before the filters so the count and the order settle together
  // rather than in two visible steps.
  var urlParams = new URLSearchParams(window.location.search);
  var tagParam = urlParams.get('tag');
  var yearParam = urlParams.get('year');
  var monthParam = urlParams.get('month');
  var dayParam = urlParams.get('day');

  if (urlParams.get('sort') === 'oldest' && sortBtn) {
    sortAsc = true;
    sortBtn.innerHTML = '<span class="sort-icon">↑</span> Oldest';
    applySort();
  }
  // Only a value this page actually offers. A stale or hand-edited
  // ?year=1998 should show the archive, not an empty grid under a lit pill.
  if (yearParam && yearPills.some(function (p) {
        return p.dataset.year === yearParam; })) {
    setYear(yearParam);
    // Assigned rather than clicked. setYear() clears the month by design, and
    // at this point the archive has not arrived -- so the month's pill does
    // not exist yet to be found or pressed. rebuildMonthRow() runs again when
    // cards.json lands, lights the right pill, and drops a month this year
    // does not have.
    if (monthParam && /^[01][0-9]$/.test(monthParam)) {
      activeMonth = monthParam;
      rebuildMonthRow();
      rebuildDayRow();
    }
  }
  if (tagParam) {
    setTag(tagParam.toLowerCase());
  } else {
    applyFilters();
  }

  // Everything above restores; from here on, changes are written back.
  // Set after the restore so that re-applying the state cannot rewrite the
  // URL it was just read from -- which on a half-applied restore would mean
  // saving a state the reader never chose.
  // A day, last, because it is the narrowest. Only a real date in the
  // shape the cards carry -- a hand-edited ?day=banana should show the
  // archive rather than an empty grid under a lit pill, same rule as the
  // year and month above.
  if (dayParam && /^\d{4}-\d{2}-\d{2}$/.test(dayParam)) {
    activeDay = dayParam;
    rebuildDayRow();
    applyFilters();
  }
  urlReady = true;
  writeUrl();

  // The rest of the archive is fetched when something actually needs it, and
  // not before.
  //
  // It used to arrive at idle on every visit: requestIdleCallback with a
  // 2500ms timeout, which on a phone means it fires whether the browser is
  // idle or not, right while the reader is still scrolling. That built 199
  // more cards into the page -- 5,473 DOM nodes against the 24 posts actually
  // on screen -- and the cost is not the fetch, it is the layout and paint of
  // everything after it. Traced on an emulated phone: 3.35s of paint and 3.34s
  // of layout on this page.
  //
  // Nothing is lost, because every path that needs the whole set already asks
  // for it: search, any filter, and sorting all call hydrate() and wait. A
  // reader who lands on /blog/ and reads the newest posts now never pays for
  // the other 199.
  if (grid) {
    // A reader who types or clicks a filter must not get a search over 24
    // posts, so every entry point waits for the full set first.
    if (searchInput) searchInput.addEventListener('focus', hydrate, { once: true });
    document.addEventListener('click', function (e) {
      // .post-cal-d is in this list because a calendar cell is a filter
      // click that does not look like one: it carries no .filter-pill
      // class, so without it picking the 3rd would filter the newest 24
      // posts and present that as the day.
      if (e.target.closest('.filter-pill, .sb-tag, .svc-name, .topic-chip, .post-cal-d')) hydrate();
    }, true);

    // Deep links are the exception: ?q=, ?tag=, ?service= and ?topic= all
    // filter the page the moment it loads, with no click to hang the fetch
    // off. They were correct only because idle hydration happened to run a
    // moment later and re-applied the filter over the full set -- so removing
    // it without this would make a shared link quietly return matches from
    // the newest 24 posts and call that the archive.
    //
    // year, month and sort are in this list for the same reason. A restored
    // ?year=2025 filtering over the 24 posts this page ships would show a
    // convincing, short year -- the worst kind of wrong, because nothing
    // about it looks broken.
    const dl = new URLSearchParams(window.location.search);
    if (dl.get('q') || dl.get('tag') || dl.get('service') || dl.get('topic') ||
        dl.get('year') || dl.get('month') || dl.get('day') || dl.get('sort')) {
      hydrate().then(function () {
        if (sortAsc) applySort();
        applyFilters();
      });
    }
  }
  // One compact control surface for the archive's existing filter state.
  if (grid && builtStack && topicSel && yearSel && riverSearch) {
    const style = document.createElement('style');
    style.textContent = `
.filter-stack.river-mode > .filters, .sort-btn.river-original {display:none!important}
.filter-stack.river-mode {background:var(--surface);border-bottom:1px solid var(--border)}
#river {max-width:620px;margin:auto;padding:10px 16px;color:var(--text);font:15px/1.4 "DM Sans",sans-serif}
#river * {box-sizing:border-box}
#river button {display:block;color:inherit;background:none;border:0;padding:5px 9px;min-height:42px;font:inherit;cursor:pointer}
#river :focus-visible {outline:2px solid currentColor;outline-offset:1px}
#river button:disabled {opacity:.36;cursor:default}
#river input {width:100%;display:block;padding:9px 16px;font:16px "DM Sans",sans-serif;border:1px solid var(--border);border-radius:24px;color:inherit;background:var(--card-bg)}
#river .stones {display:flex;gap:12px;margin:11px auto 3px;max-width:460px}
#river input::placeholder {color:var(--text-muted);opacity:1}
@media(max-width:760px){body:has(#river .rock[aria-expanded=true]) #fb-btn{visibility:hidden}}
#river .panel {scrollbar-width:thin}
#river .bar .apply {white-space:nowrap}
#river .rock{flex:1;padding:0;height:clamp(50px,14vw,66px);position:relative;isolation:isolate;overflow:hidden;border-radius:57% 43% 52% 48% /65% 60% 40% 35%;background:radial-gradient(ellipse at 37% -15%,#86827a,#4a4844 43%,#292825 76%);color:#fff2dc;box-shadow:inset 0 2px 3px #fff5,inset -2px -6px 7px #0009,0 6px 6px -3px #27190470;font:600 19px Georgia;text-shadow:0 1px 2px #000;transition:transform .2s}#river .rock:nth-child(2){border-radius:48% 52% 37% 63% /60% 66% 34% 40%}#river .rock:last-child{border-radius:62% 38% 47% 53% /62% 66% 34% 38%}#river .rock:before{content:"";position:absolute;inset:0;z-index:-1;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='148' height='148'%3E%3Cfilter id='f'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.51' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Cpath filter='url(%23f)' opacity='.95' d='M0 0h148v148H0z'/%3E%3C/svg%3E");opacity:.8;mix-blend-mode:overlay;background-size:91px}#river .rock[aria-expanded=true]{background:radial-gradient(ellipse at 36% 0%,#fff5da,#dec19c 60%,#ab815a);color:#372315;text-shadow:0 1px #fff6;box-shadow:inset 0 -5px 8px #70442577,0 6px 7px -4px #27190470;transform:translateY(-2px)}
#river .chips {display:flex;align-items:center;flex-wrap:wrap;gap:5px;max-height:88px;overflow:auto}
#river .chips:not(:empty){margin-top:10px}
#river .chips button {border:1px solid var(--border);font-size:13px;min-height:34px;border-radius:20px;overflow-wrap:anywhere}
#river .chips .clear {margin-left:auto;border:none;text-decoration:underline}
#river .panel:not(:empty) {margin-top:10px;border:1px solid var(--border);background:var(--card-bg);border-radius:16px;padding:8px;max-height:min(440px,calc(100svh - var(--nav-h,64px) - var(--occasion-banner-h,0px) - 242px));overflow:auto}
#river .choices {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:3px}
#river .choices button {border:1px solid var(--border);border-radius:11px;padding:3px}
#river .days {grid-template-columns:repeat(7,minmax(0,1fr));gap:0;text-align:center}
#river .days button {border:0}
#river .days button:enabled:after {content:'';display:block;width:4px;height:4px;border-radius:50%;margin:1px auto;background:currentColor}
#river .bar {display:flex;align-items:center;justify-content:space-between;font-size:14px}
#river .bar button {padding:4px 7px;border-radius:18px}
#river .year {justify-content:center;gap:14px;font:20px Georgia,serif}
#river .wide {width:100%;text-align:left;border-bottom:1px solid var(--border)}
#river .center {text-align:center;width:100%}
#river button.on,#river button.apply {background:var(--text);color:var(--surface);border-radius:13px}
#river .bar:last-child {margin-top:6px}
@media(max-height:530px){.filter-stack.river-mode{position:relative;top:auto}#river .panel:not(:empty){max-height:300px}}
@media(max-width:380px){#river{padding-inline:10px}#river .bar:not(.year){font-size:12px}}
`;
    document.head.appendChild(style);
    const root = document.createElement('div');
    root.id = 'river';
    const el = (parent, cls, tag='div') => {
      const node = document.createElement(tag);
      node.className = cls;
      parent.appendChild(node);
      return node;
    };
    root.appendChild(riverSearch);
    const stones = el(root,'stones'), chips = el(root,'chips'), panel = el(root,'panel');
    const dockRow = document.createElement('div');
    dockRow.className = 'river-dock';
    stones.before(dockRow);
    dockRow.append(stones);
    const shortcuts = document.querySelector('#section-jumps.wood');
    if (shortcuts) dockRow.append(shortcuts);
    panel.id = 'river-panel';
    const compact = matchMedia('(max-width:820px), (any-pointer:coarse)');
    let topicQuery = '';
    function searchTopics() {
      const query = topicSearch.value.trim().toLowerCase();
      topicQuery = topicSearch.value;
      let matches = 0;
      for (const item of panel.querySelectorAll('.wide')) {
        item.hidden = !item.textContent.toLowerCase().includes(query);
        if (!item.hidden) matches++;
      }
      empty.hidden = matches > 0;
    }
    const topicSearch = document.createElement('input');
    topicSearch.type = 'search';
    topicSearch.placeholder = 'Search topics';
    topicSearch.setAttribute('aria-label','Search topics');
    topicSearch.addEventListener('input',searchTopics);
    const empty = document.createElement('p');
    empty.textContent = 'No matching topics';
    empty.setAttribute('role','status');
    const days = Object.keys(dayCounts()).sort().reverse();
    const archiveYears = Array.from(yearSel.options, o=>o.value).filter(y=>/^\d{4}$/.test(y)).sort().reverse();
    let open = '', calendar = false;
    const button = (parent,label,click,cls='',disabled=false) => {
      const b = el(parent,cls,'button');
      b.type = 'button';
      b.textContent = label;
      b.disabled = disabled;
      b.onclick = click;
      return b;
    };
    function close() {
      const trigger = stones.querySelector('[aria-expanded=true]');
      open = '';
      refreshRiver();
      if (trigger) trigger.focus({preventScroll:true});
    }
    function change(fn) {
      if (hydrated) return fn();
      hydrate().then(()=>{
        if (hydrated) fn();
        else panel.textContent = 'Archive unavailable. Please try again.';
      });
    }
    function chooseDate(y='all',m='all',d='all') {
      activeDay = d;
      activeYear = yearSel.value = y;
      activeMonth = m;
      rebuildMonthRow();
      rebuildDayRow();
      applyFilters();
    }
    const defaultEmpty = emptyEl && Array.from(emptyEl.childNodes);
    for (const title of ['Topics','Date','Sort']) {
      const b = button(stones,title,()=>{
        if (open === title) return close();
        topicQuery = '';
        open = title;
        calendar = activeDay !== 'all';
        refreshRiver();
        panel.scrollTop = 0;
        if (!hydrated) change(refreshRiver);
      },'rock');
      b.setAttribute('aria-controls',panel.id);
    }
    document.addEventListener('pointerdown',e=>{
      if (compact.matches && open && !panel.contains(e.target) && !stones.contains(e.target)) {
        open = '';
        refreshRiver();
      }
    });
    let dragStart;
    panel.addEventListener('touchstart', e=>{
      dragStart = panel.scrollTop <= 0 && e.touches.length === 1 ? e.touches[0].clientY : null;
    }, {passive:true});
    panel.addEventListener('touchend', e=>{
      if (compact.matches && dragStart != null && e.changedTouches[0].clientY - dragStart > 70) close();
      dragStart = null;
    });
    compact.addEventListener('change',()=>{ if(open) close(); });
    root.addEventListener('keydown',e=>{
      if (e.key === 'Escape' && open) { e.stopPropagation(); close(); }
    });
    function drawDate() {
      const y = activeYear !== 'all' ? activeYear : activeDay !== 'all' ? activeDay.slice(0,4) : archiveYears[0];
      const i = archiveYears.indexOf(y);
      const m = activeMonth !== 'all' ? activeMonth : activeDay.slice(5,7);
      const bar = el(panel,'bar year');
      const select = yr=>change(()=>{ calendar=false; chooseDate(yr); });
      button(bar,'‹',()=>select(archiveYears[i+1]),'',i>=archiveYears.length-1).setAttribute('aria-label','Previous year');
      button(bar,y,()=>select(y),activeYear===y && !m?'on':'').title='All posts in '+y;
      button(bar,'›',()=>select(archiveYears[i-1]),'',i<=0).setAttribute('aria-label','Next year');
      const months = el(panel,'choices');
      MONTH_NAMES.forEach((name,index)=>{
        const value = String(index+1).padStart(2,'0');
        button(months,name,()=>change(()=>{calendar=false;chooseDate(y,value);}),m===value?'on':'',!days.some(d=>d.startsWith(y+'-'+value)));
      });
      if (m) button(panel,calendar?'Hide calendar ↑':'Choose a day ↓',()=>{calendar=!calendar;refreshRiver();if(calendar)panel.scrollTop=panel.scrollHeight;},'center');
      if (m && calendar) {
        const table = el(panel,'choices days');
        for (const day of 'SMTWTFS') el(table,'','small').textContent = day;
        for(let j=0;j<new Date(+y,+m-1,1).getDay();j++) el(table,'');
        for(let j=1;j<=new Date(+y,+m,0).getDate();j++){
          const iso = y+'-'+m+'-'+String(j).padStart(2,'0');
          button(table,j,()=>change(()=>{chooseDate(y,m,iso);close();}),iso===activeDay?'on':'',!dayCounts()[iso]).setAttribute('aria-label',iso);
        }
      }
      const shortcuts = el(panel,'bar');
      button(shortcuts,'All dates',()=>chooseDate());
      const today = isoLocal(new Date());
      const yesterday = isoLocal(new Date(Date.now()-86400000));
      days.slice(0,2).forEach(d=>button(shortcuts,dayLabel(d,today,yesterday),()=>change(()=>{chooseDate(d.slice(0,4),d.slice(5,7),d);close();})));
      const count = filtersActive() ? cards.filter(c=>c.style.display!=='none').length : cards.length;
      button(shortcuts, hydrated ? 'Show ' + count : 'Done',close,'apply');
    }
    refreshRiver = function () {
      const focused = document.activeElement;
      const oldPos = panel.scrollTop;
      const restore = panel.contains(focused) && focused.textContent;
      const todayActive = activeDay === isoLocal(new Date());
      if (emptyEl) {
        const noPostsToday = hydrated && todayActive && !dayCounts()[activeDay];
        if (noPostsToday && !emptyEl.querySelector('a')) {
          emptyEl.replaceChildren();
          el(emptyEl,'','h3').textContent = 'No posts today.';
          const latest = el(emptyEl,'','a');
          latest.href = '/blog/';
          latest.textContent = 'View latest posts →';
        } else if (!noPostsToday && emptyEl.firstChild !== defaultEmpty[0]) {
          emptyEl.replaceChildren(...defaultEmpty);
        }
      }
      for(const b of stones.querySelectorAll('[aria-controls]')) b.setAttribute('aria-expanded',String(open===b.textContent));
      chips.replaceChildren();
      if(activeTag!=='all') button(chips,(topicSel.selectedOptions[0]?.textContent.replace(/ \(\d+\)$/,'')||activeTag)+' ×',()=>setTag('all'));
      if(activeDay!=='all'||activeYear!=='all') button(chips,(activeDay!=='all'?activeDay:((MONTH_NAMES[+activeMonth-1]||'')+' '+activeYear).trim())+' ×',()=>chooseDate());
      if(activeService!=='all') button(chips,activeService+' ×',()=>setService('all'));
      if(activeTopic!=='all') button(chips,activeTopic+' ×',()=>{activeTopic='all';applyFilters();});
      if(sortAsc) button(chips,'Oldest ×',()=>sortBtn.click());
      if(filtersActive()) button(chips,'Clear',()=>{
        open=''; activeTopic='all'; searchTerm=riverSearch.value='';
        if(sortAsc) sortBtn.click();
        setTag('all'); chooseDate();
      },'clear');
      panel.replaceChildren();
      if (open && compact.matches) {
        const head = el(panel,'filter-title');
        head.textContent = open;
        button(head,'Close',close);
        if (open === 'Topics') {
          topicSearch.value = topicQuery;
          panel.append(topicSearch);
        }
      }
      if(open==='Date') drawDate();
      if(open==='Topics') for(const o of topicSel.options) {
        button(panel,o.textContent,()=>change(()=>{setTag(o.value);close();}),'wide'+(o.value===activeTag?' on':''));
      }
      if(open==='Sort') ['Newest first','Oldest first'].forEach((label,i)=>{
        button(panel,label,()=>change(()=>{if(!!i!==sortAsc)sortBtn.click();close();}),'wide'+(!!i===sortAsc?' on':''));
      });
      if (open === 'Topics' && compact.matches) {
        panel.append(empty);
        searchTopics();
        if (focused === topicSearch) topicSearch.focus({preventScroll:true});
      }
      if(restore) Array.from(panel.querySelectorAll('button')).find(b=>b.textContent===restore)?.focus({preventScroll:true});
      panel.scrollTop = oldPos;
    };
    riverSearch.addEventListener('focus',()=>{ if(open){open='';refreshRiver();} });
    riverSearch.addEventListener('input',()=>{ if(!hydrated) hydrate(); });
    refreshRiver();
    builtStack.prepend(root);
    builtStack.classList.add('river-mode');
    sortBtn.classList.add('river-original');
  }
})();

// ── Screenshot / diagram lightbox ───────────────────
(function () {
  var jkPost = document.getElementById('jk-post');
  if (!jkPost) return;
  var imgs = Array.prototype.slice.call(jkPost.querySelectorAll('img'));
  // Top-level inline SVG diagrams (architecture/flow diagrams authored
  // directly in a post). Excludes any SVG nested inside one we've already
  // wrapped, so re-running this logic never double-wraps.
  var svgs = Array.prototype.slice.call(jkPost.querySelectorAll('svg')).filter(function (svg) {
    return !svg.closest('.zoomable-img');
  });
  if (!imgs.length && !svgs.length) return;

  var overlay = document.createElement('div');
  overlay.className = 'lightbox-overlay';
  overlay.innerHTML =
    '<button class="lightbox-x" aria-label="Close">&times;</button>' +
    '<img class="lightbox-img" alt=""/>' +
    '<div class="lightbox-svg"></div>' +
    '<button class="lightbox-close" aria-label="Close">Close</button>';
  document.body.appendChild(overlay);
  var lbImg = overlay.querySelector('.lightbox-img');
  var lbSvg = overlay.querySelector('.lightbox-svg');

  // Blogger serves a resized thumbnail in <img src> (e.g. "/s600/" or
  // "=w640-h156") — fine for the inline post, but blurry once stretched
  // to fill the lightbox. Swap in Blogger's "s0" marker (original,
  // unscaled size) so the zoomed view is actually sharp.
  function fullResSrc(src) {
    if (!src || src.indexOf('googleusercontent.com') === -1) return src;
    return src.replace(/\/s\d+\//, '/s0/').replace(/=([a-zA-Z])\d+(-[a-zA-Z]\d+)?$/, '=s0');
  }

  function openImg(src, alt) {
    lbSvg.style.display = 'none';
    lbSvg.innerHTML = '';
    lbImg.style.display = '';
    lbImg.src = fullResSrc(src);
    lbImg.alt = alt || '';
    overlay.classList.add('open');
  }
  function openSvg(svg) {
    lbImg.style.display = 'none';
    lbImg.src = '';
    lbSvg.style.display = '';
    lbSvg.innerHTML = '';
    var clone = svg.cloneNode(true);
    clone.removeAttribute('width');
    clone.removeAttribute('height');
    clone.style.width = 'min(900px, 90vw)';
    clone.style.height = 'auto';
    lbSvg.appendChild(clone);
    overlay.classList.add('open');
  }
  function close() {
    overlay.classList.remove('open');
    lbImg.src = '';
    lbSvg.innerHTML = '';
  }

  function addTrigger(el, onClick) {
    var wrap = document.createElement('span');
    wrap.className = 'zoomable-img';
    el.parentNode.insertBefore(wrap, el);
    wrap.appendChild(el);
    var btn = document.createElement('button');
    btn.className = 'zoom-trigger';
    btn.setAttribute('aria-label', 'Zoom image');
    btn.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 4H5a1 1 0 0 0-1 1v4"/><path d="M15 4h4a1 1 0 0 1 1 1v4"/><path d="M4 15v4a1 1 0 0 0 1 1h4"/><path d="M20 15v4a1 1 0 0 1-1 1h-4"/></svg>';
    wrap.appendChild(btn);
    btn.addEventListener('click', function (e) {
      e.preventDefault();
      onClick();
    });
  }

  imgs.forEach(function (img) {
    addTrigger(img, function () { openImg(img.srcset ? img.src : (img.currentSrc || img.src), img.alt); });
  });
  svgs.forEach(function (svg) {
    addTrigger(svg, function () { openSvg(svg); });
  });

  overlay.querySelector('.lightbox-x').addEventListener('click', close);
  overlay.querySelector('.lightbox-close').addEventListener('click', close);
  overlay.addEventListener('click', function (e) {
    if (e.target === overlay) close();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && overlay.classList.contains('open')) close();
  });
})();

// ── Back to top ───────────────────────────────────
(function () {
  var btn = document.getElementById('back-top');
  if (!btn) return;
  function checkScroll() {
    var scrolled = window.scrollY || document.documentElement.scrollTop || document.body.scrollTop;
    btn.classList.toggle('show', scrolled > 400);
  }
  window.addEventListener('scroll', checkScroll, { passive: true });
  document.addEventListener('scroll', checkScroll, { passive: true });
  btn.addEventListener('click', function () {
    window.scrollTo({ top: 0, behavior: 'smooth' });
  });
})();

// Load the shared automatic copyright footer on every blog surface.
//
// The cache-busting token is carried over from this file's own URL rather than
// hardcoded: sync_blog.py stamps blog.js and site-footer.js with one combined
// hash, so whatever version loaded this script is the correct version of the
// script it injects. Without a token the browser reruns a cached copy — which
// matters because site-footer.js is what registers the service worker.
(function () {
  // Two injections, two guards. There used to be one:
  //
  //     if (document.querySelector('script[data-site-footer]')) return;
  //
  // at the top, which was right when site-footer.js was the only thing this
  // block loaded. Then every page started shipping its own
  // <script data-site-footer> tag in its head -- 426 of them -- so the guard
  // matched on every single page and returned BEFORE the occasion banner
  // below was ever reached. The banner had been extracted from index.html
  // precisely so it would show on the blog and the posts, and from that day it
  // showed on neither. Nothing errored; there is simply no banner, on days
  // there ought to be one, and the next Diwali is the sort of thing you notice
  // a year late.
  //
  // Each injection now guards on its OWN marker, so neither can suppress the
  // other.
  var version = '';
  var self = document.currentScript ||
             document.querySelector('script[src*="/blog/assets/blog.js"]');
  if (self) {
    var match = /[?&]v=([0-9a-zA-Z]+)/.exec(self.getAttribute('src') || '');
    if (match) version = '?v=' + match[1];
  }

  if (!document.querySelector('script[data-site-footer]')) {
    var script = document.createElement('script');
    script.src = '/blog/assets/site-footer.js' + version;
    script.setAttribute('data-site-footer', '');
    document.body.appendChild(script);
  }

  // The occasion banner, injected the same way and for the same reason. It was
  // inline in index.html, so a reader arriving straight at a post on
  // Independence Day saw nothing and the site looked like two different sites
  // on the same day. Injecting from here reaches every blog surface including
  // the arch pages, which sync_blog.py never rebuilds and so cannot be given a
  // new script tag.
  if (!document.querySelector('script[data-occasion-banner]')) {
    var ob = document.createElement('script');
    ob.src = '/blog/assets/occasion-banner.js' + version;
    ob.setAttribute('data-occasion-banner', '');
    document.body.appendChild(ob);
  }
})();

// Service worker registration lives in site-footer.js, which every page on the
// site loads — the portfolio root and resume include it directly, and the
// block above injects it here. That makes it the one place registration
// reaches the whole origin rather than just /blog/.

// ---------------------------------------------------------------------------
// "Read this with AI" and "Save as PDF", on every post page.
//
// Injected from here rather than written into a template, and that is the whole
// reason it reaches every post: the 32 arch, Azure and GCP pages are
// externally_built, so sync_blog.py never regenerates them. A template change
// would reach ~118 of 150 posts and silently miss the rest. blog.js loads on
// every blog surface including those pages.
//
// The prompt carries the title, the canonical URL and the opening paragraphs.
// The URL alone would be cleaner, but only models that can browse could read it;
// the excerpt makes it work everywhere, at the cost of a length budget.
(function () {
  // Under the header meta, not above Previous/Next. Both actions are decided
  // early rather than after reading: "save this for later" is a decision made
  // before the first paragraph, and "explain this" is reached for mid-post,
  // when the reader is nowhere near the bottom. The site already has floating
  // .back-top and .ask-launcher controls, so a reader deep in a post is not
  // short of things to press -- what was missing was something visible at the
  // point the decision is actually made.
  //
  // .post-info, NOT .post-header-meta. The header runs eyebrow, h1,
  // description, then .post-info -- the date and read-time line. Anchoring to
  // .post-header-meta put the row ABOVE the title, because that class is the
  // eyebrow rather than the meta line its name suggests. Present on all 150
  // post pages, sync-built and hand-built alike; checked before moving here.
  var body = document.querySelector('.post-body');
  var meta = document.querySelector('.post-info');
  var anchor = document.querySelector('nav.post-nav') ||
               document.getElementById('disqus_thread');
  if (!body || !(meta || anchor) || document.querySelector('.pa-line')) return;

  // Vendors whose prefill parameter is documented enough to rely on. Two, not
  // five: each is an undocumented ?q= that can change without notice and fails
  // silently -- an empty chat window, no error. "Copy prompt" is the one that
  // cannot break, and it covers Gemini, Perplexity and Grok as well.
  var VENDORS = [
    { name: 'ChatGPT', url: 'https://chatgpt.com/?q=' },
    { name: 'Claude',  url: 'https://claude.ai/new?q=' }
  ];

  // Two budgets, because the two paths have different limits and conflating
  // them was the bug: a URL must survive a browser, a redirect and a vendor's
  // own router, and encoding roughly triples punctuation-heavy prose. The
  // CLIPBOARD has no such limit. Capping copied text at the URL's budget sent
  // people a prompt that stopped mid-sentence for no reason at all.
  // Raised from 900 on 2026-08-25 after testing on a phone: the ChatGPT and
  // Claude apps both received the prompt intact, so the original figure was
  // more cautious than it needed to be. 3,000 raw is roughly 6-9k once
  // encoded, which stays inside the ~8k a router or proxy typically accepts
  // while tripling what arrives in the chat. If a vendor ever starts
  // truncating, this is the number to lower -- not the copy path, which is
  // not a URL and has no such limit.
  var LINK_BUDGET = 3000;
  var COPY_BUDGET = 40000;

  function paragraphs() {
    var out = [];
    var ps = body.querySelectorAll('p');
    for (var i = 0; i < ps.length; i++) {
      var t = (ps[i].textContent || '').replace(/\s+/g, ' ').trim();
      if (t.length > 40) out.push(t);          // skip captions and one-liners
    }
    return out;
  }

  // Trim on a boundary, never mid-word. The old version sliced at a fixed count
  // and ended "...what changed was a routing decision. So th" -- which reads as
  // a broken feature rather than a deliberate excerpt. Prefer the end of a
  // paragraph, fall back to the end of a sentence, and only then cut at a space.
  function trimTo(text, budget) {
    if (text.length <= budget) return text;
    var cut = text.slice(0, budget);
    var para = cut.lastIndexOf('\n\n');
    if (para > budget * 0.5) return cut.slice(0, para).trim() + '\n\n[...continues at the URL above]';
    var dot = Math.max(cut.lastIndexOf('. '), cut.lastIndexOf('.\n'));
    if (dot > budget * 0.5) return cut.slice(0, dot + 1).trim() + ' [...continues at the URL above]';
    var space = cut.lastIndexOf(' ');
    return cut.slice(0, space > 0 ? space : budget).trim() + ' [...continues at the URL above]';
  }

  function prompt(budget) {
    var title = (document.querySelector('h1') || {}).textContent || document.title;
    var canon = document.querySelector('link[rel=canonical]');
    var url = canon ? canon.href : location.href;
    var text = trimTo(paragraphs().join('\n\n'), budget);
    var lead = budget >= COPY_BUDGET ? 'The article:' : 'It opens:';
    return 'Explain this article to me, and tell me what I should take away ' +
           'from it.\n\nTitle: ' + title.trim() + '\nURL: ' + url +
           '\n\n' + lead + '\n\n' + text;
  }

  var wrap = document.createElement('div');
  wrap.className = 'pa-line';
  wrap.innerHTML =
    '<span class="pa-menu">' +
      '<button type="button" class="pa-trig" aria-haspopup="true" aria-expanded="false">' +
        'Read this with AI <span aria-hidden="true">▾</span></button>' +
      '<span class="pa-pop" role="menu"></span>' +
    '</span>' +
    '<span class="pa-right"><button type="button" class="pa-pdf">Save as PDF</button></span>';

  var menu = wrap.querySelector('.pa-menu');
  var trig = wrap.querySelector('.pa-trig');
  var pop  = wrap.querySelector('.pa-pop');

  VENDORS.forEach(function (v) {
    var a = document.createElement('a');
    a.href = v.url + encodeURIComponent(prompt(LINK_BUDGET));
    a.target = '_blank';
    a.rel = 'noopener';
    a.setAttribute('role', 'menuitem');
    a.textContent = v.name;
    pop.appendChild(a);
  });

  var copy = document.createElement('button');
  copy.type = 'button';
  copy.setAttribute('role', 'menuitem');
  copy.textContent = 'Copy prompt';
  copy.addEventListener('click', function () {
    // The clipboard is not a URL: send the whole post, not an opening.
    var text = prompt(COPY_BUDGET);
    var done = function () {
      copy.textContent = 'Copied';
      setTimeout(function () { copy.textContent = 'Copy prompt'; }, 1600);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else { fallback(); }
    // execCommand is deprecated but is the only path on a non-secure origin or
    // an older browser, and this must not be the button that does nothing.
    function fallback() {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.cssText = 'position:fixed;top:-1000px;opacity:0';
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); done(); } catch (e) { /* nothing to do */ }
      document.body.removeChild(ta);
    }
  });
  pop.appendChild(copy);

  function close(refocus) {
    if (!menu.classList.contains('open')) return;
    menu.classList.remove('open');
    trig.setAttribute('aria-expanded', 'false');
    if (refocus) trig.focus();
  }

  trig.addEventListener('click', function (e) {
    e.stopPropagation();
    var open = menu.classList.toggle('open');
    trig.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) { var f = pop.querySelector('a,button'); if (f) f.focus(); }
  });

  // The three things a menu has to get right and usually does not.
  document.addEventListener('click', function (e) {
    if (!menu.contains(e.target)) close(false);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' || e.key === 'Esc') close(true);
  });
  pop.addEventListener('click', function () { close(false); });

  // Browsers take the PDF's default filename from document.title, so the save
  // dialog offered "AWS Architecture Series #29 - Strangler Fig ... | Jayanth
  // Katta Blog.pdf" -- the site suffix belongs in a browser tab, not in a
  // filename. Swap in a clean title for the duration of the print, then put the
  // real one back so the tab and any bookmark are unaffected.
  wrap.querySelector('.pa-pdf').addEventListener('click', function () {
    var original = document.title;
    var h1 = document.querySelector('h1');
    var name = (h1 ? h1.textContent : original)
      .replace(/\s*\|\s*Jayanth Katta Blog\s*$/, '')
      // Characters Windows and macOS refuse in a filename, plus the em dashes
      // these titles use throughout. A browser silently mangles them otherwise.
      .replace(/[\/:*?"<>|]/g, ' ')
      .replace(/[‐-―]/g, '-')
      .replace(/\s+/g, ' ')
      .trim()
      .slice(0, 120);

    var restore = function () {
      document.title = original;
      window.removeEventListener('afterprint', restore);
      window.removeEventListener('focus', restore);
      document.removeEventListener('visibilitychange', onVisible);
    };
    var onVisible = function () {
      // Only once the page is genuinely back in front. On mobile the share
      // sheet hides the page; restoring while it is still up would rename the
      // file out from under the save.
      if (document.visibilityState === 'visible') restore();
    };

    window.addEventListener('afterprint', restore);
    window.addEventListener('focus', restore);
    document.addEventListener('visibilitychange', onVisible);

    document.title = name || original;
    window.print();

    // A 5s timer was wrong, and mobile is where it showed: tapping Save as PDF
    // opens a share sheet, and picking Files, choosing a folder and confirming
    // routinely takes longer than that. The timer restored the site title
    // BEFORE the OS read it to name the file, so the PDF came out named after
    // the site rather than the post. The restore is now driven by the page
    // coming back into focus, with a 10-minute backstop purely so a tab that
    // never regains focus does not keep the stripped title forever.
    setTimeout(restore, 600000);
  });

  const more = document.querySelector('header.post-header .article-more');
  if (more) {
    more.querySelector('summary').after(wrap);
  } else if (meta) {
    // After the date line, which closes the header block -- so the row belongs
    // to the header rather than interrupting the title-to-body run.
    meta.parentNode.insertBefore(wrap, meta.nextSibling);
    wrap.classList.add('pa-top');
  } else {
    anchor.parentNode.insertBefore(wrap, anchor);
  }
})();

/* ── Subscribe form ───────────────────────────────────────────────────────
   Progressive enhancement, deliberately.

   The form already works with no JavaScript: it POSTs to Buttondown and the
   browser navigates to their confirmation page. That is the floor, and it is
   why the markup carries a real action and method rather than being wired up
   here. This only improves on it -- posting in the background so the reader
   keeps their place in the list they were reading.

   If anything below throws, the submit handler is simply never attached and
   the native form takes over. There is no state in which the button does
   nothing. */
(function () {
  var form = document.getElementById('sub-form');
  if (!form) return;
  var msg = document.getElementById('sub-msg');
  var btn = form.querySelector('.sub-btn');
  var input = form.querySelector('.sub-input');

  function say(text, kind) {
    if (!msg) return;
    msg.textContent = text;
    msg.className = 'sub-msg show ' + kind;
  }

  form.addEventListener('submit', function (e) {
    if (!input || !input.value) return;          // let the browser validate
    e.preventDefault();
    // target="_blank" is on the form for the no-JS path. Once we are handling
    // it here, leaving it would open a blank tab on every submit.
    form.removeAttribute('target');
    btn.disabled = true;
    var original = btn.textContent;
    btn.textContent = 'Subscribing…';

    fetch(form.action, {
      method: 'POST',
      mode: 'no-cors',                           // Buttondown's embed endpoint
                                                 // sends no CORS headers, so
                                                 // the response is opaque and
                                                 // cannot be read. Success is
                                                 // inferred from the request
                                                 // completing, which is what
                                                 // the no-JS path effectively
                                                 // does too.
      body: new FormData(form)
    }).then(function () {
      form.reset();
      say('Check your inbox to confirm — the email is from Buttondown.', 'ok');
    }).catch(function () {
      // The request itself failed: offline, blocked, DNS. Send them down the
      // path that does not depend on us.
      say('That did not go through. Try again, or subscribe via RSS.', 'err');
    }).then(function () {
      btn.disabled = false;
      btn.textContent = original;
    });
  });
})();

// One listening preference for the blog queue and individual recordings.
function blogSpeedControl(media) {
  const key = 'jk-playback-speed';
  const speeds = [0.75, 1, 1.25, 1.5, 1.75, 2];
  const control = document.createElement('select');
  control.setAttribute('aria-label', 'Playback speed');
  control.style.cssText = 'appearance:none;cursor:pointer;text-align:center;text-align-last:center;font:600 14px system-ui;color:inherit;background:transparent;border:1px solid currentColor;border-radius:18px;min-height:36px;width:58px;padding:0;flex:none';
  for (const speed of speeds) {
    const option = new Option(speed + '×', String(speed));
    option.style.cssText = 'color:CanvasText;background:Canvas';
    control.add(option);
  }
  function apply(speed) {
    control.value = String(speed);
    media.defaultPlaybackRate = speed;
    media.playbackRate = speed;
  }
  function restore() {
    let speed;
    try { speed = Number(localStorage.getItem(key)); } catch {}
    apply(speeds.includes(speed) ? speed : Number(control.value));
  }
  control.value = '1';
  restore();
  if ('preservesPitch' in media) media.preservesPitch = true;
  media.addEventListener('loadedmetadata', restore);
  control.onchange = () => {
    apply(Number(control.value));
    try { localStorage.setItem(key, control.value); } catch {}
  };
  media.addEventListener('ratechange', () => {
    if (speeds.includes(media.playbackRate) && media.playbackRate !== Number(control.value)) {
      control.value = String(media.playbackRate);
      control.onchange();
    }
  });
  window.addEventListener('pageshow', restore);
  window.addEventListener('storage', event => { if (event.key === key) restore(); });
  return control;
}

// Store seconds by recording, independent of playback speed and queue order.
function blogResume(media) {
  const prefix = 'jk-listen-v1:';
  const last = prefix + 'last';
  let key, active = false, dirty = false, savedAt = 0;
  function read(k) {
    try { return localStorage.getItem(k); } catch { return null; }
  }
  function position() {
    const t = Number(read(key));
    return Number.isFinite(t) && t > 0 ? t : 0;
  }
  function save() {
    if (!active || !dirty || media.ended || media.error || !media.readyState) return;
    try {
      localStorage.setItem(key, String(media.currentTime));
      localStorage.setItem(last, key);
      savedAt = Date.now();
    } catch {}
  }
  function flush() {
    save();
    dirty = false;
  }
  media.addEventListener('loadedmetadata', () => {
    const t = position();
    if (t && t < media.duration) media.currentTime = t;
    active = true;
  });
  media.addEventListener('playing', () => { dirty = true; save(); });
  media.addEventListener('timeupdate', () => {
    if (media.paused || !active) return;
    dirty = true;
    if (Date.now() - savedAt >= 2000) save();
  });
  media.addEventListener('seeked', () => {
    if (active) { dirty = true; save(); }
  });
  media.addEventListener('pause', flush);
  media.addEventListener('ended', () => {
    dirty = false;
    try {
      localStorage.removeItem(key);
      if (read(last) === key) localStorage.removeItem(last);
    } catch {}
  });
  window.addEventListener('pagehide', flush);
  document.addEventListener('visibilitychange', () => { if (document.hidden) flush(); });
  return {
    track(kind, slug) {
      flush();
      active = false;
      key = prefix + kind + '~' + slug;
      return position();
    },
    lastIndex(songs) {
      const previous = read(last);
      return Math.max(0, songs.findIndex(s => prefix + s.kind + '~' + s.slug === previous));
    }
  };
}

// A first Play requests a shared recording by narration type. Page views never request audio.
(function () {
  const header = document.querySelector('article .post-header');
  const path = location.pathname.match(/^\/blog\/([a-z0-9-]{1,190})\/(?:index\.html)?$/);
  if (!header || !path || document.getElementById('bella-summary')) return;
  const tags = Array.from(header.querySelectorAll('.post-header-meta .tag-badge'), el => el.textContent).join(' ');
  const kind = /\b(life|health)\b/i.test(tags) ? 'full' : /\barchitecture\b/i.test(tags) ? 'architecture' : 'short';
  const labels = {full:'full article in English', architecture:'architecture briefing', short:'summary'};
  const box = document.createElement('div');
  box.id = 'bella-summary';
  box.style.cssText = 'margin:1rem 0;display:grid;justify-items:start;gap:.45rem';
  function makeButton(label) {
    const button = document.createElement('button');
    button.type = 'button';
    button.style.cssText = 'cursor:pointer;font:inherit;font-size:.94rem;color:inherit;background:transparent;border:1px solid currentColor;border-radius:24px;min-height:44px;padding:.5rem 1rem';
    button.textContent = '▶  Listen to ' + label;
    button.title = label + ' · elevenlabs.io';
    return button;
  }
  const button = makeButton(labels[kind]);
  const status = document.createElement('small');
  status.setAttribute('role', 'status');
  box.append(button, status);
  header.append(box);
  const choices = [button];
  function endpoint(choice) {
    const prefix = choice === button ? kind + '~' : '';
    return 'https://jayanth-audio.katta-jayant.workers.dev/bella/' + prefix + path[1];
  }
  function indicate(choice, saved) {
    const dot = choice.firstElementChild;
    dot.style.backgroundColor = saved ? '#29b66c' : '#e99b22';
    choice.setAttribute('aria-label', choice.textContent + (saved ? ', recorded' : ', creates a recording'));
  }
  for (const choice of choices) {
    const dot = document.createElement('span');
    dot.setAttribute('aria-hidden', 'true');
    dot.style.cssText = 'display:inline-block;width:.58em;height:.58em;margin-right:.55em;border-radius:50%;vertical-align:.06em';
    choice.prepend(dot);
    fetch(endpoint(choice), {credentials:'omit', cache:'no-store', referrerPolicy:'no-referrer'})
      .then(r => r.ok ? r.json() : null)
      .then(data => {
        if (!choice.hidden && typeof data?.saved === 'boolean') indicate(choice, data.saved);
      }).catch(() => {}); // Leave the indicator blank if status is unknown.
  }
  let current;
  for (const choice of choices) choice.addEventListener('click', async function (event) {
    if (!event.isTrusted || choice.disabled) return;
    choices.forEach(el => el.disabled = true);
    if (current) current.pause();
    status.textContent = 'Preparing audio…';
    try {
      const response = await fetch(endpoint(choice), {
        method: 'POST', headers: {'X-Listen': '1'}, credentials: 'omit', referrerPolicy: 'no-referrer'
      });
      if (response.status !== 200 || !response.headers.get('Content-Type')?.startsWith('audio/')) {
        status.textContent = [202,409,422,429].includes(response.status) ? await response.text() : 'Audio is temporarily unavailable.';
        return;
      }
      const player = document.createElement('audio');
      player.controls = true;
      player.title = choice.title;
      player.setAttribute('aria-label', choice.title);
      player.style.cssText = 'width:100%;max-width:24rem';
      blogResume(player).track(kind, path[1]);
      player.src = URL.createObjectURL(await response.blob());
      if (current) {
        URL.revokeObjectURL(current.src);
        current.remove();
      }
      indicate(choice, true);
      current = player;
      choices.forEach(el => el.hidden = el === choice);
      const row = document.createElement('div');
      row.style.cssText = 'display:flex;width:100%;max-width:29rem;gap:8px;align-items:center';
      player.style.minWidth = '0';
      row.append(player, blogSpeedControl(player));
      box.prepend(row);
      status.textContent = '';
      try { await player.play(); } catch { status.textContent = 'Tap Play to listen.'; }
    } catch {
      status.textContent = 'Audio is temporarily unavailable.';
    } finally {
      choices.forEach(el => el.disabled = false);
    }
  });
})();

// Blog playlist. Only the read-only recording library is reachable here.
(async function () {
  const filters = document.querySelector('.filter-stack');
  if (!filters || !/^\/blog\/(?:index\.html)?$/.test(location.pathname) || document.getElementById('listen')) return;
  const base = 'https://jayanth-audio.katta-jayant.workers.dev/playlist/';
  const read = async url => {
    const response = await fetch(url, {credentials:'omit'});
    if (!response.ok) throw Error('Library unavailable');
    return response.json();
  };
  const [library, cards] = await Promise.all([read(base + 'index'), read('/blog/cards.json')]);
  const bySlug = new Map(cards.map(c => [c.slug, c]));
  const songs = [];
  const seen = new Set();
  for (const item of library) {
    const card = bySlug.get(item.slug);
    if (!card || seen.has(item.slug) || !/^(full|architecture|short)$/.test(item.kind)) continue;
    seen.add(item.slug);
    const title = card.title.replace(/^.*?Architecture Series #\d+ — /, '').replace(/^Why I Pray: .*/, 'Why I Pray');
    const label = {full:'Full article',architecture:'Briefing',short:'Summary'}[item.kind];
    songs.push({...item, title:card.title.startsWith('Health: ') ? card.title.slice(8) : title,
      category:card.tag1.replace(' Architecture Series','') + ' · ' + label});
  }
  if (!songs.length) return;
  songs.sort((a,b) => Number(b.slug === 'why-i-pray') - Number(a.slug === 'why-i-pray'));
  filters.insertAdjacentHTML('beforebegin', `<style>
#listen{margin:16px auto;width:min(92%,680px);scroll-margin-top:110px;font:15px/1.4 system-ui;position:relative;z-index:2}
#listen [hidden]{display:none!important}
#listen button{border:0;background:none;color:inherit;cursor:pointer;padding:0;font:inherit;text-align:left;min-height:44px}
#listen .lr{display:flex;align-items:center;gap:6px}
#listen .lr button{display:grid;place-items:center;min-width:36px}
#listen #lplay{border-radius:50%;width:40px;height:40px;min-height:40px;background:#d1ad89;color:#241f1b}
#listen #ltoggle{display:block;flex:1;min-width:0;padding-left:5px}
#listen b{display:block;font:500 16px system-ui;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#listen small{display:block;font:12px/1.5 system-ui;opacity:.8}
#listen #lstatus:empty{display:none}
#listen #lseek{accent-color:#c79d76;width:100%;height:24px;margin:0;cursor:pointer;background:transparent}
#listen #lqueue{max-height:310px;overflow:auto}
#listen #lqueue button{display:flex;align-items:center;gap:12px;width:100%;padding:10px 0;border-top:1px solid #998c8040}
#listen #lqueue span{flex:1;min-width:0;overflow-wrap:anywhere}
#listen #lqueue [aria-current=true] span{font-weight:650}
#listen #lqueue [aria-current=true] .gold{border-bottom:2px solid #c79d76}
#listen button:focus-visible{outline:2px solid #c79d76}
#listen #lcontrols{display:flex;align-items:center}
@media(max-width:370px){#listen .lr{gap:1px}#listen b{font-size:14px}}
</style>
<div id="listen">
<div class="lr">
<button id="lplay" aria-label="Play"><svg width="15" height="15" viewBox="0 0 16 16"><path fill="currentColor" d="M2 0L16 8L2 16Z"/></svg></button>
<button id="ltoggle" aria-expanded="false" aria-controls="lbox">
<span id="lintro"><b>Listen</b><small></small></span>
<span id="ltrack" hidden><b id="lname"></b><small><span id="ltime"></span> / <span id="lend"></span></small></span>
</button>
<div id="lcontrols" hidden>
<button id="lback" aria-label="Previous article"><svg width="16" height="16" fill="currentColor"><path d="M15 1L4 8L15 15ZM1 1h2v14H1Z"/></svg></button>
<button id="lnext" aria-label="Next article"><svg width="16" height="16" fill="currentColor"><path d="M1 1L12 8L1 15ZM13 1h2v14h-2Z"/></svg></button>
</div>
<button id="larr" aria-label="Playlist" aria-expanded="false" aria-controls="lbox"><svg width="21" height="20" stroke="currentColor" stroke-width="1.5"><path d="M1 4h19M1 10h19M1 16h11"/></svg></button>
</div>
<small id="lstatus" role="status"></small>
<input hidden type="range" id="lseek" min="0" step="0.1" aria-label="Position" value="0">
<div id="lbox" hidden><div id="lqueue"></div></div></div>
`);
  const box = document.getElementById('listen');
  const q = id => box.querySelector('#l' + id);
  const audio = document.createElement('audio');
  audio.crossOrigin = 'anonymous';
  audio.preload = 'none';
  box.append(audio);
  const resume = blogResume(audio);
  const speed = blogSpeedControl(audio);
  speed.style.cssText += ';width:46px;border:0;min-height:44px';
  q('controls').prepend(speed);
  const icon = q('play').innerHTML;
  const fmt = n => Math.floor(n/60) + ':' + String(Math.floor(n%60)).padStart(2,'0');
  const total = songs.reduce((n,s) => n+s.seconds,0);
  q('toggle').querySelector('small').textContent = songs.length + (songs.length===1?' article':' articles') + ' · ' + Math.round(total/60) + ' min';
  let index = 0, failures = 0;
  const rows = songs.map((song,i) => {
    const row = document.createElement('button');
    row.innerHTML = '<small class="gold"></small><span></span><small></small>';
    row.firstChild.textContent = String(i+1).padStart(2,'0');
    row.children[1].textContent = song.title;
    const category = document.createElement('small');
    category.textContent = song.category;
    row.children[1].append(category);
    row.lastChild.textContent = fmt(song.seconds);
    row.onclick = () => select(i,true);
    q('queue').append(row);
    return row;
  });
  function expand(open) {
    q('box').hidden = !open;
    q('toggle').setAttribute('aria-expanded',String(open));
    q('arr').setAttribute('aria-expanded',String(open));
  }
  function state() {
    const label = audio.paused ? 'Play' : 'Pause';
    q('play').setAttribute('aria-label',label);
    q('play').innerHTML = audio.paused ? icon : '<svg width="14" height="16" viewBox="0 0 14 16"><path fill="currentColor" d="M1 0h4v16H1zM9 0h4v16H9z"/></svg>';

  }
  function play() {
    audio.play().catch(err => {
      if (err.name === 'NotAllowedError') q('status').textContent = 'Tap Play to continue';
      state();
    });
  }
  function select(i,start) {
    index = (i+songs.length)%songs.length;
    const song = songs[index];
    rows.forEach((r,j) => r.setAttribute('aria-current',String(j===index)));
    q('name').textContent = song.title;
    q('status').textContent = '';
    q('intro').hidden = start;
    q('track').hidden = q('controls').hidden = q('seek').hidden = !start;
    if (start) expand(false);
    q('seek').max = song.seconds;
    q('seek').disabled = !start;
    const offset = resume.track(song.kind, song.slug);
    q('seek').value = offset;
    q('time').textContent = fmt(offset);
    q('end').textContent = fmt(song.seconds);
    audio.title = song.title + ' · elevenlabs.io';
    if (!start) { audio.removeAttribute('src'); audio.load(); return; }
    audio.src = base + song.kind + '~' + song.slug + '.mp3';
    if (start) play();
  }
  audio.onplaying = () => { failures=0; state(); };
  audio.onpause = state;
  audio.onloadedmetadata = () => {
    if (Number.isFinite(audio.duration)) q('seek').max = audio.duration;
  };
  audio.ontimeupdate = () => {
    if (!audio.readyState) return;
    q('time').textContent = fmt(audio.currentTime);
    q('seek').value = audio.currentTime;
  };
  audio.onended = () => select(index+1,index+1<songs.length);
  audio.onerror = () => {
    if (!audio.hasAttribute('src')) return;
    if (++failures < songs.length) select(index+1,true);
    else { q('status').textContent = 'Audio temporarily unavailable'; state(); }
  };
  q('seek').oninput = () => { audio.currentTime = Number(q('seek').value); };
  q('toggle').onclick = q('arr').onclick = () => expand(q('box').hidden);
  q('back').onclick = () => select(index-1,true);
  q('next').onclick = () => select(index+1,true);
  q('play').onclick = () => {
    if (!audio.paused) return audio.pause();
    q('status').textContent = '';
    if (!audio.hasAttribute('src') || audio.error) { failures=0; select(index,true); }
    else play();
  };
  select(resume.lastIndex(songs),false);
})().catch(() => { /* Reading the blog remains available if the library is offline. */ });

// Keep the extra assets off desktop and unrelated pages.
(() => {
  if (!/^\/blog\/(index\.html)?$/.test(location.pathname) &&
      !document.querySelector('article .post-body')) return;
  const mobile = matchMedia('(max-width:820px), (any-pointer:coarse)');
  function loadShortcuts() {
    if (!mobile.matches) return;
    mobile.removeEventListener('change',loadShortcuts);
    const jumps = document.createElement('script');
    jumps.src = '/blog/assets/section-jumps.js?v=5';
    document.head.append(jumps);
  }
  if (mobile.matches) loadShortcuts();
  else mobile.addEventListener('change',loadShortcuts);
})();

// Article-only Focus Mode. Keep the original article and media nodes mounted.
(() => {
  const article = document.querySelector('main.post-page-layout > article');
  const body = article?.querySelector(':scope > .post-body');
  const meta = article?.querySelector(':scope > .post-header > .post-info');
  if (!body || !meta || document.getElementById('jk-focus-enter')) return;
  const key = 'jk-reader-focus-v1';
  const root = document.documentElement;
  const style = document.createElement('style');
  style.textContent = `
#jk-focus-enter, #jk-focus-exit {
  cursor:pointer; color:inherit; font:500 14px/1.2 system-ui;
  background:transparent; border:1px solid currentColor;
  border-radius:2rem; min-height:44px; padding:0 15px;
}
.post-info:has(#jk-focus-enter) {flex-wrap:wrap}
#jk-focus-enter {display:inline-flex;align-items:center;gap:7px}
#jk-focus-enter::before {content:"";width:11px;height:11px;border:1px solid;border-radius:50%;background:radial-gradient(currentColor 32%,transparent 36%)}
#jk-reader-strip {display:none}
@media screen {
  html.jk-reading {scroll-padding-top:64px;--occasion-banner-h:0px!important;--nav-h:0px!important}
  html.jk-reading body {
    --paper:#faf6ed;--ink:#312c26;--faded:#765c45;--stroke:#995830;
    background:var(--paper)!important;color:var(--ink)!important;
    padding:0!important;margin:0!important;display:block!important;
  }
  html.jk-reading body.dark {
    --paper:#1d201f;--ink:#eeeae1;--faded:#c2b7aa;--stroke:#ddb68c;
  }
  html.jk-reading body > :not(main.post-page-layout,.lightbox-overlay,#jk-reader-strip,script,style,link,template),
  html.jk-reading main.post-page-layout > :not(article),
  html.jk-reading main.post-page-layout > article > :not(.post-header,.post-body),
  html.jk-reading article > .post-header > :not(h1,.post-header-meta,.post-info,#bella-summary),
  html.jk-reading article > .post-header .post-info > :not(span),
  html.jk-reading #bella-summary:not(.jk-media-ready),
  html.jk-reading #section-jumps, html.jk-reading #life-languages,html.jk-reading #jk-focus-enter,
  html.jk-reading #occasion-banner {display:none!important}
  html.jk-reading #jk-reader-strip {
    position:fixed;inset:0 0 auto;z-index:910;display:flex;align-items:center;
    justify-content:space-between;box-sizing:border-box;
    padding:calc(4px + env(safe-area-inset-top,0px)) max(12px,calc((100% - 680px)/2)) 4px;
    background:var(--paper);color:var(--faded);font:italic 15px Georgia,serif;
  }
  html.jk-reading #jk-reader-strip > span {padding-left:10px}
  #jk-reader-strip i {position:absolute;top:0;left:0;width:100%;height:3px;background:var(--stroke);transform-origin:left;transform:scaleX(0)}
  #jk-focus-exit {width:44px;padding:0;border:0;font:26px/1 system-ui}
  html.jk-reading main.post-page-layout {
    box-sizing:border-box;width:100%;max-width:720px;margin:0 auto!important;
    padding:calc(72px + env(safe-area-inset-top,0px)) clamp(20px,5vw,36px) 12vh!important;
    background:transparent!important;
  }
  html.jk-reading .post-header {margin:0 0 1.3rem;border-bottom:1px solid #97826b55;padding-bottom:1rem}
  html.jk-reading .post-header h1 {font:600 clamp(30px,6vw,42px)/1.16 Georgia,serif;letter-spacing:-.03em;color:var(--ink);margin:12px 0 16px;overflow-wrap:anywhere}
  html.jk-reading .post-info {flex-wrap:wrap;color:var(--faded);gap:.7rem}
  html.jk-reading .post-header-meta .tag-badge {background:none;color:var(--stroke);padding:0;letter-spacing:.12em}
  html.jk-reading .post-body,html.jk-reading .post-body #jk-post {
    color:var(--ink)!important;background:transparent!important;
    font:clamp(18px,2.1vw,20px)/1.78 Georgia,serif!important;overflow-wrap:anywhere;
  }
  html.jk-reading .post-body :is(p,li,blockquote) {
    font-family:Georgia,serif!important;font-size:clamp(18px,2.1vw,20px)!important;line-height:1.78!important;
  }
  html.jk-reading .post-body :is(h2,h3,h4) {font-family:Georgia,serif!important;line-height:1.3!important;scroll-margin-top:62px}
  html.jk-reading .post-body pre {max-width:100%;overflow:auto;white-space:pre}
  html.jk-reading .post-body img {max-width:100%;height:auto}
}
@media print {#jk-reader-strip,#jk-focus-enter {display:none!important}}
`;
  document.head.append(style);
  const enter = document.createElement('button');
  enter.type = 'button';
  enter.id = 'jk-focus-enter';
  enter.textContent = 'Focus';
  enter.setAttribute('aria-label','Enter Focus Mode');
  meta.append(enter);
  const strip = document.createElement('div');
  strip.id = 'jk-reader-strip';
  strip.innerHTML = '<i aria-hidden="true"></i><span>Jayanth Katta</span><button type="button" id="jk-focus-exit" aria-label="Exit Focus Mode" title="Exit Focus Mode">×</button>';
  document.body.append(strip);
  const exit = strip.querySelector('button');
  const meter = strip.querySelector('i');
  const audio = article.querySelector('#bella-summary');
  if (audio) {
    const sync = () => audio.classList.toggle('jk-media-ready',
      !!audio.querySelector('audio,button:disabled') || !!audio.querySelector('[role="status"]')?.textContent);
    new MutationObserver(sync).observe(audio,{childList:true,subtree:true,attributes:true,attributeFilter:['disabled']});
    sync();
  }
  let active = false, pending = false;
  function progress() {
    if (!active || pending) return;
    pending = true;
    requestAnimationFrame(() => {
      pending = false;
      const bounds = article.getBoundingClientRect();
      const ratio = (72 - bounds.top) / Math.max(1,bounds.height - innerHeight + 72);
      meter.style.transform = 'scaleX(' + Math.max(0,Math.min(1,ratio)) + ')';
    });
  }
  function toggle(on, user) {
    const anchor = user && document.elementFromPoint(innerWidth/2,innerHeight*.36);
    const keep = anchor && body.contains(anchor) && scrollY > 80;
    const before = keep && anchor.getBoundingClientRect().top;
    active = on;
    root.classList.toggle('jk-reading',on);
    if (user) {
      try { localStorage.setItem(key,on?'1':'0'); } catch {}
      (on ? exit : enter).focus({preventScroll:true});
      if (keep) window.scrollBy({top:anchor.getBoundingClientRect().top-before,behavior:'instant'});
      else window.scrollTo({top:0,behavior:'instant'});
    }
    progress();
  }
  enter.onclick = () => toggle(true,true);
  exit.onclick = () => toggle(false,true);
  document.addEventListener('keydown',e => {
    if (active && e.key==='Escape' && !e.defaultPrevented &&
        !document.querySelector('.lightbox-overlay.open,dialog[open]') &&
        !e.target.closest?.('input,textarea,select,[contenteditable]')) toggle(false,true);
  },true);
  window.addEventListener('scroll',progress,{passive:true});
  window.addEventListener('resize',progress);
  if (window.ResizeObserver) new ResizeObserver(progress).observe(article);
  function restore() {
    try { toggle(localStorage.getItem(key)==='1',false); } catch {}
  }
  restore();
  window.addEventListener('pageshow',e=>{if(e.persisted) restore();});
})();

// Keep the full Iceberg diagram and lightbox. A focused view lets readers
// compare its three columns without shrinking their labels to phone width.
(function () {
  const diagram = document.querySelector('#jk-post img[src$="/dp001-iceberg-v3.svg"]');
  if (!diagram) return;
  const paths = [
    ['Managed Iceberg', 'Unity Catalog owns the table. You give up catalog independence.'],
    ['Foreign Iceberg', 'The external catalog owns the table. Its owner controls writes and maintenance.'],
    ['Self-managed Iceberg', 'You own the catalog and files, including maintenance and upgrades.']
  ];
  const details = document.createElement('details');
  details.className = 'iceberg-detail';
  details.innerHTML = '<summary>Read diagram by path</summary>' +
    '<div class="iceberg-frame"></div><div class="iceberg-controls">' +
    '<button type="button">Previous</button><strong aria-live="polite"></strong>' +
    '<button type="button">Next</button></div><p></p>';
  const picture = document.createElement('img');
  picture.src = diagram.src;
  picture.alt = '';
  const frame = details.querySelector('.iceberg-frame');
  frame.append(picture);
  const [prev, next] = details.querySelectorAll('button');
  let current = 0;
  function show(index) {
    current = (index + paths.length) % paths.length;
    // These offsets refer to the 1040 × 470 source viewBox.
    picture.style.left = -(26 + current * 334) / 320 * 100 + '%';
    details.querySelector('strong').textContent = (current + 1) + ' / 3';
    details.querySelector('p').textContent = paths[current].join(' — ');
  }
  prev.onclick = () => show(current - 1);
  next.onclick = () => show(current + 1);
  let start;
  frame.addEventListener('touchstart', e => {
    start = e.touches.length === 1 ? e.touches[0] : null;
  }, {passive:true});
  frame.addEventListener('touchend', e => {
    if (!start) return;
    const dx = e.changedTouches[0].clientX - start.clientX;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(e.changedTouches[0].clientY - start.clientY))
      show(current + (dx < 0 ? 1 : -1));
    start = null;
  });
  show(0);
  details.open = matchMedia('(max-width: 600px)').matches;
  (diagram.closest('.zoomable-img') || diagram).after(details);

  const table = document.querySelector('#jk-post .table-scroll table');
  if (!table || !table.tHead || !table.tBodies.length) return;
  const headings = Array.from(table.tHead.rows[0].cells, cell => cell.textContent.trim());
  if (headings.join('|') !== 'Decision|Choose this when|What it costs') return;
  const cards = document.createElement('div');
  cards.className = 'iceberg-cards';
  for (const row of table.tBodies[0].rows) {
    const item = document.createElement('dl');
    Array.from(row.cells).forEach((cell,i) => {
      const label = document.createElement('dt');
      label.textContent = headings[i];
      const value = document.createElement('dd');
      value.textContent = cell.textContent;
      item.append(label,value);
    });
    cards.append(item);
  }
  const container = table.closest('.table-scroll');
  container.after(cards);
  container.classList.add('iceberg-grid');
})();


// The archive and its paginated copies share this script.
(() => {
  const stats = document.querySelector('section.hero .hero-stats');
  if (!stats) return;
  for (const label of stats.querySelectorAll('.hero-stat-l')) {
    if (label.textContent.trim() !== 'Min of reading') continue;
    const number = label.previousElementSibling;
    const minutes = Number(number.textContent);
    if (minutes >= 60) {
      number.textContent = Math.round(minutes / 60);
      label.textContent = Number(number.textContent) === 1 ? 'Hour of reading' : 'Hours of reading';
      number.parentNode.title = minutes.toLocaleString() + ' minutes of reading';
    }
  }
  const ticker = document.querySelector('#wn-ticker');
  if (!ticker) return;
  const news = document.createElement('details');
  news.className = 'archive-news';
  news.innerHTML = '<summary>Latest cloud announcements</summary>';
  ticker.before(news);
  news.append(ticker);
  news.addEventListener('toggle', () => {
    const track = ticker.querySelector('.wn-ticker-track');
    if (news.open && track) track.style.animationDuration = Math.max(1, track.scrollWidth / 120) + 's';
  });
})();
