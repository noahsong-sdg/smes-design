// Scene 10: the window closes. Supercap price learning erodes the 100 MW lead; the build factor eats the rest.
(()=>{
const Y0=2026,Y1=2040,GR='#8a908d',AX='#5b615e',MI="'Michroma',sans-serif",JM="'JetBrains Mono',monospace";
// model points at 2026, 2030, 2040 (time.md, NbTi 100 MW, materials cost)
const CUR=[[[11.1,9.5,6.2],'−3 %/yr'],[[11.1,8.1,2.6],'−6 %/yr']],YRS=[2026,2030,2040];
const wiR=()=>narrow()?{x:20,y:H*.22,w:W-40,h:H*.26}:{x:L().x,y:Math.max(240,H*.3),w:Math.min(W-530-L().x,660),h:H*.44};
const wiAx=(R,title,a,top,ticks)=>{const px=R.x+40,py=R.y+8,pw=R.w-(narrow()?100:140),ph=R.h-60,X=Y=>px+(Y-Y0)/(Y1-Y0)*pw,V=g=>py+ph*(1-g/top);
 txt(title,R.x,R.y-10,INK,'left',14,a);line([[px,py],[px,py+ph],[px+pw,py+ph]],AX,a,1);
 ticks.filter(g=>g!==0).forEach(g=>txt(String(g),px-8,V(g)+4,AX,'right',13,a));[2026,2030,2035,2040].forEach(Y=>txt(String(Y),X(Y),py+ph+18,AX,'center',13,a));return{X,V,px,py,pw,ph}};
// live: the supercap cell price as an index on today's $12k/kWh, and the 100 MW lead read off the documented model points
// (lead is monotone in the price index across all five points, so we interpolate between them; outside, we clamp)
const wiPts=[[.42,2.6],[.653,6.2],[.781,8.1],[.885,9.5],[1,11.1]];
const wiLead=ix=>{const q=cl(ix,.42,1);for(let i=1;i<wiPts.length;i++)if(q<=wiPts[i][0]){const[a0,v0]=wiPts[i-1],[a1,v1]=wiPts[i];return v0+(v1-v0)*(q-a0)/(a1-a0)}return 11.1};
const wiIx=()=>window.LIVE?LIVE.x.sc_kwh/12000:1;
function wiReticle(R,a){for(let i=0;i<=10;i++){const x=R.x+R.w*i/10,y=R.y-20+(R.h+40)*i/10;line([[x,R.y-20],[x,R.y+R.h+20]],'#0f1211',a,1);line([[R.x,y],[R.x+R.w,y]],'#0f1211',a,1)}}
function draw(T){const R=wiR(),nw=narrow(),fs=13;
 // beat 0: compounding price decline
 if(b===0){const a=k(0,0,1),A=wiAx(R,'supercap cell price, today = 1',a,1,[0,.5,1]),p=k(0,.6,3);
  [[.97,B,1.8,'−3 %/yr'],[.94,GR,1.2,'−6 %/yr']].forEach(([r,col,lw,lab],i)=>{const pts=[];for(let j=0;j<=56;j++){const t=14*j/56*p;pts.push([A.X(Y0+t),A.V(r**t)])}
   line(pts,col,a,lw);const e=pts[56];dot(e[0],e[1],3,col,a);txt(lab+'  '+(r**(14*p)).toFixed(2),e[0],e[1]+22,col,'right',fs,a,JM)});
  // live crosshair: where the chosen cell price sits, and the year the −3 %/yr path reaches it
  if(window.LIVE){const ix=wiIx(),la=k(0,2.4,3.4),yv=A.V(cl(ix,0,1.05)),yr=ix<1?Y0+Math.log(ix)/Math.log(.97):Y0;
   c.setLineDash([2,4]);line([[A.px,yv],[A.px+A.pw,yv]],G,la*.7,1);if(yr<=Y1&&ix<1)line([[A.X(yr),yv],[A.X(yr),A.py+A.ph]],G,la*.5,1);c.setLineDash([]);
   {const ry=A.py+A.ph+42,rw=A.pw*.45;line([[A.px,ry],[A.px+rw,ry]],AX,la*.6,1);LIVE.knob('sc_kwh',A.px,ry,A.px+rw,ry,{lo:0,hi:12600,a:la,col:G,label:'cell price '+LIVE.fmt('sc_kwh')+'/kWh',dx:rw+16-rw*cl(ix*12000/12600,0,1),dy:4})}
   if(ix<1)txt(yr<=Y1?'reached about '+Math.round(yr):'beyond 2040 at −3 %/yr',A.px+A.pw,yv-8,G,'right',fs,la)}}
 // beats 1-2: the lead falls
 if(b===1||b===2){const a=k(1,0,1),A=wiAx(R,'lead of SMES over supercaps at 100 MW, $M',a,12,[0,4,8,12]);
  dot(A.X(Y0),A.V(11.1),3.5,INK,a);txt('$11.1M today',A.X(Y0)+10,A.V(11.1)-10,INK,'left',fs,a);
  CUR.forEach(([vs,nm],i)=>{const p=k(i+1,.3,3);if(p<=0)return;const ye=mix(Y0,Y1,p),cur=b===i+1,col=cur?G:GR,pts=[[A.X(Y0),A.V(vs[0])]];
   for(let j=1;j<3;j++){if(ye>=YRS[j])pts.push([A.X(YRS[j]),A.V(vs[j])]);else{const f=(ye-YRS[j-1])/(YRS[j]-YRS[j-1]);pts.push([A.X(ye),A.V(mix(vs[j-1],vs[j],f))]);break}}
   if(cur&&pts.length>1){c.globalAlpha=.08;c.fillStyle=G;c.beginPath();c.moveTo(pts[0][0],A.V(11.1));pts.forEach(q=>c.lineTo(q[0],q[1]));c.lineTo(pts[pts.length-1][0],A.V(11.1));c.fill();c.globalAlpha=1}
   line(pts,col,1,cur?1.8:1.2);pts.forEach(q=>dot(q[0],q[1],3,col,1));const e=pts[pts.length-1],v=ye<2030?mix(vs[0],vs[1],(ye-Y0)/4):mix(vs[1],vs[2],(ye-2030)/10);
   txt(`${nm}: $${v.toFixed(1)}M`,e[0]-12,e[1]+22,col,'right',fs,1)});
  // live: the lead at the chosen cell price, read off the model points
  if(window.LIVE){const ix=wiIx(),v=wiLead(ix),la=k(b,2,3);if(Math.abs(ix-1)>1e-6){const yv=A.V(v);
   c.setLineDash([2,4]);line([[A.px,yv],[A.px+A.pw,yv]],G,la*.6,1);c.setLineDash([]);
   txt('at '+LIVE.fmt('sc_kwh')+'/kWh: lead ≈ $'+v.toFixed(1)+'M'+(ix<.42||ix>1?' (clamped)':''),A.px+4,yv-8,G,'left',fs,la)}
   const ry=A.py+A.ph+42,rw=A.pw*.45;line([[A.px,ry],[A.px+rw,ry]],AX,la*.6,1);LIVE.knob('sc_kwh',A.px,ry,A.px+rw,ry,{lo:wiPts[0][0]*12000,hi:12000,a:la*.9,col:G,label:'cell price '+LIVE.fmt('sc_kwh')+'/kWh',dx:rw+16-(A.px+rw*(cl(ix,.42,1)-.42)/.58-A.px),dy:4})}
  if(b===2){const la=k(2,3,3.8);line([[A.X(2040)-4,A.V(6.2)],[A.X(2040)-4,A.V(2.6)]],G,la,1.5)}}
 // beat 3: the build factor against break-even
 // beat 3: predict the break-even build factor. Beat 4: reveal it, then move it through time.
 if(b===3)PRED.ask('win_be',{q:'Under what build factor (× materials) does a 100 MW coil beat supercaps today?',unit:'×',min:1,max:10,log:true,truth:3.3,fmt:v=>v.toFixed(1),x:nw?R.x:PRED.slot().x,y:nw?R.y+R.h*.45:PRED.slot().y,w:nw?undefined:PRED.slot().w});
 if(b===4)wiBE(T,R,nw,fs);
 // beat 5: takeaway
 if(b===5){const tk=k(5,0,1.2),cy=R.y+R.h*.3,sz=nw?16:24;
  txt('Build the magnet case now,',R.x,cy,INK,'left',sz,tk,MI);
  txt('at scale, on a DC bus,',R.x,cy+sz*1.8,INK,'left',sz,k(5,.6,1.8),MI);
  txt('in a short series.',R.x,cy+sz*3.6,G,'left',sz,k(5,1.2,2.4),MI);
  const g=k(5,2.4,3.4);line([[R.x,cy+sz*4.6],[R.x+(R.w*.6)*g,cy+sz*4.6]],G,.6,1)}}
// ---- break-even build factor through time (beat 4) ----
// Lead at materials cost vs the supercap price index: the five model points above, extended below index 0.42 along
// the last segment's slope (marked extrapolated). Break-even scaling (our assumption, stated on screen): the factor's
// excess over 1 is proportional to the lead, anchored at 3.3× with the $11.1M lead in 2026 (nbti-100mw.md).
const wiLeadX=ix=>ix>=.42?wiLead(ix):2.6+(ix-.42)*(6.2-2.6)/(.653-.42);
const wiBEf=(Y,d)=>1+2.3*Math.max(0,wiLeadX(Math.pow(1-d,Y-Y0)))/11.1;
const WI={d:.03,y:2026,key:'',fan:null};
function wiFan(){const kk=WI.d.toFixed(4);if(WI.key===kk)return WI.fan;WI.key=kk;const R2=SIM.rng(7),N=400,ys=[];for(let Y=Y0;Y<=Y1;Y++)ys.push(Y);
 const ds=[...Array(N)].map(()=>Math.max(0,WI.d-.02+.04*R2()));
 WI.fan=ys.map(Y=>{const v=ds.map(d=>wiBEf(Y,d)).sort((p,q)=>p-q);return[Y,v[Math.floor(N*.05)],v[Math.floor(N*.25)],v[Math.floor(N*.5)],v[Math.floor(N*.75)],v[Math.floor(N*.95)]]});return WI.fan}
function wiBE(T,R,nw,fs){const a=k(4,0,1),rv=PRED.reveal('win_be',nw?R.x:PRED.slot().x,nw?R.y-34:PRED.slot().y,{w:nw?R.w:PRED.slot().w,a}),A=wiAx(nw?{x:R.x,y:R.y+60,w:R.w,h:R.h-60}:{x:R.x,y:R.y-40,w:R.w,h:R.h},'break-even build factor, 100 MW NbTi, × materials',a*k(4,1.4,2),5,[0,1,2,3,4,5]);
 const V=A.V,fan=wiFan(),fa=a*k(4,1.6,2.6);
 // where real builds land: first and tenth unit bands
 c.globalAlpha=fa*.1;c.fillStyle=INK;c.fillRect(A.px,V(4.6),A.pw,V(3.1)-V(4.6));c.fillStyle=B;c.globalAlpha=fa*.14;c.fillRect(A.px,V(2.8),A.pw,V(2.0)-V(2.8));c.globalAlpha=1;
 txt('first unit',A.px+A.pw+10,V(3.85)+4,GR,'left',fs,fa);txt('tenth unit',A.px+A.pw+10,V(2.4)+4,B,'left',fs,fa);
 const band=(lo,hi,al)=>{c.globalAlpha=fa*al;c.fillStyle=G;c.beginPath();fan.forEach((r,i)=>{const p=[A.X(r[0]),V(r[hi])];i?c.lineTo(...p):c.moveTo(...p)});[...fan].reverse().forEach(r=>c.lineTo(A.X(r[0]),V(r[lo])));c.closePath();c.fill();c.globalAlpha=1};
 band(1,5,.12);band(2,4,.2);line(fan.map(r=>[A.X(r[0]),V(r[3])]),G,fa,1.8);
 // extrapolated stretch: index below the lowest model point
 const xe=fan.find(r=>Math.pow(1-WI.d,r[0]-Y0)<.42);if(xe){c.setLineDash([2,4]);line([[A.X(xe[0]),A.py],[A.X(xe[0]),A.py+A.ph]],AX,fa,1);c.setLineDash([]);txt('extrapolated →',A.X(xe[0])+4,A.py+12,AX,'left',fs,fa)}
 const be=wiBEf(WI.y,WI.d),cx=A.X(WI.y);line([[cx,A.py],[cx,A.py+A.ph]],INK,fa*.5,1);dot(cx,V(be),4.5,G,fa);glow(cx,V(be),18,'rgba(61,255,154,.3)',fa);
 const fb=document.querySelector('#fig b');if(fb&&rv>=1){const s2=be.toFixed(1)+'×',sub='break-even, built in '+Math.round(WI.y);if(fb.textContent!==s2)fb.textContent=s2;if(fb.nextSibling&&fb.nextSibling.textContent!==sub)fb.nextSibling.textContent=sub}
 const ky=A.py+A.ph+(nw?44:52),kw=nw?R.w-10:R.w*.4,ka=a*k(4,2,2.8);
 GAP.knob('wi_dec',{x:A.px,y:ky,w:kw,label:'supercap price decline',min:0,max:.08,get:()=>WI.d,set:v=>WI.d=v,fmt:v=>'−'+(v*100).toFixed(1)+' %/yr',a:ka,col:G});
 GAP.knob('wi_year',{x:nw?A.px:A.px+kw+64,y:nw?ky+40:ky,w:kw,label:'build year',min:Y0,max:Y1,get:()=>WI.y,set:v=>WI.y=Math.round(v),fmt:v=>String(Math.round(v)),a:ka,col:G});
}
scene(5,{t:'The window closes',d:draw,beats:[
 {h:'supercaps keep getting cheaper',p:'Cell prices have fallen about 3 % a year in real terms since 2006. Over 14 years that leaves a cell at about 65 % of today’s price.',e:'price(t) = price₀ · 0.97ᵗ',f:['0.65×','cell price by 2040'],n:'Full narration: Cell prices have fallen about 3 % a year in real terms since 2006. Compounded over 14 years, that leaves a cell at about 65 % of today’s price. At DOE’s funded-innovation rate of 6 % a year it falls to about 42 %. time.md: 2006 and 2026 list prices give about −3 %/yr real; −6 %/yr is DOE’s funded-innovation case. The compounding is exact arithmetic.'},
 {h:'the lead shrinks',p:'**Supercapacitors aren’t standing still.** Cell prices have fallen ~3% a year since 2006 (and DOE targets 6%/yr). Every year you wait, the competition gets cheaper.\n\nFeed that price curve into our 100 MW comparison and SMES’s materials-cost lead shrinks from $11.1M today to **$9.5M by 2030** and **$6.2M by 2040**.',e:'lead(2040) = $6.2M at −3 %/yr',f:['$6.2M','lead in 2040 at −3 %/yr'],n:'Model results at 2026, 2030 and 2040 (materials cost). Caveats: straight segments between the computed years.'},
 {h:'faster learning closes it',p:'And if prices fall 6 % a year? The lead drops to about $2.6M by 2040. The coil is best built early, while supercaps are still expensive.',e:'price(t) = price₀ · 0.94ᵗ',f:['$2.6M','lead in 2040 at −6 %/yr'],n:'Full narration: And if prices fall 6 % a year? The lead drops to $8.1M by 2030 and only about $2.6M by 2040. The coil is best built early, while supercaps are still expensive. Model results at the same three years. Caveats: no learning-by-doing for the magnet build, which would favour SMES.'},
 {q:'win_be',i:true,h:'but someone has to build it',p:'**Here is the real race:** that $11.1M lead assumed the magnet costs only its raw materials (1×). A finished magnet always costs more.\n\n**Lock a guess:** how many times its raw materials can a finished 100 MW coil cost today and still beat supercaps?',e:'win ⇔ build factor < break-even',f:['?','your guess first'],n:'A prediction beat. Lock a guess with Enter. The answer, 3.3×, is from nbti-100mw.md (0.1 Hz low-pass rule, 300 optimiser iterations).'},
 {i:true,h:'and the window narrows',p:'**Plain takeaway:** today a 100 MW coil breaks even at **3.3×** its materials. Unit #1 lands around **3.1–4.6×** (too expensive), while unit #10 drops into **2.0–2.8×** (a winner).\n\nBecause supercaps get cheaper every year, that 3.3× ceiling **falls toward the tenth-unit band**. Slide the build year and watch the window narrow — you have to get down the learning curve fast.',e:'win ⇔ build factor < 3.3',f:['3.3×','break-even build factor'],n:'Full narration: Those leads assume the coil costs only its materials. A built coil costs more. It beats supercaps if it costs under 3.3× its materials. Scaling a line-by-line estimate gives 3.1 to 4.6× for a first unit and 2.0 to 2.8× for the tenth. So the case needs a short series. nbti-100mw.md, 0.1 Hz low-pass rule. Live part: the break-even curve is back-of-envelope. It takes the model’s 100 MW lead at materials cost against the cell-price index (time.md points at 2026, 2030 and 2040 for −3 and −6 %/yr), extends it linearly below the lowest model point (dashed marker), and assumes break-even − 1 scales with that lead, anchored at 3.3× and $11.1M. The fan is a computed Monte Carlo over the decline rate only (400 uniform draws, knob ± 2 %/yr, our judgement). Caveats: the proportional scaling is our assumption and was never run through the optimiser; the work breakdown’s hours and rates are judgement; the margin at the tenth unit is about $2.4M on an $86M supercap cost.'},
 {h:'so what do we do?',p:'The magnet’s advantage is real but shrinks every year. It is strongest today, at 100 MW on a DC bus, built as one of several.',e:'strongest now, at scale, on MVDC',f:['now','is the window'],n:'Full narration: The magnet’s advantage is real, but it depends on the setup and it shrinks every year. It is strongest today, at 100 MW, on a medium-voltage DC bus, built as one of several. Magnet build cost is about half of the spread in the gap (how sure are we, act II).'}]});
})();
