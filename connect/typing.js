// The card's original 380 x 1067 artboard is anchored bottom right.
(() => {
  const hero = document.querySelector('.bottom .hero');
  if (!hero) return;
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const canvas = document.createElement('canvas');
  canvas.width = 760;
  canvas.height = 2134;
  canvas.style.cssText = 'width:100%;height:100%;object-fit:contain;object-position:right bottom;display:block;pointer-events:none';
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const video = document.createElement('video');
  video.muted = video.loop = video.playsInline = true;
  const resting = new Image();
  resting.src = '/connect/terraform-rest.webp';
  let visible = true, frame = 0, generation = 0;
  const figure = new Path2D('M109 158 L196 146 L222 202 L249 210 L263 183 Q266 155 278 144 L268 162 L258 151 L249 148 L242 136 L235 131 L223 132 L213 121 L214 104 L225 94 L237 89 L250 73 L268 71 L287 78 L295 87 L305 119 Q330 109 343 141 Q376 162 381 207 Q404 210 404 253 L410 289 Q408 313 371 314 L308 312 L260 301 L216 305 L149 305 Q130 246 154 238 L136 233 Z');
  function place(source) {
    ctx.save();
    ctx.translate(-64,757);
    ctx.scale(.82,.82);
    ctx.clip(figure);
    ctx.drawImage(source,0,0);
    ctx.restore();
  }
  async function drawCard() {
    const id = ++generation;
    const dark = document.documentElement.dataset.theme === 'dark';
    const scene = new Image();
    scene.src = dark ? '/connect/ink-scene-dusk.webp?v=ffe6fb97' : '/connect/ink-scene.webp?v=29e759c1';
    await Promise.all([scene.decode(), resting.decode()]);
    if (id !== generation) return;
    ctx.setTransform(2,0,0,2,0,0);
    ctx.clearRect(0,0,380,1067);
    ctx.drawImage(scene,0,0);
    ctx.save();
    ctx.globalCompositeOperation='destination-out';
    ctx.fill(new Path2D('M74 1009 L78 985 L94 938 L106 914 L125 909 L148 872 L154 861 L154 821 L182 810 L208 817 L209 847 L234 879 L255 946 L254 990 L232 1008 Z'));
    ctx.restore();
    // Fade the distant derricks into the mountains, with pale ink at dusk.
    const mist = document.createElement('canvas');
    mist.width=150; mist.height=108;
    const brush=mist.getContext('2d');
    brush.drawImage(resting,0,0);
    const pixels=brush.getImageData(0,0,150,108);
    for(let i=0; i<pixels.data.length; i+=4) {
      const x=(i/4)%150, y=Math.floor(i/600);
      const fade=Math.max(0,1-((x-73)/72)**4-((y-62)/46)**4);
      const shade=Math.max(0,(228-pixels.data[i])/105);
      pixels.data.set(dark?[245,210,164,255*shade*fade]:[79,59,41,335*shade*fade],i);
    }
    brush.putImageData(pixels,0,0);
    ctx.drawImage(mist,1,745,158,113);
    ctx.save();
    ctx.fillStyle=dark?"#100f0c":"#44362b";
    ctx.beginPath();ctx.ellipse(159,1007,109,13,0,0,2*Math.PI);ctx.fill();
    ctx.restore();
    if(dark){
      ctx.save();ctx.translate(-64,757);ctx.scale(.82,.82);
      ctx.strokeStyle='rgba(228,196,148,.55)';ctx.lineWidth=2;ctx.stroke(figure);ctx.restore();
    }
    place(resting);
    if (!canvas.isConnected) {
      video.style.cssText="position:absolute;bottom:8%;right:14%;width:2px;height:2px;opacity:.01;pointer-events:none";
      hero.append(canvas,video);
      hero.style.setProperty('background-image','none','important');
    }
    sync();
  }
  function tick() {
    frame=0;
    if (video.paused || !visible || motion.matches || document.hidden) return;
    if (video.readyState>=2) place(video);
    frame = video.requestVideoFrameCallback ? video.requestVideoFrameCallback(tick) : requestAnimationFrame(tick);
  }
  function sync() {
    if (!canvas.isConnected) return;
    if (motion.matches || !visible || document.hidden) {
      video.pause();
      if(frame) {
        if(video.cancelVideoFrameCallback) video.cancelVideoFrameCallback(frame);
        else cancelAnimationFrame(frame);
        frame=0;
      }
      if (motion.matches) place(resting);
      return;
    }
    if(!video.src) video.src='/connect/terraform-typing.mp4';
    video.play().then(()=>{if(!frame)tick();}).catch(()=>place(resting));
  }
  if(window.IntersectionObserver)new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;sync();}).observe(hero);
  document.addEventListener('visibilitychange',sync);
  window.addEventListener('pageshow',sync);
  motion.addEventListener('change',sync);
  const render=()=>drawCard().catch(()=>{}); // Leave the original art when offline.
  new MutationObserver(render).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
  render();
})();
