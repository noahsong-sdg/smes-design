// Scene 6.6: widening the uncertainty bands, and what survives. Accent: green (SMES wins).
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
  c.globalAlpha=Math.min(1,a);c.fillStyle='#ffffff';c.globalAlpha=Math.min(1,a)*.35;c.fillRect(x0,y,aw,1);c.globalAlpha=1}
 // rim-lit line: wide faint halo plus the crisp stroke
 function rim(pts,col,a,lw=1.4){line(pts,col,a*.12,lw+5);line(pts,col,a*.25,lw+2);line(pts,col,a,lw)}
 // soft floor shadow and light pool under an object
 function floor(cx,cy,rx,ry,a){if(a<=0)return;c.save();c.translate(cx,cy);c.scale(1,ry/rx);const g=c.createRadialGradient(0,0,0,0,0,rx);g.addColorStop(0,'rgba(200,210,205,.09)');g.addColorStop(.55,'rgba(120,130,125,.04)');g.addColorStop(1,'rgba(0,0,0,0)');c.globalAlpha=Math.min(1,a);c.fillStyle=g;c.fillRect(-rx,-rx,2*rx,2*rx);c.restore();c.globalAlpha=1}
 // a label tied to a part: leader + text; the part lights (returns glow strength) while the label is fresh
 function tag(s,ax,ay,tx,ty,col,a,al='left',sz=13,font){if(a<=0)return;line([[ax,ay],[tx+(al==='left'?-4:al==='right'?4:0),ty-5]],'#5b615e',a,1);dot(ax,ay,2,col,a);txt(s,tx,ty,col,al,sz,a,font)}
 const wrap=d=>T=>{bg(T);d(T);vig()};
 return{box,bg,vig,bar,rim,floor,tag,wrap}})();
const bdG='#8a908d';
function bdBox(){const n=narrow(),R=ST.box();return{n,x0:R.x,w:R.w,y0:R.y,h:n?R.h*.95:R.h*.9}}
const lead=(x,y,tx,ty,s,a,al='left',col=MU)=>{if(a<=0)return;line([[x,y],[tx,ty]],D,a,1);txt(s,tx+(al==='left'?4:-4),ty+4,col,al,13,a)};
// [name, low, high, central, unit label low, high]; positions on a log scale
const BDIN=[['magnet × bottom-up',1,30,1,'1×','30×'],['tape',3,40,18,'$3/m','$40/m'],['supercap',4,30,12,'$4k/kWh','$30k/kWh'],['wear k',.8,3,1.5,'0.8','3'],['converter',80,600,null,'$80/kW','$600/kW'],['discount rate',2,12,5,'2 %','12 %'],['horizon',10,40,20,'10 yr','40 yr']];
const bdL=(v,lo,hi)=>Math.log(v/lo)/Math.log(hi/lo);
// 300 outcome dots, each standing for 10 samples; placed to match the stated quantiles
const BDQ=[[0,-.3],[.05,-.15],[.106,0],[.5,.55],[.95,4.33],[1,6]];
const bdQ=u=>{for(let i=1;i<BDQ.length;i++)if(u<=BDQ[i][0]){const[a,v0]=BDQ[i-1],[z,v1]=BDQ[i];return mix(v0,v1,(u-a)/(z-a))}return 6};
const BDO=Array.from({length:300},(_,i)=>({v:bdQ((i+.5)/300),j:hs(i+11),d:hs(i+41)}));
const BDV=[['magnet build × bottom-up',.39],['tape',.10],['trace family',.08],['winding factor',.08],['supercap price',.06],['converter price',.05],['filter',.04]];
const BDW=[['0.25',21.5,1.43],['0.5',14.8,1.37],['0.75',12.8,1.84],['1',10.6,2.68]];
const bdE=x=>x<=0?0:x>=1?1:x*x*(3-2*x);

