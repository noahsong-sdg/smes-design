// Scene 7.2: first-principles bounds. Numbers from RESULTS.md "First-principles bounds" and workstreams/physics.md.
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
const AX='#5b615e',GR='#8a908d',AC=G;
const box=()=>ST.box();
const FPK={m:3.29};const TR=[...Array(241)].map((_,i)=>P(i/240*6));
function fpAxes(R,title,xl,yl,a){txt(title,R.x,R.y-8,INK,'left',14,a);const px=R.x+40,py=R.y+10,pw=R.w-50,ph=R.h-40;
 line([[px,py],[px,py+ph],[px+pw,py+ph]],AX,a,1);txt(xl,px+pw,py+ph+36,AX,'right',13,a);txt(yl,px-6,py-2,AX,'right',13,0);return{px,py,pw,ph}}
const MONO="'JetBrains Mono',monospace";
function draw(T){const n=narrow(),R=box();
 if(b===0){const a=k(0,0,1.5),f=k(0,1,3.5),A=fpAxes(R,'site power, fraction of peak','time','',a),X=i=>A.px+A.pw*i/240,Y=v=>A.py+A.ph*(1-v),fl=.7*f;
  c.globalAlpha=.35*a;c.fillStyle=Rd;c.beginPath();c.moveTo(X(0),Y(Math.max(TR[0],fl)));TR.forEach((v,i)=>c.lineTo(X(i),Y(Math.max(v,fl))));for(let i=240;i>=0;i--)c.lineTo(X(i),Y(TR[i]));c.fill();c.globalAlpha=1;
  line(TR.map((v,i)=>[X(i),Y(v)]),INK,a,1.2);
  if(f>0){line([[A.px,Y(fl)],[A.px+A.pw,Y(fl)]],AC,f,1.5);txt('green line: '+(fl*100).toFixed(0)+' % floor',A.px+A.pw,A.py-8,AC,'right',13,f)}
  [0,1].forEach(v=>txt(String(v),A.px-6,Y(v)+4,AX,'right',13,a))}
 if(b===1){const a=k(1,0,2.5),rows=[['supercaps',17.0,1],['SMES, NbTi',16.8],['SMES, REBCO',18.8],['LFP battery',35.0],['flywheels',56.2],['50 % floor + caps',31.8],['70 % floor',43.2]],rh=Math.min(58,R.h/8),lw=n?120:150,bw=R.w-lw-50;
  txt('20-year cost, $M',R.x,R.y-8,INK,'left',14,a);
  rows.forEach(([l,v,hi],i)=>{const t=cl(a*1.6-i*.1),y=R.y+8+i*rh;ST.bar(R.x+lw,y,bw*v/56.2*t,rh*.5,hi?AC:GR,t);txt(l,R.x+lw-8,y+rh*.42,MU,'right',13,t);txt((v*t).toFixed(1),R.x+lw+bw*v/56.2*t+6,y+rh*.42,INK,'left',13,t)})}
 if(b===2){const a=k(2,0,1.5),d=k(2,1,3.5),A=fpAxes(R,'SMES 20-year cost vs magnet cost (REBCO)','magnet cost, $M',' ',a),X=m=>A.px+A.pw*m/4,Y=v=>A.py+A.ph*(1-(v-15)/5),sl=(18.8-17.0)/(3.29-2.02),S=m=>17.0+(m-2.02)*sl;
  [0,1,2,3,4].forEach(m=>txt(String(m),X(m),A.py+A.ph+16,AX,'center',13,a));[15,17,19].forEach(v=>txt(String(v),A.px-6,Y(v)+4,AX,'right',13,a));
  line([[A.px,Y(17)],[A.px+A.pw,Y(17)]],GR,a,1);txt('supercaps $17.0M',A.px+4,Y(17)-8,MU,'left',13,a);
  const m0=mix(4,0.6,d);line([[X(4),Y(S(4))],[X(m0),Y(S(m0))]],INK,a,1.4);
  dot(X(3.29),Y(18.8),3.5,INK,a);txt('bottom-up $3.29M',X(3.29)+(n?-8:8),Y(18.8)+(n?-10:16),MU,n?'right':'left',13,a);
  if(d>.6){const t=cl((d-.6)/.4);dot(X(2.02),Y(17),4,AC,t);line([[X(2.02),Y(17)],[X(2.02),A.py+A.ph]],AC,t,1);line([[X(2.08),A.py+A.ph-10],[X(2.08),A.py+A.ph]],GR,t,1);txt('budget $2.02M',X(2.02)-12,A.py+A.ph-12,AC,'right',13,t)}
  const mm=FPK.m;dot(X(mm),Y(S(mm)),5,INK,a);GAP.knob('fpM',{x:A.px,y:A.py+A.ph+66,w:Math.min(260,A.pw*.6),label:'magnet cost',min:.5,max:4,get:()=>FPK.m,set:v=>FPK.m=v,fmt:v=>'$'+v.toFixed(2)+'M',a,col:INK});
  const g=S(mm)-17;txt('SMES $'+S(mm).toFixed(2)+'M,  '+(g>0?'loses by $':'wins by $')+Math.abs(g).toFixed(2)+'M',A.px,A.py+A.ph+102,g>0?INK:AC,'left',13,a,"'JetBrains Mono',monospace")}
 if(b===3){const a=k(3,0,2.5),rows=[['virial floor, 500 MPa',.83,1],['virial floor, 100 MPa',4.2],['steel in our coil',5.65]],rh=Math.min(90,R.h/4),lw=n?150:180,bw=R.w-lw-50;
  txt('steel for the 52.6 MJ REBCO coil, tonnes',R.x,R.y-8,INK,'left',14,a);
  rows.forEach(([l,v,hi],i)=>{const t=cl(a*1.6-i*.2),y=R.y+10+i*rh;ST.bar(R.x+lw,y,bw*v/5.65*t,rh*.45,hi?AC:GR,t);txt(l,R.x+lw-8,y+rh*.36,MU,'right',13,t);txt((v*t).toFixed(2),R.x+lw+bw*v/5.65*t+6,y+rh*.36,INK,'left',13,t)})}}
