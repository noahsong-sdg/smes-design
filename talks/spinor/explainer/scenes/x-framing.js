// Scene 8.9: questioning the framing. Reframings, voltage matching, upstream smoothing, time, value of information.
(()=>{
// Iteration 5 stage: one big free-area box, act texture (far layer), vignette, ledger bars, rim-lit lines, floor shadow.
const ST=(()=>{const ACT=3;
 const box=()=>{if(narrow())return{x:20,y:H*.2,w:W-40,h:H*.31};const x=L().x,y=Math.max(190,H*.24);return{x,y,w:Math.max(320,Math.min(W-560-x,720)),h:Math.max(260,Math.min(H*.86-y-34,520))}};
 function bg(T){const R=box(),n=narrow(),px=0,x0=R.x-24,x1=R.x+R.w+24,y0=R.y-36,y1=R.y+R.h+40;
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
  }
  c.restore();c.globalAlpha=1}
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
const GR='#8a908d',AX='#5b615e',MI="'Michroma',sans-serif",JM="'JetBrains Mono',monospace";
const frRg=()=>ST.box();
const frR=(x,y,w,h,col,a)=>{if(a<=0||w<=0)return;c.globalAlpha=Math.min(1,a);c.fillStyle=col;c.fillRect(x,y,w,h);c.globalAlpha=1};
const frRows=[['800 V DC site',3.2,5.6],['GPUs smooth first',1.8,2.7],['hybrid band',2.0,5.6]];
function frFlow(pts,col,a,wd,sp,T){line(pts,col,a*.5,wd);const L2=[];let tot=0;for(let i=1;i<pts.length;i++){const d=Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]);L2.push(d);tot+=d}
 for(let j=0;j<6;j++){let s=((T*sp+j/6)%1)*tot,i=0;while(i<L2.length-1&&s>L2[i]){s-=L2[i];i++}const f=s/L2[i];dot(mix(pts[i][0],pts[i+1][0],f),mix(pts[i][1],pts[i+1][1],f),Math.max(1.5,wd*.6),col,a)}}
const fe={wd:1,key:'',r:null};
function frEvpi(T,R){const a=k(2,0,.8),{y:y0}=R,nw=narrow(),x=R.x+(nw?34:44),w=R.w-(nw?34:44);
 // the knob sits above the plot frame, its value printed by the knob itself
 GAP.knob('frWd',{label:'input range width, × today',min:.25,max:4,log:true,get:()=>fe.wd,set:v=>fe.wd=v,fmt:v=>v.toFixed(2)+'×',x:R.x,y:y0-(nw?40:52),w:Math.min(R.w,300),a,col:INK});
 const key=fe.wd.toFixed(3);if(key!==fe.key){fe.key=key;const bands=LIVE.bands.map(bd=>{const c0=bd.k==='magx'?1:LIVE.x0[bd.k],s=v=>c0*Math.pow(v/c0,fe.wd);return{...bd,lo:s(bd.lo),hi:s(bd.hi)}});
  const r=SIM.mc(3000,bands),m=r.draws.reduce((q,d)=>q+d.gap,0)/r.n,scNow=m>0,ev=r.draws.reduce((q,d)=>q+Math.max(0,scNow?-d.gap:d.gap),0)/r.n;fe.r={r,m,ev,scNow};AUD.click(.06,1800)}
 const{r,m,ev,scNow}=fe.r,py=y0+26,ph=R.h*(nw?.36:.46),lo=-4,hi=6,X=g=>x+(g-lo)/(hi-lo)*w,bins=new Float32Array(40);
 r.draws.forEach(d=>{const i=Math.floor((d.gap-lo)/(hi-lo)*40);if(i>=0&&i<40)bins[i]++});
 // y axis: share of draws per bin, top tick rounded up to a whole percent
 const mx=Math.max(...bins)/r.n,top=Math.max(.01,Math.ceil(mx*100)/100),Y=s=>py+ph-s/top*ph;
 line([[x,py],[x,py+ph],[x+w,py+ph]],AX,a,1);
 txt('share of draws',R.x,py-12,AX,'left',12,a);[0,top].forEach(s=>txt((s*100).toFixed(0)+' %',x-6,Y(s)+4,AX,'right',12,a,JM));
 bins.forEach((v,i)=>{const g=lo+(i+.5)/40*(hi-lo),bh=py+ph-Y(v/r.n);c.globalAlpha=a*.85;c.fillStyle=g<0?G:GR;c.fillRect(x+i*w/40+1,py+ph-bh,w/40-2,bh);c.globalAlpha=1});
 line([[X(0),py],[X(0),py+ph]],INK,a*.5,1);[-4,0,3,6].forEach(v=>txt(String(v),X(v),py+ph+16,AX,'center',12,a,JM));
 txt('20-yr gap, SMES − supercap, $M',x+w,py-12,AX,'right',12,a);
 txt('EVPI = $'+(ev>=1?ev.toFixed(2)+'M':(ev*1000).toFixed(0)+'k'),R.x,py+ph+(nw?44:48),G,'left',nw?15:18,a,JM)}
function draw(T){const R=frRg(),nw=narrow(),fs=13,{x,y:y0,w}=R;
 // beat 0: reframings as gap ranges against today's gap
 if(b===0){const a0=k(0,0,.8),lw=nw?0:150,px=x+lw,pw=w-lw-30,PX=v=>px+v/6*pw,rh=nw?50:R.h/4.2;
  txt('extra 20-year cost of SMES, $M',x,y0-10,INK,'left',14,a0);
  const yb=y0+20+3*rh;line([[px,yb],[px+pw,yb]],AX,a0,1);[0,2,4,6].forEach(v=>txt('+'+v,PX(v),yb+16,AX,'center',fs,a0));
  c.setLineDash([3,4]);line([[PX(1.6),y0+6],[PX(1.6),yb]],GR,a0,1);c.setLineDash([]);
  txt('today +1.6',PX(1.6),yb+34,GR,'center',fs,a0*k(0,.4,1.2));
  frRows.forEach((r,i)=>{const p=k(0,.6+i*.5,1.6+i*.5),yy=y0+20+i*rh+(nw?18:20);
   txt(r[0],nw?x:px-12,nw?yy-8:yy+8,GR,nw?'left':'right',fs,a0*p);
   frR(PX(r[1]),yy,(PX(r[2])-PX(r[1]))*p,nw?8:14,B,a0);if(p>.99){dot(PX(r[1]),yy+(nw?4:7),3,B,a0);line([[PX(r[1]),yy-6],[PX(r[1]),yy+(nw?14:20)]],INK,a0*.5,1);line([[PX(r[2]),yy-6],[PX(r[2]),yy+(nw?14:20)]],INK,a0*.5,1)}})}
 // beat 2: upstream smoothing shrinks both stores, but not the magnet's floor
 if(b===1){const a=k(1,0,1),s=k(1,.8,3),bx=x+(nw?50:120),bw=w-(nw?60:150),Sx=v=>bx+v/12*bw,rh=nw?34:R.h/5,yA=y0+30,yB=yA+rh*1.6;
  txt('20-year cost as upstream smoothing grows, $M',x,y0-10,INK,'left',14,a);
  const sc=mix(11.0,1.5,s),sm=mix(12.6,2.8,s);
  {const nr=narrow();txt('supercap',nr?bx:bx-10,nr?yA-6:yA+rh*.4,GR,nr?'left':'right',fs,a);txt('SMES',nr?bx:bx-10,nr?yB-6:yB+rh*.4,INK,nr?'left':'right',fs,a)}
  frR(bx,yA,Sx(sc)-bx,rh*.5,GR,a*.8);frR(bx,yB,Sx(sm)-bx,rh*.5,INK,a*.85);
  frR(bx,yB,Sx(1.5)-bx,rh*.5,B,a*k(1,2.6,3.4));
  txt(sc.toFixed(1),Sx(sc)+8,yA+rh*.4,GR,'left',fs,a,JM);txt(sm.toFixed(1),Sx(sm)+8,yB+rh*.4,INK,'left',fs,a,JM);
  const yS=yB+rh*1.6;txt('site swing left: '+Math.round(mix(100,10,s))+' %',bx,yS+10,GR,'left',fs,a);
  const la=k(1,3,3.8);line([[Sx(.75),yB+rh*.5],[Sx(.75),yS+34]],AX,la,1);txt('cryoplant and controls stay',Sx(.75)+6,yS+40,B,'left',fs,la)}
 // beat 3: time, falling supercap prices (2026, 2030, 2040 are model points)
 if(b===-2){const a1=k(2,0,.8),px=x+40,pw=w-(nw?90:130),ph=R.h-60,PX=yr=>px+(yr-2026)/14*pw,PY=v=>y0+8+(12-v)/14*ph;
  txt('100 MW NbTi lead over supercaps, $M',x,y0-10,INK,'left',14,a1);
  line([[px,y0+8],[px,PY(-2)],[px+pw,PY(-2)]],AX,a1,1);
  [0,5,10].forEach(v=>txt(String(v),px-8,PY(v)+4,AX,'right',fs,a1));[2026,2030,2040].forEach(yr=>txt(String(yr),PX(yr),PY(-2)+18,AX,'center',fs,a1));
  const p=k(2,.6,2.8),path=(vs,col,lw)=>{const yrs=[2026,2030,2040],ye=mix(2026,2040,p),pts=[[PX(2026),PY(vs[0])]];
    for(let i=1;i<3;i++){if(ye>=yrs[i])pts.push([PX(yrs[i]),PY(vs[i])]);else{const f=(ye-yrs[i-1])/(yrs[i]-yrs[i-1]);pts.push([PX(ye),PY(mix(vs[i-1],vs[i],f))]);break}}
    line(pts,col,a1,lw);pts.forEach(q=>dot(q[0],q[1],3,col,a1));return pts[pts.length-1]};
  const e1=path([11.1,9.5,6.2],B,1.8),e2=path([11.1,8.1,2.6],GR,1.2);
  const la=k(2,2.8,3.6)*a1;{const nr=narrow();txt('−3 %/yr: 6.2',nr?e1[0]:e1[0]+8,nr?e1[1]-12:e1[1]+4,B,nr?'right':'left',fs,la);txt('−6 %/yr: 2.6',nr?e2[0]:e2[0]+8,nr?e2[1]+22:e2[1]+4,GR,nr?'right':'left',fs,la)}txt('11.1 today',PX(2026)+8,PY(11.1)-10,INK,'left',fs,la)}
 // beat 3: live EVPI over input widths
 if(b===2)frEvpi(T,R);}
function valC(cx,cy,a){for(let i=0;i<5;i++){c.globalAlpha=a;c.strokeStyle=B;c.lineWidth=1;c.beginPath();c.ellipse(cx,cy-10+i*5,14,4,0,0,6.2832);c.stroke()}c.globalAlpha=1}
scene(11,{t:'Questioning the framing',d:ST.wrap(draw),beats:[
 {h:'what if we asked the wrong question?',p:'So far we took the problem as given: an AC site, one technology, and the cost of meeting the grid rule. Every reframing we tried makes SMES look worse.',e:'gap(800 V DC) = +$3.2M',f:['+$3.2M','800 V DC site'],n:'The given problem was an AC site, one technology and today’s prices. The 800 V DC result is in act II (where the magnet wins, choosing the voltage); how supercap prices fall over time is in the window closes (act II). Out of scope: this study prices the cost of compliance only. It counts no revenue from grid services such as fast frequency response, grid-forming capability, inertia or reserve sold back, and either store could earn some; we give no number because the study computed none. Also not modelled: supercap self-discharge and string balancing losses (a standing loss the cost model does not carry), and the SMES re-cool time after a dump (recharge alone is L·I/V ≈ 3.6 s). RESULTS.md "Questioning the framing". 800 V range runs to +$5.6M with a step-up stage; upstream smoothing +$1.8–2.7M; hybrids +$2.0–5.6M. Caveats: only a 10 kV DC bus with unstackable supercaps flips the result, and nobody is building one.'},
 {h:'what if the GPUs smooth first?',p:'If racks and GPUs take out most of the swing, both stores shrink. At 10 % of the swing SMES still loses by $1.3M, because its cryoplant and controls stay.',e:'SMES / supercap ≈ 1.9× at 10 % swing',f:['+$1.3M','at 10 % of the swing'],n:'At 10 % of today’s swing the supercap costs $1.5M. Upstream layers also remove the fastest content first, which is exactly what SMES is good at. source.md via RESULTS.md. Back-of-envelope: SMES at 10 % ≈ 1.5 + 1.3 = $2.8M; the 100 % end uses the headline $12.6M and $11.0M (ws_headline central, re-optimised SMES); the animation interpolates between the two ends.'},
 {h:'is more study worth it?',p:'Suppose a perfect study told us every input exactly before we chose. EVPI, the expected value of perfect information, is how much that study would save us on average: the money we lose in the draws where today\'s choice turns out wrong. Drag the width of the input ranges. With today\'s ranges it is small, and only much wider ranges make a measurement worth paying for.',e:'EVPI = E[cost of choosing now] − E[min(SMES, supercap)]',f:['EVPI','live from 3,000 draws'],i:true,
  n:'Green bars are draws where SMES is cheaper; with today\'s inputs the mean gap favours supercaps, so choosing now means supercaps. Computed live: SIM.mc(3000) over LIVE.bands (magnet cost ×0.5 to 2, chopper $/kVA, supercap $/kWh, DC-DC $/kVA, each log-uniform between the revised low and high cases), each band stretched geometrically about central by the width knob, priced with LIVE.eval. EVPI = E[max(0, −gap)] when the supercap is the choice now (else E[max(0, gap)]). Evidence: voi.py gives $31k on today\'s ranges (200 samples, RESULTS.md "Is more study worth it?") and bands.md $2.7M on very wide ranges. Caveats: the live version samples only four inputs and holds the supercap bank fixed, so it will not match voi.py exactly; information value cannot price a surprise outside the sampled ranges.'}]});
})();
