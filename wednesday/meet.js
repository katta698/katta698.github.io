(()=>{
const days=['sun','mon','tue','wed','thu','fri','sat'];
const query=new URLSearchParams(location.search);
const selected=query.get('walk') || 'week';
const day=document.documentElement.dataset.walkDay || (selected==='week'?days[new Date().getDay()]:selected);
if(!days.includes(day))return;
// Atlas landmarks: torso centre, crown, neck, hem, arm, trousers, shoe,
// profile and rear views. Coordinates are in the original 1254px art.
const outfits={
 mon:[237,28,148,450,80,445,65,450,975,206,168,89,494,1219,226,603,1019],
 tue:[234,18,129,487,85,483,56,474,968,245,185,117,511,1226,229,596,1007],
 thu:[210,20,139,465,78,453,54,451,989,275,160,71,487,1220,223,620,1019],
 fri:[211,26,138,435,57,435,40,438,952,210,192,125,482,1223,250,610,1006],
 sat:[212,12,145,466,54,448,44,446,961,182,194,127,489,1220,228,611,1010],
 sun:[218,23,146,468,58,458,45,455,967,246,201,92,481,1220,239,624,1004]
};
const art=outfits[day],atlas=new Image();
if(art)atlas.src='/wednesday/'+day+'.png';
function limb(sx,sy,sw,sh,x,y,X,Y,w,overlap){
 ctx.save();ctx.translate(x,y);ctx.rotate(Math.atan2(x-X,Y-y));
 ctx.drawImage(atlas,sx,sy,sw,sh,-w/2,-overlap,w,Math.hypot(X-x,Y-y)+overlap*2);
 ctx.restore();
}
function dressed(hip,lean){
 const [cx,top,neck,hem]=art;
 const long=day==='thu'||day==='tue';
 ctx.save();ctx.translate(0,hip);ctx.rotate(lean);
 const scale=day==='sat'?1.93:1.74;
 ctx.translate(0,-565);ctx.scale(scale,1);ctx.translate(-cx,0);

 ctx.save();ctx.translate(cx,0);ctx.scale(1/scale,1);ctx.rotate(tilt);ctx.scale(scale,1);ctx.translate(-cx,0);
 ctx.drawImage(atlas,0,0,350,neck+10,0,-235,350,254);ctx.restore();
 ctx.drawImage(atlas,0,neck-6,350,hem-neck+6,0,-8,350,718);
 if(long||day==='sat'){
   // Continue the coat below the bag using its matching profile hem.
   const end=day==='tue'?1050:day==='thu'?1010:1000;
   const start=day==='tue'?922:day==='thu'?918:933;
   const base=590;
   ctx.drawImage(atlas,90,start,270,end-start,cx-141,base,270,(day==='sat'?270:430));
 }
 ctx.restore();
}


const sheet=new Image(), arms=new Image();
const road=document.querySelector('.road');
const figure=road.querySelector('.jump'), companion=road.querySelector('.f1 .bot');
const motion=matchMedia('(prefers-reduced-motion: no-preference)');
const canvas=document.createElement('canvas');
canvas.width=360;canvas.height=450;
canvas.style.cssText='position:absolute;width:36px;height:45px;bottom:-.625px;left:-3px';
let weight=0, tilt=0, settle=0;
const pi=Math.PI, stride=1160, ground=1600;
const ease=t=>t<=0?0:t>=1?1:t*t*t*(10+t*(6*t-15));
const fraction=t=>t-Math.floor(t);
function piece(l,r,u,v,x,y,angle,size=1){
  ctx.save();ctx.translate(x,y);ctx.rotate(angle);ctx.scale(size,size);
  ctx.drawImage(sheet,l,0,r-l,887,l-u,-v,r-l,887);
  ctx.restore();
}
let ctx;
const mix=(a,b,v)=>a+(b-a)*v;
function paintLeg(r,side,p,hip) {
 const foot=r[side+'Foot'], toe=r[side+'ToeBase'], upper=r[side+'UpLeg'];
 const roll=Math.atan2(foot[2]-toe[2],toe[1]-foot[1])-.64;
 const a=weight*roll*(roll<0?.43:.72);
 const pivot=a>0?150:-58;
 const rel=upper[1]-r.Hips[1];
 const x0=rel*550*weight;
 const travel=1160;
 const contact=travel*(.202-p);
 const swing=ease((p-.52)/.12)*(1-ease((p-.84)/.16));
 const locked=contact+travel*ease((p-.55)/.45)+pivot*(1-Math.cos(a))+92*Math.sin(a);
 const x=mix(side==='Left'?42:-65,mix(locked,(foot[1]-.03)*629,swing),weight);
 const base=ground-92*Math.cos(a)-pivot*Math.sin(a);
 const y=mix(base,Math.min(base,1508-(foot[2]-.131)*670),swing*weight);
 const dy=y-hip,dx=x-x0,d=Math.hypot(dx,dy);
 const along=(385**2-372**2+d*d)/(2*d);
 const bend=Math.sqrt((550+1250*weight)*Math.log1p(Math.exp((385**2-along**2)/(550+1250*weight))));
 const kx=x0+(along*dx+bend*dy)/d,ky=hip+(along*dy-bend*dx)/d;
 if(art){
   const [,,,,,,top,bottom,sx,sy,sw,sh]=art;
   const mid=(top+bottom)/2;
   ctx.save();ctx.translate(x,y);ctx.rotate(a);
   ctx.drawImage(atlas,sx,sy,sw,sh,-85,92-Math.min(175,265*sh/sw),265,Math.min(175,265*sh/sw));ctx.restore();
   const left=day==='mon'||day==='tue'?693:673;
   limb(left,mid-16,170,bottom-mid+16,kx,ky,x,y,320,37);
   limb(left,top,170,mid-top+16,x0,hip,kx,ky,370,50);
   return;
 }
 piece(1410,1774,1511,666,x,y,a,.85);
 piece(1170,1390,1283,407,kx,ky,Math.atan2(kx-x,y-ky),1.03);
 piece(870,1150,997,392,x0,hip,Math.atan2(x0-kx,ky-hip)+.16,1.18);
}
function arm(r,side,hip,lean) {
 const far=side==='Right',A=r[side+'Arm'],B=r[side+'ForeArm'],C=r[side+'Hand'];
 const angle=(a,b)=>Math.atan2(a[1]-b[1],a[2]-b[2]);
 const l=far?540:0,u=far?794:228,elbow=far?810:171;
 const rot=mix(far?.04:-.035,angle(A,B)*.8+(far?.035:-.11),weight);
 const lower=mix(-.015,angle(B,C)*.77+(far?.11:.19),weight);
 ctx.save();
 ctx.translate((far?35:-54)+lean*340+(A[1]-r.Spine2[1]-.02)*410*weight,hip-341+(r.Spine2[2]-A[2]+.055)*400*weight);
 if(art){
   const top=art[4],bottom=art[5],mid=(top+bottom)/2;
   const left=day==='mon'||day==='tue'?437:415;
   const x=-Math.sin(rot)*248,y=Math.cos(rot)*248;
   limb(left,mid-12,140,bottom-mid+12,x,y,x-296*Math.sin(lower),y+296*Math.cos(lower),211,24);
   limb(left,top,140,mid-top+12,0,0,x,y,252,44);
   ctx.restore();return;
 }
 ctx.rotate(rot);ctx.scale(.475,.475);ctx.translate(-u,-185);
 ctx.save();ctx.translate(elbow,612);ctx.rotate(lower-rot);
 ctx.drawImage(arms,l,552,480,960,l-elbow,-60,480,960);ctx.restore();
 ctx.drawImage(arms,l,0,480,667,l,0,480,667);ctx.restore();
}
function traveler(t) {
 const i=Math.round(t*72)%72,r=keys[i];
 const hip=mix(755+settle,781+600*(.997-r.Hips[2]),weight);
 const lean=.026+weight*(r.Neck[1]-r.Hips[1])*.98+tilt*.12;
 ctx.save();
 ctx.fillStyle='rgba(76,43,19,.14)';
 ctx.beginPath();ctx.ellipse(0,ground,374,13,0,0,2*pi);ctx.fill();
 paintLeg(r,'Right',fraction(t+.5-20/72),hip);
 arm(r,'Right',hip,lean);
 paintLeg(r,'Left',fraction(t-20/72),hip);
 if(art){dressed(hip,lean);arm(r,'Left',hip,lean);ctx.restore();return}
 ctx.save();ctx.translate(0,hip);ctx.rotate(lean);ctx.translate(-414,-760);
 // Rigid scarf tail pivots at the knot. Hold its base underneath the collar.
 const tail=t=>{ctx.beginPath();ctx.moveTo(0,200);ctx.lineTo(321,220);ctx.lineTo(287,342);ctx.lineTo(155,402);ctx.lineTo(101,502);ctx.lineTo(0,502);ctx.closePath()};
 ctx.save();ctx.translate(299,286);ctx.rotate(weight*(.051*Math.sin(4*pi*t-.7)+.034*Math.sin(2*pi*t))+settle*.003);ctx.translate(-299,-286);
 tail();ctx.clip();ctx.drawImage(sheet,0,0);ctx.restore();
 // Turn around the base of the skull, behind the scarf.
 ctx.save();
 ctx.drawImage(sheet,407,190,64,47,407,193,64,49);
 ctx.translate(432,222);
 ctx.rotate(tilt+.006*weight*Math.sin(4*pi*t+.6));
 ctx.translate(-432,-222);
 ctx.beginPath();ctx.moveTo(309,0);ctx.lineTo(603,0);ctx.lineTo(603,226);
 ctx.lineTo(500,226);ctx.lineTo(487,265);ctx.lineTo(388,231);ctx.lineTo(310,220);ctx.closePath();
 ctx.clip();ctx.drawImage(sheet,0,0);ctx.restore();
 ctx.beginPath();ctx.moveTo(310,219);ctx.lineTo(394,222);ctx.lineTo(493,257);ctx.lineTo(504,229);ctx.lineTo(620,229);ctx.lineTo(620,887);ctx.lineTo(0,887);ctx.lineTo(0,502);ctx.lineTo(101,502);ctx.lineTo(155,402);ctx.lineTo(287,342);ctx.lineTo(310,220);ctx.lineTo(0,200);ctx.closePath();ctx.clip();ctx.drawImage(sheet,0,0);
 ctx.restore();
 arm(r,'Left',hip,lean);
 ctx.restore();
}
const closeup=new URLSearchParams(location.search).get('closeup');
const teams=[
 [...road.querySelectorAll('.f2,.azure-scout')],
 [...road.querySelectorAll('.f4,.f5,.f6')],
 [...road.querySelectorAll('.f3,.gcp-scout')]
];
teams.forEach((team,i)=>team.forEach(el=>{
 el.style.marginLeft=[-13,-19.5,-13][i]+'px';
}));
// Keep the AWS team in sight between the two stationary visitors.
teams[1].forEach((el,i)=>{
 el.style.marginLeft=(-19.5+(1-i)*5)+"px";
 el.querySelector(".bot").style.scale=".68";
});
const human=figure.closest('.hiker'), model=companion.closest('.f1');
// Fixed formation. Both walkers inherit one road position and braking curve.
human.style.marginLeft='5px';
model.style.marginLeft='-5px';
const turnSheet=new Image(),botSheet=new Image();
if(!art)turnSheet.src='/wednesday/turn.png';
botSheet.src='/wednesday/robot.webp';
const robot=document.createElement('canvas');
robot.width=210;robot.height=210;
robot.style.cssText='display:block;width:21px;height:21px;background:none';
robot.className='bot';
const rc=robot.getContext('2d');
const rear=new Image();
rear.src='/wednesday/rear.webp';
function drawBot(facing,turn,reply,distance,pose){
 if(pose>0 && pose<6){
   const col=Math.min(pose,6-pose)-1;
   rc.setTransform(1,0,0,1,0,0);
   rc.clearRect(0,0,210,210);
   rc.translate(105,210);
   rc.scale((pose>3?-facing:facing)*.262,.262);
   rc.drawImage(rear,col*512,0,512,1024,col*512-[259,765,1258][col],-906,512,1024);
   return;
 }
 const stage=Math.round(turn*4);
 const view=stage>2?4-stage:stage;
 const sign=stage>2?-facing:facing;
 rc.setTransform(1,0,0,1,0,0);rc.clearRect(0,0,210,210);
 rc.translate(105,210);
 rc.scale(sign*.27,.27);
 const u=distance/15.8*2*pi;
 const bob=weight*12*Math.cos(2*u);
 if(view!==0){
   rc.drawImage(botSheet,512*view,111,512,790,-256,-769,512,790);
   return;
 }
 // The lead foot travels back at road speed during support.
 function step(t){
   const p=fraction(t);
   const dx=weight*585*(.29-p+ease((p-.58)/.42));
   const lift=weight*63*Math.sin(pi*Math.max(0,(p-.58)/.42))**2;
   const y=-58-lift, top=-354+bob, dy=y-top;
   const kx=dx*.5+Math.sqrt(Math.max(0,149**2-(dy*dy+dx*dx)/4));
   const ky=top+dy*.5-(kx-dx*.5)*dx/dy;
   function bone(x,y,X,Y,cut,h){
     rc.save();rc.translate(x,y);rc.rotate(Math.atan2(x-X,Y-y));
     rc.drawImage(botSheet,185,cut,145,h,-72,-31,145,Math.hypot(X-x,Y-y)+67);
     rc.restore();
   }
   bone(0,top,kx,ky,492,202);
   bone(kx,ky,dx,y,631,205);
   rc.drawImage(botSheet,197,791,150,94,dx-54,y-33,150,94);
 }
 step(u/(2*pi)+.5);step(u/(2*pi));
 rc.translate(0,bob);
 rc.drawImage(botSheet,125,290,275,283,-135,-590,275,283);
 rc.save();rc.translate(0,-582);rc.rotate(-.08+.32*reply+.025*weight*Math.sin(u));
 rc.drawImage(botSheet,122,110,275,190,-138,-188,275,190);rc.restore();
 rc.translate(0,-528);rc.rotate(.38*weight*Math.cos(u));
 rc.drawImage(botSheet,221,308,85,283,-41,-44,85,283);
}
function turnBody(f,phase){
 // Step through profile, rear three-quarter and back. Preserve feet baseline.

 if(phase===0||phase===6)return false;
 const view=Math.min(phase,6-phase)-1;
 const x=[277,753,1262][view];
 const floor=[1002,999,997][view];
 ctx.save();
 ctx.fillStyle="rgba(76,43,19,.14)";
 ctx.beginPath();ctx.ellipse(0,ground,374,13,0,0,2*pi);ctx.fill();
 ctx.translate(31*Math.sin(f*2*pi),1600);
 ctx.scale(phase>3?-1:1,1);
 const unit=(1590-16*Math.sin(f*2*pi)**2)/(floor-20);
 if(art){
   const y=art[12]-4,h=art[13]-y;
   const left=420*view;
   ctx.scale(1590/h,1590/h);
   ctx.drawImage(atlas,left,y,410,h,left-art[14+view],-h,410,h);
   ctx.restore();return true;
 }
 ctx.scale(unit,unit);
 ctx.drawImage(turnSheet,512*view,0,512,1024,512*view-x,-floor,512,1024);
 ctx.restore();
 return true;
}

let request,epoch,width;
const viewport=window.visualViewport;
let pinching=false, zoomed=false, settleTimer, pausedAt=null, resumeDraw;
function updateZoom(){
 const next=pinching || (viewport?.scale ?? 1)>1.01;
 if(!next && !zoomed)return;
 clearTimeout(settleTimer);
 if(!zoomed){
   document.documentElement.classList.add('card-zoom');
   zoomed=true;
 }
 if(resumeDraw && motion.matches && pausedAt===null){
   pausedAt=performance.now();
   cancelAnimationFrame(request);
 }
 if(!pinching) settleTimer=setTimeout(()=>{
   zoomed=(viewport?.scale ?? 1)>1.01;
   document.documentElement.classList.toggle('card-zoom',zoomed);
   if(zoomed && CSS.supports("-webkit-touch-callout","none"))return;
   if(pausedAt!==null){
     epoch+=performance.now()-pausedAt;
     pausedAt=null;
     if(motion.matches)request=requestAnimationFrame(resumeDraw);
   }
 },180);
}
function touchCount(event){
 const multi=event.touches.length>1;
 if(multi!==pinching){pinching=multi;updateZoom()}
}
for(const name of ['touchstart','touchend','touchcancel']){
 document.addEventListener(name,touchCount,{passive:true});
}
viewport?.addEventListener('resize',updateZoom,{passive:true});
updateZoom();
function begin(){
 cancelAnimationFrame(request);
 width=road.clientWidth;
 if(!width)return;
 const ramp=.55, speed=23.2/1.2;
 // Measure once per layout. The leading walker changes at each end.
 const center=el=>el.offsetLeft+el.offsetWidth/2;
 const targets=teams.map(team=>team.reduce((x,el)=>x+center(el),0)/team.length);
 // Map foot positions onto the 244-unit perspective road artwork.
 const roadOffset = left => {
   const x = left * 244 / width;
   return 36 + 15 * (1 - x / 245) ** 2 - 1.35 * Math.sin(x * .045) - 40;
 };
 const clearance=23;
 const azure=(targets[0]+clearance+31.5)*100/width;
 const gcp=(targets[2]-clearance+2)*100/width;
 const stops=[azure,57,gcp];
 const segments=[[gcp,57,4.65],[57,azure,3.05],[azure,57,4.65],[57,gcp,3.05]]
   .map(([a,b,w])=>[a,b,w,Math.abs(b-a)*width/100/speed+ramp]);
 const duration=segments[0][3];
 const period=segments.reduce((n,row)=>n+row[2]+row[3],0);
 epoch=performance.now();
 pausedAt=null;
 resumeDraw=draw;
 let lastPaint=-Infinity;
 function draw(now){
  if(zoomed && now-lastPaint<1000/30-1){
    if(motion.matches)request=requestAnimationFrame(draw);
    return;
  }
  lastPaint=now;
  const arrival=closeup==='pivot'?duration+segments[1][3]+segments[0][2]:closeup==='gcp'?period-segments[3][2]:closeup==='nod'?duration:1;
  let t=motion.matches?((now-epoch)/1000+arrival-1)%period:duration+1.45;
  for(const [from,to,wait,duration] of segments){
   if(t>=duration+wait){t-=duration+wait;continue}
   const direction=Math.sign(to-from), rest=t-duration;
   const meeting=to===57;
   const x=Math.min(duration,t),end=duration-x;
   const distance=speed*(x<ramp?x*x/(2*ramp):end<ramp?duration-ramp-end*end/(2*ramp):x-ramp/2);
   const pos=rest>=0?to:from+direction*distance*100/width;
   road.style.setProperty('--visitor',pos+'%');
   const lead = pos * width / 100;
   human.style.translate = '0 ' + roadOffset(lead - 2) + 'px';
   model.style.translate = '0 ' + roadOffset(lead - 31.5) + 'px';
   weight=ease(t/ramp)*ease(end/ramp);
   const phase=fraction(distance/23.2+.04);
   settle=rest>0?6*Math.sin(8*rest)*Math.exp(-3*rest):0;
   const windowAt=(start,peak,release,finish)=>ease((rest-start)/(peak-start))-ease((rest-release)/(finish-release));
   const inspect=meeting?windowAt(.72,1.18,1.88,2.32):windowAt(-.28,.38,1.52,1.97);
   const exchange=meeting?windowAt(1.94,2.32,3.38,3.72):0;
   const nod=meeting?windowAt(2.34,2.61,2.62,2.98):windowAt(.48,.71,.76,1.02);
   const target=targets[stops.indexOf(to)];
   const gaze=(offset,drop)=>Math.atan2(drop,Math.abs(target-(pos*width/100-offset)));
   tilt=.145+(meeting?.27:Math.min(.42,gaze(2,15)))*inspect+.28*exchange+.15*nod;
   const reply=meeting?windowAt(2.97,3.19,3.22,3.55):windowAt(.61,.84,.89,1.12);
   const turn=meeting?0:Math.min(1,Math.max(0,(rest-2)/.95));
   // Only the outward-facing member needs to pivot at the middle station.
   const inward=meeting?Math.min(1,Math.max(0,rest/.84),Math.max(0,(4.57-rest)/.84)):0;
   const humanTurn=direction>0?turn+inward:turn;
   const robotTurn=direction<0?turn+inward:turn;
   teams.forEach((team,i)=>team.forEach((el,j)=>{
     const cue=(meeting?1:1.13)+.1*j;
     const response=stops[i]===to?windowAt(cue,cue+.19,cue+.2,cue+.49):0;
     el.style.translate='0 '+(-1.6*response)+'px';
   }));
   ctx=canvas.getContext('2d');
   ctx.setTransform(.25,0,0,.25,180,43.75);
   ctx.clearRect(-720,-175,1440,1800);
   const pose=Math.round(6*humanTurn);
   const pivot=turnBody(humanTurn,pose);
   if(!pivot) traveler(phase);
   figure.style.transform=direction*(humanTurn>.5&&!pivot?-1:1)<0?'scaleX(-1)':'none';
   drawBot(direction,robotTurn>.5?1:0,reply+(meeting?-.36:(.08-gaze(31.5,3))/.32)*inspect-.72*exchange,distance,Math.round(6*robotTurn));
   break;
  }
  if(motion.matches)request=requestAnimationFrame(draw);
 }
 draw(epoch);
 if(zoomed)updateZoom();
}
if(!art){sheet.src='/wednesday/traveler.png';arms.src='/wednesday/arms.png';}
const images=Promise.all([...(art?[atlas.decode()]:[sheet.decode(),arms.decode(),turnSheet.decode()]),botSheet.decode(),rear.decode()]);
let deadline;
const timeout=new Promise((_,reject)=>{
 deadline=setTimeout(()=>reject(new Error('Walk image timeout')),12000);
});
window.weeklyWalkReady=Promise.race([images,timeout]).finally(()=>clearTimeout(deadline)).then(()=>{
 // Render both first frames before replacing either fallback sprite.
 begin();
 companion.closest('.f1').style.zIndex='7';
 companion.replaceWith(robot);
 figure.style.cssText='position:relative;background:none';
 figure.append(canvas);
 motion.addEventListener('change',begin);
 new ResizeObserver(()=>{if(width!==road.clientWidth)begin()}).observe(road);
});
})();
