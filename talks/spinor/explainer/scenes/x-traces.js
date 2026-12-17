// Scene 10.1 (act IV): the six modelled site traces (scrub + hear) and every row of the 64 distinct
// real-trace cases (live/realtraces.js, exported from studies/economics/evidence/traces_*.json).
(()=>{
const trGr='#8a908d',trMono="'JetBrains Mono',monospace";
// load the exported real-trace rows (static local file, no network beyond the deck folder)
if(!window.REALTRACES&&!document.querySelector('script[data-x="realtraces"]')){const s=document.createElement('script');s.src='live/realtraces.js';s.dataset.x='realtraces';document.head.append(s)}
const trNames=['S1','S2','S3','S4','S5','S6'];
const st={sel:0,t:0,auto:true,lastBelow:false,N:16,nCache:{},curve:null,set:'sync20',hover:-1};
let me=null,act=false;
function trWatch(){if(typeof MODE==='undefined'){requestAnimationFrame(trWatch);return}const on=me&&SC[s]===me&&me.beats[b]&&me.beats[b].w;if(on!==act){act=on;MODE.wheel=!!on;cv.style.touchAction=on?'none':''}requestAnimationFrame(trWatch)}requestAnimationFrame(trWatch);
const take=()=>{const c0=M.click;M.click=null;return c0};
const axes=(x,y,w,h,a,yl,xl,lo,hi)=>{line([[x,y],[x,y+h],[x+w,y+h]],D,a,1);txt(yl,x,y-8,D,'left',12,a);txt(xl,x+w,y+h+18,D,'right',12,a);
 txt(String(hi),x-6,y+4,D,'right',12,a,trMono);txt(String(lo),x-6,y+h+4,D,'right',12,a,trMono)};
// ---------------- beat 0: scrub the six modelled traces
function b0(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.52),y0=H*(nw?.2:.22),h=H*(nw?.16:.2);
 const tr=SIM.trace(trNames[st.sel]);if(!tr){txt('live/traces.js not loaded',x,y0,Rd,'left',13,a);return}
 // wheel: scrub time; shift or horizontal wheel: change scenario; click a name to pick
 if(M.wheel){st.t=(st.t+M.wheel*.4+tr.dur)%tr.dur;st.auto=false;M.wheel=0}
 const ck=take();
 trNames.forEach((n,i)=>{const bx=x+i*(nw?w/6:62),by=y0;const hit=ck&&Math.abs(ck.x-(bx+20))<26&&Math.abs(ck.y-by+4)<14;if(hit){st.sel=i;AUD.click(.12,1200)}
  txt(n,bx,by,i===st.sel?O:D,'left',13,a,trMono);if(i===st.sel)line([[bx,by+5],[bx+22,by+5]],O,a,1)});
 if(st.auto)st.t=(st.t+1/60*12)%tr.dur;
 const py=y0+48,lo=6,hi=21,Y=v=>py+h-(v-lo)/(hi-lo)*h;
 axes(x,py,w,h,a,'site power, MW','time, 0 to 1200 s',lo,hi);
 const pts=[];for(let i=0;i<tr.lo.length;i+=2)pts.push([x+i/tr.lo.length*w,Y(tr.lo[i])]);line(pts,trGr,a*.8,1);
 const px=x+st.t/tr.dur*w,pv=tr.at(st.t);line([[px,py],[px,py+h]],O,a*.6,1);dot(px,Y(pv),3.5,O,a);
 txt(tr.label,x,py+h+40,MU,'left',13,a);
 // zoom: 10 s window around the playhead, read from the same lo series (4 Hz) and the 50 Hz hi window if inside it
 const zy=py+h+(nw?84:92),zh=H*(nw?.14:.17),span=12;line([[x,zy],[x,zy+zh],[x+w,zy+zh]],D,a,1);
 txt('12 s around the playhead',x,zy-8,D,'left',12,a);const zp=[];
 for(let i=0;i<=240;i++){const t=st.t-span/2+i/240*span;const inHi=t>=tr.hi_t0&&t<=tr.hi_t0+tr.hi.length/tr.hi_hz;
  const v=t<0||t>tr.dur?null:(inHi?tr.atHi(t-tr.hi_t0):tr.at(t));if(v!=null)zp.push([x+i/240*w,zy+zh-(v-lo)/(hi-lo)*zh])}
 line(zp,O,a,1.4);line([[x+w/2,zy],[x+w/2,zy+zh]],INK,a*.25,1);
 // audio: power -> pitch; a click each time the power drops through the mean (each dip)
 AUD.tone('trP',{f:110+22*(pv-lo),g:.05,type:'triangle'});const below=pv<tr.mean;if(below&&!st.lastBelow)AUD.click(.18,900);st.lastBelow=below}
// ---------------- beat 2: every real-trace row
const setNames={sync20:'lockstep, 20 yr',sync40:'lockstep, 40 yr',jitter20:'32 groups ±50 ms',indep20:'independent phases'};
function b2(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.52),y0=H*(nw?.2:.22),RT=window.REALTRACES;
 if(!RT){txt('loading live/realtraces.js',x,y0,D,'left',13,a);return}
 const ck=take(),keys=Object.keys(setNames);
 keys.forEach((kk,i)=>{const bx=x+(nw?(i%2)*w/2:i*w/4),by=y0+(nw?Math.floor(i/2)*20:0);if(ck&&ck.x>bx-4&&ck.x<bx+w/4-8&&Math.abs(ck.y-by+4)<11){st.set=kk;AUD.click(.1,1400)}
  txt(setNames[kk],bx,by,kk===st.set?O:D,'left',12,a)});
 const S=RT.sets[st.set],rows=S.rows,py=y0+(nw?56:40),h=H*(nw?.3:.44),gw=w;
 // one fixed range over every set's rows, so switching sets keeps the axes still and the clouds compare by eye
 let e0=1e9,e1=-1e9,p0=1e9,p1=-1e9;keys.forEach(kk=>RT.sets[kk].rows.forEach(r=>{e0=Math.min(e0,r[2]);e1=Math.max(e1,r[2]);p0=Math.min(p0,r[3]);p1=Math.max(p1,r[3])}));
 const pe=Math.max(.5,(e1-e0)*.06),pp=Math.max(.5,(p1-p0)*.06);e0=Math.max(0,Math.floor(e0-pe));e1=Math.ceil(e1+pe);p0=Math.max(0,Math.floor(p0-pp));p1=Math.ceil(p1+pp);
 const X=e=>x+(e-e0)/(e1-e0)*gw,Y=p=>py+h-(p-p0)/(p1-p0)*h;
 line([[x,py],[x,py+h],[x+gw,py+h]],D,a,1);txt('peak power the store must give, MW',x,py-8,D,'left',12,a);txt('energy swing, MJ',x+gw,py+h+34,D,'right',12,a);
 txt(String(p1),x-6,py+4,D,'right',12,a,trMono);txt(String(p0),x-6,py+h-2,D,'right',12,a,trMono);txt(String(e0),x,py+h+20,D,'center',12,a,trMono);txt(String(e1),x+gw,py+h+18,D,'center',12,a,trMono);
 let best=-1,bd=1e9,w0n=0,w1n=0;
 rows.forEach((r,i)=>{const px=X(r[2]),pyy=Y(r[3]),g1=r[4][1]-r[5][1];if(r[4][0]<r[5][1])w0n++;if(g1<0)w1n++;
  const d=Math.hypot(M.x-px,M.y-pyy);if(d<bd){bd=d;best=i}
  const col=g1<0?G:O,rr=nw?3:4.5;if(r[1])dot(px,pyy,rr,col,a*.85);else{c.globalAlpha=a*.85;c.strokeStyle=col;c.lineWidth=1;c.beginPath();c.arc(px,pyy,rr,0,6.283);c.stroke();c.globalAlpha=1}});
 // faint zoom inset for a set that sits in one corner of the shared range (the independent-phases set)
 {let a0=1e9,a1=-1e9,b0=1e9,b1=-1e9;rows.forEach(r=>{a0=Math.min(a0,r[2]);a1=Math.max(a1,r[2]);b0=Math.min(b0,r[3]);b1=Math.max(b1,r[3])});
  if(!(bd<12)&&(a1-a0)<(e1-e0)*.35&&(b1-b0)<(p1-p0)*.35){a0=Math.floor(a0);a1=Math.ceil(a1);b0=Math.floor(b0);b1=Math.ceil(b1);const ix=x+18,iy=py+44,iw=gw*.3,ih=h*.32,IX=e=>ix+(e-a0)/(a1-a0)*iw,IY=q=>iy+ih-(q-b0)/(b1-b0)*ih;
   c.globalAlpha=a*.6;c.fillStyle='#000';c.fillRect(ix-4,iy-4,iw+8,ih+8);c.globalAlpha=1;line([[ix,iy],[ix,iy+ih],[ix+iw,iy+ih]],D,a*.6,1);
   txt('zoom: '+a0+' to '+a1+' MJ, '+b0+' to '+b1+' MW',ix,iy-8,D,'left',12,a*.8,trMono);
   line([[X(a0),Y(b1)],[X(a1),Y(b1)],[X(a1),Y(b0)],[X(a0),Y(b0)],[X(a0),Y(b1)]],D,a*.5,1);
   rows.forEach(r=>{const col=r[4][1]-r[5][1]<0?G:O;dot(IX(r[2]),IY(r[3]),2.5,col,a*(r[1]?.6:.3))})}}
 if(bd<12&&best>=0){const r=rows[best],px=X(r[2]),pyy=Y(r[3]),ty=py+h+(nw?56:60);c.globalAlpha=a;c.strokeStyle=INK;c.lineWidth=1.2;c.beginPath();c.arc(px,pyy,(nw?3:4.5)+4,0,6.283);c.stroke();c.globalAlpha=1;
  txt('case '+(best+1)+'/'+rows.length+', caps '+(r[1]?'on':'off')+':  E '+r[2].toFixed(1)+' MJ  P '+r[3].toFixed(1)+' MW  SMES−SC '+((r[4][1]-r[5][1])<0?'−':'+')+'$'+Math.abs(r[4][1]-r[5][1]).toFixed(2)+'M',x,ty,INK,'left',13,a,trMono)}
 if(!(bd<12))txt('SMES wins at mf 1:  '+w1n+' / '+rows.length,x,py+h+(nw?56:60),w1n?G:INK,'left',nw?14:16,a,trMono);txt('filled: rack caps on,  ring: off',x,py+h+(nw?78:84),D,'left',12,a)}
