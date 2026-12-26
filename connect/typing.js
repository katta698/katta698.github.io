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
  // Only the screen and fingers move. Keep the portrait and its edges stable.
  const typing = new Path2D('M115 159 L194 151 L218 204 L249 209 L249 246 L175 236 L141 228 Z');
  let dusk=false;
  function place(source) {
    ctx.save();
    ctx.translate(-64,765);
    ctx.scale(.82,.82);
    if (source === video || source === resting) ctx.clip(typing);
    if (dusk) ctx.filter='brightness(83%)';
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
    ctx.filter='blur(24px)'; ctx.fillRect(99,810,112,133);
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
    dusk=dark;
    // Separate warm paper from ink only along the outer silhouette.
    const portrait=document.createElement('canvas');
    portrait.width=420; portrait.height=340;
    const ink=portrait.getContext('2d');
    ink.drawImage(resting,0,0);
    const layer=ink.getImageData(0,0,420,340);
    const data=layer.data;
    for(let i=0;i<data.length;i+=4){
      const x=(i/4)%420, y=Math.floor(i/1680);
      // Include the narrow gaps beneath the beard and the laptop hinge.
      const paper=(y>=153 && y<201 && x<280) || (y>=232 && y<251 && x<178) ||
        (y<234 && x<267 && !(x>251 && y<153)) ||
        (x<149 && y>230) || (x>341 && y<204) || (x>383 && y<246);
      let alpha=1;
      if(paper || y<120 || (x>300 && y<205)){
        // Preserve the face, ear and neckline, including the tip of the nose.
        const skin=y>=113 && y<149 && x>234+(y-130)*.48 && x<301;
        alpha=Math.min(1,Math.max(0,((skin?182:128)-data[i+2])/42));
      }
      if(y<62 || (x<105 && y<255) || (x<205 && y<141) ||
         (x>303 && y<115) || (x<231 && y<90) || (x>290 && y<83) || (x>367 && y<166) || (x>405 && y<283) || (x<134 && y>250) || (x>315 && y<116+(x-315)*.58) ||
         (x>384 && y<203) || (x<134 && y>233 && y<265)) alpha=0;
      if(x>395 && y<248 && x>398+(y-225)*.27)alpha=0;
      if(y>277){
        const edge=Math.min(1,(x-134)/(5+Math.min(20,Math.max(0,y-293))),(420-x)/15,(335-y)/28);
        alpha*=Math.max(0,edge);
        if(dark){
          const rock=Math.min(1,(y-277)/22)*Math.min(1,Math.max(0,(data[i+2]-38)/62));
          if(x<310 || y>305)for(let k=0;k<3;k++)data[i+k]*=1-.84*rock;
        }
      }
      data[i+3]=255*alpha;
    }
    ink.putImageData(layer,0,0);
    place(portrait);
    if (!canvas.isConnected) {
      video.style.cssText="position:absolute;bottom:8%;right:14%;width:2px;height:2px;opacity:.01;pointer-events:none";
      hero.append(canvas,video);
      hero.style.setProperty('background-image','none','important');
    }
    document.documentElement.classList.remove("scene-loading");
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
  const render=()=>drawCard().catch(()=>document.documentElement.classList.remove("scene-loading")); // Leave the original art when offline.
  new MutationObserver(render).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
  render();
})();