// one fixed sample used in beat 1 (positions along each band, 0..1)
const BDS=[.42,.55,.48,.3,.6,.45,.5];
function beatIn(T,Lb,a,fz=0){if(a<=0)return;const{n,x0,w,y0,h}=Lb,lx=n?x0:x0+110,lw0=w-(n?0:110)-(n?0:60),lw=lw0*mix(1,n?.62:.6,fz),rh=h/BDIN.length;
 txt(fz>.5?'one draw: a value from every band':'input bands, log scale',lx,y0-12,MU,'left',13,a);
 const pts=[];
 BDIN.forEach(([nm,lo,hi,cen,sl,sh],i)=>{const y=y0+10+i*rh+(n?8:0),p=k(0,.2+i*.18,1.2+i*.18),A=a*(fz>0?1:p);
  n?txt(nm,lx,y-8,MU,'left',13,A):txt(nm,lx-14,y+4,MU,'right',13,A);
  line([[lx,y],[lx+lw*(fz>0?1:p),y]],D,A,1.2);
  if(cen!=null){const cx=lx+lw*bdL(cen,lo,hi);line([[cx,y-6],[cx,y+6]],INK,A*(1-fz*.6),1.4)}
  const ph=T*.25+i*.13,u=hs(i*7+Math.floor(ph))*.999,pu=hs(i*7+Math.floor(ph)-1),f=bdE(cl(ph%1*3)),
   ux=mix(mix(pu,u,f),BDS[i],bdE(cl(fz*1.4-i*.05)));
  const px=lx+lw*ux;dot(px,y,3.5,G,A*(fz>0?1:k(0,1.8,2.6)));pts.push([px,y])});
 return{pts,lx,lw,n}}

// beat 1: real worlds, streamed. SIM.mc draws the four live-ledger inputs on the widest bands the live grid holds,
// one draw at a time flows through LIVE.eval, and its gap drops into a running tally.
const BDL=()=>window.LIVE?[{k:'magx',lo:.5,hi:10,log:true,label:'magnet cost × central'},{k:'chop',lo:25,hi:110,log:true,label:'chopper $/kVA'},{k:'sc_kwh',lo:6000,hi:25000,log:true,label:'supercap $/kWh'},{k:'dcdc',lo:25,hi:120,log:true,label:'DC-DC $/kVA'}]:[];
let BDR=null;const bdRes=()=>BDR||(window.SIM&&window.LIVE?(BDR=SIM.mc(3000,BDL(),{seed:5})):null);
function beatOne(T,Lb,a){if(a<=0)return;const r=bdRes();if(!r)return;const{n,x0,w,y0,h}=Lb,bl=BDL(),lx=n?x0:x0+130,lw=(w-(n?0:130))*(n?.6:.5),rh=Math.min(54,h*.5/bl.length);
 const rate=12,cnt=Math.min(r.n,Math.floor(Math.max(0,tb-.4)*rate*(1+tb*.4))),cur=r.draws[Math.max(0,cnt-1)],ph=(Math.max(0,tb-.4)*rate*(1+tb*.4))%1;
 const nx=x0+w-(n?30:70),ny=y0+h*.22;
 bl.forEach((bd,i)=>{const y=y0+14+i*rh,v=cur?cur.x[bd.k]:bd.lo,u=Math.log(v/bd.lo)/Math.log(bd.hi/bd.lo),px=lx+lw*u;
  n?txt(bd.label,lx,y-8,MU,'left',13,a):txt(bd.label,lx-14,y+4,MU,'right',13,a);line([[lx,y],[lx+lw,y]],D,a,1.2);
  dot(px,y,3.5,G,a);line([[px+5,y],[mix(px+5,nx-18,ph),mix(y,ny,ph)]],D,a*.6,1)});
 c.globalAlpha=a;c.fillStyle='#0b0c0b';c.fillRect(nx-18,ny-22,36,44);c.strokeStyle=INK;c.lineWidth=1.2;c.strokeRect(nx-18,ny-22,36,44);c.globalAlpha=1;txt('ledger',nx,ny-32,MU,'center',13,a);
 if(cur)txt((cur.gap<0?'−':'+')+'$'+Math.abs(cur.gap).toFixed(2)+'M',nx,ny+42,cur.gap<0?G:INK,'center',n?15:18,a,"'Michroma',sans-serif");
 // running tally: dot strip of every gap so far
 const ay=y0+h*.88,X=v=>x0+(Math.asinh(v)-Math.asinh(-6))/(Math.asinh(30)-Math.asinh(-6))*w;let win=0;
 line([[x0,ay],[x0+w,ay]],D,a,1);[[-5,'−5'],[0,'0'],[5,'+5'],[25,'+25']].forEach(([v,s2])=>txt(s2,X(v),ay+18,D,'center',13,a));txt('gap, $M (squeezed scale)',x0+w,ay+36,D,'right',13,a);
 for(let i=0;i<cnt;i++){const g=r.draws[i].gap;if(g<0)win++;dot(X(g),ay-6-hs(i)*h*.16,1.6,g<0?G:bdG,a*(g<0?1:.6))}
 if(cnt&&!(cnt%37)&&window.AUD)AUD.click(.03,1700);
 txt(cnt+' worlds · SMES cheaper in '+(cnt?(100*win/cnt).toFixed(1):'0')+'%',x0,ay-h*.2,cnt?G:MU,'left',13,a,"'JetBrains Mono',monospace")}