// ---------------- beat 3: energy is the area of each dip, integrated on the modelled S1 trace
function b3(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.52),y0=H*(nw?.22:.24),tr=SIM.trace('S1');if(!tr)return;
 const h=H*(nw?.24:.38),yb=y0+22,dt=1/tr.hi_hz,n=tr.hi.length,lo=6,hi=21,Yv=v=>yb+h-(v-lo)/(hi-lo)*h,X=i=>x+i/n*w;
 const ref=tr.hi.reduce((p,q)=>Math.max(p,q),0),fill=k(2,.6,3.6),ie=Math.floor(n*fill);
 txt('modelled S1, 20 s at 50 Hz',x,y0-12,INK,'left',13,a);line([[x,yb],[x,yb+h],[x+w,yb+h]],D,a,1);
 txt(String(hi),x-6,yb+4,D,'right',12,a,trMono);txt(String(lo),x-6,yb+h+4,D,'right',12,a,trMono);txt('MW',x,yb-8,D,'left',12,a);txt('20 s',x+w,yb+h+18,D,'right',12,a);
 c.globalAlpha=a*.22;c.fillStyle=O;c.beginPath();c.moveTo(X(0),Yv(ref));let E=0;for(let i=0;i<=ie&&i<n;i++){c.lineTo(X(i),Yv(tr.hi[i]));E+=(ref-tr.hi[i])*dt}c.lineTo(X(Math.min(ie,n-1)),Yv(ref));c.fill();c.globalAlpha=1;
 line([[x,Yv(ref)],[x+w,Yv(ref)]],trGr,a*.7,1);const pts=[];for(let i=0;i<n;i++)pts.push([X(i),Yv(tr.hi[i])]);line(pts,O,a,1.3);
 let dips=0;for(let i=1;i<n;i++)if(tr.hi[i]<tr.mean&&tr.hi[i-1]>=tr.mean)dips++;
 txt('∫ (P_top − P) dt so far = '+E.toFixed(0)+' MJ over '+(ie*dt).toFixed(1)+' s',x,yb+h+(nw?38:42),MU,'left',13,a,trMono);
}
function draw(T){const a0=k(0,0,.7)*(1-k(1,0,.5)),a2=k(1,.2,.8)*(1-k(2,0,.5)),a3=k(2,.2,.8);
 if(a0>0)b0(T,a0);if(a2>0)b2(T,a2);if(a3>0)b3(T,a3)}
