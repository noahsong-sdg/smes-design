// Scene 4.6: REBCO tape price and how it moves the answer. Registers itself with scene(key, spec).
(()=>{
const TAU2=6.2832,AX='#5b615e',GR='#8a908d',PTS=[[30,15.30],[24,14.43],[18,13.56],[14,12.98],[10,12.40],[6,11.82],[4,11.53]],SUP=11.005,BE=0.37;
const tpBox=()=>narrow()?{x:44,y:H*.21,w:W-70,h:H*.28}:{x:W*.1,y:H*.21,w:W*.46,h:H*.44};
const tpCost=p=>13.560+.1449*(Math.min(30,Math.max(2,p))-18);  // ws_costs ledger, fixed design, fixed winding labor: matches LIVE.rel() identically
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
  const ys=Y(SUP);c.setLineDash([4,4]);line([[x0,ys],[x0+bx.w,ys]],INK,a1*.7,1);c.setLineDash([]);txt('supercap $11.01M',x0+bx.w,ys-8,INK,'right',13,a1);
  // the curve draws in from $30 down to $18 in beat 2, then on to $6 in beat 3
  const lt=window.LIVE?LIVE.x.tape:18,mv=Math.abs(lt-18)>1e-6&&b!==3,pAn=b<=2?mix(30,18,a1):b===3?18:mix(18,2,a2),pEnd=mv?mix(pAn,lt,cl(a1*2-1)):pAn,cEnd=mv?2:pEnd,pts=[];
  // the live cursor: when the tape input is moved (drag the knob on the price axis), the dot follows it
  for(let p=30;p>=cEnd-1e-6;p-=.25)pts.push([X(p),Y(tpCost(p))]);pts.push([X(cEnd),Y(tpCost(cEnd))]);line(pts,GR,a1,1.3);
  if(window.LIVE&&b!==3){const ka=a1*(b===2?(PRED.locked('tape_be')?k(2,1.4,2.4):0):1);LIVE.knob('tape',X(2),y0,X(30),y0,{lo:2,hi:30,a:ka,label:false});
   if(mv){const g=LIVE.rel();line([[X(lt),y0],[X(lt),Y(tpCost(lt))]],G,a1*.5,1);
    // the live gap goes to the corner figure, so it never collides with the guess row under the plot
    const fb=(b!==2||PRED.locked('tape_be'))&&document.querySelector('#fig b'),fs=(g.gap<0?'−':'+')+'$'+Math.abs(g.gap).toFixed(2)+'M',sub='gap at $'+lt.toFixed(1)+'/m, today’s inputs';if(fb&&fb.textContent!==fs)fb.textContent=fs;if(fb&&fb.nextSibling&&fb.nextSibling.textContent!==sub)fb.nextSibling.textContent=sub}}
  for(const[p,v]of PTS)if(p>=pEnd-.01)dot(X(p),Y(v),2.5,GR,a1);
  tpHalf(X,Y,ah*(1-a2));const lA=b===3?0:a1,v=tpCost(pEnd),win=v<SUP,col=win?G:INK,px=X(pEnd),py=Y(v);dot(px,py,4,col,a1);if(win)glow(px,py,22,'rgba(61,255,154,.35)',a1);
  // one label, kept off the curve (which climbs up-right) and off the supercap line
  const near=Math.abs(v-SUP)<.35,lx=near?px-16:px+24,ly=near?py-30:py+12;
  if(near)line([[px,py],[px-10,py-24]],AX,lA,1);txt('$'+pEnd.toFixed(1)+'/m → $'+v.toFixed(2)+'M',lx,ly,col,near?'right':'left',13,lA)}}

