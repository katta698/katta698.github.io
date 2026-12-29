
/* ---------------------------------------------------------------------------
   One panel at a time.

   Reported from a phone: open the palette, then tap the menu mark, and the
   palette stays up underneath the menu. Tapping the palette button again
   closed it, and so did tapping anywhere else on the page -- which is the
   shape of the bug rather than an inconsistency in it.

   The menu's own handler lives on the document in the CAPTURE phase and
   calls stopPropagation when the tap lands on its button, deliberately: it
   is the only way it survives the nav being rebuilt under it. But capture
   runs first, so stopping there means the palette's own "a click outside
   closes me" listener -- which is on the document in the bubble phase --
   never runs at all. Every other outside tap reached it; the one tap that
   was stopped did not.

   Rather than unpick that, each panel now says when it opens and closes
   itself when it hears another one. It is one line at each opening point,
   it does not care which phase anybody listens in, and a panel added later
   only has to say its own name.
   ------------------------------------------------------------------------ */
(function () {
  window.JKPanels = {
    opened: function (name) {
      try {
        document.dispatchEvent(new CustomEvent('jk:panel-open',
                                               { detail: name }));
      } catch (e) {
        /* Older engines: a panel that fails to announce is the old
           behaviour, not a broken one. */
      }
    },
    onOther: function (name, close) {
      document.addEventListener('jk:panel-open', function (e) {
        if (e.detail !== name) close();
      });
    }
  };
})();
(function () {
  'use strict';

  var timer;

  function updateYear() {
    var year = String(new Date().getFullYear());
    document.querySelectorAll('[data-current-year]').forEach(function (node) {
      node.textContent = year;
    });
  }

  function scheduleMidnightRefresh() {
    var now = new Date();
    var nextMidnight = new Date(now);
    nextMidnight.setHours(24, 0, 0, 0);
    window.clearTimeout(timer);
    timer = window.setTimeout(function () {
      updateYear();
      scheduleMidnightRefresh();
    }, nextMidnight.getTime() - now.getTime() + 50);
  }

  function ensureStyles() {
    if (document.querySelector('link[data-site-footer-style]')) return;
    var link = document.createElement('link');
    link.rel = 'stylesheet';
    // Carry this file's own ?v= token onto the stylesheet. Without it the CSS
    // was the one asset on the site with no cache-busting at all, so an edit
    // here shipped behind a stale copy -- the same silent failure that left
    // returning visitors running a site-footer.js that predated the service
    // worker registration. sync_blog.py includes site-footer.css in the
    // JS_VERSION hash, so editing the CSS changes this script's token too.
    var self = document.querySelector('script[src*="site-footer.js"]');
    var v = self && (self.getAttribute('src').split('?v=')[1] || '');
    link.href = '/blog/assets/site-footer.css' + (v ? '?v=' + v : '');
    link.setAttribute('data-site-footer-style', '');
    document.head.appendChild(link);
  }

  /* Turn smooth scrolling on only once the page has settled.
   *
   * `html { scroll-behavior: smooth }` also applies to the browser's own
   * scroll restoration, and a restore is a programmatic scroll -- so on a
   * refresh Safari ANIMATES its way back to where you were. Measured in WebKit
   * from 2600px: 2600 -> 1095 -> 135 -> 0 across three frames, which reads as
   * the page scrolling itself, quickly and then slowly. Chromium jumps
   * straight there, which is why this only ever showed on a phone.
   *
   * The stylesheets now key smooth behaviour on this class, so restoration
   * lands instantly and an anchor link clicked later still glides. Two frames
   * of delay, because a restore happens before the first paint and `load` can
   * be seconds away on a slow connection -- long enough for a reader to click
   * something and get a jump where they expected a glide.
   */
  /* Smooth scrolling belongs to the gestures that ask for it.
   *
   * It was `html { scroll-behavior: smooth }`, which also governs the
   * browser's own scroll restoration -- a restore IS a programmatic scroll --
   * so Safari animated its way back to the reader's position on every refresh.
   * Gating that rule behind a class added two frames after init did not fix
   * it: iOS restores after layout settles, long past two frames, by which time
   * smooth was on again. A timer cannot win that race, so the rule is gone.
   *
   * What remains is an anchor click, which is the one case that actually wants
   * a glide. It is asked for explicitly here. Back-to-top already passed
   * behavior itself.
   */
  /* An opt-in scroll recorder, for a fault that only exists on a phone.
   *
   * Five attempts at "scrolling goes too fast and then slows down" have each
   * fixed something real and none of them was the reported fault, because it
   * does not reproduce in either headless engine at any width. Guessing a
   * sixth time would be worse than measuring.
   *
   * Add ?scrolldebug=1 to any URL and a panel appears showing what the page
   * is actually doing: where it is, how far it moved on the last frame, the
   * largest single jump seen, whether the movement came from a touch or from
   * the page itself, and what scroll-behavior is in force. Inert without the
   * flag -- it is not loaded, it is not bound, it costs nothing.
   */
  function scrollDebug() {
    if (!/[?&]scrolldebug=1/.test(location.search)) return;
    var box = document.createElement('div');
    box.setAttribute('style',
      'position:fixed;left:8px;right:8px;bottom:8px;z-index:99999;' +
      'background:rgba(0,0,0,.88);color:#EDEBE6;font:12px/1.5 ui-monospace,monospace;' +
      'padding:10px 12px;border-radius:10px;white-space:pre;pointer-events:none');
    document.body.appendChild(box);

    var last = window.scrollY, biggest = 0, biggestWhen = '-';
    var touching = false, sinceTouch = 999;
    // How many untouched jumps, and whether the viewport changed size when
    // they happened. Safari reclaims its toolbars on the first scroll, which
    // grows the viewport, shrinks the page's maximum scroll, and pulls the
    // reader up by the difference -- once. If the count keeps climbing, or
    // climbs without the viewport changing, it is not the toolbar.
    var untouched = 0, vh = window.innerHeight, vhChanges = 0, lastVh = vh;
    addEventListener('touchstart', function () { touching = true; sinceTouch = 0; },
                     { passive: true });
    addEventListener('touchend', function () { touching = false; }, { passive: true });

    (function tick() {
      var y = window.scrollY, d = y - last;
      last = y;
      if (window.innerHeight !== lastVh) { vhChanges++; lastVh = window.innerHeight; }
      if (Math.abs(d) > 40 && !touching && sinceTouch >= 60) untouched++;
      if (Math.abs(d) > Math.abs(biggest)) {
        biggest = d;
        // The distinction that matters: a jump while no finger is down, and
        // none recently, did not come from the reader.
        biggestWhen = touching ? 'finger down'
                    : (sinceTouch < 60 ? 'just after a flick' : 'NO TOUCH');
      }
      sinceTouch++;
      box.textContent = [
        'scrollY      ' + Math.round(y) + ' of ' +
          (document.documentElement.scrollHeight - innerHeight),
        'this frame   ' + Math.round(d) + 'px',
        'biggest      ' + Math.round(biggest) + 'px  (' + biggestWhen + ')',
        'untouched    ' + untouched + ' jump(s) over 40px',
        'viewport     ' + window.innerHeight + 'px, resized ' + vhChanges + ' time(s)',
        'behavior     ' + getComputedStyle(document.documentElement).scrollBehavior
      ].join('\n');
      requestAnimationFrame(tick);
    })();
  }

  /* A reload should not fling you back down the page.
   *
   * Measured on the reporting device, from the panel below:
   *
   *     biggest    10278px  (NO TOUCH)
   *     untouched  1 jump over 40px
   *     viewport   742px, resized 0 times
   *
   * Ten thousand pixels in a single frame, no finger down, and the viewport
   * never changed size -- so it is not Safari reclaiming its toolbars, not
   * momentum, and not scroll-behavior. It is the browser restoring the scroll
   * position from the last visit, and on a page eleven thousand pixels tall
   * that restore is enormous.
   *
   * Five earlier attempts each fixed something real and none of them was this,
   * because I was theorising about the mechanism instead of recording it.
   *
   * Back and Forward still restore -- losing your place there would be a
   * worse bug than this one. Only a reload, or opening the address fresh,
   * starts at the top. performance navigation type is what tells them apart.
   */
  function tameScrollRestoration() {
    if (!('scrollRestoration' in history)) return;
    var nav = (performance.getEntriesByType &&
               performance.getEntriesByType('navigation')[0]) || null;
    var kind = nav ? nav.type : (performance.navigation &&
               performance.navigation.type === 2 ? 'back_forward' : 'navigate');
    // Only a reload. Not 'navigate', not 'back_forward'.
    //
    // The first version disabled restoration for everything except a detected
    // back_forward, and lost the reader's place going Back in both engines --
    // the navigation type is not reported as back_forward reliably enough to
    // hang that on. A fresh navigation has no saved position to restore
    // anyway, so reload is the whole of the reported fault and the whole of
    // what needs changing.
    if (kind !== 'reload') return;
    history.scrollRestoration = 'manual';
    // An anchor in the address is an explicit request for a position, and
    // manual restoration would otherwise swallow it.
    if (location.hash && location.hash.length > 1) {
      var target = document.getElementById(location.hash.slice(1));
      if (target) target.scrollIntoView({ block: 'start' });
    }
  }

  function smoothAnchors() {
    document.addEventListener('click', function (e) {
      var a = e.target.closest ? e.target.closest('a[href^="#"]') : null;
      if (!a) return;
      var id = a.getAttribute('href').slice(1);
      if (!id) return;
      var target = document.getElementById(id);
      if (!target) return;
      // Reduce Motion asks for movement to stop; honour it here rather than
      // animating anyway.
      var still = window.matchMedia &&
                  window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      e.preventDefault();
      target.scrollIntoView({ behavior: still ? 'auto' : 'smooth',
                              block: 'start' });
      // Keep the address bar honest, the way the default jump would.
      if (history.replaceState) history.replaceState(null, '', '#' + id);
    });
  }

  function initFooter() {
    if (document.body.hasAttribute('data-feed-reader')) return;
    tameScrollRestoration();
    smoothAnchors();
    scrollDebug();
    ensureStyles();
    var footer = document.querySelector('footer');
    if (!footer) {
      footer = document.createElement('footer');
      document.body.appendChild(footer);
    }
    footer.classList.add('site-footer');
    // The palette explanation used to live here as an expandable panel. It moved
    // into the nav control, which does the same job where readers actually look
    // -- keeping both was the same thing said twice.
    // The feeds, named once, on every page.
    //
    // Both existed and neither was findable by a person: /blog/rss.xml had
    // nothing anywhere pointing at it, and the incident feed was named only at
    // the very bottom of the status page -- 99% of the way down, below the
    // map, the timeline and the sources table. Discovery links in <head> serve
    // software. A reader needs somewhere to look.
    //
    // One paragraph, not two: the footer is a 64px flex row, so a second <p>
    // would sit beside this one rather than under it.
    //
    // "blog, incidents" and not "blog posts, cloud incidents". The longer
    // wording wrapped an extra line at 320px and took the footer from 100px to
    // 117px. This way only 390px gains one, 82px to 100px, and that is the
    // footer alone, below everything else on the page.
    footer.innerHTML =
      // The name is in its own span so the narrowest phones can drop it.
      //
      // At 360px -- Pixel, most Samsungs -- only 201px is free between the
      // scroll-to-top button and the ask launcher, and this line needs 225.
      // No amount of padding trimming closes that: the space simply is not
      // there. So below 380px the line becomes "(c) 2026 jayanthkatta.com",
      // which says the same thing, because the domain IS the name.
      '<p>&copy; <span data-current-year></span>' +
      '<span class="foot-name"> Jayanth Katta &mdash;</span> ' +
      '<a href="https://jayanthkatta.com/">jayanthkatta.com</a>' +
      // The footer used to end with "-- feeds: blog, incidents". It was
      // the only way to find them from four of the five pages, which is why
      // it was there. Subscribing now lives in the bar, on every page, with
      // the email list and all five feeds behind one control -- so this line
      // is a second, quieter answer to a question already answered above.
      //
      '</p>';
    updateYear();
    // paintInstrument BEFORE buildNavControl. It publishes window.jkInstrument,
    // and buildNavControl paints the palette dot, which now needs to know which
    // glyph the instrument button is showing so it can avoid picking the same
    // one. In the other order the dot is painted first, jkInstrument is still
    // undefined, and the collision guard silently never fires -- which is worse
    // than not having it, because the code reads as though it is protected.
    paintInstrument();
    if (!document.documentElement.dataset.materialWeek) initWeek();
    buildNavControl();
    scheduleMidnightRefresh();
  }

  // ---- "why does this site change colour?" -------------------------------
  //
  // The seven grounds rotate by weekday and nothing on the site said so, which
  // makes a returning reader's own memory look unreliable. This names today's
  // colour in the footer and, on click, explains the rotation and shows the
  // whole week.
  //
  // Two things it deliberately does NOT do:
  //
  //  * It does not compute the day. It reads <html data-palette>, which is set
  //    before first paint by the inline script in every page's <head> and which
  //    honours the ?palette= override. Recomputing here would disagree with the
  //    page whenever that override is in use, and would need the same seven-key
  //    day table in a second place.
  //
  //  * It does not decide light/dark from a class. The blog uses `body.dark`
  //    and the portfolio pages use `body.light` for the same intent, so a class
  //    check has to know which page it is on. Measuring the body's own
  //    background luminance cannot make that mistake -- the same reasoning as
  //    site-footer.css using currentColor instead of a token chain.
  var DAYS = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
  var DAY_NAMES = {
    sun: 'Sunday', mon: 'Monday', tue: 'Tuesday', wed: 'Wednesday',
    thu: 'Thursday', fri: 'Friday', sat: 'Saturday'
  };
  // Match the daily materials in site-footer.css. Solid colors keep
  // the picker lightweight even when all seven choices are open.
  var onConnect = location.pathname.startsWith('/connect/');
  var GROUND = onConnect ? {
    mon: { name: 'stone blue',  light: '#EFF7FB', dark: '#191E20',
           note: 'the coolest of the seven',
           mean: 'distance, and cold water' },
    tue: { name: 'bone',        light: '#F7F4EF', dark: '#1F1D1B',
           note: 'paper, not cream',
           mean: 'what remains — paper, age, patience' },
    wed: { name: 'teal stone',  light: '#EFF8F7', dark: '#191F1E',
           note: 'slate with water on it',
           mean: 'still water over slate' },
    thu: { name: 'clay',        light: '#FAF2F2', dark: '#211C1C',
           note: 'earth, warmed',
           mean: 'earth in the hands; the material you shape' },
    fri: { name: 'sage',        light: '#F2F8F3', dark: '#1B1E1B',
           note: 'green gone grey',
           mean: 'the herb garden — healing, and keeping' },
    sat: { name: 'ash violet',  light: '#F4F4FA', dark: '#1D1D21',
           note: 'the last of the light',
           mean: 'last light, and what follows it' },
    sun: { name: 'moss grey',   light: '#F5F7F2', dark: '#1D1E1B',
           note: 'green under grey',
           mean: 'what grows on things left alone' }
  } : {
    mon: { name: 'Scholar', light: '#d6b585', dark: '#402b20', note: 'Ivory vellum', mean: 'Espresso leather' },
    tue: { name: 'Cartographer', light: '#b9a089', dark: '#423939', note: 'Pressed-flower atlas', mean: 'Nautical chart' },
    wed: { name: 'Bookbinder', light: '#c7aa88', dark: '#623a23', note: 'Oat flax', mean: 'Braided cognac leather' },
    thu: { name: 'Philosopher', light: '#ac9c8b', dark: '#393634', note: 'Handmade rag paper', mean: 'Charcoal slate' },
    fri: { name: 'Explorer', light: '#c18c50', dark: '#47372b', note: 'Frayed papyrus', mean: 'Weathered walnut' },
    sat: { name: 'Naturalist', light: '#d3b68e', dark: '#41402a', note: 'Botanical manuscript', mean: 'Moss linen' },
    sun: { name: 'Archivist', light: '#afa49c', dark: '#372028', note: 'Moonlit letters', mean: 'Gilded charcoal leather' }
  };

  function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

  // Keep data-palette as the seven weekday keys used by hero-media.js.
  // The second week only changes materials and colours.
  var RICH = {
    mon: { name:'Lamplight', light:'#f2e5d0', dark:'#251a14', note:'Honey parchment', mean:'Weathered walnut' },
    tue: { name:'Rain on Glass', light:'#e4e5df', dark:'#202827', note:'Misted glass', mean:'Rain-darkened stone' },
    wed: { name:'Wool &amp; Oak', light:'#efe4d6', dark:'#30251e', note:'Oat flax', mean:'Wood and linen' },
    thu: { name:'Limewash', light:'#f3ebde', dark:'#302d28', note:'Handmade paper', mean:'Charcoal slate' },
    fri: { name:'Copper Hearth', light:'#f1dfd1', dark:'#301c18', note:'Burnished copper', mean:'Scorched parchment' },
    sat: { name:'Forest Cabin', light:'#e6e7d9', dark:'#20271f', note:'Botanical manuscript', mean:'Moss linen' },
    sun: { name:'Wine &amp; Velvet', light:'#f0e2de', dark:'#281a21', note:'Oxblood wax', mean:'Midnight cloth' }
  };
  var themeNames = 'Scholar|Cartographer|Bookbinder|Philosopher|Explorer|Naturalist|Archivist|Lamplight|Rain on Glass|Wool & Oak|Limewash|Copper Hearth|Forest Cabin|Wine & Velvet|Forest Mist|Ivy & Slate|Fern Canopy|Storm Window|Candle Moss|Winter Pine|Stone Serpent|Brass Compass|Verdigris|Temple Bells|Moonlit Post|Ink & Iron|Ember Script|Wax & Twine'.split('|'),
    themeDays = 'mon tue wed thu fri sat sun'.split(' ')
  var themePics = 'ivory-vellum pressed-flower-atlas oat-flax handmade-rag-paper frayed-papyrus botanical-manuscript moonlit-letters lamplight rain-on-glass wool-oak limewash copper-hearth forest-cabin wine-velvet'.split(' ').map((s, i) => '/blog/assets/materials/' + s + (i < 7 ? '.webp' : '.jpg'))
  themePics.push(...['forest-mist.webp', 'ivy-slate.webp', 'fern-canopy.webp', 'storm-window.webp', 'candle-moss.webp', 'winter-pine.webp', 'stone-serpent.webp', 'brass-compass.webp', 'verdigris.webp', 'temple-bells.webp', 'moonlit-post.webp', 'ink-iron.webp', 'ember-script.webp', 'wax-twine.webp'].map(file => '/blog/assets/materials/' + file))

  function themeIndex() {
    return 'abcd'.indexOf(document.documentElement.dataset.rotationWeek || 'a') * 7 + themeDays.indexOf(todayKey())
  }
  function rotationWeek(date) {
    // Count local calendar days, independent of daylight-saving transitions.
    var stamp = Date.UTC(date.getFullYear(), date.getMonth(), date.getDate());
    var weeks = Math.floor((stamp - Date.UTC(2026, 11, 21)) / 604800000);
    return 'abcd'[(weeks % 4 + 4) % 4];
  }
  function setWeek(week) {
    if (onConnect) return;
    var data = document.documentElement.dataset;
    data.rotationWeek = week;
    // Weeks C and D inherit the textured layout with their own materials.
    data.materialWeek = week === 'a' ? 'a' : 'b';
    if (themeIndex() >= 14) data.sample = themeIndex();
    else delete data.sample;
  }
  function palette() {
    return document.documentElement.dataset.materialWeek === 'b' ? RICH : GROUND;
  }
  function initWeek() {
    if (onConnect || !todayKey()) return;
    var query = new URLSearchParams(location.search);
    // Blog filters may have cleaned the address before deferred scripts run.
    if (!query.has("week") && !query.has("palette") && window.performance && performance.getEntriesByType) {
      var entry = performance.getEntriesByType("navigation")[0];
      if (entry) query = new URL(entry.name).searchParams;
    }
    var override = query.get('week');
    var pinned = chosen();
    var choice;
    try { choice = localStorage.getItem('paletteWeek'); } catch (e) {}
    if (['a','b','c','d'].includes(override)) setWeek(override);
    else if (DAYS.includes(query.get('palette'))) setWeek('a');
    else if (pinned) setWeek(['b','c','d'].includes(choice) ? choice : 'a');
    else setWeek(rotationWeek(new Date()));
  }
  initWeek();

  // Has the reader pinned a colour? The <head> setter on every page already
  // reads localStorage.paletteDay before first paint, so writing that key is
  // all a choice needs -- it survives navigation and reloads with no work here.
  function chosen() {
    try { return GROUND[localStorage.getItem('paletteDay')] ? true : false; }
    catch (e) { return false; }
  }

  // ---- the day's mark ----------------------------------------------------
  //
  // The nav control carries an emoji rather than a fixed glyph, and it changes
  // every day. Each day draws from its OWN set, chosen to echo that day's
  // ground: clay gets earthenware, teal stone gets water, ash violet gets last
  // light. A single shuffled pool would have put a cactus on the coldest day of
  // the week, which is exactly the arbitrariness the palette was built to avoid
  // -- the day order there was solved, not picked.
  //
  // Within a day the set advances by week number, so the mark differs tomorrow
  // AND differs next Thursday, repeating on a five-week cycle. That is the
  // impermanence the rotation is about, applied to the control for it.
  // Six weeks x seven days = 42 slots carrying all 37 marks in the catalogue,
  // with five deliberate repeats. Two rules hold:
  //
  //   * No mark falls on consecutive days, checked across the week wrap as well
  //     as within a week. Same constraint the ground order was solved for.
  //   * Each day's set echoes its ground where it can. That holds for about 40
  //     of the 42 -- 🧵 on teal stone is the one genuinely loose placement, kept
  //     because covering the whole catalogue was the ask and one weak fit in
  //     six weeks is the price. 🌱 was dropped: it is not in the catalogue and
  //     had been added here by mistake.
  var MARKS = {
    // stone, peak, mist, cloud -- the coolest ground gets the coldest things
    mon: ['🪨', '🌫️', '🗻', '☁️', '🌊', '⛅'],
    // bone: what remains. Shells, dried grass, empty nests, hand-woven craft
    tue: ['🐚', '🌾', '🪹', '🪸', '🧺', '🪘'],
    // teal stone: still water over slate
    wed: ['🌊', '🪸', '🐚', '🌫️', '🪷', '🧵'],
    // clay: earthenware, fired brick, sun-baked ground, primordial earth
    thu: ['🏺', '🧱', '🏜️', '🌵', '🛖', '🌋'],
    // sage: the herb garden, and what is steeped from it
    fri: ['🌿', '🍃', '🎋', '🪴', '🧉', '🌾'],
    // ash violet: last light, and what follows it
    sat: ['🌙', '🕯️', '🥀', '✨', '🌬️', '☄️'],
    // moss grey: the forest floor, and timber returning to it
    sun: ['🍄', '🍂', '🪵', '🪺', '🕸️', '🪓']
  };

  // What each mark is, condensed from the catalogue it came from. Shown beside
  // the mark rather than left as decoration: an emoji nobody can name is a
  // glyph, and the whole point of this set is that every one of them was chosen
  // for a reason.
  var MARK_MEAN = {
    '🪨': 'mossy stone; rough edges, permanence',
    '🏺': 'hand-thrown pottery, cracked earthenware',
    '🧱': 'clay and silt, fired into something square',
    '🗻': 'monolithic and quiet; static time',
    '🏜️': 'sun-baked expanse, raw sandstone',
    '🌋': 'primordial earth, raw heat',
    '🪵': 'raw grain, concentric rings of aging',
    '🍂': 'transience; the cycle, and beautiful decay',
    '🍄': 'spontaneous growth on a damp forest floor',
    '🪺': 'fragile geometry, temporary shelter',
    '🪹': 'twig structure, and what has left it',
    '🪓': 'the human hand meeting raw timber',
    '🌾': 'pampas and sun-bleached stalks',
    '🌿': 'unmanicured weeds; foraging',
    '🍃': 'an invisible current, seasons passing',
    '🎋': 'weathered stalks, hollow cores, flexibility',
    '🪴': 'greenery housed in raw ceramic',
    '🌵': 'resilient in harsh sun, on little water',
    '🪷': 'growth rising from muddy water',
    '🐚': 'tumbled by the sea; sun-bleached calcium',
    '🪸': 'skeletal sea structure, slow growth',
    '🌊': 'erosion; stones smoothed over millennia',
    '🌫️': 'obscured horizons, soft morning damp',
    '🌬️': 'the invisible hands of nature',
    '☁️': 'soft, diffused, ever-changing',
    '⛅': 'hazy light, half withheld',
    '🌙': 'night cycles; reflective, slow pacing',
    '🕸️': "nature's temporary lace",
    '🥀': 'mono no aware — the beauty in aging',
    '☄️': 'cosmic matter, fleeting light',
    '✨': 'stardust, used sparingly',
    '🧺': 'woven willow and seagrass; hand-gathered',
    '🧵': 'natural fibre, weaving, macramé',
    '🪘': 'taut hide on hollow wood; old rhythm',
    '🧉': 'slow mornings, herbal steeping',
    '🕯️': 'melting wax, ephemeral light',
    '🛖': 'built entirely from the ground it stands on'
  };

  // Whole weeks since the epoch. A property of the date, not of the visit, so
  // two readers on the same day see the same mark.
  function weekIndex() { return Math.floor(Date.now() / 86400000 / 7); }

  // Fixed emblems follow the selected material, including pinned days.
  // Connect retains its weekly marks and their original descriptions.
  // Silhouette and inset cuts for each material, in rotation order.
  const carvings = [
    ['Book','M2 5Q7 3 12 6Q17 3 22 5V20Q17 18 12 21Q7 18 2 20Z','M12 6V20M5 9L9 10M15 10L19 9M5 13L9 14'],
    ['Map','M2 6L9 3L15 6L22 3V18L15 21L9 18L2 21Z','M9 3V18M15 6V21M4 13Q10 7 14 12T20 9'],
    ['Journal','M6 2H20V22H6Q3 22 3 19V5Q3 2 6 2Z','M8 3V17M4 19Q4 17 8 17H20M13 3V12L15 10L17 12V3'],
    ['Pillar','M2 3H22L20 7H18V17L21 19V21H3V19L6 17V7H4Z','M5 7H19M6 17H18M10 9V15M14 9V15'],
    ['Mountain','M1 20L10 3L15 12L18 8L23 20Z','M6 11L10 13L13 9M10 20L15 12'],
    ['Leaf','M4 19Q0 6 21 2Q22 22 4 19Z','M2 22L17 7M9 15V10M12 12H17'],
    ['Archive','M2 4H22V9H20V21H4V9H2Z','M4 9H20M9 13H15V16H9Z'],
    ['Lantern','M9 6V4Q12 0 15 4V6L20 9L18 18L20 21H4L6 18L4 9Z','M5 9H19M6 18H18M12 11Q7 17 12 17T12 11'],
    ['Raindrop','M12 2Q20 11 20 14A8 8 0 1 1 4 14Q4 11 12 2Z','M8 12Q6 17 11 18'],
    ['Acorn','M4 10Q2 4 12 5Q22 4 20 10L18 17L12 22L6 17Z','M4 10H20M12 5L15 2M8 13L10 17'],
    ['Trowel','M3 20L8 7H16L21 20Z M10 7V2H14V7Z','M12 7V15M7 17H16'],
    ['Hearth','M12 22Q1 21 5 9L9 12Q13 8 11 2Q23 10 19 18Q17 22 12 22Z','M11 21Q8 18 14 13Q17 18 14 21'],
    ['Cabin','M1 11L12 2L23 11H20V21H4V11Z','M4 11L12 5L20 11M10 21V14H14V21'],
    ['Goblet','M5 3H19Q21 14 13 15V20L18 22H6L11 20V15Q3 14 5 3Z','M6 8Q10 6 14 8T19 8'],
    ['Mist','M2 16L8 4L12 11L16 5L22 16Z','M5 13H12M2 19H16M10 22H21'],
    ['Ivy','M12 22L2 9L8 10L12 2L16 10L22 9Z','M12 20V8M8 13L12 16L16 13'],
    ['Fern','M4 21L4 14L8 15L6 9L12 11L11 5L20 2L19 11L14 10L16 16L10 15L11 20Z','M2 22L17 6'],
    ['Window','M4 21V9A8 7 0 0 1 20 9V21Z','M12 2V21M4 11H20M7 18L9 15'],
    ['Candle','M6 21V10H18V21Z M12 9Q6 7 13 1Q18 8 12 9Z','M7 13Q10 11 12 14T17 13M3 22H21'],
    ['Pine','M12 2L19 10H16L21 15H17L22 20H2L7 15H3L8 10H5Z','M12 8V23M8 15L12 17L16 15'],
    ['Serpent','M3 7Q4 1 15 3L21 7L15 10L12 7Q4 6 10 10Q24 13 19 19Q15 24 3 19Q16 20 14 16Q1 13 3 7Z','M16 6L17 7'],
    ['Compass','M12 2A10 10 0 1 0 12 22A10 10 0 1 0 12 2Z','M17 7L14 14L7 17L10 10ZM10 10L14 14'],
    ['Urn','M6 3H18L15 8Q24 15 15 21H9Q0 15 9 8Z','M8 8H16M6 13Q12 16 18 13M8 18H16'],
    ['Bell','M3 18Q6 15 6 10Q6 5 10 5Q12 0 14 5Q18 5 18 10Q18 15 21 18Z','M6 15H18M10 21H14'],
    ['Letter','M2 5H22V20H2Z','M2 6L12 14L22 6M3 19L9 12M21 19L15 12'],
    ['Pen nib','M3 21L6 9L15 3L21 9L15 18Z','M3 21L12 12M10 12A2 2 0 1 0 14 12A2 2 0 1 0 10 12M11 6L18 13'],
    ['Quill','M5 18Q4 4 22 2L19 10L14 11L17 13Q14 19 5 18Z','M2 22L17 7'],
    ['Wax seal','M12 2L17 4L21 8L22 14L18 20L12 22L5 20L2 15L3 8L7 4Z','M16 7Q15 17 10 17Q7 17 7 14M11 7H18']
  ];
  function emblem(day, glyph, size) {
    if (onConnect) return glyph;
    const i = themeIndex(), [name, shape, cut] = carvings[i];
    const [rim, light, face, shadow] = [
      ['#4a2919','#ffe0a0','#ab6031','#57301c'],
      ['#51311a','#fff2b5','#cb9140','#6f421d'],
      ['#532b20','#ffd1a1','#c66d49','#793822'],
      ['#273731','#d5e4b4','#699383','#304e49']
    ][i % 4];
    return `<svg aria-hidden="true" data-carving="${name}" width="${size}" height="${size}" viewBox="0 0 24 24" stroke-linejoin="round" stroke-linecap="round">
      <defs><linearGradient id="jk-carving-${i}" x2=".4" y2="1">
        <stop stop-color="${light}"/><stop offset=".42" stop-color="${face}"/><stop offset=".55" stop-color="${light}"/><stop offset="1" stop-color="${shadow}"/>
      </linearGradient></defs>
      <path d="${shape}" fill="url(#jk-carving-${i})" stroke="currentColor" stroke-width="1.45"/>
      <path d="${cut}" fill="none" stroke="${light}" transform="translate(0 .75)" stroke-width="1.6"/>
      <path d="${cut}" fill="none" stroke="${rim}" stroke-width="1.4"/>
    </svg>`;
  }

  function markFor(day) {
    if (!onConnect) return carvings[themeIndex()][0];
    var set = MARKS[day] || MARKS.thu;
    var i = weekIndex() % set.length;
    var m = set[i];

    // Do not hand back the glyph the instrument button is already showing.
    //
    // Both lists were built so that no glyph repeats WITHIN them, and that was
    // taken to be enough. It is not: the two controls sit next to each other in
    // the nav, and the rotations are independent, so the only thing stopping a
    // collision was luck. It ran out on Tuesday 8 September 2026 -- the
    // instrument rotation reached Mridangam and the tue marks reached the same
    // drum, and the nav showed two identical buttons with no way to tell which
    // was which.
    //
    // Stepping to the next mark in the same day's set keeps the mark on-theme
    // for that day, which swapping in a fixed substitute would not.
    var ins = window.jkInstrument && window.jkInstrument.glyph;
    if (ins && m === ins && set.length > 1) {
      m = set[(i + 1) % set.length];
    }
    return m;
  }

  // ---- the instrument on the audio button --------------------------------
  // It was a fixed violin. One per day now, cycling the whole list, so it
  // turns over on the same rhythm as the palette mark sitting beside it.
  //
  // Unicode has no veena, no mridangam, no nadaswaram, no tabla and no cello.
  // Where the instrument has no glyph of its own the nearest one of the same
  // family stands in, and the NAME in the tooltip is what actually says which
  // instrument it is -- 🪕 is a banjo, but it is the only long-necked plucked
  // string in the set, so it carries the veena.
  //
  // Cello is deliberately absent: its nearest glyph is 🎻, which violin
  // already has. The button shows a glyph and not a name, so two entries
  // sharing one would read as the rotation having stalled. Every glyph here is
  // distinct, which is the same rule the palette marks follow.
  // Six, in the same order as the <head> script, and that is not a
  // coincidence -- it is the whole requirement.
  //
  // Two lists set this button. The <head> script picks the GLYPH, which CSS
  // draws through ::before. This list picks the NAME in the tooltip. They are
  // indexed by the same local-day arithmetic, so they only ever agree if they
  // hold the same instruments in the same order.
  //
  // This morning they stopped. The head list was cut from ten to six -- four
  // of the glyphs were Unicode too new for some phones to draw -- and this
  // one was left at ten. Measured across the following week, the glyph and
  // the name disagreed on every single day:
  //
  //     18 Sep   drum shown        tooltip said Mridangam
  //     19 Sep   trumpet shown     tooltip said Tabla
  //     20 Sep   saxophone shown   tooltip said Nadaswaram
  //
  // Veena, Flute, Mridangam and Harmonium are gone with their glyphs. Veena
  // rode on the banjo and Mridangam on the long drum, and those are exactly
  // the characters a 2019 phone renders as an empty box. The names that
  // survive are the ones whose glyph can carry them honestly: a harmonium IS
  // a keyboard, a tabla IS a drum, and a nadaswaram is the reed horn this set
  // has a trumpet for.
  var INSTRUMENTS = [
    ['🎻', 'Violin'],
    ['🎸', 'Guitar'],
    ['🥁', 'Tabla'],
    ['🎺', 'Nadaswaram'],
    ['🎷', 'Saxophone'],
    ['🎹', 'Harmonium']
  ];

  function paintInstrument() {
    window.jkInstrument = {glyph: '🎻', name: 'Violin'};
    var btn = document.getElementById('audio-toggle');
    if (!btn) return;
    var audio = document.getElementById('beach-audio');
    function sync() {
      var on = !!audio && !audio.paused;
      btn.title = on ? 'Mute ambient sound' : 'Play ambient sound';
      btn.setAttribute('aria-label', 'Ambient sound');
      btn.setAttribute('aria-pressed', String(on));
      document.documentElement.classList.toggle('jk-audio-on', on);
    }
    sync();
    if (audio) {
      audio.addEventListener('playing', sync);
      audio.addEventListener('pause', sync);
      audio.addEventListener('error', sync);
    }
  }

  function todayKey() {
    var k = document.documentElement.getAttribute('data-palette');
    return GROUND[k] ? k : null;
  }

  function pageIsDark() {
    var bg = getComputedStyle(document.body).backgroundColor || '';
    var m = bg.match(/\d+/g);
    if (!m || m.length < 3) return false;
    // Rec. 601 luma is enough to sort a #181818 ground from a #F7F4EF one.
    return (0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2]) < 128;
  }




  // ---- nav control -------------------------------------------------------
  //
  // The footer panel works, but almost nobody scrolls to a footer to discover a
  // feature. This puts the same control where a reader already goes to change
  // how the site looks: beside the theme toggle.
  //
  // Injected rather than written into the nav markup because that nav exists in
  // four places -- sync_blog.py, index.html, now.html, resume.html -- and the
  // ~40 arch pages are never regenerated, so a markup change would miss them.
  // .theme-toggle is on all of them, which makes it the one reliable anchor.
  function buildNavControl() {
    var k = todayKey();
    if (!k) return;                                   // page does not rotate
    var anchor = document.querySelector('nav .theme-toggle, .resume-back-nav .theme-toggle');
    if (!anchor) return;

    /* ADOPT the control if the page already carries it.
     *
     * This used to build the palette three seconds into every load and the
     * stylesheet held 44px for it in the meantime, which made the bar jump
     * twice. The button is in the markup now -- and the moment it was, this
     * function hit `if (document.querySelector('.pal-nav')) return` and gave
     * up, so the button existed and did nothing: no menu, no day colours, no
     * dot. Reported immediately as the day theme having vanished on a phone.
     *
     * "Already there" has to mean "wire it", not "walk away". Building it is
     * now only the fallback for a page that has not been given one.
     */
    var wrap = document.querySelector('nav .pal-nav, .nav .pal-nav, .resume-back-nav .pal-nav');
    if (wrap) {
      if (wrap.getAttribute('data-wired')) return;
      wrap.setAttribute('data-wired', '1');
      if (!wrap.querySelector('.pal-menu')) {
        var menuEl = document.createElement('div');
        menuEl.className = 'pal-menu';
        menuEl.hidden = true;
        wrap.appendChild(menuEl);
      }
      return wireNavControl(wrap);
    }

    wrap = document.createElement('div');
    wrap.className = 'pal-nav';
    wrap.setAttribute('data-wired', '1');
    wrap.innerHTML =
      '<button type="button" class="pal-nav-btn" aria-expanded="false" ' +
              'aria-haspopup="true"><span class="pal-nav-dot"></span></button>' +
      '<div class="pal-menu" hidden></div>';
    // Where the control goes depends on what the toggle's parent IS, not on
    // what it looks like. On the home page and the blog the toggle sits in a
    // flex row (.nav-actions / .mobile-menu) and inserting a sibling puts the
    // two side by side. On the intelligence pages it sits inside an <li>, which
    // is display:list-item -- a block -- so the same insert stacked the palette
    // mark ON TOP of the theme glyph rather than beside it.
    //
    // Giving it its own <li> puts it back in the <ul>'s flex row, which is the
    // row the author actually laid out.
    var host = anchor.parentNode;
    if (host.tagName === 'LI' && host.parentNode) {
      var slot = document.createElement('li');
      // Same marker the authored control items carry, so the wrapped nav puts
      // its line break in front of this too rather than treating an injected
      // control as one more link.
      slot.className = 'nav-ctl';
      slot.appendChild(wrap);
      host.parentNode.insertBefore(slot, host);
    } else {
      host.insertBefore(wrap, anchor);
    }

    return wireNavControl(wrap);
  }

  /* Everything that makes the control WORK, for a button this script built and
     for one the page shipped. It was inline in buildNavControl before, which
     is how "the button is already here" came to mean "there is nothing left to
     do". */
  function wireRibbon(btn, wrap) {
    const names = themeNames,
      days = themeDays,
      pics = themePics;
    let bar = document.createElement('div')
    bar.id = 'theme-ribbon';
    bar.hidden = true;
    bar.setAttribute('role', 'group');
    bar.setAttribute('aria-label', 'Daily themes');
    btn.setAttribute('aria-controls', bar.id);
    btn.removeAttribute('aria-haspopup')
    bar.setAttribute('data-no-swipe', '')
    bar.innerHTML = '<div class="window"><div class="strip"></div></div><div class="line"><button aria-label="Follow the day"><i></i>Auto</button><output aria-live="polite"></output><button>Done</button></div>'
    document.body.append(bar)
    const strip = bar.querySelector('.strip'),
      [auto, done] = bar.querySelectorAll('.line button')
    // Keep all samples mounted. Wrap offscreen tiles while the strip moves.
    const mod = v => ((v % 28) + 28) % 28
    const near = (k, p) => p + mod(k - p + 14) - 14
    let n = themeIndex(),
      follow = !chosen(),
      pos = n,
      target = n,
      frame = 0,
      drag = null

    function loadSamples() {
      if (strip.firstChild) return;
      strip.innerHTML = names.map((name, k) => '<button data-k="' + k + '" aria-label="' + name + '"><img draggable="false" src="' + pics[k] + '"></button>').join('')
    }
    const tiles = strip.children,
      label = bar.querySelector('output')
    let last = -1

    function draw() {
      const active = mod(Math.round(pos))
      Array.from(tiles).forEach((tile, k) => {
        const d = mod(k - pos + 14) - 14
        tile.style.transform = 'translate3d(' + (d * 100) + '%,0,0)'
        if (last !== active) {
          tile.tabIndex = Math.abs(near(k, active) - active) <= 2 ? 0 : -1
          tile.setAttribute('aria-pressed', k === active)
        }
      })
      if (auto.getAttribute('aria-pressed') !== String(follow)) auto.setAttribute('aria-pressed', follow)
      if (active === last) return
      label.textContent = names[active]
      label.dataset.count = ["HERITAGE", "SANCTUARY", "WILDERNESS", "ANTIQUITY"][Math.floor(active / 7)] + " · " + (active + 1) + "/28"
      last = active

    }

    function glide(end) {
      cancelAnimationFrame(frame)
      target = Math.round(end)
      const from = pos,
        dist = target - from,
        t0 = performance.now()
      const duration = matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : Math.min(440, 165 + Math.abs(dist) * 72)

      function step(t) {
        const u = duration ? Math.max(0, Math.min(1, (t - t0) / duration)) : 1
        pos = target - dist * (1 - u) ** 3
        draw()
        if (u < 1) frame = requestAnimationFrame(step)
      }
      step(t0)
    }

    function set(k) {
      follow = k === null
      applyDay(follow ? null : days[mod(k) % 7], true, follow ? null : 'abcd'[Math.floor(mod(k) / 7)])
      n = themeIndex()
      glide(near(n, pos))
    }

    function place() {
      if (bar.hidden) return
      const nav = btn.closest('nav,.resume-back-nav') || btn
      const box = nav.getBoundingClientRect()
      bar.style.top = Math.max(0, box.bottom) + 'px'
      bar.style.left = Math.max(0, Math.min(innerWidth - bar.offsetWidth, btn.getBoundingClientRect().left - 180)) + 'px'
      bar.style.transform = 'none'
    }

    function show(open) {
      bar.hidden = !open
      btn.setAttribute('aria-expanded', String(open))
      if (open) {
        loadSamples();
        place();
        draw()
        if (window.JKPanels) window.JKPanels.opened('palette')
      }
    }
    strip.onclick = e => {
      if (e.detail === 0 && e.target.closest('button')) set(+e.target.closest('button').dataset.k)
    }
    strip.onpointerdown = e => {
      if (!e.isPrimary || e.button !== 0) return
      cancelAnimationFrame(frame)
      drag = {
        id: e.pointerId,
        x: e.clientX,
        p: pos,
        t: e.timeStamp,
        v: 0,
        unit: strip.clientWidth / 5,
        k: e.target.closest('button')?.dataset.k,
        moved: false
      }
      strip.setPointerCapture(e.pointerId)
    }
    strip.onpointermove = e => {
      if (!drag || drag.id !== e.pointerId) return
      const dx = drag.x - e.clientX
      if (!drag.moved && Math.abs(dx) < 5) return
      drag.moved = true
      const next = drag.p + dx / drag.unit,
        dt = e.timeStamp - drag.t
      if (dt > 0) drag.v = .4 * drag.v + .6 * (next - pos) / dt
      drag.t = e.timeStamp;
      pos = next;
      draw()
    }
    strip.onpointerup = e => {
      if (!drag || drag.id !== e.pointerId) return
      const d = drag;
      drag = null
      if (!d.moved) {
        if (d.k != null) set(+d.k);
        else glide(target);
        return
      }
      const coast = e.timeStamp - d.t > 80 ? 0 : Math.max(-2, Math.min(2, d.v * 90))
      const end = Math.round(pos + coast)
      if (end === target) glide(target);
      else set(end)
    }
    strip.onpointercancel = strip.onlostpointercapture = e => {
      if (drag && drag.id === e.pointerId) {
        drag = null;
        glide(target)
      }
    }
    auto.onclick = () => set(follow ? n : null);
    done.onclick = () => {
      show(false);
      btn.focus()
    }

    btn.addEventListener('click', e => {
      e.stopPropagation();
      show(bar.hidden);
      if (!e.detail && !bar.hidden) tiles[n].focus({
        preventScroll: true
      })
    })
    if (window.JKPanels) window.JKPanels.onOther('palette', () => show(false))
    document.addEventListener('click', e => {
      if (!bar.hidden && !wrap.contains(e.target) && !bar.contains(e.target) && !e.target.closest('.theme-toggle')) show(false)
    })
    document.addEventListener('keydown', e => {
      if (bar.hidden) return
      if (e.key === 'Escape') {
        show(false);
        btn.focus();
        return
      }
      if (!bar.contains(e.target) && e.target !== btn) return
      if (['ArrowRight', 'ArrowLeft'].includes(e.key)) {
        e.preventDefault();
        set(n + (e.key === 'ArrowRight' ? 1 : -1));
        tiles[n].focus({
          preventScroll: true
        })
      }
    })
    // Refresh a tab left open overnight, including suspended mobile tabs.
    let calendarDate = new Date().toDateString()
    function checkDate() {
      const today = new Date().toDateString()
      if (today === calendarDate || drag || document.hidden) return
      calendarDate = today
      if (!follow || chosen() || new URLSearchParams(location.search).has('palette')) return
      applyDay(null, false)
      n = themeIndex()
      if (!bar.hidden) glide(near(n, pos))
      else pos = target = n
    }
    setInterval(checkDate, 60000)
    document.addEventListener('visibilitychange', checkDate)
    window.addEventListener('resize', place)
    window.addEventListener('scroll', place, {
      passive: true
    })
  }

  function wireNavControl(wrap) {
    var btn  = wrap.querySelector('.pal-nav-btn');
    var menu = wrap.querySelector('.pal-menu');
    if (!btn || !menu) return;
    paintNavDot();
    if (!onConnect) { wireRibbon(btn,wrap); return; }

    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = btn.getAttribute('aria-expanded') === 'true';
      if (!open) menu.innerHTML = menuMarkup();
      btn.setAttribute('aria-expanded', open ? 'false' : 'true');
      menu.hidden = open;
      if (!open && !onConnect) {
        var selected = menu.querySelector('.is-on');
        if (selected) menu.scrollTop = Math.max(0, selected.offsetTop - menu.clientHeight / 2);
      }
      if (!open && window.JKPanels) window.JKPanels.opened('palette');
    });

    if (window.JKPanels) {
      window.JKPanels.onOther('palette', function () {
        if (btn.getAttribute('aria-expanded') !== 'true') return;
        btn.setAttribute('aria-expanded', 'false');
        menu.hidden = true;
      });
    }

    menu.addEventListener('click', function (e) {
      var row = e.target.closest && e.target.closest('[data-day]');
      if (row) { applyDay(row.dataset.day, true, row.dataset.week); }
      else if (e.target.closest && e.target.closest('.pal-menu-reset')) { applyDay(null, true); }
      else { return; }
      menu.innerHTML = menuMarkup();
    });

    document.addEventListener('click', function (e) {
      if (!wrap.contains(e.target) && btn.getAttribute('aria-expanded') === 'true') {
        btn.setAttribute('aria-expanded', 'false'); menu.hidden = true;
      }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { btn.setAttribute('aria-expanded', 'false'); menu.hidden = true; }
    });
  }

  function paintNavDot() {
    var dot = document.querySelector('.pal-nav-dot');
    if (!dot) return;
    var k = todayKey();
    var m = markFor(k);
    dot.innerHTML = emblem(k, m, onConnect ? 20 : 23);
    if (!onConnect) dot.parentNode.setAttribute('aria-label', 'Choose theme, current theme ' + (onConnect ? GROUND[k].name : themeNames[themeIndex()]));
    if (dot.parentNode) {
      dot.parentNode.title = DAY_NAMES[k] + ' — ' + (onConnect ? GROUND[k].name : themeNames[themeIndex()]) +
                             ' · ' + m + (onConnect ? ' ' + MARK_MEAN[m] : '');
    }
  }

  function menuMarkup() {
    var k = todayKey(), dark = pageIsDark(), pinned = chosen();
    var m = markFor(k);
    function rows(week, options) {
      return (onConnect ? DAYS : DAYS.slice(1).concat('sun')).map(function (d) {
        var mk = markFor(d);
        return '<button type="button" class="pal-row' + (d === k && (onConnect || options === palette()) ? ' is-on' : '') +
                     '" data-week="' + week + '" data-day="' + d + '" title="' + mk + '  ' + (MARK_MEAN[mk] || '') + '">' +
                 '<span class="pal-chip" style="background:' + options[d][dark ? 'dark' : 'light'] + '"></span>' +
                 '<span class="pal-row-mark">' + emblem(d, mk, 16) + '</span>' +
                 '<span class="pal-row-day">' + DAY_NAMES[d] + '</span>' +
                 '<span class="pal-row-name">' + options[d].name + '</span>' +
               '</button>';
      }).join('');
    }
    // The head of the menu carries what the footer panel used to say: the
    // colour, what it means, and what today's mark is. Three lines, each a step
    // dimmer than the last.
    return '<div class="pal-menu-head">' +
             '<strong>' + cap(palette()[k].name) + '</strong>' + (onConnect ? ' — ' : ' · Day · ') + palette()[k].note +
             '<span class="pal-mean">' + (onConnect ? '' : 'Night · ') + palette()[k].mean + '</span>' +
             '<span class="pal-mark-line"><span class="pal-mark-glyph" aria-hidden="true">' + emblem(k, m, 16) + '</span> ' + (onConnect ? MARK_MEAN[m] : m) + '</span>' +
           '</div>' +
           (onConnect ? rows('a', GROUND) :
             '<div class="pal-week">Week A</div>' + rows('a', GROUND) +
             '<div class="pal-week">Week B</div>' + rows('b', RICH)) +
    '<div class="pal-menu-foot">' +
      (pinned ? '<button type="button" class="pal-menu-reset">Follow the day</button>'
              : '<span>Following the day</span>') +
    '</div>';
  }

  // One place changes the palette, so the nav menu, the footer panel and the
  // stored preference cannot drift apart. d === null means "follow the weekday".
  function applyDay(d, persist, week) {
    var day = d || DAYS[new Date().getDay()];
    document.documentElement.setAttribute('data-palette', day);
    setWeek(d ? week : rotationWeek(new Date()));
    if (persist) {
      try {
        if (!onConnect) {
          if (d) localStorage.setItem('paletteWeek', week);
          else localStorage.removeItem('paletteWeek');
        }
        if (d) localStorage.setItem('paletteDay', d);
        else   localStorage.removeItem('paletteDay');
      } catch (e) {}
    }
    paintNavDot();
  }


  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initFooter, { once: true });
  } else {
    initFooter();
  }
})();

