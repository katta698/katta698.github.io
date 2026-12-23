(() => {
  const mobile = matchMedia('(max-width:820px)');
  const article = document.querySelector('article .post-body');
  const blog = /^\/blog\/(index\.html)?$/.test(location.pathname);
  const lab = /^\/observability\/(index\.html)?$/.test(location.pathname);
  if ((!article && !blog && !lab) || document.getElementById('section-jumps')) return;
  const headings = article ? [...article.querySelectorAll('h2')].filter(h => h.textContent.trim()) : [];
  if (article && headings.length < 3) return;

  const style = document.createElement('link');
  style.rel = 'stylesheet';
  style.href = '/blog/assets/section-jumps.css?v=1';
  const dock = document.createElement('div');
  dock.hidden = true;
  dock.id = 'section-jumps';
  dock.className = article ? 'slate' : lab ? 'lava' : 'wood';
  dock.setAttribute('role','group');
  dock.setAttribute('aria-label','Section shortcuts');
  const find = selector => document.querySelector(selector);
  const controls = [];
  function jump(target) {
    const bar = find('body > nav');
    const filters = blog && find('.filter-stack');
    const offset = Math.max(68,bar?.getBoundingClientRect().bottom || 0) + 16 +
      (target.id === 'posts-grid' && filters && getComputedStyle(filters).position === 'sticky' ? filters.offsetHeight : 0);
    const focus = target.matches('h2,select') ? target : target.querySelector('button,a') || target;
    if (!focus.matches('button,a,select,[tabindex]')) focus.tabIndex = -1;
    focus.focus({preventScroll:true});
    window.scrollBy({top:target.getBoundingClientRect().top-offset,
      behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'});
  }
  function button(label,run) {
    const el = document.createElement('button');
    el.type = 'button';
    el.textContent = label;
    el.onclick = run;
    return el;
  }
  function add(label,source,run=jump) {
    const el = button(label,() => {
      const target = source();
      if (target) run(target);
    });
    controls.push({el,source});
    dock.append(el);
  }
  function contents() {
    const dialog = document.createElement('dialog');
    dialog.id = 'jump-contents';
    dialog.setAttribute('aria-label','Article contents');
    dialog.append(button('Close ×',()=>dialog.close()));
    for (const h of headings) {
      if (h.getClientRects().length) dialog.append(button(h.textContent.trim(),()=>{
        dialog.close();
        jump(h);
      }));
    }
    dialog.onclose = () => dialog.remove();
    document.body.append(dialog);
    dialog.showModal();
  }
  if (article) {
    add('Contents',()=>article,contents);
    add('Listen',()=>find('#bella-summary'));
    add('Share',()=>find('.post-header .jk-share'));
  } else if (blog) {
    add('Posts',()=>find('#posts-grid'));
    add('Topics',()=>find('#f-topic'));
    add('Listen',()=>find('#listen'));
  } else {
    add('Evidence',()=>find('#signals')?.previousElementSibling);
    add('Actions',()=>find('#actions')?.previousElementSibling);
    add('Tools',()=>find('#tool')?.closest('.guide'));
  }

  let queued = false;
  function refresh() {
    queued = false;
    const height = innerHeight;
    const long = mobile.matches && scrollY > height * .65 &&
      (!article || (article.offsetHeight >= height*3 && article.getBoundingClientRect().bottom > 120));
    let count = 0;
    for (const {el,source} of controls) {
      const target = long && source();
      const rect = target && target.getBoundingClientRect();
      const useful = rect && rect.height && (target===article ||
        rect.top < -height*.25 || rect.top > height*1.25);
      el.hidden = !useful;
      if (useful) count++;
    }
    dock.hidden = count === 0;
    document.body.classList.toggle('has-jumps',count > 0);
  }
  function schedule() {
    if (!queued) {queued = true;requestAnimationFrame(refresh);}
  }
  style.onload = () => {
    document.body.append(dock);
    addEventListener('scroll',schedule,{passive:true});
    addEventListener('resize',schedule);
    addEventListener('pageshow',schedule);
    if (window.ResizeObserver) new ResizeObserver(schedule).observe(document.body);
    schedule();
  };
  document.head.append(style);
})();
