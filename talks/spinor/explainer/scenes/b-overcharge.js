// Break it yourself 3: overcharge a supercap cell. Drag the voltage past 2.7 V or the temperature up; side reactions accelerate, pores clog, the cell vents.
(()=>{
const TAU=6.2832,NB=36,VR=2.7,GR='#8a908d',AX='#5b615e',ST='#b7bdba',MONO="'JetBrains Mono',monospace",BIG="'Michroma',sans-serif";
const ION=[...Array(46)].map((_,i)=>[hs(i*3+1),hs(i*3+2),hs(i*3+3)]),WALL=[...Array(140)].map((_,i)=>[hs(i*7+11),hs(i*7+12)]);
let S,lastT=0,lastKey='',bt={};
function oReset(){S={V:VR,Tc:25,dep:[new Float32Array(NB),new Float32Array(NB)],gas:0,vented:false,vt:0,acc:0,fl:[],bub:[],grab:null,plume:[]}}
oReset();
const rate=(V,Tc)=>Math.pow(2,(V-VR)/.15)*Math.pow(2,(Tc-25)/10);
const capOf=()=>{let m=0;for(const d of S.dep)for(const x of d)m+=Math.min(1,x);return 1-m/(2*NB)};
const lab=(px,py,lx,ly,s,a,al='left',col=INK)=>{if(a<=0)return;line([[px,py],[lx,ly]],AX,a,1);dot(px,py,2,col,a);txt(s,lx+(al==='left'?5:-5),ly+5,col,al,13,a)};
function oVignette(){const g=c.createRadialGradient(W*.35,H*.45,Math.min(W,H)*.3,W*.35,H*.45,Math.max(W,H)*.8);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=g;c.fillRect(0,0,W,H)}
function oDraw(T){
 const n=narrow(),dt=cl(T-lastT,0,.05);lastT=T;const key=s+'.'+b;if(key!==lastKey){oReset();lastKey=key}
 const live=b===1,a0=k(0,0,1.5);
 // layout: pore cutaway (left), cell can with voltage handle (right), thermometer under the can
 const x0=n?24:W*.05,x1=n?W-24:W*.38,yc=n?H*.3:H*.4,gh=n?H*.04:H*.1,wt=n?H*.025:H*.06,
  kx=n?W*.22:W*.46,ky=n?H*.42:H*.22,kw=n?W*.14:Math.min(W*.06,80),kh=n?H*.1:H*.26,
  Vy=V=>ky+kh-(V-2)/1.6*kh,iV=y=>2+(ky+kh-y)/kh*1.6,
  tx=n?W*.52:W*.44,ty=n?H*.49:H*.57,tw=n?W*.4:Math.min(W*.15,200),Tx=t=>tx+tw*(t-15)/70,iT=x=>15+(x-tx)/tw*70;
 // ---- input
 if(live){
  // after a vent the cell resets itself once released, so the beat needs no reset control
  if(S.vented&&S.vt>5&&!M.down)oReset();
  if(M.down&&!S.vented){if(!S.grab)S.grab=Math.abs(M.y-ty)<26&&M.x>tx-20&&M.x<tx+tw+20?'T':Math.abs(M.x-(kx+kw/2))<kw&&M.y>ky-30&&M.y<Math.min(ky+kh+20,ty-26)?'V':null;
   if(S.grab==='V')S.V=cl(iV(M.y),2,3.6);if(S.grab==='T')S.Tc=cl(iT(M.x),15,85)}
  if(!M.down)S.grab=null;M.dx=M.dy=0}
 else{S.V=VR;S.Tc=25}
 const r=rate(S.V,S.Tc);
 // ---- side reactions: events at the wall, each leaves a deposit and some gas
 if(!S.vented){S.acc+=dt*.15*r;let ne=0;while(S.acc>=1){S.acc-=1;ne++;
   const w=hs(T*91+ne)<.5?0:1,i=Math.floor(hs(T*37+ne*3)*NB);S.dep[w][i]+=live?.05:.004;S.gas+=live?.0025:0;
   if(ne<4&&live)AUD.click(.06+.04*hs(T+ne),2400+800*hs(ne+T));if(ne<4&&S.fl.length<60){S.fl.push([i,w,0]);S.bub.push([x0+(i+.5)/NB*(x1-x0),w?yc+gh-4:yc-gh+4,0,hs(i+T)])}}}
 if(S.gas>=1&&!S.vented){S.vented=true;S.vt=0;AUD.crack();AUD.buzz([200,80,300])}
 if(S.vented){S.vt+=dt;if(AUD.on)AUD.noise('ovVent',{g:.12*cl(1-S.vt/6),f:900,q:.5})}
 const C=capOf();if(live){WORLD.bankSOH=Math.min(WORLD.bankSOH,C);if(M.down)S.dirty=true;else if(S.dirty){S.dirty=false;oCommit(r)}}
 // ---- carbon walls (far layer dim, near layer rim lit), with deposit growing from each wall
 for(const w of[0,1]){const yw=w?yc+gh:yc-gh,dir=w?1:-1;
  c.globalAlpha=a0*.55;c.fillStyle='#141716';c.fillRect(x0,w?yw:yw-wt,x1-x0,wt);c.globalAlpha=1;
  for(const[u,v]of WALL){if((v<.5)!==(w===0))continue;dot(x0+u*(x1-x0),yw+dir*(v%.5)*2*wt,1.2,ST,a0*.35)}
  line([[x0,yw],[x1,yw]],INK,a0*.9,1.4);
  const d=S.dep[w],pts=[[x0,yw]];for(let i=0;i<NB;i++){const h=Math.min(1,d[i])*gh*.95;pts.push([x0+(i+.5)/NB*(x1-x0),yw-dir*h])}pts.push([x1,yw]);
  c.globalAlpha=a0*.85;c.fillStyle='#4a4f4c';c.beginPath();pts.forEach(([x,y],j)=>j?c.lineTo(x,y):c.moveTo(x,y));c.closePath();c.fill();c.globalAlpha=1;line(pts,GR,a0,1)}
 line([[x1,yc-gh-wt],[x1,yc+gh+wt]],INK,a0*.9,1.4);
 // ions: packed near the walls, more tightly as the voltage rises; ambient drift
 for(const[u,v,ph]of ION){const w=v<.5?0:1,yw=w?yc+gh:yc-gh,dir=w?-1:1,depth=Math.min(1,S.dep[w][Math.floor(u*NB)]||0)*gh*.95,
  x=x0+u*(x1-x0),y=yw+dir*(depth+4+(1-cl((S.V-1.8)/1.2))*gh*.6*(v%.5)*2);
  dot(x,y,2.4,w?O:GR,a0*.85)}
 // flashes and gas bubbles
 for(const f of S.fl){f[2]+=dt;const x=x0+(f[0]+.5)/NB*(x1-x0),y=f[1]?yc+gh:yc-gh;glow(x,y,14,'#ffffff',.9*(1-f[2]/.5))}S.fl=S.fl.filter(f=>f[2]<.5);
 for(const q of S.bub){q[2]+=dt;q[0]-=dt*(30+40*q[3]);q[1]+=(yc-q[1])*dt*1.5+Math.sin(T*3+q[3]*9)*.4;
  line([...Array(13)].map((_,j)=>[q[0]+(3+3*q[3])*Math.cos(j/12*TAU),q[1]+(3+3*q[3])*Math.sin(j/12*TAU)]),INK,a0*.7*cl(1-q[2]/6),1)}S.bub=S.bub.filter(q=>q[2]<6&&q[0]>x0-10);
 // labels on the pore
 if(b===0)lab(x0+(x1-x0)*.72,yc-gh-wt*.5,x0+(x1-x0)*.6,yc-gh-wt-(n?22:30),'carbon pore wall',a0);
 if(capOf()<.98)lab(x0+(x1-x0)*.3,yc+gh-6,x0+(x1-x0)*.18,yc+gh+wt+(n?22:30),'deposit clogs the pore',1,'left',GR);
 else if(b===0)lab(x0+(x1-x0)*.25,yc+gh-6,x0+(x1-x0)*.18,yc+gh+wt+(n?22:30),'ions packed against the wall',a0,'left',O);
 // ---- the cell can with its voltage scale and handle; it bulges with gas and vents
 const bul=Math.min(1,S.gas)*kw*.18;
 c.globalAlpha=a0*.5;c.fillStyle='#000';c.beginPath();c.ellipse(kx+kw/2,ky+kh+10,kw*.8,8,0,0,TAU);c.fill();c.globalAlpha=1;
 const side=sgn=>[...Array(17)].map((_,j)=>{const u=j/16;return[kx+kw/2+sgn*(kw/2+bul*Math.sin(u*Math.PI)),ky+u*kh]});
 line(side(-1),ST,a0,1.4);line(side(1),ST,a0,1.4);
 const capY=ky-(S.vented?0:bul*.8);line([...Array(17)].map((_,j)=>[kx+kw*j/16,capY-Math.sin(j/16*Math.PI)*bul*.6]),ST,a0,1.4);line([[kx,ky+kh],[kx+kw,ky+kh]],ST,a0,1.4);
 line([[kx+kw*.35,ky-8],[kx+kw*.35,ky]],ST,a0,2);
 // fill level: charge, ~ voltage
 c.globalAlpha=a0*.18;c.fillStyle=O;c.fillRect(kx+3,Vy(S.V),kw-6,ky+kh-Vy(S.V));c.globalAlpha=1;
 [2,2.7,3.6].forEach(v=>{line([[kx-8,Vy(v)],[kx,Vy(v)]],AX,a0,1);txt(v.toFixed(1)+' V'+(v===VR?' rated':''),kx-12,Vy(v)+4,v===VR?INK:AX,'right',13,a0,MONO)});
 const hy=Vy(S.V);line([[kx-4,hy],[kx+kw+4,hy]],S.V>VR?Rd:O,a0,2);dot(kx+kw+8,hy,5,S.V>VR?Rd:O,a0);
 txt(S.V.toFixed(2)+' V',kx+kw+18,hy+5,S.V>VR?Rd:INK,'left',n?13:16,a0,MONO);
 if(S.vented){for(let j=0;j<30;j++){const u=(S.vt*.4+hs(j))%1;dot(kx+kw*.5+Math.sin(j*2.3+T)*u*kw*.9,ky-u*kh*.8,2+u*4,GR,cl(1.2-u)*.6*cl(3-S.vt*.15))}
  txt('the cell vents',kx+kw+18,ky-(n?26:36),Rd,'left',n?14:18,1,BIG)}
 if(live){// ---- thermometer track (the heat control: live beat only) and the Arrhenius factor where the temperature lives
 line([[tx,ty],[tx+tw,ty]],AX,a0,1);[25,45,65,85].forEach(t=>{line([[Tx(t),ty-4],[Tx(t),ty+4]],AX,a0,1);txt(t,Tx(t),ty+22,AX,'center',13,a0)});
 txt('°C',tx+tw+10,ty+4,GR,'left',13,a0);line([[tx,ty],[Tx(S.Tc),ty]],S.Tc>25?Rd:ST,a0,2.4);dot(Tx(S.Tc),ty,5,S.Tc>25?Rd:ST,a0);
 txt('heat',tx,ty-(n?16:20),GR,'left',13,a0);
 oFig('×'+(r<10?r.toFixed(1):String(Math.round(r))),'reaction rate vs 2.7 V, 25 °C')}
 // ---- capacitance gauge with the 80 % end-of-life line (live beat only: on beat 0 nothing is lost yet)
 if(live){ const gx=n?24:x0,gy=n?H*.59:H*.75,gw=n?W-48:x1-x0,X=v=>gx+gw*(v-.5)/.5;
 txt('capacitance left',gx,gy-14,INK,'left',13,a0);
 line([[gx,gy+12],[gx+gw,gy+12]],AX,a0,1);c.globalAlpha=a0*.85;c.fillStyle=C<.8?Rd:ST;c.fillRect(gx,gy,Math.max(0,X(C)-gx),10);c.globalAlpha=1;
 line([[X(.8),gy-4],[X(.8),gy+16]],INK,a0,1);txt('80 %: end of life',X(.8),gy+34,GR,'center',13,a0);
 txt(Math.round(C*100)+' %',gx+gw,gy+34,C<.8?Rd:INK,'right',13,a0);
}
 oVignette()}
// ledger: a bank held at this voltage and temperature ages r times faster. First-order (as in act III, why one buffer wears
// out): the PV of supercap replacements scales by r. Assumption, stated in the label. Damage already done goes in via WORLD.bankSOH.
function oCommit(r){if(!window.LEDGER)return;if(Math.abs(r-1)<.02){LEDGER.clear('break.overcharge');return}const v=LIVE.get().items.sc.replace*(r-1);
 LEDGER.set('break.overcharge',{dCap:v,label:'bank held at '+S.V.toFixed(2)+' V, '+S.Tc.toFixed(0)+' °C: supercap +$'+v.toFixed(2)+'M (assumption: replacements scale with the reaction rate ×'+(r<10?r.toFixed(1):Math.round(r))+'; derate to 2.7 V to avoid it)',scene:7.6})}

const oFig=(big,small)=>{const el=document.getElementById('fig');if(!el||el.textContent===big+small)return;el.innerHTML='';const q=document.createElement('b');q.textContent=big;el.append(q,small)};
scene(7.6,{t:'Break it: overcharge a supercap',d:oDraw,beats:[
 {h:'living at 2.7 volts',p:'The act II ledger assumed each cell stays inside its rating. At its rated 2.7 V and room temperature, a molecule of electrolyte breaks on the carbon only now and then. The cell can live for years like this.',e:'rate ∝ exp(−Eₐ / kT)',f:['2.7 V','rated cell voltage'],n:'Orange: cations packed against the pore wall; white flash: one broken solvent molecule. Caveats: the pore, ion counts and event rate are schematic; 2.7 V is the rating of the 2.7–3.0 V cells named in wear.md.'},
 {h:'now overcharge it',p:'Drag the cell above 2.7 V, or heat it. Every step speeds the reactions up, the crust clogs the pores, capacitance falls, and gas builds until the can vents. Release, and the cost of running the headline bank at that point goes into your ledger.',e:'rate = 2^((V − 2.7)/0.15) · 2^((T − 25)/10)',f:['×1.0','reaction rate vs 2.7 V, 25 °C'],i:true,n:'On canvas only the heat slider, the cell handle and the capacitance left. Reaction rate is the corner figure; the ledger entry shows in the footer chip. The cell resets itself 5 s after it vents. The gauge is capacitance C/C₀, drawn as the open pore area. Live: each side-reaction event pops one bubble and one click, so the clicks run at the computed rate; venting buzzes and hisses, and the capacitance left is written to the shared world as the bank state of health for later scenes. Reaction rate doubles per +10 K and per +0.15 V, the midpoints of wear.md (about ×2 per +10 K and per +0.1 to 0.2 V); capacitance is drawn as the open pore area, and 80 % is the datasheet end of life. Caveats: time is heavily compressed, so the screen shows minutes of abuse as seconds; the gas threshold for venting and the bulge are schematic; real cells also lose capacitance through resistance rise and partly blocked pores.'}]});
})();