me={t:'Real traces',d:draw,beats:[
 {h:'six sites we modelled',p:'Act II’s verdict rests on modelled loads. Would real GPU traces change it? First, what we modelled. We never had a measured 20 MW site, so we built six from the generator: one big lockstep job, a fail and restart, faster iterations, four jobs, a checkpoint storm and 32 small jobs. Scroll to scrub and press s to hear the power as pitch, with a click at every dip.',e:'P(t) = Σ jobs × square-wave iteration shape',f:['S1–S6','modelled sites'],i:true,w:true,
  n:'Computed: curves are SIM.trace(S1..S6) from live/traces.js, exported by live/export_traces.py from src/smes/integrated/economics/ws_traces.py facility(scenarios()[name], seed=0). Summary stats: studies/economics/evidence/ws_traces.json. Caveats: these are modelled scenarios and were never measured; the iteration shape is the generator\'s parametric square wave because the measured node shape is not in the repo.'},
 {h:'64 real-trace cases, every one plotted',p:'Elsayed et al. (2026) measured GPU nodes and shared 32 distinct traces. We scaled each to a whole site with the rack capacitors off and on, which makes 64 cases, and priced both stores on every one. Hover a point to read it. At a realistic magnet build none favours SMES, so the act II verdict holds on real loads.',e:'SMES wins at mf 1:  0 / 64 in every scaling',f:['0/64','SMES wins at mf 1'],i:true,
  n:'Data: every point is a row of live/realtraces.js (live/export_realtraces.py), copied from studies/economics/evidence/traces_20.log (lockstep 20 yr costs; traces_20.json was overwritten by the old-mf rerun, its mf 0 made tape free), traces_40.json, traces_20_jitter.json, traces_20_indep.json; RESULTS.md "Real traces". Supercap at k 1.5, $12k/kWh. The traces: Elsayed et al. 2026, FigShare, licensed CC BY-NC-ND 4.0; we show only derived quantities (E, P, model costs). Data credit: Elsayed et al. 2026, FigShare, CC BY-NC-ND 4.0 (derived quantities only). H100 and B200 nodes, 20 ms, image generation and LLM training. The dataset lists some CSVs under two study folders, so its 42 files hold 32 distinct traces; the exporter keeps one row per file name and rack setting (84 rows → 64 cases). With tape free (mf 0) against the supercap at k 1.5, SMES wins 2 / 64 on lockstep 20 yr, 4 / 64 on lockstep 40 yr, 3 / 64 on 32 groups ±50 ms and 0 / 64 on independent phases. Caveats: costs are on older prices from the third audit, about $6M above the headline totals on both sides; one node shape is tiled across the whole site.'},
 {h:'why the real job is smaller',p:'The energy a store must give is the area of each dip below the top level. Watch the integral grow on the modelled S1 window: each square dip gives about 23 MJ. That is measured down from the window top. The split scene measured only the part above 1 Hz and found 1.7 MJ, so the two numbers answer different questions. The measured node traces have briefer dips, and their swings come out at 5 to 18 MJ.',e:'E = ∫ (P_top − P) dt',f:['area','sets the energy'],
  n:'Computed: the running integral of (max − P) dt over the SIM.trace(S1) 50 Hz window, in MJ (MW × s). Over the whole 20 s window the integral reaches 68 MJ across 3 dips, about 23 MJ per dip (total divided by dips seen). Caveats: the reference level here is the window maximum; the model sizes from its own split filter, so this shows the idea and the model sizes differently.'}]};
scene(10.1,me);
})();