// Installed-app window title.
//
// Each page's <title> is written for search results and browser tabs
// ("Jayanth Katta — AWS Platform Engineer", "… | Jayanth Katta Blog"), but the
// installed app's title bar should read just "Jayanth Katta". Only the app
// window sees this override: display-mode: standalone matches solely when the
// site runs as an installed PWA, so browser tabs and SEO keep the full titles.
(function () {
  var standalone =
    (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) ||
    window.navigator.standalone === true;
  if (standalone) document.title = 'Jayanth Katta';
})();

// Register the PWA service worker for the whole site.
//
// This file is the only script every page loads — index.html, resume.html and
// now.html include it directly, and blog.js injects it on every blog surface,
// including the Architecture Series pages that sync_blog.py never rebuilds.
// Registering here therefore covers the whole origin with no per-page edits.
//
// Scope is "/" so the installed app owns the entire site: the nav's Home and
// Resume links stay inside the app instead of bouncing the reader out to the
// browser. That requires sw.js to be served from the site root — a worker can
// only claim a scope at or below its own path.
//
// localhost is left enabled: service workers are allowed there without HTTPS,
// which is what makes this testable before it ships.
(function () {
  if (!('serviceWorker' in navigator)) return;

  function register() {
    navigator.serviceWorker.register('/sw.js', { scope: '/' })
      .catch(function () { /* offline support is optional; never block the page */ });
  }

  // Registration is deferred to load so it never competes with the page's own
  // resources — but blog.js injects this file dynamically, often after load has
  // already fired, and a listener added then would never run. Check first.
  if (document.readyState === 'complete') {
    register();
  } else {
    window.addEventListener('load', register, { once: true });
  }
})();