// prediction of the break-even price (asked on beat 2, revealed on beat 4) and a tape knob under the plot
const tpBE=()=>tpCost(10); // 20-yr SMES cost at $10/m tape ($12.27M; positive & cleanly scorable)
function tpPred(T){const bx=tpBox(),n=narrow(),sl=PRED.slot(),y=n?bx.y+bx.h+90:sl.y,w=n?bx.w-90:sl.w;
 if(b===2)PRED.ask('tape_be',{q:'If tape drops to $10/m, what does SMES cost over 20 yr?',unit:'$M',min:9,max:15,truth:tpBE,fmt:v=>'$'+v.toFixed(1)+'M',x:n?bx.x:sl.x,y,w,a:k(2,1.6,2.4)});
 if(b===4){PRED.reveal('tape_be',n?bx.x:sl.x,y,{w,a:k(4,0,.6)})}}
const MONO="'JetBrains Mono',monospace",tpStep=(bt,i)=>b>bt?1:b<bt?0:cl((tb-.3-.7*i)/.8);
// beat 2: a spool pays out tape while the metre and dollar counters run
function tpBill(n,bx,a,T){if(a<=0)return;const sx=bx.x+bx.w*.14,sy=bx.y+bx.h*.35,R=Math.min(bx.w*.11,60),e=b>1?1:cl((tb-.3)/2.2),ex=bx.x+bx.w;
 for(let i=0;i<7;i++){const r=R*(1-.08*i)*(1-.3*e*(i/6));line([...Array(41)].map((_,j)=>[sx+r*Math.cos(j/40*TAU2),sy+r*.92*Math.sin(j/40*TAU2)]),i?GR:INK,a*(i?.35:.9),1)}
 dot(sx,sy,3,INK,a);const ty=sy+R*.92,tx=mix(sx,ex,e);line([[sx,ty],[tx,ty]],G,a,1.4);line([[sx,ty+4],[tx,ty+4]],G,a*.4,1);
 for(let j=0;j<24;j++){const u=((j/24)+T*.05)%1,x=sx+(ex-sx)*u;if(x<tx)line([[x,ty-2],[x,ty+6]],G,a*.5,1)}
 const km=67.9*e,cy=ty+(n?50:70);txt('tape wound',bx.x,cy,GR,'left',13,a);txt(km.toFixed(0)+' km',bx.x,cy+30,INK,'left',20,a,"'Michroma',sans-serif");
 const e2=tpStep(1,3),x2=bx.x+bx.w*(n?.5:.42);txt('× $18 per metre',x2,cy,GR,'left',13,a*e2);txt('≈ $'+(1.22*cl(e2*1.2)).toFixed(2)+'M',x2,cy+30,G,'left',20,a*e2,"'Michroma',sans-serif")}
// beat 4: straight-line prediction, then the model's answer at $10/m
function tpHalf(X,Y,a){if(a<=0)return;const e1=TH.post?1:tpStep(3,0),e2=TH.half?0:TH.post?cl((tb-.3)/.8):tpStep(3,2),pv=13.560-.1449*8*e1;
 c.setLineDash([3,5]);line([[X(18),Y(13.560)],[X(18-8*e1),Y(pv)]],INK,a*.8,1);c.setLineDash([]);
 if(e1>.99){c.globalAlpha=a;c.strokeStyle=INK;c.lineWidth=1;c.beginPath();c.arc(X(10),Y(12.40),4,0,TAU2);c.stroke();c.globalAlpha=1;
  const nn=narrow();line([[X(10),Y(12.40)],[X(10)+(nn?10:-30),Y(12.40)-50]],AX,a,1);txt(TH.half?'straight-line prediction: ?':'prediction: $12.40M',X(10)+(nn?6:-34),Y(12.40)-54,MU,nn?'left':'right',13,a)}
 if(e2>0){const pts=[];for(let p=18;p>=mix(18,10,e2);p-=.25)pts.push([X(p),Y(tpCost(p))]);line(pts,GR,a,1.3);
  if(e2>.99){dot(X(10),Y(12.40),4,INK,a);line([[X(10),Y(12.40)],[X(10)+30,Y(12.40)+40]],AX,a,1);txt('ledger: $12.40M, still above',X(10)+34,Y(12.40)+54,INK,'left',13,a)}}}

