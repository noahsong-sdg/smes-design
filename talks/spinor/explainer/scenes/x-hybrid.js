// Scene 7.5: hybrid SMES + supercap split by frequency. Numbers from workstreams/hybrid.md (revised study).
(()=>{
// Iteration 5 stage: one big free-area box, act texture (far layer), vignette, ledger bars, rim-lit lines, floor shadow.
const ST=(()=>{const ACT=2;
 const box=()=>{if(narrow())return{x:20,y:H*.2,w:W-40,h:H*.31};const x=L().x,y=Math.max(190,H*.24);return{x,y,w:Math.max(320,Math.min(W-560-x,720)),h:Math.max(260,Math.min(H*.86-y-34,520))}};
 function bg(T){const R=box(),n=narrow(),px=Math.sin(T*.07)*5,x0=R.x-24,x1=R.x+R.w+24,y0=R.y-36,y1=R.y+R.h+40;
  // dark-field lift behind the graphic
  const cx=R.x+R.w*.5,cy=R.y+R.h*.5,g=c.createRadialGradient(cx,cy,0,cx,cy,Math.max(R.w,R.h)*.75);g.addColorStop(0,ACT===2?'rgba(214,206,186,.035)':'rgba(120,170,150,.035)');g.addColorStop(1,'rgba(0,0,0,0)');c.fillStyle=g;c.fillRect(0,0,W,H);
  c.save();c.beginPath();c.rect(x0,y0,x1-x0,y1-y0);c.clip();
  if(ACT===2){// ledger paper: thin ruled lines and a double margin rule, drifting a little (far layer)
   c.strokeStyle='#8a908d';c.lineWidth=.5;c.globalAlpha=.07;c.beginPath();for(let y=y0+((px+300)%28);y<y1;y+=28){c.moveTo(x0,y);c.lineTo(x1,y)}c.stroke();
   c.globalAlpha=.16;c.beginPath();c.moveTo(R.x-14+px*.3,y0);c.lineTo(R.x-14+px*.3,y1);c.moveTo(R.x-10+px*.3,y0);c.lineTo(R.x-10+px*.3,y1);c.stroke();
  }else{// instrument: fine reticle grid, major divisions, sweeping phosphor line
   c.strokeStyle='#8a908d';c.lineWidth=.5;const sp=n?16:22;c.globalAlpha=.045;c.beginPath();
   for(let x=R.x+(px%sp);x<x1;x+=sp){c.moveTo(x,y0);c.lineTo(x,y1)}for(let y=R.y;y<y1;y+=sp){c.moveTo(x0,y);c.lineTo(x1,y)}c.stroke();
   c.globalAlpha=.09;c.beginPath();for(let x=R.x+(px%sp);x<x1;x+=sp*5){c.moveTo(x,y0);c.lineTo(x,y1)}for(let y=R.y;y<y1;y+=sp*5){c.moveTo(x0,y);c.lineTo(x1,y)}c.stroke();
   const sx=x0+((T*.06)%1)*(x1-x0),sg=c.createLinearGradient(sx-60,0,sx,0);sg.addColorStop(0,'rgba(61,255,154,0)');sg.addColorStop(1,'rgba(61,255,154,.05)');c.globalAlpha=1;c.fillStyle=sg;c.fillRect(sx-60,y0,60,y1-y0);
  }
  c.restore();c.globalAlpha=1;
  if(ACT===3){// crosshair corner brackets
   const L2=n?10:16,cr=[[x0,y0,1,1],[x1,y0,-1,1],[x0,y1,1,-1],[x1,y1,-1,-1]];cr.forEach(([x,y,sx,sy])=>line([[x+sx*L2,y],[x,y],[x,y+sy*L2]],'#8a908d',.45,1))}}
 function vig(){const g=c.createRadialGradient(W*.42,H*.46,Math.min(W,H)*.35,W*.42,H*.46,Math.hypot(W,H)*.62);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.42)');c.fillStyle=g;c.fillRect(0,0,W,H)}
 // ledger bar: a filled bar cut into thin coin-edge slices, with a lit top edge
 function bar(x,y,w,h,col,a){if(a<=0||Math.abs(w)<.5||h<=0)return;const x0=Math.min(x,x+w),aw=Math.abs(w);c.globalAlpha=Math.min(1,a)*.82;c.fillStyle=col;c.fillRect(x0,y,aw,h);
  c.globalAlpha=Math.min(1,a)*.35;c.fillStyle='#000';const st=h>w&&w<40?Math.max(4,h/40):Math.max(4,aw/40);if(h>aw&&aw<60){for(let yy=y+h-st;yy>y;yy-=st)c.fillRect(x0,yy,aw,.8)}else{for(let xx=x0+st;xx<x0+aw;xx+=st)c.fillRect(xx,y,.8,h)}
  c.globalAlpha=Math.min(1,a);c.fillStyle='#ffffff';c.globalAlpha=Math.min(1,a)*.35;c.fillRect(x0,y,aw,1);c.globalAlpha=1}
 // rim-lit line: wide faint halo plus the crisp stroke
 function rim(pts,col,a,lw=1.4){line(pts,col,a*.12,lw+5);line(pts,col,a*.25,lw+2);line(pts,col,a,lw)}
 // soft floor shadow and light pool under an object
 function floor(cx,cy,rx,ry,a){if(a<=0)return;c.save();c.translate(cx,cy);c.scale(1,ry/rx);const g=c.createRadialGradient(0,0,0,0,0,rx);g.addColorStop(0,'rgba(200,210,205,.09)');g.addColorStop(.55,'rgba(120,130,125,.04)');g.addColorStop(1,'rgba(0,0,0,0)');c.globalAlpha=Math.min(1,a);c.fillStyle=g;c.fillRect(-rx,-rx,2*rx,2*rx);c.restore();c.globalAlpha=1}
 // a label tied to a part: leader + text; the part lights (returns glow strength) while the label is fresh
 function tag(s,ax,ay,tx,ty,col,a,al='left',sz=13,font){if(a<=0)return;line([[ax,ay],[tx+(al==='left'?-4:al==='right'?4:0),ty-5]],'#5b615e',a,1);dot(ax,ay,2,col,a);txt(s,tx,ty,col,al,sz,a,font)}
 const wrap=d=>T=>{bg(T);d(T);vig()};
 return{box,bg,vig,bar,rim,floor,tag,wrap}})();
const AX='#5b615e',GR='#8a908d',AC=B,MI="'Michroma',sans-serif",JM="'JetBrains Mono',monospace";
const hyR=()=>ST.box();
const N=240,RAW=[...Array(N+1)].map((_,i)=>P(i/N*6)),SLOW=[...Array(N+1)].map((_,i)=>SL(i/N*6));
const HYK={i:0};const SPL=['0.03','0.1','0.3','1','3'],SLW=[1.8,4.7,9.2,13.8,15.9],FST=[16.7,16.3,15.2,13.0,10.1],
 ES=[7.0,12.6,16.8,19.2,19.6],EF=[17.1,13.2,8.4,3.7,1.4],
 HA=[1.98,2.37,2.99,3.65,3.38],HB=[2.77,4.29,5.31,5.61,4.48],IA=[1.68,1.54,1.54,1.88,1.83];
function hyAx(R,title,xl,a){txt(title,R.x,R.y-10,INK,'left',14,a);const px=R.x+40,py=R.y+8,pw=R.w-48,ph=R.h-44;
 line([[px,py],[px,py+ph],[px+pw,py+ph]],AX,a,1);txt(xl,px+pw,py+ph+34,AX,'right',13,a);return{px,py,pw,ph}}
function hyBars(A,a,lo,hi,top,colLo,colHi,t0){const gw=A.pw/5,bw=Math.min(48,gw*.36),Y=v=>A.py+A.ph*(1-v/top);
 SPL.forEach((s,i)=>{const t=cl((a*1.6)-i*.12),x=A.px+gw*(i+.5);ST.bar(x-bw/2,Y(lo[i]*t),bw,Y(0)-Y(lo[i]*t),colLo,t);
  ST.bar(x-bw/2,Y((lo[i]+hi[i])*t),bw,Y(lo[i]*t)-Y((lo[i]+hi[i])*t),colHi,t);txt(s,x,A.py+A.ph+16,AX,'center',13,t)});return{Y,gw,bw}}
// ---- beat 0: a live first-order split of the modelled S1 site trace ----
// P = site power minus its 20-minute mean (what a whole-site store would carry). P_slow is a first-order low-pass at
// f_split, P_fast = P − P_slow. Recomputed over all 4,800 samples (4 Hz, 1,200 s) whenever f_split moves.
const HY={f:.1,key:-1,P:null,S:null,F:null,mx:[0,0,0]};
function hyRun(){const t=SIM.trace('S1');if(!t)return false;if(HY.key===HY.f&&HY.P)return true;HY.key=HY.f;const n=t.lo.length,dt=1/t.lo_hz,m=t.lo.reduce((s,v)=>s+v,0)/n;
 const P=new Float32Array(n),S=new Float32Array(n),F=new Float32Array(n),al=dt/(1/(2*Math.PI*HY.f)+dt);let y=0;
 for(let i=0;i<n;i++){P[i]=t.lo[i]-m;y+=al*(P[i]-y);S[i]=y;F[i]=P[i]-y}
 const mx=a=>a.reduce((s,v)=>Math.max(s,Math.abs(v)),0);Object.assign(HY,{P,S,F,mx:[mx(P),mx(S),mx(F)],label:t.label,hz:t.lo_hz});return true}
function hyLive(T,R,n,fs){const a=k(0,0,1);if(!window.SIM||!hyRun()){txt('trace not loaded',R.x,R.y,GR,'left',fs,a);return}
 const win=300*HY.hz,N=600,X=i=>R.x+R.w*i/N,hh=(R.h-90)/3,sc=hh*.45/Math.max(1,HY.mx[0]),cur=Math.floor((T*25*HY.hz/4)%win);
 txt(HY.label+', first 300 s',R.x,R.y-10,INK,'left',13,a);
 [[HY.P,INK,'P, the whole swing',0],[HY.S,GR,'P_slow',1],[HY.F,AC,'P_fast',2]].forEach(([arr,col,lab,r])=>{const y0=R.y+20+hh*(r+.5),pts=[];
  for(let i=0;i<=N;i++)pts.push([X(i),y0-arr[Math.floor(i*win/N)]*sc]);line([[R.x,y0],[R.x+R.w,y0]],'#1d201f',a,1);line(pts,col,a,r?1.4:1);
  txt(lab+'  max '+HY.mx[r].toFixed(2)+' MW',R.x,y0-hh*.42,col===INK?MU:col,'left',fs,a,JM);dot(X(cur*N/win),y0-arr[cur]*sc,3,col,a)});
 const sum=HY.mx[1]+HY.mx[2],ty=R.y+20+hh*3+14;
 txt('max P_slow + max P_fast = '+sum.toFixed(2)+' MW  ≥  max P = '+HY.mx[0].toFixed(2)+' MW',R.x,ty,sum>=HY.mx[0]-1e-9?G:Rd,'left',n?11:14,a,JM);
 GAP.knob('hy_f',{x:R.x,y:ty+40,w:n?R.w:R.w*.6,label:'split frequency f_split',min:.005,max:1.5,log:true,get:()=>HY.f,set:v=>HY.f=v,fmt:v=>(v<.1?v.toFixed(3):v.toFixed(2))+' Hz',a:a*k(0,1,1.8),col:AC});
 // stereo: slow part on the left as a low hum, fast part on the right as a higher buzz, loudness from the cursor
 AUD.tone('hy_slow',{f:70+20*HY.S[cur]/Math.max(.1,HY.mx[0]),g:.08*Math.abs(HY.S[cur])/Math.max(.1,HY.mx[0]),type:'sine',pan:-.9});
 AUD.tone('hy_fast',{f:320+120*HY.F[cur]/Math.max(.1,HY.mx[0]),g:.08*Math.abs(HY.F[cur])/Math.max(.1,HY.mx[0]),type:'triangle',pan:.9})}
function draw(T){const n=narrow(),R=hyR(),fs=13;
 if(b===0){hyLive(T,R,n,fs);return}
 // beat 1: what the filter does, by frequency
 if(b===1){const a=k(1,0,1.2),A=hyAx(R,'share of each wiggle sent to each store','frequency (log), Hz',a),sw=k(1,.6,2.6),
   fsx=.5+.08*Math.sin(T*.4)*sw,F=u=>10**(-2+u*3),Y=v=>A.py+A.ph*(1-v);
  const ls=[],lf=[];for(let i=0;i<=100;i++){const u=i/100,r=F(u)/F(fsx);if(u<=sw){ls.push([A.px+u*A.pw,Y(1/Math.sqrt(1+r*r))]);lf.push([A.px+u*A.pw,Y(r/Math.sqrt(1+r*r))])}}
  ['0','0.5','1'].forEach((s,i)=>txt(s,A.px-6,Y(i/2)+4,AX,'right',fs,a));['0.01','0.1','1','10'].forEach((s,i)=>txt(s,A.px+A.pw*i/3,A.py+A.ph+16,AX,'center',fs,a));
  if(ls.length>1){line(ls,GR,a,1.8);line(lf,AC,a,1.8)}
  const la=k(1,2.4,3.2),xs=A.px+fsx*A.pw;c.setLineDash([3,4]);line([[xs,A.py],[xs,A.py+A.ph]],INK,la*.6,1);c.setLineDash([]);
  dot(xs,Y(Math.SQRT1_2),3.5,INK,la);txt('f_split: each gets 71 %',xs+8,Y(Math.SQRT1_2)-10,INK,'left',fs,la);
  txt('slow store',A.px+8,Y(1)+16,GR,'left',fs,la);txt('fast store',A.px+A.pw-4,Y(1)+16,AC,'right',fs,la)}
 // beat 2: energy divides between the parts
 if(b===2){const a=k(2,0,1.5),A=hyAx(R,'energy each part must hold, MJ','split frequency, Hz',a),{Y}=hyBars(A,a,ES,EF,26,GR,AC);
  [0,13,26].forEach(v=>txt(String(v),A.px-6,Y(v)+4,AX,'right',fs,a));
  const la=k(2,2,2.8),x0=A.px+A.pw*.1;line([[x0,Y(ES[0])],[x0+22,Y(ES[0])]],GR,la,1);
  txt('slow part',A.px+A.pw*.1+26,Y(ES[0])+4,GR,'left',fs,la);txt('fast part',A.px+A.pw*.1+26,Y(ES[0]+EF[0])+16,AC,'left',fs,la);
  txt('the energy trades off cleanly',A.px+A.pw,narrow()?A.py-40:A.py-14,INK,'right',fs,la)}
 // beat 3: power does not divide
 if(b===3){const a=k(3,0,2.5),A=hyAx(R,'peak power of each part, MW','split frequency, Hz',a),{Y,gw,bw}=hyBars(A,a,SLW,FST,34,GR,AC);
  [0,17,34].forEach(v=>txt(String(v),A.px-6,Y(v)+4,AX,'right',fs,a));
  line([[A.px,Y(17)],[A.px+A.pw,Y(17)]],INK,a,1);{c.save();c.font=fs+'px sans-serif';const tw=c.measureText('17 MW alone').width*1.35+12;c.globalAlpha=a*.85;c.fillStyle='#0b0d0c';c.fillRect(A.px+gw-tw/2,Y(17)-6-fs*1.3,tw,fs*1.6);c.restore()}txt('17 MW alone',A.px+gw,Y(17)-6,INK,'center',fs,a);
  const la=k(3,2.6,3.4),x=A.px+gw*3.5+bw/2+6;line([[x,Y(26.8)],[x+14,Y(26.8)]],INK,la,1);line([[x+14,Y(26.8)],[x+14,Y(17)],[x,Y(17)]],INK,la,1);
  txt('13.8 + 13.0 = 26.8',n?A.px+A.pw:A.px+gw*3.5,Y(30.5),INK,n?'right':'center',fs,la,JM)}
 // beat 4: every split costs more
 if(b>=4){const a=k(4,0,1.5),d=k(4,.6,3),id=b===5?k(5,0,2):0,A=hyAx(R,'extra cost over pure supercaps, $M','split frequency, Hz',a),X=i=>A.px+A.pw*(i+.5)/5,Y=v=>A.py+A.ph*(1-v/6);
  [0,2,4,6].forEach(v=>txt(String(v),A.px-6,Y(v)+4,AX,'right',fs,a));SPL.forEach((s,i)=>txt(s,X(i),A.py+A.ph+16,AX,'center',fs,a));
  line([[A.px,Y(1.64)],[A.px+A.pw,Y(1.64)]],GR,a,1);txt('pure SMES +1.64',A.px+A.pw,Y(1.64)+18,MU,'right',fs,a);
  const cut=4*d,pl=(arr,col,al,lw)=>{const p=arr.map((v,i)=>[X(i),Y(v)]).filter((_,i)=>i<=cut+.001);if(p.length>1)line(p,col,al,lw);p.forEach(q=>dot(q[0],q[1],2.5,col,al))};
  pl(HB,GR,a*(1-.5*id),1.2);pl(HA,AC,a*(1-.6*id),1.6);
  if(d>=1){txt('SMES slow',X(4)+16,Y(HB[4])+4,MU,'left',fs,a*(1-.5*id));txt('SMES fast',X(4)+16,Y(HA[4])+4,AC,'left',fs,a*(1-id))}
  if(id>0){const p=IA.map((v,i)=>[X(i),Y(v)]);p.forEach((q,i)=>{const t=cl(id*2-i*.2);line([[q[0],Y(HA[i])],[q[0],mix(Y(HA[i]),q[1],t)]],AC,.5*t,1)});
   line(p,AC,id,2);p.forEach(q=>dot(q[0],q[1],3,AC,id));txt('ideal controller',X(1),Y(.9),AC,'center',fs,k(5,1.6,2.4))}
  if(d>=1){const i=HYK.i;{const q=b===5?IA[i]:HA[i];c.globalAlpha=a;c.strokeStyle=INK;c.lineWidth=1.2;c.beginPath();c.arc(X(i),Y(q),7,0,6.283);c.stroke();c.globalAlpha=1}GAP.knob('hySp',{x:A.px,y:A.py+A.ph+62,w:Math.min(260,A.pw*.6),label:'split frequency',min:0,max:4,get:()=>HYK.i,set:v=>HYK.i=Math.round(v),fmt:v=>SPL[Math.round(v)]+' Hz',a,col:INK});
   txt('at '+SPL[i]+' Hz: '+(b===5?'ideal +$'+IA[i].toFixed(2):'SMES fast +$'+HA[i].toFixed(2))+'M',A.px,A.py+A.ph+100,INK,'left',fs,a,"'JetBrains Mono',monospace")}}}
scene(10.9,{t:'A hybrid store',d:ST.wrap(draw),beats:[
 {i:true,h:'why not use both?',p:'We can split the swing with a filter, slow wiggles to one store and fast ones to the other. Drag the split. Wherever you set it, the two peaks add up to more than the peak they share. Press s to hear the split, slow left, fast right.',e:'max|P_slow| + max|P_fast| ≥ max|P|',f:['two','stores, one DC link'],n:'Computed live: a first-order low-pass, the simplest filter, whose pass-through falls off as 1/f past the split (the same filter ws_hybrid.py uses), runs over the modelled site trace S1 (one big sync job, 4 Hz, 1,200 s, exported from the src generator into live/traces.js), with P taken as site power minus its 20-minute mean. The inequality is the triangle inequality, so it holds for every split; how much it overshoots is the computed part. Caveats: this trace and its mean-removed P stand in for the hybrid study’s duty, so its MW differ from the 17 MW of the table beats; at 4 Hz the trace has no content above 2 Hz.'},
 {h:'what the filter actually does',p:'A first-order filter does not cut cleanly. Below the split the slow store takes almost everything, above it the fast one does, and at f_split each sees 71 %.',e:'|H_slow| = 1 / √(1 + (f/f_split)²)',f:['71 %','each at f_split'],n:'Both stores share the middle. Textbook first-order low-pass and its complement; the curves are exact shapes, the sweep of f_split is for show.'},
 {h:'energy splits nicely',p:'Raise the split and energy moves from the fast store to the slow one, from 17.1 MJ at 0.03 Hz to 1.4 MJ at 3 Hz. Promising so far.',e:'E_slow + E_fast ≈ 21 to 26 MJ',f:['17 → 1.4','MJ in the fast part'],n:'Each store only has to hold its share. Energy per part at each split from the hybrid workstream table. Model results.'},
 {h:'the power refuses to split',p:'Power is another story. At a 1 Hz split the parts peak at 13.8 and 13.0 MW, so we buy 26.8 MW of converters for a 17 MW job.',e:'P_fast + P_slow > P_total',f:['E/P ≈ 1 s','power-dominated duty'],n:'This duty holds only about one second of energy per unit of power. Slow / fast peak MW from the hybrid workstream at each split; the reference line is about 17 MW. Model results. Converters are the largest cost, so this sets the outcome.'},
 {i:true,h:'every split costs more',p:'Every hybrid costs $2.0M to $5.6M more than supercaps alone. SMES on the fast part comes closest, which fits its no-wear strength, and it still loses by about $2M.',e:'gap(best hybrid) = +$1.98M',f:['+$2.0M','best hybrid'],n:'Central prices: pure SMES $12.56M (ws_hybrid uses the earlier 10 kV coil, before voltage costs were counted; the headline coil is $12.63M), pure supercap $10.92M (supercap with its wear inputs at their centre, so $0.08M below the headline’s $11.00M wear-model median); the hybrid is credited the duplicated grid-inverter rating and one controls package. At each split (0.03, 0.1, 0.3, 1, 3 Hz) the peaks are 1.8 + 16.7, 4.7 + 16.3, 9.2 + 15.2, 13.8 + 13.0 and 15.9 + 10.1 MW, and the hybrid with SMES on the fast part costs +$1.98M, +$2.37M, +$2.99M, +$3.65M and +$3.38M; with SMES on the slow part +$2.77M, +$4.29M, +$5.31M, +$5.61M and +$4.48M. Caveats: supercap part priced at the centre of its wear inputs.'},
 {h:'even a perfect controller loses',p:'Even a perfect controller that never lets the peaks add leaves the hybrid $1.5M above supercaps, because we pay two sets of fixed costs. Last, we question the framing itself.',e:'gap(ideal) ≥ +$1.54M',f:['+$1.54M','ideal-controller bound'],n:'The ideal hybrid is no cheaper than pure SMES. Hybrids pay when the slow part is energy-heavy and cheap, like a battery for minutes. Ideal bound scales each part so peaks sum exactly to the total, with one controls package. Battery-plus-supercap is the Mohammadi et al. design, a different question.'}]});
})();