// "Was this useful?" — post feedback.
//
// Lives here rather than in sync_blog.py for the same reason the service
// worker registration does: this is the one script every page loads, so one
// copy reaches all 113 posts and every future one — including the Architecture
// Series pages, which sync_blog.py never rebuilds and which would otherwise
// need editing by hand, one file at a time, forever.
//
// It stores no free text and nothing identifying. Readers with something
// specific to say get a mailto instead, which routes the detail to a human
// rather than into a table nobody moderates.
(function () {
  'use strict';

  var API = 'https://37arp5b92a.execute-api.us-east-1.amazonaws.com/feedback';
  var CONTACT = 'katta.jayant@gmail.com';

  // Below this, a score says more about who happened to click than about the
  // post — "1 of 1 found this useful" reads worse than showing nothing.
  var MIN_VOTES_FOR_COUNT = 5;

  // Must match REASONS in the query Lambda; anything else is rejected there.
  var REASONS = [
    ['too-shallow',         'Too shallow'],
    ['too-long',            'Too long'],
    ['not-what-i-expected', 'Not what I expected']
  ];

  var THUMB_UP = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M7 22V11m0 0 4.2-8.4a2 2 0 0 1 3.6 1.4L14 9h5.3a2 2 0 0 1 2 2.5l-2 8A2 2 0 0 1 17.3 21H7Z"/><rect x="2" y="11" width="5" height="11" rx="1"/></svg>';
  var THUMB_DOWN = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M17 2v11m0 0-4.2 8.4a2 2 0 0 1-3.6-1.4L10 15H4.7a2 2 0 0 1-2-2.5l2-8A2 2 0 0 1 6.7 3H17Z"/><rect x="17" y="2" width="5" height="11" rx="1"/></svg>';

  // Post pages, and the three Intelligence pages.
  // Only post pages: /blog/<slug>/. Not /blog/ itself, not /blog/assets/*.
  var m = location.pathname.match(/^\/blog\/([a-z0-9][a-z0-9-]*)\/?$/);
  if (!m || m[1] === 'assets') return;
  var slug = m[1];

  // localStorage throws outright in some privacy modes rather than failing
  // soft, and a feedback widget must never be what breaks a page.
  function remembered() {
    try { return window.localStorage.getItem('jk-feedback-' + slug); }
    catch (e) { return null; }
  }
  function remember(vote) {
    try { window.localStorage.setItem('jk-feedback-' + slug, vote); }
    catch (e) { /* asked again next visit; harmless */ }
  }
  function forget() {
    try { window.localStorage.removeItem('jk-feedback-' + slug); }
    catch (e) { /* nothing to undo if storage is unavailable */ }
  }

  // A random id for this browser, made once and kept. It is the sort key on the
  // server, so a second vote from here overwrites the first instead of being
  // counted as another reader -- which is what lets someone change their mind.
  //
  // It identifies a browser, not a person: no address, no fingerprint, gone the
  // moment site data is cleared, and shared across posts only with itself.
  function voterId() {
    try {
      var id = window.localStorage.getItem('jk-voter');
      if (id) return id;
      var buf = new Uint8Array(10);
      (window.crypto || window.msCrypto).getRandomValues(buf);
      id = Array.prototype.map.call(buf, function (b) {
        return ('0' + b.toString(16)).slice(-2);
      }).join('');
      window.localStorage.setItem('jk-voter', id);
      return id;
    } catch (e) {
      // Storage blocked (private mode) or no crypto. Fall back to a throwaway
      // id for this page view: the server requires one, so returning nothing
      // would turn a blocked cookie jar into a rejected vote. It cannot be
      // revised on a later visit, because nothing here outlives the page.
      if (!fallbackVoter) {
        fallbackVoter = '';
        for (var i = 0; i < 20; i++) {
          fallbackVoter += Math.floor(Math.random() * 16).toString(16);
        }
      }
      return fallbackVoter;
    }
  }
  var fallbackVoter = null;

  function el(tag, cls, html) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (html != null) n.innerHTML = html;
    return n;
  }

  function send(vote, reason) {
    // The voter id keys the row, so every one of these -- the thumb, a reason
    // chip a moment later, a change of mind next week -- writes to the same
    // place. There is no second insert to guard against.
    var payload = { slug: slug, vote: vote, voter: voterId() };
    if (reason) payload.reason = reason;
    // keepalive so a vote cast as the reader leaves still goes out.
    //
    // The catch is not optional: every call site fires and forgets, so without
    // it a failed POST becomes an unhandled rejection in the reader's console.
    // A vote that does not reach the table is a lost vote, not a broken page --
    // it must never surface as an error, and the UI advances either way.
    return fetch(API, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      keepalive: true
    }).catch(function () { /* lost vote; the reader should never know */ });
  }

  function thanksRow(root) {
    root.innerHTML = '';
    root.appendChild(el('span', 'qs-feedback-thanks', 'Thanks &mdash; noted.'));

    // Someone who misclicks, or reads the rest and changes their mind, has to
    // be able to say so. Without this the only way back is clearing site data,
    // and doing that used to register as a whole second reader.
    var again = el('button', 'qs-feedback-change', 'change');
    again.type = 'button';
    again.addEventListener('click', function () {
      forget();
      root.innerHTML = '';
      buildInto(root);
    });
    root.appendChild(again);

    showCount(root);
  }

  function showCount(root) {
    fetch(API + '?slug=' + encodeURIComponent(slug))
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d) return;
        var total = (d.up || 0) + (d.down || 0);
        if (total < MIN_VOTES_FOR_COUNT) return;
        root.appendChild(el('span', 'qs-feedback-count',
          d.up + ' of ' + total + ' found this useful'));
      })
      .catch(function () { /* a missing count is not worth a visible error */ });
  }

  function askWhy(root) {
    root.innerHTML = '';
    root.appendChild(el('span', 'qs-feedback-q', 'What was off?'));

    var chips = el('div', 'qs-feedback-reasons');
    REASONS.forEach(function (r) {
      var b = el('button', 'qs-reason', r[1]);
      b.type = 'button';
      b.addEventListener('click', function () {
        send('down', r[0]);
        thanksRow(root);
      });
      chips.appendChild(b);
    });

    // The one response worth more than the score. document.title carries the
    // " | Jayanth Katta Blog" suffix, which is noise in a subject line.
    var title = document.title.replace(/\s*\|\s*Jayanth Katta Blog\s*$/, '');
    var mail = el('a', 'qs-reason qs-reason-mail', 'Something&rsquo;s wrong &#8594;');
    mail.href = 'mailto:' + CONTACT +
      '?subject=' + encodeURIComponent('Correction: ' + title) +
      '&body=' + encodeURIComponent('Page: ' + location.href + '\n\nWhat looks wrong:\n');
    mail.addEventListener('click', function () { send('down', 'something-is-wrong'); });
    chips.appendChild(mail);

    root.appendChild(chips);
  }

  function build() {
    var root = el('div', 'qs-feedback');
    if (remembered()) {
      thanksRow(root);
    } else {
      buildInto(root);
    }
    return root;
  }

  // Fills an element with the question and the thumbs. Separate from build()
  // so the "change" link can re-ask inside the element already on the page,
  // rather than replacing it and losing where it sits in the box.
  function buildInto(root) {
    root.appendChild(el('span', 'qs-feedback-q', 'Was this useful?'));
    var btns = el('div', 'qs-feedback-btns');

    [['up', THUMB_UP, 'Yes, this was useful'],
     ['down', THUMB_DOWN, 'No, this was not useful']].forEach(function (v) {
      var b = el('button', 'qs-vote', v[1]);
      b.type = 'button';
      b.setAttribute('aria-pressed', 'false');
      b.setAttribute('aria-label', v[2]);
      b.addEventListener('click', function () {
        remember(v[0]);
        if (v[0] === 'up') {
          send('up');
          thanksRow(root);
        } else {
          // The vote is recorded now, not on the follow-up: most readers pick
          // no reason, and losing those down-votes would flatter every post.
          send('down');
          askWhy(root);
        }
      });
      btns.appendChild(b);
    });

    root.appendChild(btns);
  }

  function mount() {
    if (document.querySelector('.qs-feedback')) return true;
    var box = document.querySelector('.quick-summary-content');
    if (box) { box.appendChild(build()); return true; }
    return false;
  }

  // The At a glance box is written by a separate script after its own API call
  // (mount.outerHTML = ...), so it does not exist at DOMContentLoaded and may
  // never exist at all: a post the indexer has not summarised yet renders no
  // box, silently and by design. Watch for it, and fall back to the foot of the
  // post body so new posts — the ones feedback is most useful on — still ask.
  function start() {
    if (mount()) return;

    var observer = new MutationObserver(function () {
      if (mount()) observer.disconnect();
    });
    observer.observe(document.body, { childList: true, subtree: true });

    window.setTimeout(function () {
      observer.disconnect();
      if (document.querySelector('.qs-feedback')) return;
      var body = document.querySelector('.post-body');
      if (!body) return;
      var strip = build();
      strip.classList.add('qs-feedback-standalone');
      body.appendChild(strip);
    }, 5000);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, { once: true });
  } else {
    start();
  }
})();