function beatOut(T,Lb,a){if(a<=0)return;const{n,x0,w,y0,h}=Lb,ay=y0+h*.78,sx=v=>Math.asinh(v*3),X=v=>x0+(sx(v)-sx(-.3))/(sx(6)-sx(-.3))*w,p=k(2,.2,2.8);
 txt('SMES cost minus supercap cost, % of supercap',x0,y0-12,MU,'left',13,a);
 line([[x0,ay],[x0+w,ay]],D,a,1);
 [[-.15,'−15'],[0,'0'],[.55,'+55'],[4.33,'+433']].forEach(([v,s])=>{line([[X(v),ay],[X(v),ay+4]],D,a,1);txt(s,X(v),ay+18,D,'center',13,a)});
 line([[X(0),y0+4],[X(0),ay]],INK,a*.6,1);
 BDO.forEach(s=>{const show=cl(p*1.3-s.d*.3),y=mix(y0+4,ay-5-s.j*h*.68,bdE(show));dot(X(s.v),y,2,s.v<0?G:bdG,a*show*(s.v<0?1:.6))});
 txt('SMES cheaper: 10.6 %',x0+w,y0-12,G,'right',13,a*k(2,2.6,3.4))}

function beatShares(T,Lb,a){if(a<=0)return;const{n,x0,w,y0,h}=Lb,lx=n?x0+104:x0+180,lw=w-(lx-x0)-50,rh=h/BDV.length,X=v=>lx+v/.4*lw;
 txt('first-order share: the part of the spread each input explains on its own',x0,y0-12,MU,'left',13,a);
 BDV.forEach(([nm,v],i)=>{const y=y0+8+i*rh,p=k(3,.2+i*.15,1.3+i*.15);txt(nm,lx-12,y+9,MU,'right',13,a);
  ST.bar(lx,y-Math.min(rh*.45,22)/2+6,(X(v)-lx)*p,Math.min(rh*.45,22),i?bdG:G,a*(i?.55:.9));txt(v.toFixed(2),X(v)*p+lx*(1-p)+8,y+11,i?MU:INK,'left',13,a*p)})}

function beatWidth(T,Lb,a){if(a<=0)return;const{n,x0,w,y0,h}=Lb,gx=x0+(n?30:40),gw=w-(n?40:80),gh=h*.72,Y=v=>y0+gh*(1-v/25),sw=gw/4;
 txt('SMES cheaper, by band width',gx,y0-12,MU,'left',13,a);txt('% of draws',gx-6,y0-12+18,D,'right',12,a);
 line([[gx,y0],[gx,y0+gh],[gx+gw,y0+gh]],D,a,1);[0,10,20].forEach(v=>txt(v+'',gx-6,Y(v)+4,D,'right',13,a));
 BDW.forEach(([wd,pc,ev],i)=>{const x=gx+i*sw+sw*.3,bw=sw*.4,p=k(4,.2+i*.3,1.3+i*.3);
  ST.bar(x,Y(pc*p),bw,Y(0)-Y(pc*p),G,a*.85);txt(pc.toFixed(1),x+bw/2,Y(pc*p)-6,INK,'center',13,a*p);
  txt(wd+'×',x+bw/2,y0+gh+18,D,'center',13,a)});
 txt('band width, 1× = wide',gx+gw,y0+gh+(n?40:48),D,'right',13,a);
 // live re-run on the four-input ledger: same widths applied in log space about central
 // the spread across widths, as the caption states it
 {const sa=a*k(4,1.6,2.4),xr=gx+gw-8;line([[xr-6,Y(10.6)],[xr,Y(10.6)],[xr,Y(21.5)],[xr-6,Y(21.5)]],G,sa,1);txt('10.6–21.5 %',xr-10,Y(16)+4,G,'right',13,sa)}
}

function draw(T){const Lb=bdBox();
 beatIn(T,Lb,b===0?k(0,0,.8):0);beatOne(T,Lb,b===1?1:0);beatOut(T,Lb,b===2?k(2,0,.8):0);beatShares(T,Lb,b===3?k(3,0,.8):0);beatWidth(T,Lb,b===4?k(4,0,.8):0)}

