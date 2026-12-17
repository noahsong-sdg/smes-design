// PRED: ask the reader to guess before a reveal. PRED.ask draws a draggable slider inside a beat; Enter or the
// "lock" button locks it. Guesses persist in localStorage as swing.pred.<id>. A beat with q:'id' will not advance
// until that guess is locked (pressing next twice skips). PRED.reveal animates guess -> truth and shows the error.
(function(){
const P={},spec={},act={},hit={},rev={},vis={},KEY='swing.pred.';
const rd=id=>STATE.ls.get(KEY+id,null),wr=(id,o)=>STATE.ls.set(KEY+id,o);
const tv=s=>typeof s.truth==='function'?s.truth():s.truth;
const toU=(s,v)=>s.log?Math.log(v/s.min)/Math.log(s.max/s.min):(v-s.min)/(s.max-s.min);
const frU=(s,u)=>{u=Math.max(0,Math.min(1,u));return s.log?s.min*Math.pow(s.max/s.min,u):s.min+u*(s.max-s.min)};
const fmtv=(s,v)=>(s.fmt?s.fmt(v):(Math.abs(v)>=100?v.toFixed(0):Math.abs(v)>=10?v.toFixed(1):v.toPrecision(2)))+(s.unit?' '+s.unit:'');
let grab=null,ate=false,now=0;
const live=id=>performance.now()-(act[id]||0)<150;
const MONO="'JetBrains Mono',monospace",QW=460,QLH=22,refuse={};
const bare=(s,v)=>s.fmt?s.fmt(v):(Math.abs(v)>=100?v.toFixed(0):Math.abs(v)>=10?v.toFixed(1):v.toPrecision(2));
// wrap(str,maxw,font px): greedy word wrap measured with the canvas font txt() will use.
function wrap(str,maxw,px,font){c.font=px+'px '+font;const out=[];let ln='';for(const wd of String(str).split(/\s+/)){const t=ln?ln+' '+wd:wd;if(ln&&c.measureText(t).width>maxw){out.push(ln);ln=wd}else ln=t}if(ln)out.push(ln);return out}
const tsz=sz=>sz<18?Math.round(sz*(W<700?1.1:1.3)):sz;
// The reserved PRED slot (desktop): the track sits no lower than H-120, so the reveal line (y+52) clears the footer strip,
// and the track plus its lock link end left of the caption box. Scenes keep plots out of the band from slot().y-90 down.
const capL=()=>{const el=document.querySelector('.cap');return el?el.getBoundingClientRect().left:W-480};
P.slot=()=>{const x=L().x;return{x,y:H-120,w:Math.max(200,Math.min(420,capL()-150-x))}};
const fit=(x,y,w)=>{if(narrow())return[y,w];return[Math.min(y,H-120),Math.max(160,Math.min(w,capL()-150-x))]};
// ask(id,{q,unit,min,max,log,truth,fmt,x,y,w,a,signed,qw}): call every frame. Returns {guess,locked,touched}.
// The guess cannot lock until the handle has been touched; until the reveal beat a locked guess can be unlocked.
// signed:true reports the miss as "X off" plus whether the sign was right, never a % error.
P.ask=(id,o={})=>{const s=spec[id]=Object.assign(spec[id]||{},o),a=o.a??1;act[id]=performance.now();
 // a stored record means the reader has dragged (ask only writes on a drag; scenes with their own widgets write on drag too)
 let r=rd(id);const stored=!!r,nw=narrow(),x=o.x??L().x;let w=o.w??Math.min(nw?W-2*x:420,W-x-24),y=o.y??H*(nw?.42:.56);[y,w]=fit(x,y,w);
 if(!r){r={guess:frU(s,s.start??.5),t:0,truth:tv(s),locked:false,touched:false};}
 const touched=stored;
 if(grab===id&&!r.locked){r.guess=frU(s,(M.x-x)/w);r.touched=true;wr(id,{...r,truth:tv(s)})}
 const u=toU(s,r.guess),hx=x+u*w,col=r.locked?G:INK;
 if(a<=.02)return{guess:r.guess,locked:!!r.locked,touched};
 if(a>=.5)vis[id]=performance.now();
 if(s.q){const qf='Newsreader,Georgia,serif',lines=wrap(s.q,Math.min(s.qw||QW,nw?W-2*x:QW),tsz(16),qf),y0=y-60-(lines.length-1)*QLH;
  lines.forEach((ln,i)=>txt(ln,x,y0+i*QLH,INK,'left',16,a,qf))}
 line([[x,y],[x+w,y]],'#5b615e',a,2);line([[x,y],[hx,y]],col,a*.8,2);
 for(let i=0;i<=4;i++)line([[x+i*w/4,y-3],[x+i*w/4,y+3]],'#5b615e',a,1);
 txt(bare(s,s.min),x,y+20,D,'left',11,a,MONO);txt(bare(s,s.max),x+w,y+20,D,'right',11,a,MONO);
 c.globalAlpha=a;c.fillStyle=r.locked?G:'#000';c.strokeStyle=col;c.lineWidth=1.6;c.beginPath();c.arc(hx,y,r.locked?6:(grab===id?8:7),0,6.2832);c.fill();c.stroke();c.globalAlpha=1;
 txt((r.locked?(r.dflt?'default locked  ':'your guess  '):touched?'':'drag  ')+fmtv(s,r.guess),Math.max(x,Math.min(x+w,hx)),y-14,touched?col:'#8a908d',hx>x+w*.7?'right':'left',14,a,MONO);
 const canUn=r.locked&&!r.revealed,rf=performance.now()-(refuse[id]||0)<1400;
 const lab=r.locked?(canUn?'locked · unlock':'locked'):touched?'lock ⏎':'drag first';
 const lc=r.locked?'#8a908d':touched?G:(rf?O:'#8a908d');
 c.font=tsz(12)+'px '+MONO;const bw=c.measureText(lab).width,bx=nw?x+w-bw:x+w+18,by=nw?y+30:y-12;
 txt(lab,bx,by+16,lc,'left',12,a,MONO);if(touched&&!r.locked||canUn)line([[bx,by+19],[bx+bw,by+19]],lc,a*.6,1);
 hit[id]={x,y,w,bx,by,bw};return{guess:r.guess,locked:!!r.locked,touched}};
// lock(id): returns true if locked. Refuses (and flashes "drag first") until the handle has been touched.
P.lock=id=>{const s=spec[id];if(!s)return false;const r=rd(id);if(r&&r.locked)return true;
 if(!r){refuse[id]=performance.now();window.AUD&&AUD.click(.12,400);return false}
 wr(id,{guess:r.guess,t:Date.now(),truth:tv(s),locked:true,touched:true});window.AUD&&AUD.click(.2,1200);return true};
// unlock(id): allowed until the reveal beat has shown this prediction.
P.unlock=id=>{const r=rd(id);if(r&&!r.revealed){wr(id,{...r,locked:false});return true}return false};
// lockDefault(id): the reader pressed next twice without guessing. Lock wherever the handle sits, marked dflt.
P.lockDefault=id=>{const s=spec[id];if(!s)return false;const r=rd(id);if(r&&r.locked)return true;
 wr(id,{guess:r?r.guess:frU(s,s.start??.5),t:Date.now(),truth:tv(s),locked:true,touched:!!r,dflt:true});window.AUD&&AUD.click(.15,800);return true};
P.isDefault=id=>!!(rd(id)||{}).dflt;
// hide(id): true while the answer to id should stay hidden (asked but not locked). Scenes gate answer text on it:
//   if(!PRED.hide('dE'))txt('N× no cancellation',...)   ·   beats may also carry pq:'caption before the lock' (core swaps it).
P.hide=id=>!P.locked(id);
P.touched=id=>!!rd(id);
P.get=id=>{const r=rd(id);return r?{guess:r.guess,t:r.t,truth:spec[id]?tv(spec[id]):r.truth}:null};
P.locked=id=>!!(rd(id)||{}).locked;
// shown(id): the slider was drawn at least half visible in the last 150 ms (the next-press gate counts only then).
P.shown=id=>performance.now()-(vis[id]||0)<150;
P.active=()=>Object.keys(act).find(id=>live(id)&&!P.locked(id))||null;
P.all=()=>{const o={};try{for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k.startsWith(KEY))o[k.slice(KEY.length)]=JSON.parse(localStorage.getItem(k))}}catch(e){}return o};
P.spec=id=>spec[id];
// err(id): {ratio, rel, diff, signOk} of the guess against the truth.
P.err=id=>{const g=P.get(id);if(!g||g.truth==null)return null;return{ratio:g.guess/g.truth,rel:(g.guess-g.truth)/Math.abs(g.truth||1),diff:g.guess-g.truth,signOk:Math.sign(g.guess)===Math.sign(g.truth)}};
// reveal(id,x,y,{w,a,dur}): call every frame on the reveal beat. Animates a marker from the guess to the truth.
// The guess label sits on the far side of the truth marker from the model readout, so they never overlap.
P.reveal=(id,x,y,o={})=>{const s=spec[id]||o.spec,g=rd(id),a=o.a??1;if(!s)return 0;
 if(g&&g.locked&&!g.revealed)wr(id,{...g,revealed:true});
 if(rev[id]==null||rev[id].pos!==pos)rev[id]={t0:T,pos};const p=ease(Math.min(1,(T-rev[id].t0)/(o.dur??1.4))),truth=tv(s);
 let w=o.w??Math.min(narrow()?W-2*x:420,W-x-24);[y,w]=fit(x,y,w);line([[x,y],[x+w,y]],'#5b615e',a,2);
 const tx=x+cl(toU(s,truth))*w;
 if(!g){txt('no guess locked',x,y-14,D,'left',13,a);dot(tx,y,6,G,a*p);txt(fmtv(s,truth),tx,y+22,G,'center',14,a*p,MONO);return p}
 const gx=x+cl(toU(s,g.guess))*w,mx=mix(gx,tx,p),gLeft=gx<tx||(gx===tx&&tx>x+w/2);
 // guess label above, extending away from the truth; model readout below, extending away from the guess
 dot(gx,y,5,'#8a908d',a);txt((g.dflt?'default  ':'you  ')+fmtv(s,g.guess),gx+(gLeft?4:-4),y-16,MU,gLeft?'right':'left',13,a,MONO);
 line([[gx,y],[mx,y]],O,a,2);dot(mx,y,6,p>=1?G:O,a);glow(mx,y,22,p>=1?G:O,a*.5);
 if(p>=1){txt('model  '+fmtv(s,truth),tx+(gLeft?-4:4),y+26,G,gLeft?'left':'right',14,a,MONO);
  const e=P.err(id),fa=a*cl((T-rev[id].t0-(o.dur??1.4))*3);let msg,good;
  if(s.signed){msg=fmtv(s,Math.abs(e.diff))+' off · '+(e.signOk?'sign right':'sign wrong');good=e.signOk&&Math.abs(e.rel)<.25}
  else{msg=Math.abs(e.rel)<.1?'within 10 %':s.log?(e.ratio>=1?'off by '+e.ratio.toFixed(1)+'× high':'off by '+(1/e.ratio).toFixed(1)+'× low'):'off by '+(e.rel>=0?'+':'')+(e.rel*100).toFixed(0)+' %';good=Math.abs(e.rel)<.25}
  txt(msg,x,y+52,good?G:O,'left',14,fa,MONO)}
 return p};