/* ---------------------------------------------------------------------------
 * The cairn menu.
 *
 * Five destinations do not fit a phone beside a brand mark and three controls.
 * The bar has been wrapping onto two and three lines to cope, and where it
 * broke depended on the width -- which is a shape that looks deliberate on the
 * machine it was built on and broken on somebody's actual phone.
 *
 * So below 720px the links collapse behind one mark: a cairn, stacked stones
 * held by nothing but balance, each one an imperfect shape. A stone is added
 * as it opens.
 *
 * Two things this deliberately does NOT do:
 *
 *   It does not hide where you are. The collapsed bar prints the current page
 *   next to the mark, so the answer to "which page is this" is on screen
 *   without opening anything -- which is more than the wrapped row of five
 *   managed, where the current item was marked but easy to miss among four
 *   others.
 *
 *   It does not read the links out of the page it is on. The list is defined
 *   here, once, so the panel is identical everywhere by construction rather
 *   than by six templates agreeing. The portfolio keeps its section anchors in
 *   its own bar; this is the site's own navigation and it is the same object
 *   on all of them.
 *
 * It lives in site-footer.js because that is the one script every page already
 * loads, and it injects its own stylesheet -- so there is exactly one copy of
 * this behaviour rather than one per template.
 * ------------------------------------------------------------------------ */
