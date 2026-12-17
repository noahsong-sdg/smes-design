// Scene 4.6: REBCO tape price and how it moves the answer. Registers itself with scene(key, spec).
(()=>{
const TAU2=6.2832,AX='#5b615e',GR='#8a908d',PTS=[[30,14.64],[24,13.64],[18,12.63],[14,11.97],[10,11.30],[6,10.63]],SUP=11.00,BE=8.21;
const tpBox=()=>narrow()?{x:44,y:H*.21,w:W-70,h:H*.28}:{x:W*.1,y:H*.21,w:W*.46,h:H*.44};
const tpCost=p=>12.634+.1668*(Math.min(30,Math.max(6,p))-18);  // ws_costs ledger, fixed design: exactly linear in $/m
// exploded tape: stacked thin slabs drawn in pseudo-3D
const LAYERS=[['copper',.18,GR],['silver',.05,GR],['REBCO',.05,G],['buffer',.05,AX],['substrate',.3,GR],['copper',.18,GR]];
function tpTape(bx,T,a,sep){const n=narrow(),cx=bx.x+bx.w*.45,cy=bx.y+bx.h*.55,sc=Math.min(bx.w*.38,bx.h*.6),rot=-.6;let y=-.5;
 const slabs=LAYERS.map(([nm,t,col],i)=>{const y0=y+i*sep;y+=t*.6;return[nm,y0,t*.6,col]});
 slabs.forEach(([nm,y0,t,col])=>{const P=(x,yy,z)=>pr(x,yy,z,cx,cy,sc,rot,.45),L=1.6,Wd=.4,
  top=[[-L,-Wd],[L,-Wd],[L,Wd],[-L,Wd],[-L,-Wd]].map(([x,z])=>P(x,y0+t,z)),bot=[[-L,Wd],[L,Wd]].map(([x,z])=>P(x,y0,z));
  line(top,col,a*(col===G?1:.75),col===G?1.4:1);line(bot,col,a*.5,1);for(const[x,z]of[[-L,Wd],[L,Wd],[L,-Wd]])line([P(x,y0,z),P(x,y0+t,z)],col,a*.5,1)});
 return{cx,cy,sc,rot,slabs}}
function sceneTape(T){tpPred(T);const n=narrow(),bx=tpBox(),a0=k(0,0,1.8),ab=k(1,0,3),a1=k(2,0,1.6),ah=k(3,0,2.5),a2=k(4,0,3);
 tpBill(n,bx,ab*(1-a1),T);
 const tA=a0*(1-ab);
 if(tA>0){const sep=.12*k(0,.3,2.2),g=tpTape(bx,T,tA,sep),re=g.slabs[2],P=(x,y,z)=>pr(x,y,z,g.cx,g.cy,g.sc,g.rot,.45),q=P(1.2,re[1]+re[2],-.4),s=P(-1.4,g.slabs[4][1],.4);
  let ym=0;for(const sl of g.slabs)for(const x of[-1.6,1.6])for(const z of[-.4,.4])ym=Math.max(ym,P(x,sl[1],z)[1]);
  txt('green: REBCO, the superconducting layer',bx.x,ym+30,G,'left',13,tA);txt('grey: metal substrate for strength',bx.x,ym+50,MU,'left',13,tA)}
 // plot: 20-yr cost against tape price
 if(a1>0){const x0=bx.x,y0=bx.y+bx.h,X=p=>x0+bx.w*p/32,lo=10,hi=15.5,Y=v=>y0-bx.h*(v-lo)/(hi-lo);
  txt('20-year SMES cost against REBCO tape price',x0,bx.y-22,INK,'left',13,a1);
  line([[x0,y0],[x0+bx.w,y0]],AX,a1,1);line([[x0,y0],[x0,bx.y]],AX,a1,1);
  for(const p of[10,20,30])txt('$'+p,X(p),y0+18,AX,'center',12,a1);txt('tape price ($/m)',x0+bx.w,y0+36,AX,'right',13,a1);
  for(const v of[10,12,14])txt(''+v,x0-8,Y(v)+4,AX,'right',12,a1);txt('$M',x0-8,bx.y-4,AX,'right',12,a1);
  const ys=Y(SUP);c.setLineDash([4,4]);line([[x0,ys],[x0+bx.w,ys]],INK,a1*.7,1);c.setLineDash([]);txt('supercap $11.00M',x0+bx.w,ys-8,INK,'right',13,a1);
  // the curve draws in from $30 down to $18 in beat 2, then on to $6 in beat 3
  const lt=window.LIVE?LIVE.x.tape:18,mv=Math.abs(lt-18)>1e-6&&b!==3,pAn=b<=2?mix(30,18,a1):b===3?18:mix(18,6,a2),pEnd=mv?mix(pAn,lt,cl(a1*2-1)):pAn,cEnd=mv?6:pEnd,pts=[];
  // the live cursor: when the tape input is moved (drag the knob on the price axis), the dot follows it
  for(let p=30;p>=cEnd-1e-6;p-=.25)pts.push([X(p),Y(tpCost(p))]);pts.push([X(cEnd),Y(tpCost(cEnd))]);line(pts,GR,a1,1.3);
  if(window.LIVE&&b!==3){const ka=a1*(b===2?(PRED.locked('tape_be')?k(2,1.4,2.4):0):1);LIVE.knob('tape',X(6),y0,X(30),y0,{lo:6,hi:30,a:ka,label:false});
   if(mv){const g=LIVE.rel();line([[X(lt),y0],[X(lt),Y(tpCost(lt))]],G,a1*.5,1);
    // the live gap goes to the corner figure, so it never collides with the guess row under the plot
    const fb=(b!==2||PRED.locked('tape_be'))&&document.querySelector('#fig b'),fs=(g.gap<0?'−':'+')+'$'+Math.abs(g.gap).toFixed(2)+'M',sub='gap at $'+lt.toFixed(1)+'/m, today’s inputs';if(fb&&fb.textContent!==fs)fb.textContent=fs;if(fb&&fb.nextSibling&&fb.nextSibling.textContent!==sub)fb.nextSibling.textContent=sub}}
  for(const[p,v]of PTS)if(p>=pEnd-.01)dot(X(p),Y(v),2.5,GR,a1);
  tpHalf(X,Y,ah*(1-a2));const lA=b===3?0:a1,v=tpCost(pEnd),win=v<SUP,col=win?G:INK,px=X(pEnd),py=Y(v);dot(px,py,4,col,a1);if(win)glow(px,py,22,'rgba(61,255,154,.35)',a1);
  // one label, kept off the curve (which climbs up-right) and off the supercap line
  const near=Math.abs(v-SUP)<.35,lx=near?px-16:px+24,ly=near?py-30:py+12;
  if(near)line([[px,py],[px-10,py-24]],AX,lA,1);txt('$'+pEnd.toFixed(1)+'/m → $'+v.toFixed(2)+'M',lx,ly,col,near?'right':'left',13,lA)}}

// prediction of the break-even price (asked on beat 2, revealed on beat 4) and a tape knob under the plot
const tpBE=()=>18-1.634/.1668; // break-even of the fixed-design ledger line, $/m
function tpPred(T){const bx=tpBox(),n=narrow(),sl=PRED.slot(),y=n?bx.y+bx.h+90:sl.y,w=n?bx.w-90:sl.w;
 if(b===2)PRED.ask('tape_be',{q:'At what tape price does SMES tie the supercap?',unit:'$/m',min:2,max:30,truth:tpBE,fmt:v=>'$'+v.toFixed(1),x:n?bx.x:sl.x,y,w,a:k(2,1.6,2.4)});
 if(b===4){PRED.reveal('tape_be',n?bx.x:sl.x,y,{w,a:k(4,0,.6)})}}
const MONO="'JetBrains Mono',monospace",tpStep=(bt,i)=>b>bt?1:b<bt?0:cl((tb-.3-.7*i)/.8);
// beat 2: a spool pays out tape while the metre and dollar counters run
function tpBill(n,bx,a,T){if(a<=0)return;const sx=bx.x+bx.w*.14,sy=bx.y+bx.h*.35,R=Math.min(bx.w*.11,60),e=b>1?1:cl((tb-.3)/2.2),ex=bx.x+bx.w;
 for(let i=0;i<7;i++){const r=R*(1-.08*i)*(1-.3*e*(i/6));line([...Array(41)].map((_,j)=>[sx+r*Math.cos(j/40*TAU2),sy+r*.92*Math.sin(j/40*TAU2)]),i?GR:INK,a*(i?.35:.9),1)}
 dot(sx,sy,3,INK,a);const ty=sy+R*.92,tx=mix(sx,ex,e);line([[sx,ty],[tx,ty]],G,a,1.4);line([[sx,ty+4],[tx,ty+4]],G,a*.4,1);
 for(let j=0;j<24;j++){const u=((j/24)+T*.05)%1,x=sx+(ex-sx)*u;if(x<tx)line([[x,ty-2],[x,ty+6]],G,a*.5,1)}
 const km=57.9*e,cy=ty+(n?50:70);txt('tape wound',bx.x,cy,GR,'left',13,a);txt(km.toFixed(0)+' km',bx.x,cy+30,INK,'left',20,a,"'Michroma',sans-serif");
 const e2=tpStep(1,3),x2=bx.x+bx.w*(n?.5:.42);txt('× $18 per metre',x2,cy,GR,'left',13,a*e2);txt('≈ $'+(1.04*cl(e2*1.2)).toFixed(2)+'M',x2,cy+30,G,'left',20,a*e2,"'Michroma',sans-serif")}
// beat 4: straight-line prediction, then the model's answer at $10/m
function tpHalf(X,Y,a){if(a<=0)return;const e1=TH.post?1:tpStep(3,0),e2=TH.half?0:TH.post?cl((tb-.3)/.8):tpStep(3,2),pv=12.634-.1668*8*e1;
 c.setLineDash([3,5]);line([[X(18),Y(12.634)],[X(18-8*e1),Y(pv)]],INK,a*.8,1);c.setLineDash([]);
 if(e1>.99){c.globalAlpha=a;c.strokeStyle=INK;c.lineWidth=1;c.beginPath();c.arc(X(10),Y(11.30),4,0,TAU2);c.stroke();c.globalAlpha=1;
  const nn=narrow();line([[X(10),Y(11.30)],[X(10)+(nn?10:-30),Y(11.30)-50]],AX,a,1);txt(TH.half?'straight-line prediction: ?':'prediction: $11.30M',X(10)+(nn?6:-34),Y(11.30)-54,MU,nn?'left':'right',13,a)}
 if(e2>0){const pts=[];for(let p=18;p>=mix(18,10,e2);p-=.25)pts.push([X(p),Y(tpCost(p))]);line(pts,GR,a,1.3);
  if(e2>.99){dot(X(10),Y(11.30),4,INK,a);line([[X(10),Y(11.30)],[X(10)+30,Y(11.30)+40]],AX,a,1);txt('ledger: $11.30M, still above',X(10)+34,Y(11.30)+54,INK,'left',13,a)}}}

// beat 3 is split in two (guess, then answer); the drawing code keeps its original beat numbers via this map
const TH={half:0,post:0};
function draw2(T){const nb=b,ob=nb<=3?nb:nb-1;TH.half=nb===3;TH.post=nb===4;b=ob;try{sceneTape(T)}finally{b=nb}}
scene(4.5,{t:'What if tape gets cheap?',d:draw2,beats:[
 {h:'what are we paying for?',p:'Tape is the biggest single item in the magnet line of the cost stack. The coil is wound from about 58 km of REBCO tape. Only one thin ceramic layer superconducts; the rest is metal for strength and safety.',e:'Ic ∝ width × REBCO thickness × Jc',f:['58 km','of tape'],n:'Full narration: The coil is wound from about 58 km of REBCO tape. Only one thin ceramic layer in it superconducts; the rest is metal that gives it strength and carries current safely if it quenches. 57.9 km is the 4 mm tape-equivalent length of the headline SMES design (cond_km_equiv; 52.6 MJ, 4.07 kA), from talks/spinor/explainer/live/tape_sweep.py (run from smes-design with PYTHONPATH=src): ws_headline central, SMES re-optimised with the voltage costs in the objective (live/headline_design.py; the $0.13M of voltage extras included), revised(1) inputs, SMES design then held fixed, supercap median over 120 wear banks; tape and winding parts scaled with $/m. Layer thicknesses are drawn to show the order of the stack and are not to scale.'},
 {h:'the tape bill',p:'How big is the tape bill? About 58 km at $18 a metre is roughly $1.0M before anyone winds a single turn.',e:'tape cost = length × price per metre',f:['$1.04M','bare tape'],n:'Full narration: How much tape does the bill come to? The central coil winds about 58 km, and at $18 a metre that is roughly $1.0M of tape before anyone has wound a single turn. Every dollar off the price per metre takes a slice off that bill. 57.9 km × $18/m = $1.04M is back-of-envelope; the model buys $1.20M because striated tape carries a 15 % premium (STRIATION_PREMIUM, model.py). Why the cost curve on the next beats rises $0.167M per $/m, about 2.9× the bare 58 km × $1/m: each tape dollar also carries the striation premium, winding (WIND_FAB 0.35), the magnet contingency and balance-of-plant markup, and 2 %/yr upkeep over 20 years less salvage, all in the ws_costs ledger. Source: talks/spinor/explainer/live/tape_sweep.py (run from smes-design with PYTHONPATH=src): ws_headline central, SMES re-optimised with the voltage costs in the objective (live/headline_design.py; the $0.13M of voltage extras included), revised(1) inputs, SMES design then held fixed, supercap median over 120 wear banks; tape and winding parts scaled with $/m. Caveats: the design is held fixed, so the optimiser does not wind less tape when tape is dearer.'},
 {q:'tape_be',i:true,h:'today’s price loses',pq:'At $18 per metre, the central case, SMES costs $12.63M over 20 years, more than the supercap at $11.00M. So how cheap must tape get? Guess the price where the two lines meet, and lock it before you touch anything.',p:'Locked. The line rises about $0.167M for every dollar a metre, so each dollar off the price takes $0.167M off the SMES total. Keep your guess in mind; the next beats walk the price down.',e:'cost rises about $0.167M per $/m',f:['+$1.63M','at $18/m'],n:'Prediction beat: before the reveal, guess the price at which the line meets the supercap, and lock it with Enter. Sweep from talks/spinor/explainer/live/tape_sweep.py (run from smes-design with PYTHONPATH=src): ws_headline central, SMES re-optimised with the voltage costs in the objective (live/headline_design.py; the $0.13M of voltage extras included), revised(1) inputs, SMES design then held fixed, supercap median over 120 wear banks; tape and winding parts scaled with $/m: $30/m → $14.64M, $24/m → $13.64M, $18/m → $12.63M (the headline case), $14/m → $11.97M, $10/m → $11.30M, $6/m → $10.63M; supercap median $11.00M throughout. With the design fixed the ledger is exactly linear in tape price, so the slope is (14.64 − 10.63) / 24 = $0.167M per $/m. Before the voltage costs were counted, the earlier 10 kV pick gave $12.56M at $18/m, slope $0.170M and break-even $8.86/m.'},
 {h:'what if tape halves?',p:'Let us predict first. If tape falls from $18 to $10 a metre, the slope takes 8 × $0.167M off the SMES total. Work it out: does SMES drop below the supercap’s $11.00M?',e:'ΔC ≈ 0.167 $M per $/m × Δp',f:['?','SMES at $10/m'],n:'Prediction step: the dashed line is the straight-line extrapolation from today’s price. The answer comes on the next beat.'},
 {h:'halving is not quite enough',p:'The slope gives 12.63 − 8 × 0.167 ≈ $11.30M, and the ledger agrees: still $0.30M above the supercap. Halving is almost enough, and not quite.',e:'12.63 − 8 × 0.167 ≈ 11.30',f:['+$0.30M','at $10/m'],n:'Full narration: Let us predict first. If tape fell from $18 to $10 a metre, the slope says SMES would cost 12.63 − 8 × 0.167 ≈ $11.30M. The ledger gives the same $11.30M, still $0.30M above the supercap. Halving the price is almost enough, and not quite. The prediction and the ledger agree because the design is fixed and every tape-dependent cost is linear in $/m. Source: talks/spinor/explainer/live/tape_sweep.py (run from smes-design with PYTHONPATH=src): ws_headline central, SMES re-optimised with the voltage costs in the objective (live/headline_design.py; the $0.13M of voltage extras included), revised(1) inputs, SMES design then held fixed, supercap median over 120 wear banks; tape and winding parts scaled with $/m. Caveats: a re-optimised design would wind less tape at high prices, so the real curve bends slightly.'},
 {h:'how cheap is cheap enough?',p:'Drag the price down. SMES crosses below the supercap near $8.2 a metre, under half of today’s price. Tape has to get more than twice as cheap!',e:'break-even near $8.2/m',f:['−$0.37M','at $6/m'],n:'Full narration: We slide the price down. SMES crosses below the supercap near $8.20 per metre, under half of today’s central price. Tape alone has to get more than twice as cheap! And tape is only part of the magnet; somebody still has to build it. From talks/spinor/explainer/live/tape_sweep.py (run from smes-design with PYTHONPATH=src): ws_headline central, SMES re-optimised with the voltage costs in the objective (live/headline_design.py; the $0.13M of voltage extras included), revised(1) inputs, SMES design then held fixed, supercap median over 120 wear banks; tape and winding parts scaled with $/m: $10/m → $11.30M (+0.30), $8/m → $10.97M (−0.03), $6/m → $10.63M (−0.37); break-even 18 − 1.63 / 0.167 = $8.21/m (the reveal computes the same line, 18 − 1.634/0.1668). The knob under the plot sets LIVE tape for the whole deck. Share of wear banks where SMES is cheaper: 26 % at $10/m, 52 % at $8/m, 77 % at $6/m. Caveats: the SMES design is held at the headline design; markups stay at the revised central case.'}]});
})();