// pointer: grab a slider handle or the track; click the lock button. Swallow the click so the deck doesn't advance.
const cvs=document.getElementById('cv');
// Knobs (GAP.knob) take priority; a locked row only keeps its "unlock" link as a hit target, never its track.
function find(px,py){if(window.GAP&&GAP.hitAt&&GAP.hitAt(px,py))return null;
 for(const id in hit){if(!live(id))continue;const h=hit[id],lk=P.locked(id),r=lk&&rd(id);
 if(px>=h.bx&&px<=h.bx+h.bw&&py>=h.by&&py<=h.by+24&&(!lk||!r.revealed))return[id,'lock'];
 if(!lk&&px>=h.x-12&&px<=h.x+h.w+12&&Math.abs(py-h.y)<16)return[id,'track']}return null}
cvs.addEventListener('pointerdown',e=>{const f=find(e.clientX,e.clientY);ate=!!f;if(!f)return;
 if(f[1]==='lock'){if(P.locked(f[0]))P.unlock(f[0]);else P.lock(f[0])}else if(!P.locked(f[0])){grab=f[0];M.x=e.clientX}});
addEventListener('pointerup',()=>{grab=null});
addEventListener('click',e=>{if(ate&&e.target===cvs){e.stopImmediatePropagation();ate=false}},true);
requestAnimationFrame(function cur(){if(typeof M==="undefined"){requestAnimationFrame(cur);return}const f=M.x>=0&&find(M.x,M.y);if(grab||f)cvs.style.cursor=grab?'grabbing':f[1]==='lock'?'pointer':'grab';requestAnimationFrame(cur)});
window.PRED=P;
})();