(function () {
  'use strict';

  var PAGES = [
    { href: '/',                          label: 'Portfolio' },
    { href: '/blog/',                     label: 'Blog' },
    { href: '/data/',                     label: 'Data' },
    { href: '/observability/',            label: 'Observability' },
    { href: '/intelligence/',             label: 'Intelligence' },
    { href: '/intelligence/whats-new/',   label: '’s new', pre: 'What' },
    { href: '/intelligence/status/',      label: 'Live status' },
    { href: '/connect/',                  label: 'Connect' }
  ];

  // Only exact menu destinations participate. current() also matches articles
  // and nested Intelligence tools, where horizontal movement belongs to the page.
  (function () {
    var path = location.pathname.replace(/index\.html$/, '').replace(/\/?$/, '/');
    var index = PAGES.findIndex(function (page) { return page.href === path; });
    if (index < 0 || document.querySelector('script[src*="/section-swipe.js"]')) return;
    if (!('ontouchstart' in window || navigator.maxTouchPoints)) return;
    var swipe = document.createElement('script');
    swipe.src = '/blog/assets/section-swipe.js?v=7';
    swipe.dataset.previous = PAGES[(index + PAGES.length - 1) % PAGES.length].href;
    swipe.dataset.next = PAGES[(index + 1) % PAGES.length].href;
    document.head.appendChild(swipe);
  })();

  function text(p) { return (p.pre || '') + p.label; }

  // Which of the pages we are on. Longest matching path wins, so
  // /intelligence/status/ is not mistaken for /intelligence/.
  function current() {
    var path = location.pathname.replace(/index\.html$/, '');
    if (path.charAt(path.length - 1) !== '/') path += '/';
    var best = null;
    PAGES.forEach(function (p) {
      if (path.indexOf(p.href) === 0 && (!best || p.href.length > best.href.length)) {
        best = p;
      }
    });
    return best;
  }

  // Three stones resting, four once it is open -- the extra one balanced on
  // top, which is the whole animation.
  function cairn() {
    return '<svg class="ck-cairn" viewBox="0 0 24 24" aria-hidden="true">' +
      '<ellipse class="ck-s1" cx="12" cy="19" rx="7" ry="2.6"/>' +
      '<ellipse class="ck-s2" cx="11"   cy="14.4" rx="5" ry="2.3"/>' +
      '<ellipse class="ck-s3" cx="13"   cy="10.4" rx="3.4" ry="1.9"/>' +
      '<ellipse class="ck-s4" cx="11.6" cy="6.8"  rx="2.3" ry="1.5"/>' +
      '</svg>';
  }

  function start() {
    var nav = document.querySelector('nav');
    if (!nav || nav.querySelector('.ck-btn')) return;
    var here = location.pathname === '/today/' ? {href:'/today/', label:'Today'} : current();

    /* Say which page this is in the bar itself, not only inside the panel.
     *
     * The three pages that marked it did it by hand in their own markup: the
     * Intelligence pages carry class="active" on the right anchor, the blog
     * carries it too, and the portfolio carried nothing at all -- its four
     * site links sit in the action row and there is no link to "/" to mark.
     * Three sources of truth for one fact, and the one page that a reader
     * arrives on first was the one that never said where they were.
     *
     * It is derived here instead, from the same current() the panel uses, so
     * the bar and the panel cannot disagree and no page has to be told.
     */
    if (here) {
      [].forEach.call(nav.querySelectorAll('a[href]'), function (a) {
        if (a.closest('.nav-logo') || a.closest('.ck-sheet')) return;
        if (a.getAttribute('href') !== here.href) return;
        a.classList.add('is-current');
        a.setAttribute('aria-current', 'page');
      });
    }

    // Where am I, printed in the bar.
    var label = document.createElement('span');
    label.className = 'ck-here';
    label.textContent = here ? text(here) : '';

    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'ck-btn';
    btn.id = 'ck-btn';
    btn.setAttribute('aria-expanded', 'false');
    btn.setAttribute('aria-controls', 'ck-sheet');
    btn.setAttribute('aria-label', 'Open the menu');
    btn.innerHTML = cairn();

    var sheet = document.createElement('div');
    sheet.className = 'ck-sheet';
    sheet.id = 'ck-sheet';
    sheet.hidden = true;
    /* The page's own sections, when it has them.
     *
     * The portfolio's About, Writing, Skills, Contact and Tools are in-page
     * anchors, and on a phone they lived in the hamburger drawer. The cairn
     * replaced that drawer and did not carry them, so they simply vanished --
     * the same way the theme control did, and for the same reason: the drawer
     * was holding more than it looked like it was holding.
     *
     * They are read from the page rather than listed here, because they belong
     * to whichever page defines them and nothing else should have an opinion
     * about what they are.
     */
    var sections = [].slice.call(nav.querySelectorAll('a[href^="#"]'))
      .filter(function (a) { return (a.getAttribute('href') || '').length > 1; })
      .map(function (a) {
        return { href: a.getAttribute('href'), label: a.textContent.trim() };
      })
      .filter(function (x, i, all) {
        return x.label && all.findIndex(function (y) { return y.href === x.href; }) === i;
      });

    sheet.innerHTML = '<ul>' + PAGES.map(function (p) {
      var on = here && p.href === here.href;
      return '<li><a href="' + p.href + '"' +
             (on ? ' class="is-here" aria-current="page"' : '') + '>' +
             '<span class="ck-dot" aria-hidden="true"></span>' +
             '<span class="ck-label">' + text(p) + '</span>' +
             (on ? '<span class="ck-you">you are here</span>' : '') +
             '</a></li>';
    }).join('') + '</ul>' +
      (sections.length
        ? '<p class="ck-sub">On this page</p><ul class="ck-sections">' +
          sections.map(function (x) {
            return '<li><a href="' + x.href + '">' +
                   '<span class="ck-label">' + x.label + '</span></a></li>';
          }).join('') + '</ul>'
        : '');

    // Keep feedback available without floating over the reading column.
    function addFeedback() {
      var feedback = document.getElementById('fb-btn');
      if (!feedback || sheet.querySelector('.menu-feedback')) return;
      var action = document.createElement('button');
      action.type = 'button';
      action.className = 'menu-feedback';
      action.innerHTML = '<span><b>Leave a note</b>' +
        '<small>Your feedback helps shape this space.</small></span>';
      action.addEventListener('click', function () {
        close();
        btn.focus({preventScroll:true});
        feedback.click();
      });
      sheet.appendChild(action);
    }
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', addFeedback, {once:true});
    } else addFeedback();

    // Collapse exactly the site's own links, wherever the page keeps them.
    //
    // The first version hid `.nav-links > li` and that was wrong on the
    // portfolio: its list holds About, Writing, Skills, Contact and Tools --
    // in-page section anchors, not site navigation -- while the five
    // destinations sit in the action row beside them. So between 821 and 1080
    // the portfolio lost its section anchors, which the cairn does not carry
    // and nothing else offered.
    //
    // Matching on the href instead means each page collapses its own five and
    // leaves everything else alone, with no page-specific rule anywhere.
    var hrefs = PAGES.map(function (p) { return p.href; });
    [].forEach.call(nav.querySelectorAll('a[href]'), function (a) {
      // Not the brand mark. It is an anchor to one of these five on every
      // page -- "/" on the portfolio, "/blog/" on the blog -- so matching on
      // href alone collapsed the logo along with the links, and the favicon
      // disappeared from every page below 1080px. It is the mark, not
      // navigation, and it stays.
      if (a.closest('.nav-logo') || a.classList.contains('nav-logo')) return;
      var h = a.getAttribute('href');
      if (hrefs.indexOf(h) < 0) return;
      var li = a.closest('li');
      (li || a).classList.add('ck-collapsed');
    });

    // An emptied list still costs a flex gap.
    //
    // On the blog and the portfolio every item in .nav-links is either a site
    // link (now collapsed) or a section anchor their own stylesheet hides on a
    // phone, so the <ul> is zero pixels wide and still sits between the mark
    // and the controls collecting the bar's gap on both sides. That is the
    // whole of the gap that remained after the ordering was fixed.
    var list = nav.querySelector('.nav-links');
    if (list) {
      // Decided by what the list HOLDS, not by measuring it.
      //
      // The first version asked whether any item had a width, which was the
      // wrong question asked at the wrong moment: this script injects its own
      // stylesheet, so when it runs the collapse rules have not applied yet
      // and every item still measured wide. The list stayed a flex item nine
      // pixels wide in gaps, which is exactly the offset that survived on the
      // blog after everything else had been lined up.
      var holdsControls = list.querySelector(
        '.nav-ctl, .pal-nav, .theme-toggle, .audio-toggle');
      var holdsLinks = list.querySelector('li:not(.ck-collapsed)');
      // A class, not an inline style.
      //
      // Inline display:none applies at every width, and the rule that
      // collapses the links only applies below 1080. So above it the list was
      // hidden while the mark that replaces it was also hidden -- an iPad in
      // landscape had no navigation at all, not the links and not the menu.
      // Hiding it through the same media query means it can only ever
      // disappear where something takes its place.
      if (!holdsControls && !holdsLinks) list.classList.add('ck-empty');
    }

    /* The label's colour is taken from the bar, not from a theme class.
     *
     * The pages disagree about how they say "light": four of them add
     * body.light, the blog adds body.dark and treats its absence as light. A
     * CSS rule can serve one convention or the other, and the two attempts at
     * this each fixed one page while breaking the other -- 2.2:1 on the blog
     * in light mode with a body.light rule, 2.7:1 on the blog in dark mode
     * with a blog-specific override written for the version before last.
     *
     * Measuring the bar sidesteps the argument. It is also the only version
     * that stays right when the palette changes the ground colour underneath,
     * which no theme class describes at all.
     */
    var lastTone = null;
    function tone() {
      var bg = getComputedStyle(nav).backgroundColor || '';
      /* Nothing to repaint if the bar has not changed colour.
       *
       * This runs on load, on the next frame, at 250ms, and four times after
       * a theme toggle -- and each run WRITES inline styles on three elements,
       * which invalidates style and makes the next getComputedStyle force a
       * fresh recalculation. On a phone the profiler put 146ms on this
       * function during one blog navigation, almost all of it recomputing an
       * answer that had not changed.
       */
      if (bg === lastTone) return;
      lastTone = bg;
      var n = bg.match(/[\d.]+/g);
      if (!n || n.length < 3) return;
      var v = bg.indexOf('srgb') >= 0
        ? [+n[0], +n[1], +n[2]]
        : [n[0] / 255, n[1] / 255, n[2] / 255];
      var f = function (x) {
        return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
      };
      var L = 0.2126 * f(v[0]) + 0.7152 * f(v[1]) + 0.0722 * f(v[2]);
      var pale = L > 0.4;
      label.style.color = pale ? '#7A5C3C' : '#C4A484';

      /* The current page's link takes the same two values as the label beside
       * it. On a pale bar the tan the Intelligence pages use comes to 2.0:1
       * against the cream -- readable as a colour, not as text -- so the same
       * darker brown is used there, and the stylesheet reads it from here. */
      nav.style.setProperty('--nav-here', pale ? '#7A5C3C' : '#C4A484');

      /* And the links you are NOT on, which had drifted into three values.
       *
       * Measured across the five in dark mode: the portfolio and the blog used
       * rgba(255,255,255,.72) -- pure white -- while the Intelligence pages
       * used rgb(156,154,148) and the status page rgb(154,160,157). Two read
       * cold and three read warm, which is exactly how a reader described it:
       * "portfolio and blog has one color and other 3 tabs has one color".
       *
       * The warm grey wins because it is the site's own ink, and because it is
       * what three of the five were already doing. Set from the same
       * measurement as everything else here, for the same reason: no CSS rule
       * can serve two opposite conventions for saying "light".
       */
      nav.style.setProperty('--nav-idle',
        pale ? 'rgba(28,33,32,.78)' : 'rgb(156,154,148)');

      /* The disc behind the brand mark, and the ink the logo hands down.
       *
       * The mark is a transparent PNG on a coloured circle, and the blog's
       * circle was a different colour from the other four in BOTH themes --
       * rgb(33,28,28) against rgb(41,35,35) dark, rgb(250,242,242) against
       * rgb(237,228,227) light. Small, and the first thing in the bar, so it
       * is the first thing that looks not-quite-the-same when you move
       * between pages. Theme-aware, so it is set from this measurement rather
       * than pinned to one value. */
      nav.style.setProperty('--nav-mark',
        pale ? 'rgb(237,228,227)' : 'rgb(41,35,35)');
      nav.style.setProperty('--nav-word', pale ? '#1C2120' : '#EDEBE6');

      /* The wordmark takes its ink from the same measurement.
       *
       * On a dark bar the Intelligence pages used #EDEBE6 -- the warm
       * off-white the whole site is set in -- while the portfolio and the blog
       * used pure #FFFFFF. Side by side that reads as one being cold and the
       * other slightly yellow, which is the difference between a considered
       * palette and a default. Light mode already agreed on #1C2120 across all
       * five, so only the dark value was ever wrong.
       *
       * Set here rather than in CSS for the reason the label is: the two page
       * families signal "dark" with opposite classes, so no rule serves both.
       * The bar's own colour is the thing that actually decides this.
       */
      var word = nav.querySelector('.brand-name');
      if (word) word.style.color = pale ? '#1C2120' : '#EDEBE6';
    }

    nav.appendChild(label);
    nav.appendChild(btn);
    nav.appendChild(sheet);
    /* The bar animates to its colour on load too, not only on a toggle.
     *
     * The toggle path was fixed by measuring several times; the LOAD path had
     * the same flaw and did not get the same treatment. On the blog the theme
     * is applied by its own script after this one runs, and the bar transitions
     * to the new colour -- so every reading here, up to and including the load
     * event, saw a bar that was still dark. Nothing scheduled another, so the
     * page kept the dark-mode tan: the current page came up #C4A484 on cream
     * while the other four were #7A5C3C, which is the one page looking
     * different from the rest for the fourth time in this file's history.
     *
     * transitionend catches it wherever the transition ends, and the timeouts
     * cover a page that has no transition to end.
     */
    nav.addEventListener('transitionend', tone);
    tone();
    // ...and again once everything else has had its turn.
    //
    // Each page applies its theme in its own script, and on the blog index
    // that runs after this one: measuring at this instant read the bar before
    // it had been repainted, so the label was coloured for the wrong
    // background and came out at 2.2:1. Blog POST pages passed, which is the
    // tell -- same stylesheet, different script order.
    requestAnimationFrame(tone);
    [250, 600, 1200].forEach(function (ms) { window.setTimeout(tone, ms); });
    window.addEventListener('load', tone);
    // Both controls repaint the bar under it.
    document.addEventListener('click', function (e) {
      if (!e.target.closest) return;
      if (!e.target.closest('.theme-toggle, .pal-nav, .nav-mobile-theme')) return;
      /* Measured more than once, because the bar ANIMATES to its new colour.
       *
       * getComputedStyle during a CSS transition returns the interpolated
       * value at that instant, and the blog transitions its background. A
       * single reading at 60ms saw a bar that was still almost entirely dark,
       * concluded the page was dark, and never looked again -- so on the blog
       * in light mode the current page's link and the "you are here" label
       * both stayed tan on cream, about 2:1. The Intelligence pages passed,
       * which is the tell: same code, different transition duration.
       *
       * transitionend is not enough on its own -- a page with no transition
       * never fires it -- so this reads immediately and again after the
       * longest transition the site uses has finished.
       */
      [60, 250, 450, 800].forEach(function (ms) {
        window.setTimeout(tone, ms);
      });
      nav.addEventListener('transitionend', tone, { once: true });
    }, true);

    /* The page stays where it was while the menu is over it.
     * ---------------------------------------------------------------------
     * Reported as "why when I scroll here does the background move?", and it
     * moved because nothing was stopping it: the sheet is absolutely
     * positioned over a page that is still perfectly scrollable, and on a
     * phone the whole area below the sheet is page.
     *
     * Taking the body out of flow at its current offset is the part every
     * browser honours, and the offset has to be put back on close or the
     * reader is thrown to the top -- a worse bug than the one being fixed.
     *
     * iOS needs the second half. Safari keeps its own scroll on the document
     * element and hands it any touch the sheet does not consume, so the page
     * still slides about behind a body that is nailed down. Refusing the
     * gesture outright off the sheet is what holds it. Non-passive, or
     * preventDefault is ignored; and touches inside the sheet pass through,
     * or a menu longer than the screen cannot be scrolled to its end.
     */
    var ckScrollY = 0;

    function ckTouchMove(e) {
      if (sheet.contains(e.target)) return;
      if (e.cancelable) e.preventDefault();
    }

    function ckLock() {
      ckScrollY = window.scrollY || window.pageYOffset || 0;
      var b = document.body.style;
      b.position = 'fixed';
      b.top = (-ckScrollY) + 'px';
      b.left = '0';
      b.right = '0';
      b.width = '100%';
      document.addEventListener('touchmove', ckTouchMove, { passive: false });
    }

    function ckUnlock() {
      var b = document.body.style;
      if (b.position !== 'fixed') return;
      document.removeEventListener('touchmove', ckTouchMove,
                                   { passive: false });
      b.position = '';
      b.top = '';
      b.left = '';
      b.right = '';
      b.width = '';
      window.scrollTo(0, ckScrollY);
    }

    function close() {
      if (sheet.hidden) return;
      sheet.hidden = true;
      btn.setAttribute('aria-expanded', 'false');
      btn.setAttribute('aria-label', 'Open the menu');
      document.documentElement.classList.remove('ck-open');
      ckUnlock();
    }
    function open() {
      sheet.hidden = false;
      btn.setAttribute('aria-expanded', 'true');
      btn.setAttribute('aria-label', 'Close the menu');
      document.documentElement.classList.add('ck-open');
      ckLock();
      /* Focus the PANEL, not the first link inside it.
       *
       * Focusing a link made the browser paint its own focus ring around it --
       * a blue rounded rectangle on iOS Safari, sitting over "Portfolio" every
       * time the menu was opened by tapping. It was reported as "why do I see
       * this blue colour sometimes", and sometimes is right: whether a browser
       * shows a ring for programmatic focus varies.
       *
       * A container with tabindex="-1" takes focus without being drawn, so a
       * keyboard or screen-reader user still lands inside the panel -- which is
       * the reason the focus call exists -- and a tapping user sees nothing.
       * Tabbing from there still rings each link, in the site's own accent,
       * because a keyboard user who cannot see where they are is worse off than
       * a touch user seeing a ring they did not ask for.
       */
      sheet.setAttribute('tabindex', '-1');
      sheet.focus({ preventScroll: true });
    }

    // The opening tap must not also be the closing one.
    //
    // stopPropagation is not enough here: the portfolio and the blog both run
    // their own document-level click handlers for their menus, and one of
    // them fires in the capture phase, which happens before this button ever
    // sees the event. The panel opened and shut in the same tap on exactly
    // those two pages and worked fine on the other four, which is the shape
    // of a page-specific listener rather than anything wrong with the panel.
    //
    // So: ignore anything inside the button (the tap usually lands on the
    // SVG, not the button itself), and ignore any outside-click in the same
    // tick as the open.
    // Delegated, not bound to the button.
    //
    // Bound directly, this worked on four pages and silently did nothing on
    // the blog and the portfolio: the button was in the DOM, the tap reached
    // it -- capture-phase logging on the button itself saw the click -- and
    // the handler never ran. That is the signature of a node replaced after
    // the listener was attached, which strips its listeners while leaving an
    // identical-looking element behind. Both those pages rebuild parts of
    // their nav after load.
    //
    // A listener on the document cannot be detached by anything re-rendering
    // the bar, so it does not matter who rebuilds what or in which order.
    // ...and in the CAPTURE phase.
    //
    // Delegation alone was still not enough on the blog index and the
    // portfolio. A document listener in the bubble phase is the LAST thing to
    // see a click, so any stopPropagation on an element in between silences
    // it -- and both those pages carry nav handlers that do exactly that.
    // Capture on the document is the FIRST thing to see a click, before any
    // of them, and nothing can take it away.
    var openedAt = 0;
    document.addEventListener('click', function (e) {
      // A link inside the panel closes it. Section anchors scroll the page
      // underneath, so leaving the panel open would cover what it moved to.
      if (e.target.closest && e.target.closest('.ck-sheet a')) { close(); return; }
      var hit = e.target.closest ? e.target.closest('.ck-btn') : null;
      if (hit) {
        e.preventDefault();
        e.stopPropagation();
        if (sheet.hidden) {
          openedAt = Date.now();
          open();
          if (window.JKPanels) window.JKPanels.opened('cairn');
        } else { close(); }
        return;
      }
      if (sheet.hidden) return;
      // The opening tap must not also be the closing one.
      if (Date.now() - openedAt < 350) return;
      if (sheet.contains(e.target)) return;
      close();
    }, true);
    if (window.JKPanels) {
      window.JKPanels.onOther('cairn', function () {
        if (!sheet.hidden) close();
      });
    }
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !sheet.hidden) { close(); btn.focus(); }
    });
    // A resize past the breakpoint should not leave a panel open over a bar
    // that has gone back to showing all five links.
    window.addEventListener('resize', function () {
      if (window.innerWidth > 1080) close();
    }, { passive: true });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, { once: true });
  } else {
    start();
  }
})();


/* ---------------------------------------------------------------------------
 * The beach sound, carried between pages.
 *
 * Turning it on and following a link stopped it: the choice lived in the audio
 * element's own dataset, which does not survive a page load, so every page
 * started silent with the button showing muted. Theme and palette both persist
 * across the site; sound was the one control that forgot.
 *
 * The catch is that browsers will not start audio on a fresh page without a
 * gesture on THAT page -- Safari refuses outright, Chrome refuses until a site
 * has earned enough engagement. So this does not promise to resume: it tries
 * immediately, and if the browser says no it waits for the reader's next tap
 * and tries once more, which is a gesture and is allowed.
 *
 * What it never does is show the playing glyph while nothing is playing. The
 * button reports what the audio element is actually doing.
 * ------------------------------------------------------------------------ */
