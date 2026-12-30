// Astronomy Engine 2.1.19 is served locally. No geolocation or calendar API.
(() => {
  const A = window.Astronomy;
  const lamp = document.getElementById('lamp');
  if (!A || !lamp) return;
  const root = document.documentElement;
  const site = new A.Observer(30.0799, -95.4172, 38);
  const zone = 'America/Chicago';
  const format = options => new Intl.DateTimeFormat('en-US', {timeZone:zone, ...options});
  const civil = format({month:'numeric', day:'numeric', year:'numeric'});
  const when = format({month:'short', day:'numeric', hour:'numeric', minute:'2-digit'});
  const names = ['Pratipada','Dwitiya','Tritiya','Chaturthi','Panchami','Shashthi',
    'Saptami','Ashtami','Navami','Dashami','Ekadashi','Dwadashi','Trayodashi','Chaturdashi'];
  const tithi = angle => {
    const n = Math.floor(angle / 12);
    if (n === 14) return 'Pournami';
    if (n === 29) return 'Amavasya';
    return (n < 15 ? 'Shukla' : 'Krishna') + ' Paksha · ' + names[n % 15];
  };

  // The bright limb faces right while waxing in this northern view.
  // Each chord's illuminated width is proportional to the lit fraction.
  function shape(fraction, waxing) {
    const edge = [], terminator = [];
    for (let i = 0; i <= 64; ++i) {
      const a = Math.PI * i / 64;
      const x = (waxing ? 50 : -50) * Math.sin(a);
      const y = 50 - 50 * Math.cos(a);
      const point = dx => (50 + dx).toFixed(3) + '% ' + y.toFixed(3) + '%';
      edge.push(point(x));
      terminator.unshift(point(x * (1 - 2 * fraction)));
    }
    return 'polygon(' + edge.concat(terminator).join(',') + ')';
  }

  const note = document.createElement('aside');
  note.className = 'moon-note';
  note.setAttribute('role','status');
  note.hidden = true;
  document.body.append(note);
  const moon = document.createElement('span');
  moon.className = 'moon-disc';
  moon.setAttribute('aria-hidden','true');
  lamp.append(moon);
  lamp.setAttribute('aria-label','Night mode and moon calendar');
  let timer, hide;
  function refresh() {
    clearTimeout(timer);
    const now = new Date();
    const angle = A.MoonPhase(now);
    const fraction = A.Illumination(A.Body.Moon, now).phase_fraction;
    root.style.setProperty('--moon-cut',shape(fraction, angle < 180));
    root.style.setProperty('--moon-glow',(.04 + .45 * fraction).toFixed(3));
    root.classList.toggle('moon-full',fraction > .98);
    root.classList.toggle('moon-new',fraction < .02);
    lamp.title = tithi(angle) + ' · ' + Math.round(fraction*100) + '% illuminated';
    if (!note.hidden) details(now, angle, fraction);
    if (!document.hidden) timer = setTimeout(refresh,60000);
  }
  function details(now, angle, fraction) {
    // 05:00 UTC always precedes the Spring sunrise on this civil date.
    const [m,d,y] = civil.format(now).split('/').map(Number);
    const rise = A.SearchRiseSet(A.Body.Sun,site,1,new Date(Date.UTC(y,m-1,d,5)),1);
    const lines = [tithi(angle), Math.round(fraction*100) + '% illuminated · ' +
      (fraction < .001 ? 'New moon' : fraction > .999 ? 'Full moon' : angle < 180 ? 'Waxing' : 'Waning'),
      'At sunrise · ' + tithi(A.MoonPhase(rise))];
    // Tithi 15 and 30 are the 12 degrees BEFORE opposition/conjunction.
    const windows = [['Pournami',168],['Amavasya',348]].map(([name,start]) => {
      const active = angle >= start && angle < start + 12;
      const from = A.SearchMoonPhase(start,now,active ? -3 : 32);
      const to = A.SearchMoonPhase((start+12)%360,from,3);
      return {name,active,from:from.date,to:to.date};
    }).sort((a,b) => a.from - b.from);
    for (const item of windows) {
      lines.push(item.name + (item.active ? ' · Now' : ''));
      lines.push(when.format(item.from) + ' – ' + when.format(item.to));
    }
    lines.push('Spring, Texas · Central Time · ' + civil.format(now));
    note.replaceChildren(...lines.map((line,i) => {
      const row = document.createElement(i ? 'div' : 'strong');
      row.textContent = line;
      return row;
    }));
    const box = lamp.getBoundingClientRect();
    note.style.left = Math.max(8,Math.min(innerWidth-note.offsetWidth-8,box.right-note.offsetWidth))+'px';
    note.style.top = Math.max(8,Math.min(innerHeight-note.offsetHeight-8,box.bottom+8))+'px';
  }
  function dismiss() { note.hidden = true; clearTimeout(hide); }
  lamp.addEventListener('click', () => {
    note.hidden = false;
    refresh();
    clearTimeout(hide);
    hide = setTimeout(dismiss,10000);
  });
  document.addEventListener('pointerdown',e => {
    if (!lamp.contains(e.target) && !note.contains(e.target)) dismiss();
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') dismiss(); });
  document.addEventListener('visibilitychange',refresh);
  window.addEventListener('pageshow',refresh);
  window.addEventListener('resize',() => { if (!note.hidden) refresh(); });
  refresh();
})();