scene(10.7,{t:'First-principles floors',d:ST.wrap(draw),beats:[
 {h:'do we even need storage?',p:'Could we skip storage and burn dummy load to fill each dip? The lowest floor that meets the 10 MW limit is 70 %, and every MW costs about $13M.',e:'burned energy pays twice: once to make, once to cool',f:['$43.2M','70 % floor, no storage'],n:'Every MW of floor costs about $13M over 20 years. This scene runs on older prices from the third audit, from before we rebuilt converter prices and markups from the bottom up, so its totals sit about $6M above the $12.6M and $11.0M headline on both sides. Model results from floors.py (central duty, 20 yr, 5 %, PUE 1.2). Caveats: the trace is a cartoon of the GPU cycle.'},
 {h:'storage wins easily',p:'Burning power is the dearest option on the list. Even a battery or a flywheel beats it, and the supercaps sit near the bottom. So which storage?',e:'',f:['$17.0M','supercap bank alone'],n:'The supercap bank sits near the bottom with the two magnets. All from floors.py. Caveats: NbTi at $16.8M uses a bottom-up magnet that real builders have never matched (see real magnets against break-even and building the NbTi coil, both in act II).'},
 {i:true,h:'how cheap must the magnet be?',p:'SMES cost rises in a straight line with magnet cost, so we solve for the tie. For the REBCO coil on older prices from the third audit it is $2.02M, less than the tape alone costs!',e:'SMES total = fixed parts + magnet cost',f:['$2.02M','REBCO budget to tie'],n:'The tape alone costs $2.08M. Bottom-up REBCO magnet $3.29M; budget $2.02M; tape alone $2.08M (grey tick). NbTi: bottom-up $1.05M, budget $1.21M. Caveats: the line is drawn through the two model points.'},
 {h:'the floor physics sets',p:'In act III, the field pushes back, we derived the floor: the field\'s pressure needs at least 0.83 t of steel at 500 MPa. Our coil carries 5.65 t, almost seven times that, because the steel must survive the model\'s design basis of a hundred million cycles (fatigue alone needs about 2.8 t). The steel is honest, so the price must come from how magnets really get built.',e:'M ≥ ρE/σ ≈ 0.83 t   vs   5.65 t built',f:['6.8×','steel over the virial floor'],n:'A back-reference to the hoop scene in act III, which teaches the virial floor and the fatigue sizing. Design basis: 5×10⁶ full-depth cycles a year for 20 years, 10⁸ in all (model.py, A["cycles_per_yr"] × A["years"]). Steel 5.65 t and floor 0.83 t are the headline coil (re-optimised with voltage costs, live/headline_design.py); The fatigue floor is 0.83 t × 500 / 150 MPa ≈ 2.8 t, where 150 MPa = iiw_allow(10⁸)/(1 − 0.661²) is the model\'s peak-stress allowable at the headline s_min. Caveats: global checks only, no finite-element stress map.'}]});
})();