(function () {
  'use strict';

  var KEY = 'beachAudio';

  function audio() { return document.getElementById('beach-audio'); }
  function button() { return document.getElementById('audio-toggle'); }

  function paint(playing) {
    /* A class on <html>, not textContent.
     *
     * The glyph is drawn by CSS from --jk-ins and html.jk-audio-on, both set
     * in <head> before the first frame -- see the note beside those rules.
     * Writing textContent here would be invisible (the button's own text is
     * sized to nothing) and would leave the class saying the opposite.
     *
     * The textContent write is kept as well, so that anything still reading
     * the button's text -- the two page-level toggle handlers, and any check
     * that asserts on it -- sees the same answer the reader sees. */
    var d = document.documentElement;
    if (playing) { d.classList.add('jk-audio-on'); }
    else { d.classList.remove('jk-audio-on'); }
    var b = button();
    if (!b) return;
    b.textContent = playing ? '🔊'
      : ((window.jkInstrument && window.jkInstrument.glyph) || '🎻');
  }

  function remember() {
    var a = audio();
    if (!a) return;
    try { localStorage.setItem(KEY, a.paused ? 'off' : 'on'); } catch (e) {}
  }

  function wanted() {
    try { return localStorage.getItem(KEY) === 'on'; } catch (e) { return false; }
  }

  /* Play and pause, for pages that do not bring their own handler.
   *
   * The portfolio and the blog each wrote one -- toggleAudio() and
   * toggleBlogAudio() -- and the Intelligence pages had no button at all, so
   * a reader who turned sound on could not turn it off after clicking through
   * to Live status. Adding the button to those three needs the behaviour too,
   * and a fourth copy of a ten-line function is how the two that exist already
   * came to differ. This binds only where nothing else has: a button carrying
   * its own onclick is left alone.
   */
  function bindGeneric() {
    var b = button();
    if (!b || b.getAttribute('onclick') || b.getAttribute('data-bound')) return;
    b.setAttribute('data-bound', '1');
    b.addEventListener('click', function () {
      var a = audio();
      if (!a) return;
      if (a.paused) {
        // Read by hero-media.js's error handler, which swaps to the fallback
        // track and retries only if the reader actually asked for sound.
        a.dataset.wanted = '1';
        a.play().then(function () { paint(true); }).catch(function () {});
      } else {
        a.dataset.wanted = '0';
        a.pause();
        paint(false);
      }
    });
  }

  function start() {
    bindGeneric();
    // The toggle itself belongs to each page; this only records what it did.
    document.addEventListener('click', function (e) {
      if (!e.target.closest || !e.target.closest('#audio-toggle')) return;
      // After the page's own handler has run and play()/pause() has settled.
      //
      // paint() as well as remember(): the portfolio's toggleAudio() and the
      // blog's toggleBlogAudio() set the button's text themselves and know
      // nothing about the class the glyph is now drawn from. Reading the
      // element and painting from that keeps the two in step without a
      // fourth copy of the toggle logic.
      window.setTimeout(function () {
        remember();
        var a = audio();
        if (a) paint(!a.paused);
      }, 150);
    }, true);

    var a = audio();
    if (!a || !wanted() || !a.paused) return;

    /* Not before the element has a file to play.
     * ---------------------------------------------------------------------
     * Reported as: sound carries from the portfolio to Intelligence, What's
     * New and Live status, and stops the moment you open the blog.
     *
     * The audio element ships with no src -- hero-media.js picks the track
     * and sets it. On three pages that file is loaded at the FOOT, after the
     * <audio> tag, so the src is set while the document is still parsing and
     * is there by the time this runs. On the blog it is loaded early, beside
     * the hero video, so it defers its own work to DOMContentLoaded and sets
     * the src AFTER this. Measured at DOMContentLoaded:
     *
     *     /intelligence/   src=/blog/assets/audio/boho-3.mp3
     *     /blog/           src=(none)
     *
     * So this called play() on an element with nothing loaded. That does not
     * throw and does not warn -- it resolves or rejects quietly -- and then
     * hero-media.js assigns the src, which RESETS the media element and
     * discards the play. Silence, with the button correctly showing not-
     * playing, and no error anywhere.
     *
     * This is the third bug caused by where hero-media.js is loaded. Rather
     * than move it again and trade one page's problem for another's, the
     * resume now waits for the thing it actually depends on: a source. If
     * one is already set it goes immediately, as before; if not it watches
     * the attribute and goes when it arrives.
     */
    if (!(a.getAttribute('src') || a.src)) {
      try {
        var mo = new MutationObserver(function () {
          var el = audio();
          if (!el || !(el.getAttribute('src') || el.src)) return;
          mo.disconnect();
          if (!wanted() || !el.paused) return;
          el.play().then(function () { paint(true); }).catch(function () {});
        });
        mo.observe(a, { attributes: true, attributeFilter: ['src'] });
        // A source can also arrive as a <source> child or via load(), which
        // the attribute filter would not see.
        a.addEventListener('loadstart', function () {
          var el = audio();
          if (!el || !wanted() || !el.paused) return;
          el.play().then(function () { paint(true); }).catch(function () {});
        }, { once: true });
      } catch (e) {}
      return;
    }

    a.play().then(function () { paint(true); }).catch(function () {
      // Blocked until this page has a gesture of its own. Take the next one.
      var once = function () {
        var el = audio();
        if (!el || !wanted() || !el.paused) return;
        el.play().then(function () { paint(true); }).catch(function () {});
      };
      document.addEventListener('click', once, { once: true, capture: true });
      document.addEventListener('touchstart', once, { once: true, capture: true });
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, { once: true });
  } else {
    start();
  }
})();

/* ---------------------------------------------------------------------------
   Back to top, on every page that is long enough to need one.

   It existed on blog POSTS and on the two Intelligence pages, and nowhere
   else: the portfolio is the longest page on the site -- terminal, about,
   writing, skills, contact, tools -- and the blog index runs twenty posts, and
   on both of them the only way back to the navigation was to scroll the whole
   way. The button was never missing by decision; it was in blog.css, so the
   pages that do not load blog.css never had it.

   Injected rather than added to each page's markup for the reason the cairn
   is: five files that each have to remember is how the bars drifted apart in
   the first place. A page that already carries its own #back-top keeps it --
   this only fills the gaps.
   --------------------------------------------------------------------------- */
(function () {
  'use strict';

  function start() {
    if (!document.body) return;
    var btn = document.getElementById('back-top');
    if (!btn) {
      // Nothing to scroll back from. Measured rather than assumed: the
      // Intelligence hub is barely over a screen, and a control that can never
      // appear is still a control the print stylesheet and the tab order have
      // to deal with.
      if (document.documentElement.scrollHeight < window.innerHeight * 1.8) return;
      btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'back-top';
      btn.id = 'back-top';
      btn.setAttribute('aria-label', 'Back to top');
      btn.textContent = '↑';
      document.body.appendChild(btn);
    }
    // blog.js wires the one it finds on post pages. Wiring twice would toggle
    // the same class to the same value, which is harmless, but the flag keeps
    // the listener count honest.
    if (btn.getAttribute('data-wired')) return;
    btn.setAttribute('data-wired', '1');

    // Only touches the DOM when the answer CHANGES.
    //
    // classList.toggle(name, force) writes on every call, and a scroll event
    // fires dozens of times a second on every page on the site. Profiling the
    // blog showed this handler taking 28ms of main thread on one navigation,
    // for a class that changes twice. Reading scrollY is cheap; writing is
    // not.
    var showing = null;
    function check() {
      var y = window.scrollY || document.documentElement.scrollTop || 0;
      var want = y > 400;
      if (want === showing) return;
      showing = want;
      btn.classList.toggle('show', want);
    }
    window.addEventListener('scroll', check, { passive: true });
    btn.addEventListener('click', function () {
      var still = window.matchMedia &&
                  window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      window.scrollTo({ top: 0, behavior: still ? 'auto' : 'smooth' });
    });
    check();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, { once: true });
  } else {
    start();
  }
  // The portfolio builds several sections after load, so the page is short at
  // DOMContentLoaded and long a moment later.
  window.addEventListener('load', function () { window.setTimeout(start, 300); });
})();


/* ---------------------------------------------------------------------------
   Light up "Live status" while one of the clouds is actually broken.

   It adds a CLASS. The first version appended a dot element, which widened the
   link and pushed every other link in the bar sideways a second after load --
   the exact fault this file has spent a day removing everywhere else.

   /intelligence/status.json is 3.7KB and already refreshes itself, so every
   page can afford to ask. It is the same file the status page is built from,
   which matters: the light and the page it points at cannot disagree.

   Three rules, all of them about not lying:

     nothing is shown when nothing is open. A permanent light is decoration,
     and a reader stops seeing it.

     nothing is shown if the file cannot be fetched. A false all-clear is worse
     than no light at all -- and this site's whole claim is that its numbers can
     be checked, so it does not get to guess.

     the count goes in the link's accessible name, not only in a coloured dot.
     "2 open incidents" is the information; the dot is how a sighted reader
     notices it.
   --------------------------------------------------------------------------- */
(function () {
  'use strict';

  var STATUS = '/intelligence/status.json';
  var HREF = '/intelligence/status/';

  // The same rule the status page applies, and it has to stay the same rule.
  // A vendor leaves a resolved incident in its feed with the word in the
  // title rather than an end time, so array length is not a count of what is
  // open -- it counted a "[RESOLVED] Elevated packet loss" and the light said
  // 3 open while the page it links to listed 2. The note above promises "the
  // light and the page it points at cannot disagree"; this is what makes that
  // true rather than merely stated. Mirrors stillOpen() in
  // intelligence/status/pm.js -- change both, or neither.
  function stillOpen(i) {
    if (i && i.end) { return false; }
    var t = ((i && i.title) || '').replace(/^\s+/, '').toUpperCase();
    return t.indexOf('[RESOLVED]') !== 0;
  }

  function count(data) {
    var clouds = data && data.clouds;
    if (!clouds) return 0;
    var n = 0;
    Object.keys(clouds).forEach(function (c) {
      if (!Array.isArray(clouds[c])) return;
      clouds[c].forEach(function (i) { if (stillOpen(i)) n += 1; });
    });
    return n;
  }

  function mark(n) {
    if (!n) return;
    var say = n === 1 ? '1 open incident' : n + ' open incidents';
    var seen = [];
    [].forEach.call(document.querySelectorAll('a[href="' + HREF + '"]'), function (a) {
      // Not the page you are already on: a light telling you to go where you
      // are is noise.
      if (a.getAttribute('aria-current') === 'page') return;
      if (a.classList.contains('is-live')) return;
      // A class, and nothing else. Adding an ELEMENT is what made the link
      // wider and slid the whole bar sideways; a class changes colour and
      // glow, neither of which has a width.
      a.classList.add('is-live');
      // The label carries the fact; the glow carries the attention.
      a.setAttribute('aria-label', (a.textContent || 'Live status').trim() +
                     ' — ' + say);
      a.setAttribute('title', say);
      seen.push(a);
    });
    return seen.length;
  }

  /* The blog sidebar's Cloud status card, refreshed from the same fetch.
   * -------------------------------------------------------------------------
   * Reported as "three incidents still shows in the blog page" when the status
   * page said two. Two faults, not one: the card counted a [RESOLVED] entry as
   * open, and it is written into blog/index.html at BUILD time -- so it froze
   * at whatever was true the last time the blog was synced and could not
   * correct itself however many times the vendor feed moved on.
   *
   * Fixing only the count would have left a card that is right at build time
   * and drifts from that moment, which is the fault that produced the report
   * in the first place. The page already fetches status.json for the nav
   * light, so the card costs no extra request -- it is the same response,
   * applied to the markup sync_blog.py emitted.
   *
   * The build-time render stays as the no-JavaScript fallback. It is honest
   * about being a snapshot, and now it counts the same way this does.
   */
  function refreshCard(data) {
    var card = document.querySelector('.cloud-status-card');
    if (!card) { return; }
    var clouds = (data && data.clouds) || {};
    var sources = (data && data.sources) || {};
    [].forEach.call(card.querySelectorAll('.cs-row'), function (row) {
      var nameEl = row.querySelector('.cs-n');
      var dot = row.querySelector('.cs-dot');
      var val = row.querySelector('.cs-v');
      if (!nameEl || !dot || !val) { return; }
      var key = (nameEl.textContent || '').trim().toLowerCase();
      if (!Object.prototype.hasOwnProperty.call(clouds, key)) { return; }
      var list = Array.isArray(clouds[key]) ? clouds[key] : [];
      var n = 0;
      list.forEach(function (i) { if (stillOpen(i)) n += 1; });
      var cls, txt;
      if (!(sources[key] && sources[key].ok)) {
        cls = 'err'; txt = 'unknown';
      } else if (n) {
        cls = 'bad'; txt = n + ' incident' + (n === 1 ? '' : 's');
      } else {
        cls = 'ok'; txt = 'operational';
      }
      dot.className = 'cs-dot ' + cls;
      val.textContent = txt;
    });
    var foot = card.querySelector('.svc-foot');
    if (foot) {
      // It is no longer a build-time snapshot once this has run, and saying so
      // would be the "presenting a snapshot as live" lie inverted.
      foot.childNodes[0].nodeValue = 'Live now. ';
    }
  }

  function start() {
    fetch(STATUS, { cache: 'no-cache' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) { if (d) { mark(count(d)); refreshCard(d); } })
      .catch(function () { /* silence, deliberately -- see the note above */ });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start, { once: true });
  } else {
    start();
  }
  // The cairn builds its list after this may have run, so mark it again once
  // the panel exists -- a phone reader meets these links only in there.
  window.addEventListener('load', function () { window.setTimeout(start, 400); });
})();

/* The occasion banner, on every surface that loads this file.
 * ---------------------------------------------------------------------------
 * Asked as: "why don't I see festivals note on others except portfolio page?
 * Is that deliberate?" It was not. It was three faults stacked on one feature,
 * and each hid the next.
 *
 *   index.html      shipped its own <script> tag, so it worked -- and being
 *                   the only page that worked is what made the other two
 *                   look like a choice.
 *   blog + posts    blog.js injects the banner, but its single early return
 *                   for site-footer.js started matching once every page began
 *                   shipping its own data-site-footer tag, and returned first.
 *   everything else never loaded blog.js at all: the status page, What's New,
 *                   /intelligence/ and now.html only ever load THIS file.
 *
 * So it goes here. site-footer.js is the one script all 144 pages load -- the
 * same argument that put the service-worker registration in this file. blog.js
 * still injects it too, guarded on the same marker, because the arch pages are
 * never rebuilt and cannot be given a new tag; whichever arrives first wins and
 * the other is a no-op.
 *
 * The banner is position:fixed at the top, so anything with a fixed header has
 * to move down by its height. blog.css already did that. site-footer.css now
 * carries the same two rules for the pages that do not load blog.css -- and
 * because the custom property defaults to 0px, the nav sits exactly where it
 * always has on every day that has no banner, which is nearly all of them.
 */
(function () {
  if (document.querySelector('script[data-occasion-banner]')) return;

  // Carry this file's own cache token onto it, the way blog.js does: both are
  // stamped from one combined hash, so the version that loaded this is the
  // correct version of what it loads.
  var version = '';
  var self = document.currentScript ||
             document.querySelector('script[src*="/blog/assets/site-footer.js"]');
  if (self) {
    var match = /[?&]v=([0-9a-zA-Z]+)/.exec(self.getAttribute('src') || '');
    if (match) version = '?v=' + match[1];
  }

  var ob = document.createElement('script');
  ob.src = '/blog/assets/occasion-banner.js' + version;
  ob.setAttribute('data-occasion-banner', '');
  (document.body || document.documentElement).appendChild(ob);
})();

/* ?diag=1 — a meter for the reader's own device.
 * ---------------------------------------------------------------------------
 * Six rounds of "the blog refreshes" were spent measuring the wrong thing,
 * because headless Chromium on a desktop kept disagreeing with a real phone:
 * it reported the blog painting FASTER than every other page, captured 55-75
 * screencast frames per navigation with no blank frame, and could not
 * reproduce a single failed click. His phone said otherwise every time, and
 * his phone was right -- the white flash was real and was found from the head
 * markup, not from any timing I could take here.
 *
 * So this puts the numbers on HIS screen instead. Add ?diag=1 to any URL, take
 * a screenshot, and the reply contains what my instrument cannot reach: how
 * the page was entered (a pull-to-refresh is a RELOAD, which is a different
 * code path from tapping a link), when it first painted, whether anything was
 * painted before the stylesheets landed, how far the content moved afterwards,
 * and the largest single jump.
 *
 * Deliberately plain and large: it is going to be photographed, not read in a
 * console. Off unless asked for, so it costs nothing for everyone else.
 */
(function () {
  if (!/[?&]diag=1/.test(location.search)) return;

  var t0 = 0;
  var shifts = [];
  var anchorY = [];
  var firstBg = null;

  function sample() {
    var b = document.body;
    if (b && firstBg === null) {
      firstBg = getComputedStyle(b).backgroundColor;
    }
    var a = document.querySelector('#posts-grid, .posts-grid, .sum, #list, .wrap');
    if (a) anchorY.push(Math.round(a.getBoundingClientRect().top + window.scrollY));
  }
  var iv = setInterval(sample, 90);
  setTimeout(function () { clearInterval(iv); render(); }, 4000);

  try {
    new PerformanceObserver(function (l) {
      l.getEntries().forEach(function (e) {
        if (!e.hadRecentInput && e.value > 0.002) shifts.push(e.value);
      });
    }).observe({ type: 'layout-shift', buffered: true });
  } catch (e) { /* not in every browser; the rest still works */ }

  function render() {
    var nav = (performance.getEntriesByType &&
               performance.getEntriesByType('navigation')[0]) || {};
    var paint = {};
    (performance.getEntriesByType ?
      performance.getEntriesByType('paint') : []).forEach(function (e) {
      paint[e.name] = Math.round(e.startTime);
    });
    var moved = anchorY.length ? (Math.max.apply(null, anchorY) -
                                  Math.min.apply(null, anchorY)) : 0;
    var biggest = shifts.length ? Math.max.apply(null, shifts).toFixed(3) : '0';
    var total = shifts.reduce(function (a, b) { return a + b; }, 0).toFixed(3);

    var rows = [
      ['entered by', nav.type || '?'],
      ['served from', nav.transferSize === 0 ? 'cache / offline copy' :
                      ((Math.round((nav.transferSize || 0) / 1024)) + 'KB over the network')],
      ['first paint', (paint['first-paint'] || 0) + 'ms'],
      ['first content', (paint['first-contentful-paint'] || 0) + 'ms'],
      ['background at first sample', firstBg || '(none yet)'],
      ['content moved after paint', moved + 'px'],
      ['biggest single jump', biggest],
      ['total shift', total],
      ['screen', window.innerWidth + ' x ' + window.innerHeight +
                 '  dpr ' + (window.devicePixelRatio || 1)]
    ];

    var el = document.createElement('div');
    el.setAttribute('style',
      'position:fixed;left:8px;right:8px;top:8px;z-index:2147483647;' +
      'background:#0F1413;color:#EDEBE6;border:2px solid #C4A484;' +
      'border-radius:10px;padding:12px 14px;font:600 14px/1.5 ' +
      'ui-monospace,Menlo,Consolas,monospace;box-shadow:0 10px 40px rgba(0,0,0,.6)');
    el.innerHTML =
      '<div style="color:#C4A484;margin-bottom:6px">DIAG &mdash; ' +
      location.pathname + '</div>' +
      rows.map(function (r) {
        return '<div>' + r[0] + ': <span style="color:#9FCBA4">' +
               String(r[1]).replace(/[<>&]/g, '') + '</span></div>';
      }).join('') +
      '<div style="margin-top:8px;color:#9AA09D;font-weight:400">' +
      'screenshot this &middot; remove ?diag=1 to hide</div>';
    document.body.appendChild(el);
  }
})();

