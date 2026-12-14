// Shared by the main navigation and standalone Connect card.
  (function () {
    'use strict';
    var links = document.currentScript.dataset;
    var start = null;
    var passive = { passive: true };
    function blocked() {
      return !matchMedia('(max-width: 900px)').matches ||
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
      if (t.clientX < 36 || t.clientX > innerWidth - 36) return;
      var el = e.target;
      if (el.closest('button,input,textarea,select,video[controls],audio,iframe,canvas,pre,table,[contenteditable],[role="slider"],[role="dialog"],[data-no-swipe]')) return;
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
      if (e.touches.length !== 1 || (Math.abs(t.clientY - start.y) > 12 &&
          Math.abs(t.clientY - start.y) * 2 > Math.abs(t.clientX - start.x))) start = null;
    }, passive);
    document.addEventListener('touchend', function (e) {
      var from = start;
      start = null;
      if (!from || e.touches.length || e.defaultPrevented || blocked() ||
          e.timeStamp - from.time > 650 || Math.abs(scrollY - from.scroll) > 6) return;
      var t = e.changedTouches[0], dx = t.clientX - from.x;
      if (Math.abs(dx) < Math.max(72, innerWidth * 0.22) ||
          Math.abs(dx) < 2.5 * Math.abs(t.clientY - from.y)) return;
      var next = dx > 0 ? links.next : links.previous;
      if (next) location.assign(next);
    }, passive);
  })();

