// Shared by the main navigation and standalone Connect card.
  (function () {
    'use strict';
    if (window.__sectionSwipeReady) return;
    window.__sectionSwipeReady = true;
    var links = document.currentScript.dataset;
    var start = null;
    var passive = { passive: true, capture: true };
    var mobile = matchMedia('(max-width: 900px), (any-pointer: coarse)');
    // Warm only adjacent documents and the shared Connect illustration.
    function warmNeighbors() {
      var network = navigator.connection;
      if (!mobile.matches || document.hidden || (network &&
          (network.saveData || /[23]g/.test(network.effectiveType)))) return;
      [links.next, links.previous].forEach(function (path) {
        if (!path) return;
        var hint = document.createElement('link');
        hint.rel = 'prefetch';
        hint.href = path;
        document.head.appendChild(hint);
        if (path === '/connect/') {
          var art = new Image();
          art.fetchPriority = 'low';
          art.src = '/connect/pine-study.webp';
        }
      });
    }
    function scheduleWarmup() {
      if (window.requestIdleCallback) window.requestIdleCallback(warmNeighbors, {timeout: 2000});
      else setTimeout(warmNeighbors, 250);
    }
    if (document.readyState === 'complete') scheduleWarmup();
    else window.addEventListener('load', scheduleWarmup, {once: true});

    function blocked() {
      return !mobile.matches ||
        document.documentElement.classList.contains('ck-open') ||
        Array.prototype.some.call(document.querySelectorAll('dialog[open], [aria-modal="true"]'), function (box) {
          return box.getClientRects().length && !box.closest('[aria-hidden="true"]') &&
            getComputedStyle(box).visibility !== 'hidden' && getComputedStyle(box).opacity !== '0';
        }) ||
        (window.visualViewport && visualViewport.scale > 1.01) ||
        (window.getSelection() && !window.getSelection().isCollapsed);
    }
    document.addEventListener('touchstart', function (e) {
      start = null;
      if (e.touches.length !== 1 || e.defaultPrevented || blocked()) return;
      var t = e.touches[0];
      if (t.clientX < 20 || t.clientX > innerWidth - 20) return;
      var el = e.target;
      if (el.closest('input,textarea,select,video[controls],audio,iframe,canvas,[contenteditable],[role="slider"],[role="dialog"],[data-no-swipe]')) return;
      for (; el && el !== document.body; el = el.parentElement) {
        if (el.scrollWidth > el.clientWidth + 2 &&
            /auto|scroll/.test(getComputedStyle(el).overflowX)) return;
      }
      start = { x: t.clientX, y: t.clientY, time: e.timeStamp, scroll: scrollY };
    }, passive);
    document.addEventListener('touchcancel', function () { start = null; }, passive);
    document.addEventListener('touchmove', function (e) {
      if (!start) return;
      var t = e.touches[0];
      if (e.touches.length !== 1 || (Math.abs(t.clientY - start.y) > 24 &&
          Math.abs(t.clientY - start.y) * 1.1 > Math.abs(t.clientX - start.x))) start = null;
    }, passive);
    document.addEventListener('touchend', function (e) {
      var from = start;
      start = null;
      if (!from || e.touches.length || e.defaultPrevented || blocked() ||
          e.timeStamp - from.time > 950 || Math.abs(scrollY - from.scroll) > 6) return;
      var t = e.changedTouches[0], dx = t.clientX - from.x;
      if (Math.abs(dx) < Math.max(36, Math.min(54, innerWidth * 0.10)) ||
          Math.abs(dx) < 1.4 * Math.abs(t.clientY - from.y)) return;
      var next = dx < 0 ? links.next : links.previous;
      if (next) location.assign(next);
    }, passive);
  })();
