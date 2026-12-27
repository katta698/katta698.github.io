// Keep the existing controls and results in place, including their filter state.
(() => {
  const main = document.querySelector('main');
  const get = id => document.getElementById(id);
  const bar = document.createElement('div');
  bar.className = 'section-strip';
  bar.setAttribute('role', 'navigation');
  bar.setAttribute('aria-label', 'On this page');
  const links = [];
  const folds = [];
  // Some touch browsers retain :focus-visible after tapping a disclosure.
  main.addEventListener('pointerdown', event => {
    main.classList.toggle('touch-heading', event.pointerType === 'touch');
  }, true);
  document.addEventListener('keydown', () => main.classList.remove('touch-heading'), true);
  function add(target, label, id, heading = target.querySelector('h2'), parts) {
    if (!target.id) target.id = id;
    target.classList.add('section-stop');
    const link = document.createElement('a');
    link.href = '#' + target.id;
    link.textContent = label;
    bar.append(link);
    links.push({link, target});
    if (!heading) return;
    const children = parts || Array.from(target.children).filter(el => el !== heading);
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'section-toggle';
    const text = document.createElement("span");
    text.append(...heading.childNodes);
    button.append(text);
    heading.replaceChildren(button);
    const set = expanded => {
      button.setAttribute('aria-expanded', String(expanded));
      children.forEach(el => el.classList.toggle('section-folded', !expanded));
    };
    set(true);
    button.onclick = () => set(button.getAttribute('aria-expanded') !== 'true');
    link.addEventListener('click', event => {
      set(true);
      // Move focus for keyboard and assistive activation only.
      if (event.detail === 0) button.focus({preventScroll:true});
    });
    folds.push({target, children, set});
  }
  function until(start, end) {
    const parts = [];
    for (let n = start.nextElementSibling; n && n !== end; n = n.nextElementSibling) parts.push(n);
    return parts;
  }
  if (get('ai-q')) {
    main.querySelector('.ai-jump').replaceWith(bar);
    add(get('field'), 'Chart');
    add(get('models'), 'Models');
    add(get('shipped'), 'News');
    add(get('sources'), 'Sources');
    // Search applies to both lists, even if one was folded.
    for (const event of ['input','click']) main.addEventListener(event, e => {
      if (e.target.matches('#ai-q,.ai-pill')) folds.slice(1,3).forEach(f => f.set(true));
    });
  } else if (get('pn-form')) {
    const previous = main.querySelector('.data-nav');
    const anchors = [...previous.querySelectorAll('a')];
    previous.replaceWith(bar);
    anchors.forEach((a,i) => {
      const el = get(a.hash.slice(1));
      if (!i) add(el, a.textContent);
      else if (i === 1) add(el, a.textContent, null, get('platform-head'), until(el.querySelector('.pn-top')));
      else add(el, a.textContent, null, el, until(el, anchors[i+1] && get(anchors[i+1].hash.slice(1))));
    });
  } else if (get('updates') && get('filters')) {
    get('filters').before(bar);
    add(get('filters'), 'Filters', null, null);
    add(get('updates'), 'Updates');
    add(get('sources'), 'Sources', null, get('sources'), until(get('sources')));
    const open = () => folds[0].set(true);
    for (const event of ['change','input','click']) get('filters').addEventListener(event, open);
  } else {
    const economics = main.matches('.cl');
    const list = main.querySelectorAll(economics ? '.cl-sec' : ':scope > .sec');
    const names = economics ? ['Earnings','Sources','Regions','Coverage','Notes'] : ['Weekly','Contents','Inventory'];
    if (list.length !== names.length) return;
    list[0].before(bar);
    list.forEach((el,i) => {
      const disclosure = el.closest('details');
      if (disclosure) {
        // Financial sources already have a native disclosure.
        add(disclosure, names[i], 'jump-sources', null);
        bar.lastElementChild.addEventListener('click', () => { disclosure.open = true; });
      } else add(el, names[i], 'jump-'+names[i].toLowerCase());
    });
  }
  function reveal() {
    const destination = get(location.hash.slice(1));
    if (!destination) return;
    const parent = destination.closest('details');
    if (parent) parent.open = true;
    for (const f of folds) {
      if (f.target === destination || f.children.some(c => c.contains(destination))) f.set(true);
    }
  }
  window.addEventListener('hashchange', reveal);
  document.addEventListener('click', event => {
    const a = event.target.closest('a[href^="#"]');
    if (!a || !a.hash) return;
    const dest = get(a.hash.slice(1));
    if (dest && dest.closest('details')) dest.closest('details').open = true;
    if (dest) folds.forEach(f => {
      if (dest === f.target || f.children.some(c => c.contains(dest))) f.set(true);
    });
  });
  reveal();
  let active, frame, landing, fadeIn;
  function shadeEdges() {
    const right = bar.scrollWidth - bar.clientWidth - bar.scrollLeft;
    const fade = n => n <= 1 ? '0px' : Math.min(26,n)+'px';
    bar.style.setProperty('--fade-start',fade(bar.scrollLeft));
    bar.style.setProperty('--fade-end',fade(right));
  }
  bar.addEventListener('scroll',shadeEdges,{passive:true});
  if (window.ResizeObserver) new ResizeObserver(shadeEdges).observe(bar);
  if (document.fonts) document.fonts.ready.then(shadeEdges);
  function mark(next) {
    if (active !== next) {
      if (active) active.removeAttribute('aria-current');
      active = next;
      active.setAttribute('aria-current','location');
    }
    if (bar.scrollWidth > bar.clientWidth) {
      bar.scrollLeft = active.offsetLeft - (bar.clientWidth - active.offsetWidth)/2;
    }
    shadeEdges();
  }
  // Keep the real sections mounted. Native hash scrolling and the global
  // smooth-anchor listener would otherwise race the transition.
  bar.addEventListener('click', event => {
    const item = links.find(({link}) => link.contains(event.target));
    if (!item) return;
    event.stopPropagation();
    if (event.defaultPrevented || event.button || event.metaKey || event.ctrlKey ||
        event.shiftKey || event.altKey) return;
    event.preventDefault();
    const {link,target} = item;
    // Keep the sticky controls out of the animation, including on rapid taps.
    fadeIn?.cancel();
    const y = scrollY + target.getBoundingClientRect().top - headerEdge() - 14;
    if (location.hash !== link.hash) history.pushState(null, '', link.hash);
    window.scrollTo({top:y, behavior:'instant'});
    // Short final sections cannot always reach the top of the viewport.
    landing = {link, y:scrollY};
    mark(link);
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      fadeIn = target.animate?.([{opacity:.65}, {opacity:1}], {duration:160, easing:'ease-out'});
    }
  });
  function headerEdge() {
    const css = getComputedStyle(bar);
    if (css.position === 'fixed') return Math.max(0,document.querySelector('body > nav')?.getBoundingClientRect().bottom || 64);
    return (parseFloat(css.top) || 0) + bar.offsetHeight;
  }
  function update() {
    frame = 0;
    if (landing && Math.abs(scrollY - landing.y) < 2) return;
    landing = null;
    const edge = headerEdge() + 32;
    let next = links[0].link;
    for (const {link,target} of links) if (target.getBoundingClientRect().top <= edge) next = link;
    if (next === active) return;
    mark(next);
  }
  window.addEventListener('scroll', () => { if (!frame) frame = requestAnimationFrame(update); }, {passive:true});
  window.addEventListener('resize',update);
  update();
})();
