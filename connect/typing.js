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
  let visible = true, ready = false, frame = 0;
  // Only the screen and fingers move. Keep the portrait and its edges stable.
  const typing = new Path2D('M115 159 L194 151 L218 204 L249 209 L249 246 L175 236 L141 228 Z');
  function place(source) {
    ctx.setTransform(2,0,0,2,0,0);
    ctx.save();
    ctx.translate(-64,765);
    ctx.scale(.82,.82);
    ctx.clip(typing);
    if (document.documentElement.dataset.theme === 'dark') ctx.filter='brightness(83%)';
    ctx.drawImage(source,0,0);
    ctx.restore();
  }
  function revealStill() {
    ctx.setTransform(1,0,0,1,0,0);
    ctx.clearRect(0,0,canvas.width,canvas.height);
  }
  video.style.cssText="position:absolute;bottom:8%;right:14%;width:2px;height:2px;opacity:.01;pointer-events:none";
  hero.append(canvas,video);
  function tick() {
    frame=0;
    if (motion.matches) return sync();
    if (video.paused || !visible || document.hidden) return;
    if (video.readyState>=2) place(video);
    frame = video.requestVideoFrameCallback ? video.requestVideoFrameCallback(tick) : requestAnimationFrame(tick);
  }
  function sync() {
    if (!canvas.isConnected) return;
    if (!ready || motion.matches || !visible || document.hidden) {
      video.pause();
      if(frame) {
        if(video.cancelVideoFrameCallback) video.cancelVideoFrameCallback(frame);
        else cancelAnimationFrame(frame);
        frame=0;
      }
      revealStill();
      return;
    }
    if(!video.src) video.src='/connect/terraform-typing.mp4';
    video.play().then(()=>{if(!frame)tick();}).catch(revealStill);
  }
  if(window.IntersectionObserver)new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;sync();}).observe(hero);
  document.addEventListener('visibilitychange',sync);
  window.addEventListener('pageshow',sync);
  motion.addEventListener("change", () => sync());
  // A slow first request must never leave a floating keyboard over empty paper.
  const scenes = {};
  function scene(theme) {
    if (!scenes[theme]) {
      const image = new Image();
      image.src = '/connect/work-' + theme + '-1.webp';
      scenes[theme] = image;
    }
    return scenes[theme];
  }
  function prepare() {
    const theme = document.documentElement.dataset.theme;
    const image = scene(theme);
    ready = image.complete && image.naturalWidth > 0;
    revealStill();
    sync();
    if (!ready) image.onload = () => {
      if (theme !== document.documentElement.dataset.theme) return;
      ready = true;
      sync();
    };
  }
  new MutationObserver(prepare).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
  prepare();
  function preloadAlternate() {
    scene(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
  }
  if (document.readyState === 'complete') preloadAlternate();
  else window.addEventListener('load',preloadAlternate,{once:true});
})();