// beat 3 is split in two (guess, then answer); the drawing code keeps its original beat numbers via this map
const TH={half:0,post:0};
function draw2(T){const nb=b,ob=nb<=3?nb:nb-1;TH.half=nb===3;TH.post=nb===4;b=ob;try{sceneTape(T)}finally{b=nb}}
scene(4.5,{t:'What if tape gets cheap?',d:draw2,beats:[
 {h:'what are we paying for?',p:'Tape is the biggest single item in the magnet line of the cost stack. The rebased coil is wound from about 68 km of REBCO tape. Only one thin ceramic layer superconducts; the rest is metal for strength and safety.',e:'Ic ∝ width × REBCO thickness × Jc',f:['68 km','of tape'],n:'Full narration: The rebased 3.3 kV-optimised coil (57.6 MJ, 5.57 kA, 11.6 T) winds 67.9 km of 4 mm REBCO tape-equivalent (talks/spinor/explainer/live/tape_sweep.py). Layer thicknesses are drawn to show the order of the stack and are not to scale.'},
 {h:'the tape bill',p:'How big is the tape bill? About 68 km at $18 a metre is roughly $1.22M bare tape before striation premium or winding.',e:'tape cost = length × price per metre',f:['$1.22M','bare tape'],n:'67.9 km × $18/m = $1.222M bare tape ($1.405M with the 15% striation premium). With fixed winding labor per km, each $/m changes the 20-year SMES PV by $0.1449M (2.13× bare tape length due to striation, contingency/BOP, 2%/yr O&M less salvage). Source: talks/spinor/explainer/live/tape_sweep.py. Caveats: the design is held fixed, so the optimiser does not re-optimise geometry as tape price moves.'},
 {q:'tape_be',i:true,h:'today’s price loses',pq:'At $18 per metre, the central case, SMES costs $13.56M over 20 years, more than the supercap at $11.01M. Guess what SMES costs if tape drops to $10/m, and lock it before you touch anything.',p:'Locked. With winding labor held fixed per km of tape, each dollar off the tape price takes $0.145M off the SMES total. Keep your guess in mind; the next beats walk the price down.',e:'cost rises $0.145M per $/m',f:['+$2.55M','at $18/m'],n:'Prediction beat: sweep from talks/spinor/explainer/live/tape_sweep.py on the 3.3 kV-optimised headline coil (67.9 km tape, 3×25 W N+1 cryocoolers, fixed winding labor, matching live/model.js identically): $30/m → $15.30M, $18/m → $13.56M, $10/m → $12.40M, $4/m → $11.53M; supercap median $11.01M.'},
 {h:'what if tape drops 44% to $10/m?',p:'Let us predict first. If tape falls from $18 to $10 a metre (a 44% cut), the slope takes 8 × $0.145M off the SMES total. Work it out: does SMES drop below the supercap’s $11.01M?',e:'ΔC ≈ 0.145 $M per $/m × Δp',f:['?','SMES at $10/m'],n:'Prediction step: the dashed line is the straight-line extrapolation from today’s price. The answer comes on the next beat.'},
 {h:'$10/m is not enough',p:'The slope gives 13.56 − 8 × 0.145 ≈ $12.40M, and the ledger agrees: still $1.40M above the supercap. Cutting tape price 44% trims less than half the gap.',e:'13.56 − 8 × 0.145 ≈ 12.40',f:['+$1.40M','at $10/m'],n:'Source: talks/spinor/explainer/live/tape_sweep.py matching live/model.js identically.'},
 {h:'tape alone cannot close 20 MW AC',p:'Drag the price all the way down to $2/m. Fixed-design break-even sits at $0.37/m — far below the $3/m assumed long-run floor — so even $4/m tape leaves +$0.53M on a 20 MW AC bus. To win, SMES needs a medium-voltage DC bus and scale.',e:'break-even $0.37/m (below $3/m floor)',f:['+$0.53M','even at $4/m'],n:'Full narration: With winding labor fixed per km of tape (matching export_grid.py and wbs.py), the fixed-design slope is $0.1449M per $/m and break-even sits at $0.37/m — well below the $3/m assumed aggressive long-run floor. The knob under the plot sets LIVE tape for the whole deck and matches the plotted curve identically.'}]});
})();