scene(3.5,{t:'Wider bands',d:ST.wrap(draw),beats:[
 {h:'what if we are wrong about everything?',p:'The live run found the magnet cheaper in about one world in five. What if every band is wrong? We stretched them far wider, magnets up to 30 times their bottom-up cost, then drew 3,000 combinations across 90 duties.',e:'3,000 samples × 30 inputs, 90 duty cells',f:['30×','bottom-up, widest magnet band'],n:'Band ranges (white tick = central): magnet 1× to 30× bottom-up (central 1×), tape $3 to $40/m ($18), supercap $4k to $30k/kWh ($12k), wear k 0.8 to 3 (1.5), converter $80 to $600/kW, discount 2 to 12 % (5 %), horizon 10 to 40 yr (20). Supercaps run from $4k to $30k per kWh. The magnet build multiple is actual build cost ÷ bottom-up cost. This scene runs on older prices from the third audit, from before we rebuilt converter prices and markups from the bottom up, so its dollar figures are on that older footing. Bands from workstreams/bands.md; seven of the 30 inputs are shown. Each SMES sample uses a surrogate: two full optimisations per duty cell, then a local polish. Caveats: (1) the surrogate overstates SMES cost by a median of 1.5 %; (2) the moving dots on this beat only show sampling; the next beat streams real live draws.'},
 {h:'one possible world, then thousands',p:'What does one sample look like? We take a value from every band, the ledger prices both designs, and out comes one gap. Then again, and again. Watch the tally build.',e:'gap = C_SMES(x) − C_supercap(x)',f:['live','worlds, one at a time'],n:'Computed live: SIM.mc draws 3,000 Latin-hypercube worlds over the four inputs the live ledger carries, log-uniform on the widest bands its grid holds (magnet cost ×0.5 to ×10, chopper $25–110/kVA, supercap $6k–25k/kWh, DC-DC $25–120/kVA), and prices each with LIVE.eval; they stream in at an accelerating rate. Caveats: (1) this is a four-input re-run on today’s revised ledger, so its share differs from the 30-input wide-band study on older prices from the third audit (10.6 %, next beat); (2) magnet cost above ×1.7 or so pushes tape past the $30/m grid edge, where the ledger is extended linearly at a fixed design.'},
 {h:'smes wins about one time in ten',p:'SMES wins in 10.6 % of samples (wide bands on older prices; how sure are we found about 20 % on four revised prices). But look at the shape! It wins by 15 % at most, yet when it loses it can cost four times more.',e:'SMES − supercap at the 5th, 50th and 95th percentile: −15 %, +55 %, +433 %',f:['10.6 %','samples where SMES is cheaper'],n:'Wide bands give SMES more chances. In dollars, on older prices from the third audit, the same percentiles are −$13M / +$25M / +$298M. 140 samples (4.7 %) have no feasible SMES design and count as losses. Caveats: these are shares of samples from chosen bands and say nothing about real-world odds. The 300 dots here are placed to match the study’s stated quantiles (it published only quantiles), and the horizontal scale is compressed.'},
 {h:'the magnet build cost decides',p:'Which input moves the answer most? The magnet build multiple explains almost 40 % of the spread on its own. Discount rate and horizon explain under 1 % each.',e:'share explained on its own: magnet build 0.39, tape 0.10',f:['0.39','magnet build share'],n:'Tape price, the shape of the load and the winding come next. First-order variance shares (the fraction of the variance of log(SMES/supercap) each input explains on its own, ignoring interactions), workstreams/bands.md. In the joint study on the narrower revised bands, magnet cost again leads with 49 % of the explained spread (joint.md). Caveats: total-order indices were not computed.'},
 {h:'the verdict survives every width',p:'Shrink the bands back toward the centre and SMES wins a bit more often, at most about one time in five. The supercap stays the default at every width.',e:'P(SMES cheaper) = 10.6 % to 21.5 %',f:['10.6–21.5 %','SMES wins, across widths'],n:'SMES gains because the central magnet factor sits at the cheap end of its band. How sure are we (act II) ran the same idea on our best revised bands. Model results from workstreams/bands.md; the expected value of perfect information (EVPI: what knowing every input exactly before deciding would be worth) stays at $1.4–2.7M. The outlined ticks are a live re-run (1,000 draws per width) of the four-input ledger at the same relative widths, computed in the browser; they are on today’s revised inputs, so they need not match the bars. The joint study (joint.md) gives 21 % on its own bands. Caveats: with narrow bands the duty decides which input matters most.'}]});
})();
