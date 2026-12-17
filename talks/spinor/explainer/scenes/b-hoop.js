// Break it yourself 2: tear the winding open. Drag the field up and the steel thinner; hoop stress p·r/t runs live until the band yields and tears.
(()=>{const AX0='#8a908d';
const TAU=6.2832,MU0=4e-7*Math.PI,RM=.97,T0=.185,SY=500,EPS_TEAR=.2,RHO=7900,SEG=120;
const GR='#8a908d',AX='#5b615e',ST='#b7bdba',MONO="'JetBrains Mono',monospace",BIG="'Michroma',sans-serif";
const ring=[...Array(SEG+1)].map((_,i)=>[Math.cos(i/SEG*TAU),Math.sin(i/SEG*TAU)]);
const CON=[];for(let l=0;l<5;l++)for(let a=0;a<60;a++)CON.push([.62+l*.085,(a+(l%2)*.5)/60*TAU,hs(l*97+a)]);
let S,lastT=0,lastKey='',bt={};
function hReset(){S={B:7.3,t:T0,eps:0,torn:false,tt:0,th:-.7,grab:null}}
hReset();
const pOf=B=>B*B/(2*MU0)/1e6,sig=(B,t)=>pOf(B)*RM/t,Ejl=B=>52.6*(B/7.26)**2,floorT=B=>RHO*Ejl(B)*1e6/(SY*1e6)/1000,massT=t=>5.65*t/T0;
const lab=(px,py,lx,ly,s,a,al='left',col=INK,sz=13,f)=>{if(a<=0)return;line([[px,py],[lx,ly]],AX,a,1);dot(px,py,2,col,a);txt(s,lx+(al==='left'?5:-5),ly+5,col,al,sz,a,f)};
function hVignette(){const g=c.createRadialGradient(W*.35,H*.45,Math.min(W,H)*.3,W*.35,H*.45,Math.max(W,H)*.8);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=g;c.fillRect(0,0,W,H)}
function hDraw(T){
 const n=narrow(),dt=cl(T-lastT,0,.05);lastT=T;const key=s+'.'+b;if(key!==lastKey){hReset();lastKey=key}
 const live=b===1,a0=k(0,0,1.5);
 const cx=n?W*.5:W*.29,cy=n?H*.33:H*.47,R=n?W*.2:Math.min(W*.12,H*.19),P2=(x,y,z=0)=>pr(x,z,y,cx,cy,R,0,.95);
 if(!live){S.B=7.3*k(0,.3,2.8);S.t=T0}
 const tv=t=>.04+t*1.1; // drawn band thickness in coil units
 // ---- input
 if(live){
  // a torn band resets itself once released, so the beat needs no reset control
  if(S.torn&&S.tt>5&&!M.down)hReset();
  if(M.down&&!S.torn){const dx=(M.x-cx)/R,dy=(M.y-cy)/(R*.6),rr=Math.hypot(dx,dy);
   if(!S.grab)S.grab=rr<.55?'B':rr>.85&&rr<1.7?'t':null;
   if(S.grab==='B')S.B=cl(7.3+(cy-M.y)/(R*.5)*4,0,16);
   if(S.grab==='t')S.t=cl((rr-1.06)/1.1,.015,.3)}
  if(!M.down)S.grab=null;M.dx=M.dy=0}
 const p=pOf(S.B),sg=sig(S.B,S.t),over=sg/SY;
 if(live&&!S.torn&&over>1)S.eps+=dt*(.035*(over-1)+.012);
 if(live&&!S.torn&&S.eps>=EPS_TEAR){S.torn=true;S.tt=0;hCommit('torn')}
 if(live&&!M.down&&S.eps>0&&!S.torn&&!S.sentY){S.sentY=true;hCommit('yield')}
 if(S.torn)S.tt+=dt;
 const el=.025*Math.min(over,1.2),rw=1+el+S.eps*.9;
 // ---- shadow and far layer: field dots in the bore
 c.globalAlpha=.55;c.fillStyle='#000';c.beginPath();c.ellipse(cx,cy+R*.28,R*1.4,R*.5,0,0,TAU);c.fill();c.globalAlpha=1;
 for(let x=-.45;x<=.46;x+=.15)for(let y=-.45;y<=.46;y+=.15)if(x*x+y*y<.22){const q=P2(x,y);dot(q[0],q[1],1.3+S.B/8,GR,a0*(.25+.04*S.B))}
 // ---- steel band: top and bottom edges plus rim struts, coloured by stress; split open after the tear
 const ri=rw+.04,ro=ri+tv(S.t),gap=S.torn?Math.min(1.4,.05+S.tt*.25):0,bandCol=S.torn||S.eps>0?Rd:over>.8?O:ST;
 const arc=(r,z)=>{const pts=[];for(let i=0;i<=SEG;i++){const th=S.th+gap/2+(TAU-gap)*i/SEG,rr=r*(1+(S.torn?.12*Math.min(S.tt,4)*Math.exp(-Math.abs(Math.sin((th-S.th)/2))*3):0));pts.push(P2(rr*Math.cos(th),rr*Math.sin(th),z))}return pts};
 for(const z of[-.1,.1])for(const r of[ri,ro])line(arc(r,z),bandCol,a0*(z<0?.35:.9),r===ro?1.6:1.1);
 for(let i=0;i<24;i++){const th=S.th+gap/2+(TAU-gap)*i/24,q1=P2(ro*Math.cos(th),ro*Math.sin(th),-.1),q2=P2(ro*Math.cos(th),ro*Math.sin(th),.1);line([q1,q2],bandCol,a0*.4,1)}
 // ---- winding conductors: bulge outward; near the tear they fly out in slow motion
 for(const[r0,th0,h]of CON){let r=r0*rw,dz=0;if(S.torn){const d=Math.abs(Math.atan2(Math.sin(th0-S.th),Math.cos(th0-S.th)));const f=Math.exp(-d*d*4);r+=f*S.tt*(.18+.2*h)*(r0-.5);dz=f*S.tt*.1*(h-.5)}
  const q=P2(r*Math.cos(th0),r*Math.sin(th0),dz);dot(q[0],q[1],1.7,INK,a0*.75)}
 // ---- magnetic pressure: arrows pushing outward, length grows with B²
 const L0=cl(p/40,0,1)*.32;for(let i=0;i<16;i++){const th=i/16*TAU+.1,r1=1.0*rw,a=P2(r1*Math.cos(th),r1*Math.sin(th)),z=P2((r1+L0)*Math.cos(th),(r1+L0)*Math.sin(th));if(L0>.02)arrow(a[0],a[1],z[0],z[1],O,a0*.8,1.4)}
 if(S.eps>0&&!S.torn)glow(cx,cy,R*1.4,Rd,.15);
 // ---- equation terms where they live: p in the bore, r along a radius, t across the band, σ on the band
 const c0=P2(0,0),rE=P2(rw*Math.cos(2.4),rw*Math.sin(2.4));
 line([c0,rE],GR,a0*.8,1);if(!live)txt('r = 0.97 m',(c0[0]+rE[0])/2-8,(c0[1]+rE[1])/2-8,GR,'right',13,a0,MONO);
 const pl=n?[W*.3,H*.2]:[cx-R*1.75,cy-R*1.45];
 lab(c0[0],c0[1]-4,pl[0],pl[1],S.B.toFixed(1)+' T → '+p.toFixed(0)+' MPa',a0,'left',O,n?13:16,BIG);
 const tA=-.35,bi=P2(ri*Math.cos(tA),ri*Math.sin(tA),.1),bo=P2(ro*Math.cos(tA),ro*Math.sin(tA),.1);
 line([bi,bo],INK,a0,2);const sl=n?[cx+R*.1,cy+R*1.1]:[cx+R*1.7,cy+R*.25];
 lab(bo[0],bo[1],sl[0],sl[1],'t = '+(S.t*100).toFixed(1)+' cm of steel',a0,'left',INK,13,MONO);
 txt('σ = p·r/t = '+(S.torn?'failed':sg.toFixed(0)+' MPa'),sl[0]+5,sl[1]+(n?24:30),over>=1?Rd:INK,'left',n?13:16,a0,BIG);
 if(S.torn)txt('the band has torn open',n?24:Math.max(24,cx-R*1.75),n?H*.51:cy+R*1.55,Rd,'left',n?14:18,1,BIG);
 else if(S.eps>0)txt('yielding: the steel stretches for good',n?24:Math.max(24,cx-R*1.75),n?H*.51:cy+R*1.55,Rd,'left',13,1);
 // ---- virial floor bars: steel we have against the physics minimum
 const vx=n?28:W*.47,vy=n?H*.555:H*.2,vw=n?W-56:Math.min(W*.13,190),Xm=m=>vx+vw*Math.min(m,8)/8,mass=massT(S.t),fl=floorT(S.B),va=live?1:0;
 if(va>0){
  line([[vx,vy],[vx,vy+50]],AX,va,1);
  c.globalAlpha=va*.9;c.fillStyle=ST;c.fillRect(vx,vy+6,Xm(mass)-vx,14);c.fillStyle=O;c.fillRect(vx,vy+30,Math.max(1,Xm(fl)-vx),14);c.globalAlpha=1;
  txt(S.torn?'':mass.toFixed(1)+' t steel',Xm(mass)+6,vy+19,INK,'left',13,va);
  txt('floor '+fl.toFixed(2)+' t',Xm(fl)+6,vy+43,O,'left',13,va)}
 hVignette()}
// ledger: a torn band loses the magnet (assumption: rebuild = the live magnet storage line, tape plus build); a yielded band
// is replaced (assumption: the 5.65 t of steel again at the model's $15/kg, $0.085M). No repair cost is documented in studies/.
function hCommit(kind){if(!window.LEDGER)return;const g=LIVE.get(),v=kind==='torn'?g.items.smes.storage:5.65*15e3/1e6;
 LEDGER.set('break.hoop',{dSmes:v,label:kind==='torn'?'torn winding: rebuild the magnet +$'+v.toFixed(2)+'M (assumption: total loss, priced at the magnet storage line)':'yielded band: replace the steel +$'+v.toFixed(3)+'M (assumption: 5.65 t at $15/kg)',scene:8.2});AUD.click(.12,700)}

scene(8.2,{t:'Break it: tear the winding open',d:hDraw,beats:[
 {h:'the band that holds',p:'The magnet stack in act II pays for 5.65 t of steel. Here is its job. Spread over that steel, the magnetic pressure becomes about 110 MPa of hoop tension, well below where steel yields.',e:'σ = p · r / t',f:['110 MPa','hoop tension'],n:'On canvas: the bore label is B → p = B²/2μ₀. 7.26 T, mean radius 0.97 m, height 0.55 m and 5.65 t of steel are the 20 MW headline design (ws_headline central re-optimised with voltage costs, live/headline_design.py); B²/2μ₀ at 7.26 T is 21.0 MPa. The 18.5 cm band is the model\'s steel gathered into one band: archs.py spreads it through the winding and adds 15 % for bobbin and supports, so 5.65 t / 1.15 / (7,900 kg/m³ × 2π × 0.97 m × 0.55 m) = 0.185 m, giving σ = 21.0 × 0.97 / 0.185 ≈ 110 MPa. The model\'s own allowable is fatigue-limited: iiw_allow at the 100 million design-basis cycles gives about 84 MPa of stress range (model.py, used by archs.py), well under the 500 MPa static figure. Caveats: the single outer band is a picture; the model spreads the steel through the winding, and the thin-shell formula is invalid when the build is close to the radius (physics.md), so σ here is an average.'},
 {h:'now tear it',p:'Drag the field up, or drag the band thinner. Past about 500 MPa the steel yields, the winding bulges, and then the band tears. Watch the floor climb as the stored energy grows. A torn or yielded band goes into your ledger.',e:'M ≥ ρ E / σ',f:['0.83 t','floor at 7.3 T'],i:true,n:'Bars: steel mass against the floor M ≥ ρE/σ (scale 0 to 8 t). Yield is about 500 MPa. A torn band resets itself 5 s after release; the ledger entry shows in the footer chip. Live: p = B²/2μ₀, σ = p·r/t, stored energy scaled as 52.6 MJ × (B/7.26 T)², floor = ρE/σ with ρ = 7,900 kg/m³ (archs.py) and 500 MPa, 0.83 t at the design point against 5.65 t of steel (ratio 6.8×; the earlier 10 kV pick had 0.86 t and 5.34 t, ws_physics.json). Caveats: the yield-then-tear sequence, its speed and the 20 % elongation at break are a slow-motion sketch; a REBCO strain limit is not documented in the project, so the winding failing first is not shown; real coils fail through stress concentrations that a global average misses.'}]});
})();
