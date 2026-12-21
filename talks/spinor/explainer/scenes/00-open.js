// Scene -2: the cold open. Full-screen modelled S1 site trace (SIM.trace, 50 Hz window), audible once sound is on.
// The caption holds back for 4 s (beat flag hold:4, handled by core), then the deck moves on to the drag-the-swing opener.
// A click starts the sound (core has no click-to-begin, so the beat is interactive and this scene takes the click).
// The trace clock is aligned so the first drop lands 1.5 s in, and again 1.5 s after the sound starts.
(()=>{
let tr=null,lastI=-1,cliffT=-9,cliffAt=0,adv=false,off=null,t0=0,wasOn=false;
const WIN=8; // seconds of trace on screen
scene(-2,{t:'The problem, scoped',d(T){
 if(b===1){
  // Beat 1: plain-English outsider primer (scale, swing, horizon & contenders)
  const nw=narrow(),x0=L().x,w=nw?W-2*x0:Math.min(W-x0-530,660),y0=H*(nw?.17:.19);
  const JM="'JetBrains Mono',monospace",GR='#8a908d';
  const cards=[
   ['01 · SCALE — WHAT IS A 20–100 MW AI HALL?','From one hall to a gigawatt campus',G,['Enterprise data center: 5–20 MW (~10k homes); AI hall: 20–100 MW','Frontier campuses (Colossus, Stargate): 300 MW–1+ GW (many halls)','Baseline models one 20 MW hall (~10k GPUs), then scales to 100 MW']],
   ['02 · THE SWING — WHY AI BREAKS SMOOTH GRIDS','Tens of thousands of chips in lockstep',O,['Normal cloud servers run independent jobs → power averages flat','Synced AI training drops 10+ MW in ms (like a stadium jumping at once)','Utility turbines are too slow → sites need a fast shock absorber']],
   ['03 · CONTENDERS & 20-YR HORIZON','Supercaps vs Superconducting Magnet',INK,['Supercaps: ultra-fast batteries — cheaper upfront, chemically wear out','SMES: magnetic coil — zero chemical wear, needs cryo & always-on power','GPUs swap every 3–5 yr; substations last 20 yr → compare 20-yr cost']]
  ];
  const ch=nw?122:134,gap=nw?12:16;
  cards.forEach(([tag,head,col,lines],idx)=>{
   const ca=k(1,.08+idx*.2,.55+idx*.2),yy=y0+idx*(ch+gap);
   c.globalAlpha=ca*.92;c.fillStyle='#0a0d0c';c.fillRect(x0,yy,w,ch);
   c.strokeStyle=col;c.lineWidth=1;c.globalAlpha=ca*.65;c.strokeRect(x0+.5,yy+.5,w,ch);
   c.fillStyle=col;c.globalAlpha=ca;c.fillRect(x0,yy,3,ch);c.globalAlpha=1;
   txt(tag,x0+16,yy+23,col,'left',11,ca,JM);
   txt(head,x0+16,yy+46,INK,'left',nw?13:15,ca,"'Michroma',sans-serif");
   lines.forEach((ln,j)=>txt('· '+ln,x0+16,yy+70+j*20,GR,'left',nw?11:12,ca));
  });
  return;
 }
 if(b===2){
  // Beat 2: plain-English guide to AC / 800 V DC / MVDC buses
  const nw=narrow(),x0=L().x,w=nw?W-2*x0:Math.min(W-x0-530,660),y0=H*(nw?.18:.2);
  const JM="'JetBrains Mono',monospace",GR='#8a908d';
  txt('A BUS = THE MAIN ELECTRICAL HIGHWAY FROM UTILITY TO RACKS',x0,y0-16,INK,'left',11,k(2,0,.6),JM);
  const buses=[
   ['AC BUS · TODAY’S STANDARD','Supercaps win (+$2.55M)',O,['Utility AC comes in; BOTH sides need big AC/DC converters ("translators")','Converters are ~40% of cost and nearly tied → cheaper storage wins']],
   ['800 V DC BUS · NEXT-GEN AI RACKS','Supercaps win harder (+$3.05M)',O,['Low-voltage DC highway inside the hall (next-gen GPU racks)','Supercaps fit ~1,000 V naturally; magnets want kV → SMES penalized']],
   ['MVDC BUS · ~10,000 V DC (SST LINK)','Only bus where SMES flips (−$1.37M*)',G,['High-voltage DC highway (e.g., inside a solid-state transformer)','SMES uses one kV converter; low-V supercaps need an extra isolated stage']]
  ];
  const ch=nw?114:124,gap=nw?14:18;
  buses.forEach(([tag,head,col,lines],idx)=>{
   const ca=k(2,.08+idx*.2,.55+idx*.2),yy=y0+idx*(ch+gap);
   c.globalAlpha=ca*.92;c.fillStyle='#0a0d0c';c.fillRect(x0,yy,w,ch);
   c.strokeStyle=col;c.lineWidth=1;c.globalAlpha=ca*.65;c.strokeRect(x0+.5,yy+.5,w,ch);
   c.fillStyle=col;c.globalAlpha=ca;c.fillRect(x0,yy,3,ch);c.globalAlpha=1;
   txt(tag,x0+16,yy+24,col,'left',11,ca,JM);
   txt(head,x0+16,yy+48,INK,'left',nw?13:15,ca,"'Michroma',sans-serif");
   lines.forEach((ln,j)=>txt('· '+ln,x0+16,yy+74+j*21,GR,'left',nw?11:12,ca));
  });
  return;
 }
 if(!tr)tr=SIM.trace('S1');
 // first cliff of the high-rate window, so the opening drop is guaranteed to land on screen and on the speaker
 if(tr&&off===null){off=0;for(let i=4;i<tr.hi.length;i++)if(tr.hi[i]-tr.hi[i-4]<-2.5){off=i/tr.hi_hz-1.5;break}}
 if(tb<.05){t0=0;adv=false}
 if(M.click){M.click=null;if(!AUD.on)AUD.toggle(true);else go(1)}
 if(AUD.on&&!wasOn){t0=tb;cliffT=-9}wasOn=AUD.on;
 const tl=tb-t0;const nw=narrow(),x0=nw?16:W*.06,x1=W-(nw?16:W*.06),y0=H*(nw?.16:.14),y1=H*(nw?.56:.66);
 const lo=0,hi=22,Y=p=>y1-(p-lo)/(hi-lo)*(y1-y0);
 // pull back: after 8.5 s the trace shrinks toward the centre and fades; at 10 s we move on to the opener
 const pull=ease(cl((tl-8.5)/1.5)),sc=1-.85*pull,cx=W/2,cy=H*.5;
 c.save();c.translate(cx,cy);c.scale(sc,sc);c.translate(-cx,-cy);c.globalAlpha=1;
 if(!tr){txt('trace data missing (live/traces.js)',x0,H/2,Rd,'left',14);c.restore();return}
 const span=tr.hi.length/tr.hi_hz,now=(((tl+off)%span)+span)%span,a=1-pull;
 // grid and axis
 for(const p of[0,10,20]){line([[x0,Y(p)],[x1,Y(p)]],'#1c201e',a,1);txt(p+' MW',x0,Y(p)-5,D,'left',11,a*.8,"'JetBrains Mono',monospace")}
 // the trace: last WIN seconds, newest at the right edge
 const pts=[],n=Math.ceil(WIN*tr.hi_hz);for(let i=0;i<=n;i++){const t=now-WIN+i/tr.hi_hz,tt=((t%span)+span)%span;pts.push([x0+(i/n)*(x1-x0),Y(tr.atHi(tt))])}
 c.globalAlpha=a*.12;c.fillStyle=G;c.beginPath();c.moveTo(x0,y1);pts.forEach(p=>c.lineTo(p[0],p[1]));c.lineTo(x1,y1);c.fill();c.globalAlpha=1;
 line(pts,G,a,nw?1.6:2);const P=tr.atHi(now);dot(x1,Y(P),4,INK,a);glow(x1,Y(P),26,'rgba(61,255,154,.5)',a*.7);
 // detect each iteration's cliff (a fast drop) for the thud and the −10 MW mark
 const i=Math.floor(now*tr.hi_hz);if(i!==lastI){const dp=tr.hi[i]-tr.hi[(i-4+tr.hi.length)%tr.hi.length];if(dp<-2.5&&T-cliffT>1){cliffT=T;cliffAt=now;AUD.thud(.35);if(AUD.on)AUD.buzz(30)}lastI=i}
 const ago=now-cliffAt;if(ago>=0&&ago<WIN&&T-cliffT<2.2){const cxp=x1-(ago/WIN)*(x1-x0);txt('−10 MW',cxp+8,Y(8),Rd,'left',13,a*(1-(T-cliffT)/2.2),"'JetBrains Mono',monospace")}
 AUD.tone('open',{f:45+4*P,g:.05,type:'sawtooth'});AUD.noise('openhiss',{g:.012*P/20,f:300+40*P,q:.8});
 txt(nw?'modelled site trace S1':tr.label,x0,y1+(nw?22:28),D,'left',11,a,"'JetBrains Mono',monospace");
 c.restore();
 if(!AUD.on)txt('click or press s to hear it',W-(nw?16:56),nw?52:44,G,'right',12,(.55+.35*Math.sin(T*2.4))*(1-pull),"'JetBrains Mono',monospace");
 if(tl>10&&!adv&&SC[s].key===-2&&STATE.mode!=='pitch'){adv=true;go(1)}
},beats:[
 {hold:4,i:true,h:'',p:'You are looking at 10,000 GPUs breathing in unison. Every few seconds, 10 megawatts vanish in milliseconds — and the power grid was never built for this.',e:'',f:['',''],n:'Cold open. Modelled site trace S1 (one big synchronised job) from the deck’s scenario generator, 50 Hz window. Each training iteration drops about 10 MW in a fraction of a second. Sound starts on the first click or the s key; the trace clock restarts then so the first drop is heard. Caveats: this is a modelled scenario; no measured trace is shown.'},
 {h:'the problem, in plain English',p:'**I set out to find where a superconducting magnet beats a supercapacitor bank.** This is the story of why it mostly doesn’t — and the narrow opening where it still could.\n\nTraditional cloud data centers hum like a flat line because millions of users average out. An AI training hall (20–100 MW, stacked into 300 MW–1 GW campuses like Colossus and Stargate) runs tens of thousands of GPUs in **lockstep**, dropping 10+ MW in milliseconds like a stadium jumping at once. GPUs swap every 3–5 years, but substations are **20-year assets** — so we price two electrical shock absorbers over 20 years: **supercapacitors** (cheap upfront, chemically wear out) vs **SMES** (a magnetic coil with zero chemical wear, but cryo cooling and always-on power).',e:'scope: 20-yr facility TCO (5% real) · smoothing only',f:['SMES vs SC','20–100 MW · 20 yr'],n:'Plain-English context: (1) Scale — enterprise data centers are ~5–20 MW; modern AI training halls are 20–100 MW, grouped into 300 MW–1+ GW frontier campuses. Even a 1 GW campus is built from modular 20–100 MW electrical blocks (and SMES would deploy as 5–10 modular 100 MW coils rather than one monolithic GW magnet). (2) Duty — our central 20 MW 0.2 Hz reference case has a 16.9 MW / 19.7 MJ trace residual, margined to 19 MW / 29.6 MJ usable (57.6 MJ stored); meeting ERCOT\'s draft ≤10 MW pp / 5 s variation screen needs ~0.05 Hz (~51.3 MJ). (3) Horizon — substations and utility interconnections are 20-yr infrastructure.'},
 {h:'what is a bus — and why it decides the winner',p:'Before any physics, you need one piece of electrical jargon: a **bus** is just the main electrical highway carrying power from the utility substation to the server racks.\n\nA gigawatt campus actually has **two voltage layers**: the substation steps utility power down, and the hall feeds racks (increasingly at **800 V DC**, NVIDIA’s next-gen standard). Because power converters are ~40% of total cost, the bus you plug into decides who pays an extra translator tax. On **AC** and **800 V DC**, supercapacitors win. Only upstream — on an emerging **~10 kV MVDC** highway inside a solid-state transformer (SST) — can SMES flip ahead.',e:'bus voltage decides which side pays for extra conversion',f:['AC / 800V / MVDC','electrical highway'],n:'Bus guide for non-electrical readers: MVDC / SST is the NEWER emerging architecture (cutting 1–2% conversion losses = 10–20 MW saved per GW campus, though still early-commercial). On AC (today\'s standard), both sides need AC/DC converters so cheaper storage (supercaps) wins (+$2.55M). On 800 V DC (next-gen AI racks), supercaps match the voltage naturally while high-power SMES wants several kV (+$3.05M direct / +$6.87M isolated). On 10 kV MVDC (e.g., an SST internal link), SMES plugs in with one simpler converter while low-voltage supercaps need an isolated step-down stage (−$1.37M at 1× materials, conditional on supercaps not being series-stacked).'}]});
})();