/* The page you were served was out of date. Replace it, once, if it is safe.
 * ---------------------------------------------------------------------------
 * The service worker serves the copy it already has and fetches the current
 * one for next time. That is what makes moving between pages instant, and it
 * is also why a fix could be deployed, verified live from another machine, and
 * still be absent on the reader's phone -- they were looking at the page from
 * before it, with no way to know.
 *
 * It cost an evening on the music button alone: broken on two pages, fixed,
 * deployed, confirmed playing on all five from here, and still silent on the
 * phone because the phone was running the previous page.
 *
 * sw.js now compares the fetched HTML with what it served and posts a message
 * when they differ. This acts on it, under conditions that make replacing the
 * page unsurprising:
 *
 *   only for THIS page, not another tab's
 *   only in the first 10 seconds, while it is still arriving rather than
 *     being read
 *   only if the reader has not scrolled, typed, or opened anything
 *   only once per page view, guarded in sessionStorage so a reload cannot
 *     trigger another reload
 *
 * Fail any of those and it does nothing at all. A page that reloads under
 * someone mid-sentence is worse than a stale one, and the next visit will be
 * current anyway -- this only shortens the window, it does not have to close
 * every instance of it.
 */
(function () {
  if (!('serviceWorker' in navigator)) return;

  var touched = false;
  var mark = function () { touched = true; };
  window.addEventListener('scroll', mark, { passive: true, once: true });
  window.addEventListener('keydown', mark, { once: true });
  window.addEventListener('pointerdown', mark, { once: true });

  navigator.serviceWorker.addEventListener('message', function (ev) {
    var d = ev.data || {};
    if (d.type !== 'page-updated') return;
    if (d.url && d.url.split('#')[0] !== location.href.split('#')[0]) return;
    if (touched) return;
    if (performance.now() > 10000) return;

    var key = 'jk-refreshed-' + location.pathname;
    try {
      if (sessionStorage.getItem(key)) return;
      sessionStorage.setItem(key, '1');
    } catch (e) {
      return;            // no sessionStorage means no guard, so do nothing
    }
    location.replace(location.href);
  });
})();

/* Subscribe, in the bar, on every page.  [PROTOTYPE — not yet approved]
 * ---------------------------------------------------------------------------
 * The feeds have existed all along and were reachable from two places: a
 * section at the foot of the blog and one line in the footer. A reader on the
 * portfolio, Intelligence or What's New had no way to find them at all.
 *
 * Built here rather than in five templates for the same reason the cairn is:
 * one definition, one appearance, and no page has to be told.
 *
 * Desktop gets a glyph beside the other controls. A phone gets a row inside
 * the cairn, because the bar is already tight enough there that the controls
 * had to be pinned to stop them moving.
 */
(function () {
  var FEEDS = [
    ['Every post', '/blog/rss.xml', 'the same writing, in your reader'],
    ['Cloud incidents', '/intelligence/status/feed.xml', 'all three clouds'],
    ['AWS only', '/intelligence/status/feed-aws.xml', ''],
    ['Azure only', '/intelligence/status/feed-azure.xml', ''],
    ['Google Cloud only', '/intelligence/status/feed-gcp.xml', '']
  ];

  function panel() {
    var el = document.createElement('div');
    el.className = 'sub-panel';
    el.id = 'sub-panel';
    el.setAttribute('data-no-swipe', '');
    el.setAttribute('role', 'region');
    el.setAttribute('aria-label', 'Subscribe');
    el.hidden = true;
    el.innerHTML =
    // Email FIRST, then the feeds.
    //
    // The blog already had a Buttondown signup at the foot of every post, and
    // the first version of this panel offered feeds only -- so moving
    // subscribing into the bar and deleting that block would have quietly
    // dropped the email list, which is the one most people actually use. The
    // two are different things, and the panel has to carry both before the
    // old block can go anywhere.
    //
    // Same action and the same field name as the form on the posts, so this
    // is that list rather than a second one.
      // Two named routes, not one flat list.
      //
      // This was an email field with five links under it and nothing saying
      // why both were there. Asked directly: "what's the point of having
      // every post... if you have subscribe?" They are the same writing by
      // two deliveries -- one wants an address, the other wants nothing at
      // all -- and a reader who has to work that out will not bother.
      //
      // The three per-cloud feeds have no email equivalent, so the second
      // group is not just an alternative to the first.
      '<div class="sub-head">Subscribe<button type="button" class="sub-close" aria-label="Close subscription panel">×</button></div>' +
      '<div class="sub-group">By email</div>' +
      '<form class="subnav-form" method="post" target="_blank" ' +
        'action="https://buttondown.com/api/emails/embed-subscribe/katta698">' +
        // aria-label rather than a visually-hidden <label>: .sr-only is
        // defined in the page stylesheets, not this one, so on the pages that
        // do not load blog.css the label simply rendered.
        '<input class="subnav-input" id="subnav-email" type="email" name="email" ' +
          'aria-label="Email address" placeholder="you@example.com" ' +
          'required autocomplete="email"/>' +
        '<button class="subnav-go" type="submit">Get posts by email</button>' +
      '</form>' +
      '<p class="sub-lede">One email when a post goes up. Unsubscribe in one ' +
      'click.</p>' +
      '<div class="sub-group">By feed reader' +
        '<span class="sub-group-note">no email needed</span></div>' +
      '<p class="sub-lede">Copy a link into Feedly, Inoreader, Slack or ' +
      'anything else that reads feeds. Nothing is shared with me.</p>' +
      '<ul class="sub-list">' +
      FEEDS.map(function (f) {
        return '<li><a href="/feed-reader.html?feed=' + f[1] + '" target="_blank" rel="noopener">' +
               '<span class="sub-name">' + f[0] +
               '</span>' + (f[2] ? '<span class="sub-note">' + f[2] + '</span>' : '') +
               '</a><button class="sub-copy" data-url="' + f[1] +
               '" aria-label="Copy the link to ' + f[0] + '">copy</button></li>';
      }).join('') + '</ul>';
    return el;
  }

  function wire(root) {
    root.addEventListener('click', function (ev) {
      var b = ev.target.closest && ev.target.closest('.sub-copy');
      if (!b) return;
      ev.preventDefault();
      var url = location.origin + b.getAttribute('data-url');
      var done = function () { b.textContent = 'copied';
        setTimeout(function () { b.textContent = 'copy'; }, 1400); };
      if (navigator.clipboard) navigator.clipboard.writeText(url).then(done, done);
      else done();
    });
  }

  function start() {
    var nav = document.querySelector('nav, .resume-back-nav');
    // Skip only if the PANEL is already built, not if the button exists.
    //
    // This used to return whenever a .subnav-btn was found, which was right
    // while the button was created here. Then the button moved into each
    // page's markup -- to stop it arriving after first paint -- and the guard
    // began firing on every page, so the panel was never created and no click
    // handler was ever attached. The button was there and did nothing at all.
    //
    // Reported as "the subscribe button doesn't work, it still exists", which
    // is exactly the shape of a guard that outlived its reason.
    if (!nav || document.getElementById('sub-panel')) return;

    // Use the one the page shipped; build one only if a page has not got it
    // yet, which is every post page and anything built before this.
    var btn = nav.querySelector('#subnav-btn, .subnav-btn');
    var existing = !!btn;
    if (!btn) {
      btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'subnav-btn';
      btn.id = 'subnav-btn';
    }
    btn.setAttribute('aria-label', 'Subscribe');
    btn.title = 'Subscribe';
    btn.setAttribute('aria-expanded', 'false');
    btn.setAttribute('aria-controls', 'sub-panel');
    btn.innerHTML =
      '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
      '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="m3 6 9 7 9-7M3 18l6-7m12 7-6-7"/>' +
      '<circle cx="12" cy="12.5" r="2.1" stroke="none" fill="currentColor"/></svg>';

    // Anchored on the AUDIO control, not the theme one.
    //
    // Anchoring on theme put this before audio on the portfolio and the blog,
    // where the controls are siblings, but AFTER it on the Intelligence pages,
    // where each one is wrapped in its own <li class="nav-ctl"> -- 1213 on two
    // pages and 1301 on three. The audio toggle is the first of the run on
    // every page, so going in front of it lands in the same place everywhere
    // whatever the wrapper is.
    var anchor = nav.querySelector('#audio-toggle, .audio-toggle, .resume-back-nav .pal-nav') ||
                 nav.querySelector('.theme-toggle, #nav-theme-btn');
    // Place it ONLY if this script made it.
    //
    // This read `if (!existing && anchor) { place } else { nav.appendChild }`,
    // so the moment a page started shipping its own button the condition went
    // false and the else moved that button to the end of <nav>. On the two
    // pages whose controls are direct children of the bar nothing looked wrong
    // -- CSS order put it back in front. On the three that keep their controls
    // inside the links list it left the list entirely, so it rendered after
    // everything in it:
    //
    //     blog          subscribe 1213  audio 1257  palette 1301
    //     Live status   audio 1213  palette 1257  ...  subscribe 1345
    //
    // Which is the icons being in a different order on the two kinds of page
    // -- reported as portfolio and blog being one thing and the other three
    // being another. The fallback was for "no anchor to place it against" and
    // quietly became "the page already did this".
    if (!existing) {
      if (anchor && anchor.parentElement) {
        var host = anchor.parentElement.classList.contains('nav-ctl')
                   ? anchor.parentElement : anchor;
        var carrier = btn;
        if (host !== anchor) {
          carrier = document.createElement('li');
          carrier.className = 'nav-ctl';
          carrier.appendChild(btn);
        }
        host.parentElement.insertBefore(carrier, host);
      } else {
        nav.appendChild(btn);
      }
    }

    var p = panel();
    document.body.appendChild(p);
    wire(p);

    let trigger = btn;
    function closeSubscribe(restoreFocus = false) {
      if (p.hidden) return;
      p.hidden = true;
      btn.setAttribute('aria-expanded', 'false');
      if (restoreFocus) trigger.focus({preventScroll:true});
    }
    function toggleSubscribe(source) {
      if (!p.hidden) return closeSubscribe();
      trigger = source;
      p.hidden = false;
      p.scrollTop = 0;
      btn.setAttribute('aria-expanded', 'true');
      if (window.JKPanels) window.JKPanels.opened('subscribe');
    }
    const handle = p.querySelector('.sub-head');
    handle.querySelector('button').onclick = () => closeSubscribe(true);
    let origin;
    handle.addEventListener('pointerdown', e => {
      if (e.target !== handle || !e.isPrimary || e.pointerType === 'mouse') return;
      origin = e;
      handle.setPointerCapture(e.pointerId);
    });
    handle.addEventListener('pointercancel', () => { origin = null; });
    handle.addEventListener('pointerup', e => {
      if (!origin || origin.pointerId !== e.pointerId) return;
      const dy = e.clientY - origin.clientY;
      if (dy > 48 && dy > Math.abs(e.clientX - origin.clientX) * 1.5) closeSubscribe(true);
      origin = null;
    });
    btn.addEventListener('click', function (ev) {
      toggleSubscribe(btn);
      if (!p.hidden && ev.detail === 0) p.querySelector('.subnav-input').focus();
    });
    if (window.JKPanels) window.JKPanels.onOther('subscribe', () => closeSubscribe());
    document.addEventListener('click', function (ev) {
      if (p.hidden) return;
      if (p.contains(ev.target) || btn.contains(ev.target)) return;
      // A click on the bar itself does not close it.
      //
      // Reported: open subscribe, switch between dark and light, and the
      // panel disappears -- so the theme has to be set first and subscribe
      // opened again. The theme control sits inches away in the same bar, and
      // as far as this handler was concerned pressing it was a click
      // somewhere else on the page.
      //
      // Anything in the bar is part of the same piece of furniture as the
      // panel: theme, palette, the instrument. Pressing one should not throw
      // away what the other has open. A nav LINK closes it by navigating,
      // which needs no help from here.
      if (nav.contains(ev.target)) return;
      closeSubscribe();
    });
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' && !p.hidden) {
        closeSubscribe(true);
      }
    });

    if (nav.matches('.resume-back-nav') || location.pathname.startsWith('/connect/')) return;
    const blogCard = document.querySelector('.subscribe-card #sub-form');
    const letter = document.createElement('button');
    letter.type = 'button';
    letter.className = 'jay-letter';
    letter.setAttribute('aria-controls', p.id);
    if (blogCard) {
      // Preserve the inline email form. Give phone readers the full feed list too.
      letter.classList.add('jay-feeds');
      letter.textContent = 'Explore all feeds →';
      blogCard.closest('.subscribe-card').querySelector('.svc-foot').append(letter);
    } else {
      letter.innerHTML = '<svg aria-hidden="true" viewBox="0 0 52 38" width="44" height="34" fill="none" stroke="currentColor" stroke-linejoin="round">' +
        '<path d="M3 6L48 4L50 32L4 34Z" fill="#c5956138"/><path d="M4 7L26 22L48 5M5 33L20 18M49 31L32 18"/>' +
        '<path fill="#a8472e" stroke="none" d="M22 19Q22 14 27 15Q32 15 31 20Q31 25 26 24Q21 24 22 19"/></svg>' +
        '<span><strong>A letter from Jay</strong><small>Cloud, experiments and lessons learned.</small>' +
        '<span class="jay-action">Subscribe to my writing →</span></span>';
      const writing = document.querySelector('#writing #posts-grid');
      const footer = document.querySelector('.site-footer, footer');
      if (writing) writing.after(letter);
      else if (footer) footer.before(letter);
      else document.body.append(letter);
    }
    const syncLetter = () => letter.setAttribute('aria-expanded', String(!p.hidden));
    syncLetter();
    new MutationObserver(syncLetter).observe(p, {attributes:true, attributeFilter:['hidden']});
    letter.addEventListener('click', function (ev) {
      ev.stopPropagation();
      toggleSubscribe(letter);
      if (!p.hidden) {
        p.querySelector(blogCard ? '.sub-list a' : '.subnav-input').focus();
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { setTimeout(start, 60); });
  } else {
    setTimeout(start, 60);
  }
})();

/* ---------------------------------------------------------------------------
   Pull to refresh, and ONLY when there is no browser to do it for you.

   Reported after adding the site to an iPhone home screen: inside Safari you
   can pull the page down to reload it, but the installed app has no way to
   refresh at all. That is correct and it is the manifest's doing --
   "display": "standalone" removes the address bar, the reload button and the
   pull gesture along with them.

   The service worker does notice a changed page and reload it, but it is
   deliberately hobbled so it can never yank the page out from under a reader:

       if (touched) return;                      // you scrolled
       if (performance.now() > 10000) return;    // more than 10s in

   Open the app, scroll once, and nothing will ever refresh it again. So the
   gesture the standalone window took away is given back here, and nowhere
   else: in a browser tab this does not attach at all, because the browser's
   own pull gesture is better than any imitation of it and two of them
   fighting is worse than either.

   Deliberately NOT a reload on returning to the app. It sounds tidier and it
   throws away your scroll position in the middle of reading, which is a worse
   annoyance than a stale page.
   ------------------------------------------------------------------------ */
