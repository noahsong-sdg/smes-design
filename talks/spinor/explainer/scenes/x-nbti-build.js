// Scene 8.5: what it would take to build the NbTi coil. Registers itself with scene(key, spec).
(()=>{
// Iteration 5 stage: one big free-area box, act texture (far layer), vignette, ledger bars, rim-lit lines, floor shadow.
const ST=(()=>{const ACT=2;
 const box=()=>{if(narrow())return{x:20,y:H*.2,w:W-40,h:H*.31};const x=L().x,y=Math.max(190,H*.24);return{x,y,w:Math.max(320,Math.min(W-560-x,720)),h:Math.max(260,Math.min(H*.86-y-34,520))}};
 function bg(T){const R=box(),n=narrow(),px=0,x0=R.x-24,x1=R.x+R.w+24,y0=R.y-36,y1=R.y+R.h+40;
  // dark-field lift behind the graphic
  const cx=R.x+R.w*.5,cy=R.y+R.h*.5,g=c.createRadialGradient(cx,cy,0,cx,cy,Math.max(R.w,R.h)*.75);g.addColorStop(0,ACT===2?'rgba(214,206,186,.035)':'rgba(120,170,150,.035)');g.addColorStop(1,'rgba(0,0,0,0)');c.fillStyle=g;c.fillRect(0,0,W,H);
  c.save();c.beginPath();c.rect(x0,y0,x1-x0,y1-y0);c.clip();
  if(ACT===2){// no ruled paper: it read as a grid behind the data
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
const TAU=6.2832,AX='#5b615e',GR='#8a908d';
const nbBox=()=>ST.box();
// helix winding: 1.48 to 1.66 m bore radius, 1.27 m tall, drawn with a few hundred points
const HEL=[];for(let i=0;i<=900;i++){const u=i/900,th=u*TAU*28;HEL.push([Math.cos(th),u-.5,Math.sin(th)])}
const WBS=[['design and analysis',1.26],['QA, dump, switch, shipping',.78],['conductor, leads, joints',.52],['winding',.44],['cold test',.38],['structure',.35],['tooling',.33],['cryostat',.31]];
function nbCoil(cx,cy,sc,rot,a,grow,col=INK,ghost=false){const P=(x,y,z)=>pr(x*1.57,y*1.27,z*1.57,cx,cy,sc,rot,.5),m=Math.max(2,Math.floor(HEL.length*grow));if(!ghost){const fb=P(0,-.62,0);ST.floor(cx,fb[1],sc*2.4,sc*.5,a)}
 const hp=HEL.slice(0,m).map(([x,y,z])=>P(x,y,z));if(ghost)line(hp,col,a*.35,1);else ST.rim(hp,col,a*.55,1);
 if(!ghost)for(const y of[-.5,.5])for(const r of[1.12,1.2])line([...Array(49)].map((_,i)=>P(r*Math.cos(i/48*TAU),y,r*Math.sin(i/48*TAU))),GR,a*.6,1);return P}
const nbRight=(P,r,y)=>{let q=null;for(let i=0;i<48;i++){const p=P(r*Math.cos(i/48*TAU),y,r*Math.sin(i/48*TAU));if(!q||p[0]>q[0])q=p}return q};
function nbLab(s,ax,ay,tx,ty,col,a,al='left'){line([[ax,ay],[tx+(al==='left'?-4:4),ty-4]],AX,a,1);txt(s,tx,ty,col,al,13,a)}
function sceneNbti(T){const n=narrow(),bx=nbBox(),a0=k(0,0,3),ax=k(1,0,2.5),a1=k(2,0,1.6),ar=k(3,0,2.5),a2=k(4,0,1.6),a3=k(5,0,2),rot=.5;
 const cA=a0*(1-a1);nbBudget(n,bx,ar*(1-a2));
 if(cA>0){const cx=bx.x+bx.w*(n?.45:.36),cy=bx.y+bx.h*.5,sc=Math.min(bx.w,bx.h)*.24,P=nbCoil(cx,cy,sc,rot,cA,a0),
   p1=P(Math.cos(.4),.1,Math.sin(.4)),p2=P(-1.2,.5,0);
  const lA=cA*cl(a0*2-1)*(1-ax),pw0=nbRight(P,1,.1);nbLab('3,390 turns at 2.3 kA',pw0[0],pw0[1],n?bx.x+bx.w*.5:cx+sc*2.3,n?cy+sc*1.3:pw0[1]+4,G,lA);
  nbExplode(n,bx,cx,cy,sc,rot,cA*ax)}
 // beat 2: work breakdown, first unit medians
 const wA=a1*(1-ar);
 if(wA>0){const lw=n?0:190,x0=bx.x+lw,bw=bx.w-lw-50,rh=bx.h/(WBS.length+.5),X=v=>x0+bw*v/1.4;
  txt('first-unit build cost by line, median ($M)',bx.x,bx.y-20,INK,'left',13,wA);line([[x0,bx.y+4],[x0,bx.y+4+rh*WBS.length]],AX,wA,1);
  WBS.forEach(([nm,v],i)=>{const y=bx.y+8+rh*i,e=cl(a1*1.6-i*.08),col=i?GR:G,w=(X(v)-x0)*e,bh=Math.min(10,rh*.45);
   if(n){if(rh>18)txt(nm,x0+4,y-1,MU,'left',12,wA*e)}else txt(nm,x0-10,y+bh,MU,'right',13,wA*e);
   ST.bar(x0,y+2,w,bh,col,wA*e*.85);txt(v.toFixed(2),x0+w+6,y+bh+1,col,'left',13,wA*e)})}
 // beat 3: cost per unit vs series size, against the tie budget
 const uA=a2*(1-a3);
 if(uA>0){const U=[['1',3.7,4.5,5.6],['10',2.4,2.8,3.3],['100',2.0,2.4,2.9]],x0=bx.x+30,y0=bx.y+bx.h,Y=v=>y0-bx.h*v/6,cw=(bx.w-30)/3;
  txt('cost per coil against units built ($M, 5–95 % band)',bx.x,bx.y-22,INK,'left',13,uA);
  line([[x0,y0],[x0+bx.w-30,y0]],AX,uA,1);line([[x0,y0],[x0,bx.y]],AX,uA,1);for(const v of[0,2,4,6])txt(''+v,x0-8,Y(v)+4,AX,'right',12,uA);
  U.forEach(([u,lo,md,hi],i)=>{const x=x0+cw*(i+.5),e=cl(a2*1.5-i*.25);txt(u+(i?' units':' unit'),x,y0+18,AX,'center',13,uA);
   line([[x,Y(lo)],[x,Y(lo+(hi-lo)*e)]],GR,uA*e,6);dot(x,Y(md),3.5,INK,uA*e);txt(md.toFixed(1),x+12,Y(md)+4,INK,'left',13,uA*e)});
  const yt=Y(1.21);line([[x0,yt],[x0+bx.w-30,yt]],G,uA,1.2);txt('budget to tie the supercap, $1.21M',x0+bx.w-30,yt-12,G,'right',13,uA);
  glow(x0+cw*2.5,(Y(2)+yt)/2,30,'rgba(61,255,154,.18)',uA*cl(a2*1.5-1))}
 // beat 4: the one opening, a 100 MW coil
 if(a3>0){const cx=bx.x+bx.w*(n?.5:.36),cy=bx.y+bx.h*.52,s0=Math.min(bx.w,bx.h)*.13,s1=s0*mix(1,1.59,a3);
  nbCoil(cx,cy,s0,rot,a3,1,GR,true);nbCoil(cx,cy,s1,rot,a3,1,G);
  const pa=pr(0,.64*1.27,0,cx,cy,s0,rot,.5),pb=pr(1.57*1.08,0,0,cx,cy,s1,rot,.5);
  const P0=(x,y,z)=>pr(x*1.57,y*1.27,z*1.57,cx,cy,s0,rot,.5),P1=(x,y,z)=>pr(x*1.57,y*1.27,z*1.57,cx,cy,s1,rot,.5),qa=nbRight(P0,1,.5),qb=nbRight(P1,1.08,0),tx=n?bx.x+bx.w:cx+s1*2.3;
  nbLab('103 MJ coil',qa[0],qa[1],n?bx.x:tx,n?bx.y+8:qa[1]-40,MU,a3);nbLab('about 420 MJ, for 100 MW',qb[0],qb[1],tx,n?cy+s1*1.4:qb[1]+30,G,a3,n?'right':'left')}}

// beat 2: exploded view, cryostat lid up, structure rings up, cryostat can down, winding stays
function nbExplode(n,bx,cx,cy,sc,rot,a){if(a<=0)return;const P=(x,y,z)=>pr(x*1.57,y*1.27,z*1.57,cx,cy,sc,rot,.5),R=(r,y,col,al)=>line([...Array(49)].map((_,i)=>P(r*Math.cos(i/48*TAU),y,r*Math.sin(i/48*TAU))),col,al,1),
 u=a,lid=.5+.6*u,str=.5+.3*u,can=-.5-.5*u;
 for(const r of[1.12,1.2])R(r,str,INK,a*.8);for(let j=0;j<12;j++){const th=j/12*TAU;line([P(1.12*Math.cos(th),str,1.12*Math.sin(th)),P(1.2*Math.cos(th),str,1.2*Math.sin(th))],INK,a*.5,1)}
 R(1.35,lid,GR,a*.7);R(.85,lid,GR,a*.4);R(1.35,can,GR,a*.7);R(1.35,can-.25,GR,a*.5);
 for(let j=0;j<16;j++){const th=j/16*TAU;line([P(1.35*Math.cos(th),can,1.35*Math.sin(th)),P(1.35*Math.cos(th),can-.25,1.35*Math.sin(th))],GR,a*.3,1)}
 const e=b>1?1:cl((tb-1.6)/.8),pl=nbRight(P,1.35,lid),ps=nbRight(P,1.2,str),pw=nbRight(P,1,-.1),pc=nbRight(P,1.35,can-.12),tx=cx+sc*2.3;
 // all four labels sit in the clear column right of the coil, each at its part's height
 if(n){nbLab('steel structure, 10 t',ps[0],ps[1],bx.x+bx.w,ps[1]-30,MU,a*e,'right');nbLab('NbTi winding, 33.5 km',pw[0],pw[1],bx.x,pw[1]+48,G,a*e);return}
 nbLab('cryostat lid',pl[0],pl[1],tx,pl[1]-14,MU,a*e);nbLab('steel structure, 10 t',ps[0],ps[1],tx,ps[1]+14,MU,a*e);
 nbLab('NbTi winding, 33.5 km',pw[0],pw[1],tx,pw[1]+4,G,a*e);nbLab('cryostat, 40 m² of wall',pc[0],pc[1],tx,pc[1]+4,MU,a*e)}
// beat 4: worked budget, tie budget minus materials leaves almost nothing for labour
const NB={mat:1};
function nbBudget(n,bx,a){if(a<=0)return;const lw=n?0:200,x0=bx.x+lw,bw=bx.w-lw-60,X=v=>x0+bw*v/1.4,rh=n?50:Math.max(66,bx.h/4.8),y0=bx.y+(n?60:54),MONO="'JetBrains Mono',monospace",
 st=i=>b>3?1:cl((tb-.3-.7*i)/.8),mat=1.05*NB.mat,left=1.21-mat;
 txt('the budget to tie the supercap ($M)',bx.x,y0-32,INK,'left',13,a);line([[x0,y0-6],[x0,y0+rh*3]],AX,a,1);
 const row=(i,nm,v,col,from=0)=>{const e=st(i),y=y0+i*rh;if(n)txt(nm,x0+4,y-4,MU,'left',13,a*cl(e*3));else txt(nm,x0-10,y+12,MU,'right',13,a*cl(e*3));
  ST.bar(X(from),y,(X(from+v)-X(from))*e,14,col,a*e*.85);txt(v.toFixed(2),X(from+v*e)+8,y+12,col,'left',13,a*e,MONO)};
 row(0,'to tie the supercap',1.21,G);row(1,'NbTi materials',mat,GR);
 const e2=st(2),y2=y0+2*rh;if(e2>0){c.setLineDash([3,4]);line([[X(mat),y0+rh+16],[X(mat),y2+16]],AX,a*e2,1);c.setLineDash([]);
  c.globalAlpha=a*e2;c.strokeStyle=G;c.lineWidth=1.2;c.strokeRect(X(mat),y2,X(1.21)-X(mat),14);c.globalAlpha=1;
  if(n)txt('left for all the labour',x0+4,y2-4,MU,'left',13,a*e2);else txt('left for all the labour',x0-10,y2+12,MU,'right',13,a*e2);txt(left.toFixed(2),X(1.21)+8,y2+12,G,'left',13,a*e2,MONO)}
 const e3=st(3),y3=y0+3*rh+10;txt('design alone: 1.26',X(1.26)+8,y3,INK,'left',13,a*e3);line([[X(1.26),y3+4],[X(1.26),y0+2*rh+22]],INK,a*e3*.6,1);
 if(b!==3||a<.5)return;const ky=y3+56;
 GAP.knob('nbtiMat',{x:bx.x+(n?0:lw),y:ky,w:260,label:'NbTi materials, × central',min:0,max:1.5,get:()=>NB.mat,set:v=>NB.mat=v,fmt:v=>v.toFixed(2)+'×',a:a*e3});
 const short=1.26-left,tx=bx.x+(n?0:lw);txt('short by $'+short.toFixed(2)+'M',tx,ky+36,G,'left',13,a*e3)}

scene(4.7,{t:'Building the NbTi coil',d:ST.wrap(sceneNbti),beats:[
 {h:'what would we actually build?',p:'Where the magnet wins pointed at an NbTi coil. What would we actually build? Here is the central NbTi design: a 103 MJ solenoid at 4.9 T, about 3 m across, wound from 33.5 km of wire and held by 10 t of steel.',e:'E = ½ L I²',f:['103 MJ','NbTi at 4 K'],n:'It is 1.27 m tall with 3,390 turns inside a 40 m² cryostat. Design from wbs.py (RESULTS.md). Bore radius 1.48–1.66 m. The helix is drawn with far fewer turns than 3,390 and the structure is drawn as rings for clarity.'},
 {h:'taking it apart',p:'Pull it apart and the coil is three things: the NbTi winding, a steel structure that holds it against its own field, and a 4 K vacuum cryostat.',e:'cold mass + structure + cryostat',f:['10 t','steel structure'],n:'Each piece needs its own design, tooling, people and tests. Parts from the wbs.py design in RESULTS.md: 33.5 km wound, 10 t structure, 40 m² cryostat. The exploded positions, ring counts and lid shape are drawn for clarity and are off scale.'},
 {h:'where the money goes',p:'We priced every line of the build with low, likely and high guesses, 20,000 times. Engineering hours are the biggest line, bigger than wire and steel together.',e:'first unit ≈ $4.5M median',f:['$4.5M','first unit'],n:'RESULTS.md work breakdown medians. Grouped: QA 0.21 + dump 0.19 + switch 0.19 + shipping and install 0.19; conductor 0.19 + leads 0.10 + impregnation 0.19 + joints 0.04. Line medians do not sum exactly to the total median. Converter, controls, cryoplant and land are priced elsewhere.'},
 {h:'the budget arithmetic',p:'On older prices from the third audit, the whole NbTi coil may cost $1.21M to tie the supercap. Materials take $1.05M, leaving $0.16M for all labour, while design alone has a $1.26M median. Drag the materials price to zero: design alone still does not fit.',e:'$1.21M − $1.05M ≈ $0.16M',f:['$0.16M','left for labour'],n:'That $0.16M must cover every hour of design, winding, testing and shipping. $1.21M tie budget and $1.05M materials from RESULTS.md; the subtraction is back-of-envelope. Design and analysis median $1.26M from the work breakdown. Caveats: the tie budget includes contingency and balance of plant ($0.78M without), which makes the gap worse.'},
 {h:'can a production line save it?',p:'Building ten or a hundred spreads out the design and tooling. Even the cheapest hundredth coil costs about $2.0M, while the supercap is matched at $1.21M. No sample reaches it.',e:'built cost > $1.21M in every sample',f:['$2.0M','best 5 % at 100 units'],n:'RESULTS.md: 1 unit $3.7/4.5/5.6M, 10 units $2.4/2.8/3.3M, 100 units $2.0/2.4/2.9M (5 %/median/95 %). Budget to tie $1.21M, or $0.78M without contingency and balance of plant. Caveats: hour counts and rates are labelled guesses.'},
 {h:'the one opening',p:'Scale to 100 MW under a 0.1 Hz grid rule and a 420 MJ coil can just win, if a vendor quotes under about $7M, or $5M each for ten.',e:'saves about $2.4M of $86M',f:['< $7M','quote to ask for'],n:'nbti-100mw.md: break-even factor 3.30; built 3.2–4.8× first unit, 2.1–2.9× at ten. Margin about $2.4M (range $1.2–3.6M) at a = 0.3, ten units. This is scaling from the 103 MJ breakdown, which is back-of-envelope. Coil drawn about 1.6× larger (energy ratio to the 1/3 power) for size only. Caveats: the fixed-cost exponent a is a guess and decides most of it; the 0.1 Hz rule is hypothetical.'}]});
})();