(function () {
  'use strict';

  /* iOS home-screen only, and deliberately not Android.
   *
   * The first version also matched (display-mode: standalone), which is true
   * for an installed app on Android and on desktop. That is the wrong test
   * for the problem being solved. Chrome KEEPS its own pull-to-refresh in an
   * installed PWA; only iOS takes the gesture away and gives nothing back.
   *
   * So on Android this would have been a second pull gesture layered over a
   * working one, with preventDefault deciding which of them won -- the same
   * mistake as attaching it in a browser tab, just harder to notice because
   * the symptom is a gesture that feels slightly wrong rather than one that
   * is missing.
   *
   * navigator.standalone is non-standard and iOS-only, which is exactly why
   * it is the right test here. */
  var installed = false;
  try { installed = (window.navigator.standalone === true); }
  catch (e) { installed = false; }
  if (!installed) return;
  if (!('ontouchstart' in window)) return;

  /* Two distances, and keeping them apart matters.
   *
   * RAW is how far the thumb actually travelled. RESISTED is how far the
   * indicator moves, damped so the pull feels like it is pulling against
   * something rather than dragging a sheet of paper.
   *
   * The first version armed on the RESISTED value, which reads fine and is
   * wrong: with dy = raw^0.82, arming at 72 needs 72^(1/0.82) = 184px of
   * travel. On a phone that is most of the screen, and the check duly
   * reported "pulled past the threshold and the indicator never armed" at a
   * 110px pull -- the code was working exactly as written and the number
   * meant something other than what it looked like.
   *
   * So: arm on the thumb, animate on the damping. */
  var THRESHOLD = 90;   // raw finger travel before this arms
  /* Keep pulling and it escalates.
   *
   * The ordinary pull is already stronger than a browser reload: navigations
   * are network-first and every asset URL carries a content hash, so a
   * changed file is a changed URL and there is nothing stale to serve. It is
   * enough in every case anyone can construct.
   *
   * Except one: a service worker that has itself gone wrong. Nothing inside
   * the app can reach that -- there is no dev menu, no Cmd+Shift+R -- and the
   * answer today is deleting the app or clearing all of Safari's website
   * data. So the same gesture, carried well past the point where it would
   * have let go, clears every cache and unregisters the worker first.
   *
   * 210 rather than something closer: this must be unreachable by accident,
   * and the only cost of it being far is that the one time you want it you
   * pull for longer. site-footer.js re-registers the worker on the next load,
   * so it comes straight back. */
  var HARD = 210;       // raw travel for a full clear
  var MAX = 132;        // the indicator stops travelling here
  var startY = null, raw = 0, dy = 0, pulling = false, firing = false;

  var el = document.createElement('div');
  el.className = 'jk-ptr';
  el.setAttribute('aria-hidden', 'true');
  el.innerHTML = '<span class="jk-ptr-mark"></span>';

  function attach() {
    if (!el.parentNode && document.body) document.body.appendChild(el);
  }
  if (document.body) attach();
  else document.addEventListener('DOMContentLoaded', attach, { once: true });

  function paint() {
    var t = Math.min(dy, MAX);
    el.style.transform = 'translate3d(-50%,' + t + 'px,0)';
    el.style.opacity = String(Math.min(1, raw / THRESHOLD));
    if (raw >= THRESHOLD) { el.classList.add('is-ready'); }
    else { el.classList.remove('is-ready'); }
    // A second state, so you can see which of the two you are about to get
    // before you let go rather than after.
    if (raw >= HARD) { el.classList.add('is-hard'); }
    else { el.classList.remove('is-hard'); }
  }

  function reset() {
    startY = null; raw = 0; dy = 0; pulling = false;
    el.classList.remove('is-ready');
    el.classList.remove('is-hard');
    el.style.transition = 'transform .18s ease, opacity .18s ease';
    el.style.transform = 'translate3d(-50%,0,0)';
    el.style.opacity = '0';
    window.setTimeout(function () { el.style.transition = ''; }, 200);
  }

  document.addEventListener('touchstart', function (e) {
    if (firing || e.touches.length !== 1) return;
    // Only from the very top. Anywhere else this is an ordinary scroll and
    // must be left completely alone.
    if ((window.scrollY || window.pageYOffset || 0) > 0) return;
    startY = e.touches[0].clientY;
    raw = 0; dy = 0;
  }, { passive: true });

  document.addEventListener('touchmove', function (e) {
    if (firing || startY === null || e.touches.length !== 1) return;
    var d = e.touches[0].clientY - startY;
    if (d <= 0) {                       // moving up: an ordinary scroll
      if (pulling) reset();
      return;
    }
    if ((window.scrollY || window.pageYOffset || 0) > 0) { reset(); return; }
    pulling = true;
    raw = d;
    dy = Math.pow(d, 0.82);        // damped, for the indicator only
    // preventDefault ONLY once we are certain this is a pull, and only while
    // it continues. Calling it any earlier would break ordinary scrolling,
    // which is the one thing this must not do.
    if (e.cancelable) e.preventDefault();
    paint();
  }, { passive: false });

  /* Clear everything this app is holding, then carry on regardless.
   *
   * Every step is optional and none of them may block the reload: a refresh
   * that hangs because a cache would not open is worse than the stale page
   * it was called to fix. So failures fall through, and a timer guarantees
   * the navigation happens whatever the promises do.
   */
  function wipe(done) {
    /* Not while offline.
     *
     * The caches ARE the app when there is no network. Clearing them and
     * then asking for a page that cannot be fetched turns a stale page into
     * no page at all, and the reader who reached for the strongest refresh
     * would be the one who ends up with nothing. Offline, this degrades to
     * the ordinary reload, which is the honest thing it can still do.
     */
    try {
      if (navigator.onLine === false) { done(); return; }
    } catch (e) {}
    var fired = false;
    var go = function () { if (!fired) { fired = true; done(); } };
    var jobs = [];
    try {
      if (window.caches && caches.keys) {
        jobs.push(caches.keys().then(function (keys) {
          return Promise.all(keys.map(function (k) { return caches.delete(k); }));
        }));
      }
    } catch (e) {}
    try {
      var sw = navigator.serviceWorker;
      if (sw && sw.getRegistrations) {
        jobs.push(sw.getRegistrations().then(function (regs) {
          return Promise.all(regs.map(function (r) { return r.unregister(); }));
        }));
      }
    } catch (e) {}
    if (!jobs.length) { go(); return; }
    Promise.all(jobs).then(go, go);
    window.setTimeout(go, 1500);
  }

  function reload() {
    // A token, so the worker cannot answer this from its cache. That is the
    // whole point of pulling: the reader is asking for what is on the server
    // now, not for what was on it earlier.
    var u = location.href.split('#')[0].replace(/[?&]r=\d+/, '');
    u += (u.indexOf('?') === -1 ? '?' : '&') + 'r=' + Date.now();
    location.replace(u);
  }

  function release() {
    if (firing || startY === null) return;
    if (pulling && raw >= HARD) {
      firing = true;
      el.classList.add('is-firing');
      wipe(function () { window.setTimeout(reload, 60); });
      return;
    }
    if (pulling && raw >= THRESHOLD) {
      firing = true;
      el.classList.add('is-firing');
      window.setTimeout(reload, 180);
      return;
    }
    reset();
  }
  document.addEventListener('touchend', release, { passive: true });
  document.addEventListener('touchcancel', reset, { passive: true });
})();

/* Keep <html>'s background matching the page's, whatever changes the theme.
 *
 * Reported as: "resume page looks different -- when you shift between dark and
 * light mode somehow things are off", with a screenshot showing a cream strip
 * across the top of a dark page.
 *
 * That strip is <html>. Every page sets its background in an inline <head>
 * script, from localStorage, so the first frame is already the right colour
 * instead of flashing white -- and nothing has ever updated it again. The
 * theme toggles all change `body.light` and stop there. Measured after one
 * toggle, on the portfolio, the resume, and the blog alike:
 *
 *     html  rgb(31, 29, 27)      <- still dark, set at load
 *     body  rgb(250, 242, 242)   <- light, as asked
 *
 * A reload fixed it, which is exactly why it survived: it is invisible the
 * moment you go looking properly, and only a reader who toggles and then
 * scrolls past the end of the page ever sees it. On a phone that is the
 * overscroll area at the top, which is where it was reported from.
 *
 * Even in agreement the two were never the same colour -- the head script
 * uses #F7F4EF/#1F1D1B while the pages paint #FAF2F2/#211C1C -- so there was
 * a faint band at the top of every page, in both themes, always.
 *
 * Copying the body's COMPUTED background rather than re-deciding the colour
 * here: there are four separate toggleTheme() implementations on this site
 * and a fifth would not know to update a hard-coded pair. Whatever the page
 * paints, html gets. A transparent body is left alone -- overwriting it with
 * rgba(0,0,0,0) would produce the white flash all of this exists to avoid.
 */
(function () {
  var root = document.documentElement;
  function sync() {
    var bg = window.getComputedStyle(document.body).backgroundColor;
    if (!bg || bg === 'transparent' || bg.indexOf('rgba(0, 0, 0, 0)') === 0) {
      return;
    }
    if (root.style.backgroundColor !== bg) root.style.backgroundColor = bg;
  }
  /* Read it again once the colour has finished moving.
   *
   * The portfolio animates background-color, so getComputedStyle() at the
   * instant the class changes returns the colour it is transitioning FROM.
   * Syncing on that reading made html lag exactly one toggle behind body --
   * which looks identical to not having this code at all, and measured that
   * way: t1 html dark / body light, t2 html light / body dark.
   *
   * transitionend catches it properly; the timeout covers a page with no
   * transition to end, and a transition interrupted by a second toggle. Both
   * are idempotent -- sync() writes only when the value differs -- so running
   * three times costs nothing and misses nothing.
   */
  function syncSoon() {
    sync();
    window.requestAnimationFrame(sync);
    window.setTimeout(sync, 450);
  }
  function start() {
    sync();
    // The class is what every toggle on this site changes, so watching it
    // covers all of them without any of them knowing this exists.
    new MutationObserver(syncSoon).observe(document.body,
      { attributes: true, attributeFilter: ['class'] });
    document.body.addEventListener('transitionend', function (e) {
      if (e.propertyName === 'background-color' && e.target === document.body) {
        sync();
      }
    });
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();

/* ── Share a post ──────────────────────────────────────────────────────
 *
 * On a phone this is one tap into the OS share sheet -- WhatsApp, LinkedIn,
 * X, mail, whatever is installed -- which is the whole point: copying the
 * URL out of the address bar and pasting it somewhere was the alternative.
 *
 * On a desktop browser, navigator.share mostly does not exist, so the same
 * button opens a small row of the destinations worth having plus a copy
 * link. One control, two behaviours, nothing to choose between.
 *
 * ONLY ON POSTS. Asked of the page rather than the URL -- og:type=article,
 * which every post builder emits and no listing page does -- so a post at
 * any path is covered and the index never grows a share button for a list.
 */
(function () {
  'use strict';

  function isArticle() {
    return !!document.querySelector('meta[property="og:type"][content="article"]');
  }

  function meta(name) {
    var el = document.querySelector('meta[property="' + name + '"]')
          || document.querySelector('meta[name="' + name + '"]');
    return el ? (el.getAttribute('content') || '') : '';
  }

  function details() {
    var url = meta('og:url')
           || (document.querySelector('link[rel=canonical]') || {}).href
           || location.href;
    var h1 = document.querySelector('header.post-header h1');
    /* The <title> carries " | Jayanth Katta Blog"; og:title does not. Prefer
       the clean one so a shared card is not suffixed with the site name. */
    var title = meta('og:title') || (h1 ? h1.textContent : '') || document.title;
    return { url: url, title: title.trim() };
  }

  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text) n.textContent = text;
    return n;
  }

  function fallbackCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }

  function copyLink(url, btn) {
    function done(ok) {
      var was = btn.textContent;
      btn.textContent = ok ? 'Link copied' : 'Could not copy';
      setTimeout(function () { btn.textContent = was; }, 2200);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(
        function () { done(true); },
        function () { done(fallbackCopy(url)); });
    } else {
      done(fallbackCopy(url));
    }
  }

  function targets(d) {
    var u = encodeURIComponent(d.url), t = encodeURIComponent(d.title);
    return [
      ['LinkedIn', 'https://www.linkedin.com/sharing/share-offsite/?url=' + u],
      ['X',        'https://twitter.com/intent/tweet?url=' + u + '&text=' + t],
      ['Email',    'mailto:?subject=' + t + '&body=' + t + '%0A%0A' + u]
    ];
  }

  function buildRow(d) {
    var row = el('div', 'jk-share');

    /* The "SHARE" caption only appears when it is captioning something. On a
       phone the native path is a single button that already says the word,
       and a label beside it reads as two share controls -- which is exactly
       how it was reported. */

    /* The native sheet, where it exists. Checked at click time rather than
       at build time: a browser can expose navigator.share and still reject
       the call, and the fallback row has to still be reachable when it does. */
    if (navigator.share) {
      var one = el('button', 'jk-share-btn jk-share-native', 'Share…');
      one.type = 'button';
      one.addEventListener('click', function () {
        navigator.share({ title: d.title, url: d.url })['catch'](function (err) {
          /* AbortError is the reader closing the sheet, which is not a
             failure and must not be answered with a second UI. */
          if (err && err.name === 'AbortError') return;
          row.replaceChild(buildLinks(d), one);
          row.insertBefore(el('span', 'jk-share-lab', 'Share'), row.firstChild);
        });
      });
      row.appendChild(one);
    } else {
      row.appendChild(el('span', 'jk-share-lab', 'Share'));
      row.appendChild(buildLinks(d));
    }
    return row;
  }

  function buildLinks(d) {
    var wrap = el('span', 'jk-share-links');
    targets(d).forEach(function (t) {
      var a = el('a', 'jk-share-btn', t[0]);
      a.href = t[1];
      if (t[0] !== 'Email') {
        a.target = '_blank';
        a.rel = 'noopener noreferrer';
      }
      wrap.appendChild(a);
    });
    var copy = el('button', 'jk-share-btn', 'Copy link');
    copy.type = 'button';
    copy.addEventListener('click', function () { copyLink(d.url, copy); });
    wrap.appendChild(copy);
    return wrap;
  }

  function styles() {
    if (document.getElementById('jk-share-css')) return;
    var css = document.createElement('style');
    css.id = 'jk-share-css';
    css.textContent =
      '.jk-share{display:flex;flex-wrap:wrap;align-items:center;gap:8px;' +
        'margin:14px 0 0;padding-top:12px;border-top:1px solid var(--border,#DCD8CB)}' +
      '.jk-share-lab{font-size:11px;letter-spacing:.14em;text-transform:uppercase;' +
        'color:var(--text-muted,#6B7770)}' +
      '.jk-share-links{display:flex;flex-wrap:wrap;gap:8px}' +
      '.jk-share-btn{font:inherit;font-size:13px;line-height:1;' +
        'padding:9px 13px;min-height:38px;display:inline-flex;align-items:center;' +
        'border:1px solid var(--border,#DCD8CB);border-radius:999px;' +
        'background:transparent;color:var(--text-muted,#6B7770);' +
        'cursor:pointer;text-decoration:none;white-space:nowrap}' +
      '.jk-share-btn:hover{border-color:var(--orange,#C4A484);' +
        'color:var(--orange,#C4A484)}' +
      '.jk-share-native{border-color:var(--orange,#C4A484);' +
        'color:var(--orange,#C4A484);font-weight:600}';
    document.head.appendChild(css);
  }

  function start() {
    if (!isArticle()) return;
    var header = document.querySelector('header.post-header');
    if (!header || header.querySelector('.jk-share')) return;
    var d = details();
    if (!d.url) return;
    styles();
    const more = document.createElement('details');
    more.className = 'article-more';
    more.innerHTML = '<summary>More<span class="sr-only"> article actions</span></summary>';
    const actions = header.querySelector('.pa-line');
    if (actions) more.append(actions);
    more.append(buildRow(d));
    header.append(more);
    more.addEventListener('keydown', e => {
      if (e.key !== 'Escape' || more.querySelector('.pa-menu.open')) return;
      more.open = false;
      more.querySelector('summary').focus();
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();

// Some mobile keyboards shrink only the visual viewport. Keep fixed panels
// inside it without changing the page scale or overriding pinch zoom.
(() => {
  const view = window.visualViewport;
  if (!view) return;
  function fit() {
    const typing = document.activeElement?.matches('input,textarea') && view.scale === 1;
    const raised = typing && (innerWidth <= 820 || matchMedia("(any-pointer: coarse)").matches) && innerHeight - view.height > 100;
    document.body.classList.toggle('keyboard-open', !!raised);
    if (raised) {
      document.body.style.setProperty('--keyboard-inset', Math.max(0, innerHeight - view.height - view.offsetTop) + 'px');
      document.body.style.setProperty('--keyboard-height', view.height + 'px');
    }
  }
  view.addEventListener('resize', fit);
  view.addEventListener('scroll', fit);
  document.addEventListener('focusin', fit);
  document.addEventListener('focusout', fit);
})();

// Move the assistant only when it covers an actionable control. Measure from
// its original resting position so scrolling back cannot cause oscillation.
(() => {
  function start() {
    const launcher = document.querySelector('.ask-launcher');
    if (!launcher || !('IntersectionObserver' in window)) return;
    const visible = new Set();
    let shift = 0, frame;
    function layout() {
      frame = 0;
      const box = launcher.getBoundingClientRect();
      if (!box.width) return;
      const base = box.top + shift;
      let y = base;
      const obstacles = [];
      for (const el of visible) {
        if (!el.isConnected) { visible.delete(el); continue; }
        const r = el.getBoundingClientRect();
        if (r.height && r.height <= 150 && r.right > box.left - 5 && r.left < box.right + 5)
          obstacles.push(r);
      }
      obstacles.sort((a,b) => b.bottom - a.bottom);
      for (const r of obstacles) {
        if (r.bottom > y-5 && r.top < y+box.height+5) y = r.top-box.height-6;
      }
      const next = y > 80 ? Math.round(base-y) : 0;
      if (next !== shift) {
        shift = next;
        launcher.style.translate = shift ? '0 -' + shift + 'px' : '';
      }
    }
    function schedule() { if (!frame) frame = requestAnimationFrame(layout); }
    const watch = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (entry.isIntersecting) visible.add(entry.target);
        else visible.delete(entry.target);
      }
      schedule();
    });
    const selector = 'button,summary,input,textarea,select,[role="button"],.jk-share a,.pa-line a,.post-body a,.post-info a,.post-nav a,.jay-letter';
    function register(node) {
      if (node.matches(selector) && !launcher.contains(node)) watch.observe(node);
      node.querySelectorAll(selector).forEach(el => { if (!launcher.contains(el)) watch.observe(el); });
    }
    register(document.body);
    new MutationObserver(records => {
      for (const record of records) {
        for (const el of record.addedNodes) if (el.nodeType === 1) register(el);
        for (const el of record.removedNodes) if (el.nodeType === 1 && !el.isConnected) {
          watch.unobserve(el);
          el.querySelectorAll(selector).forEach(child => watch.unobserve(child));
        }
      }
      schedule();
    }).observe(document.body, {childList:true,subtree:true});
    addEventListener('scroll',schedule,{passive:true});
    addEventListener('resize',schedule);
    document.addEventListener('toggle',schedule,true);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded',start,{once:true});
  else start();
})();

// Keep keyboard focus above fixed section shortcuts, including the two-row
// Data layout. Leave touch scrolling and focus inside the bars alone.
document.addEventListener('focusin', ({target}) => {
  const docks = '.section-strip,#stone-links,.river-dock,#section-jumps';
  if (!target.closest('main,article,section') || target.closest(docks)) return;
  requestAnimationFrame(() => {
    if (document.activeElement !== target || !target.matches(':focus-visible')) return;
    const r = target.getBoundingClientRect();
    let edge = innerHeight;
    for (const dock of document.querySelectorAll(docks)) {
      const box = dock.getBoundingClientRect();
      if (box.height && box.top > innerHeight/2 && getComputedStyle(dock).visibility === 'visible')
        edge = Math.min(edge,box.top);
    }
    if (edge < innerHeight && r.bottom > edge-8 && r.top < innerHeight && r.height < edge-90)
      window.scrollBy({top:r.bottom-edge+8,behavior:'instant'});
  });
});
