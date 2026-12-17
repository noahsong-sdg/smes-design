// Scene 7.1: flywheels and LFP batteries as alternatives. Numbers from RESULTS.md "Flywheels and batteries".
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
const TAU=6.2832,AX='#5b615e',GR='#8a908d',AC=O;
const box=()=>ST.box();
const FWK={p:600},FWP=[[140,17.0],[600,34.0],[1200,56.2],[2400,100.6]],fwAt=p=>{let i=0;while(i<FWP.length-2&&FWP[i+1][0]<p)i++;const[a0,b0]=FWP[i],[a1,b1]=FWP[i+1];return b0+(b1-b0)*(p-a0)/(a1-a0)};
const RIM=[];for(let r=0;r<3;r++)for(let i=0;i<48;i++)RIM.push([.6+r*.2,i/48*TAU,(r-1)*.12]);
const ION=[...Array(18)].map((_,i)=>({p:hs(i*3.1)*TAU,y:hs(i*7.7)}));
function fwTitle(s,x,y,a){txt(s,x,y,INK,'left',14,a)}
function fwBars(R,rows,a,max,unit){const rh=Math.min(64,R.h/(rows.length+1)),lw=narrow()?150:150,bw=R.w-lw-(narrow()?56:70);
 fwTitle('20-year cost, $M, older prices from the third audit',R.x,R.y,a);
 rows.forEach(([lab,v,hi],i)=>{const t=cl(a*1.6-i*.12),y=R.y+20+i*rh;
  ST.bar(R.x+lw,y,bw*v/max*t,rh*.5,hi?AC:GR,t);
  txt(lab,R.x+lw-8,y+rh*.42,MU,'right',13,t);if(t>=1&&hi)dot(R.x+lw+((T*.15+i*.21)%1)*bw*v/max,y+rh*.25,1.6,INK,.6);txt((v*t).toFixed(1),R.x+lw+bw*v/max*t+6,y+rh*.42,INK,'left',13,t)});
 return R.y+20+rows.length*rh}
// beat 2: sizing by power. 57 modules appear one by one, then the energy they carry is compared with the energy we use
function fwSize(T,R,n){const cols=19,cs=Math.min(R.w/cols,46),gx=R.x,gy=R.y+(n?6:R.h*.08);
 txt('19 MW ÷ 333 kW = 57 modules',gx,gy-12,INK,'left',n?13:15,k(2,0,.8),"'JetBrains Mono',monospace");
 for(let i=0;i<57;i++){const a=k(2,.5+i*.03,.8+i*.03),x=gx+(i%cols)*cs,y=gy+8+Math.floor(i/cols)*cs,r=cs*.32,sp=T*1.6+i*.37;
  c.globalAlpha=a*.7;c.strokeStyle=GR;c.lineWidth=1;c.beginPath();c.arc(x+cs/2,y+cs/2,r,0,TAU);c.stroke();c.globalAlpha=1;
  line([[x+cs/2,y+cs/2],[x+cs/2+Math.cos(sp)*r,y+cs/2+Math.sin(sp)*r]],INK,a*.8,1)}
 const rows=Math.ceil(57/cols),by=gy+16+rows*cs+(n?24:30),bw=R.w*(n?.95:.85),E=k(2,2.6,4),F=k(2,3.6,5);
 txt('energy bought: 57 × 1.5 kWh = 85.5 kWh',gx,by-8,MU,'left',13,E);
 ST.bar(gx,by,bw*E,16,GR,E*.5);
 txt('energy used: 19 MW × 1.5 s ≈ 7.9 kWh',gx,by+44,AC,'left',13,F);
 ST.bar(gx,by+52,bw*7.9/85.5*F,16,AC,F*.9);
}
// beat 2: why a rotor cannot simply spin faster. speed ramps up; energy and hoop stress both grow as v², stress hits the material limit
function fwRim(T,R,n){const cx=R.x+R.w*(n?.3:.25),cy=R.y+R.h*.5,rr=Math.min(R.w*(n?.25:.2),R.h*.42),v=k(1,.3,3.3),spin=T*(.5+3*v);
 const ring=r=>[...Array(65)].map((_,i)=>[cx+Math.cos(i/64*TAU)*r,cy+Math.sin(i/64*TAU)*r]);ST.rim(ring(rr),INK,.9,1.2);ST.rim(ring(rr*.82),INK,.6,1);
 for(let i=0;i<12;i++){const an=spin+i*TAU/12;dot(cx+Math.cos(an)*rr*.91,cy+Math.sin(an)*rr*.91,1.8,AC,.5+.5*v)}
 // outward pull on the rim grows with v²
 for(let i=0;i<8;i++){const an=i*TAU/8+.2,l=6+22*v*v;arrow(cx+Math.cos(an)*(rr+4),cy+Math.sin(an)*(rr+4),cx+Math.cos(an)*(rr+4+l),cy+Math.sin(an)*(rr+4+l),Rd,.35+.5*v*v,1)}
 // two meters: energy and stress, both ∝ v²; the stress meter has a limit line it reaches at the end
 const mx=R.x+R.w*(n?.62:.55),mw=n?R.w*.34:R.w*.4,mh=14,my=R.y+R.h*.25,lim=1,f=v*v;
 const meter=(y,lab,col,fr)=>{txt(lab,mx,y-8,MU,'left',13,1);line([[mx,y],[mx+mw,y],[mx+mw,y+mh],[mx,y+mh],[mx,y]],AX,1,1);c.globalAlpha=.85;c.fillStyle=col;c.fillRect(mx,y,mw*fr,mh);c.globalAlpha=1};
 meter(my,'stored energy',AC,f*.9);meter(my+60,'hoop stress',Rd,f*.9);txt('material limit',mx+mw*.9,my+60+mh+22,MU,'center',13,1);
 line([[mx+mw*.9,my+52],[mx+mw*.9,my+60+mh+6]],INK,1,1.2);
 ST.floor(cx,cy+rr*1.05,rr*1.3,rr*.18,1);const vd=[cx+Math.cos(spin)*rr*.91,cy+Math.sin(spin)*rr*.91],M5="'JetBrains Mono',monospace";
 ST.tag('E = ½ m v²',cx-rr*.3,cy-rr*.2,R.x,cy-rr-34,AC,k(1,.4,1.2),'left',n?13:15,M5);
 ST.tag('σ = ρ v²',cx+Math.cos(.2)*(rr+30),cy+Math.sin(.2)*(rr+30),cx+rr+30,cy+rr*.75,Rd,k(1,1.6,2.4),'left',n?13:15,M5);
 txt('E / m = σ / 2ρ',cx,cy+rr+(n?60:78),INK,'center',n?14:18,k(1,3.2,4.2),"'Michroma',sans-serif");
 if(v>=1){const p=.5+.5*Math.sin(T*2);glow(mx+mw*.9,my+67,16,'rgba(255,90,70,.25)',p)}}
// beat 7: all options on one axis, $M over 20 years
function fwAll(T,R,n){const rows=[['supercaps',17.0,17.0],['SMES, REBCO',18.8,18.8],['LFP, dedicated',19.9,35.0],['LFP, shared',4,32],['flywheels',34.0,100.6]];
 const lw=n?110:140,px=R.x+lw,pw=R.w-lw-(n?14:30),X=v=>px+pw*v/105,rh=Math.min(70,R.h/(rows.length+1.5)),y0=R.y+26;
 fwTitle('20-year cost, $M, older prices from the third audit (range across cases)',R.x,R.y-6,k(6,0,.6));
 rows.forEach(([lab,lo,hi],i)=>{const a=k(6,.2+i*.3,.9+i*.3),y=y0+i*rh,hl=i===0;txt(lab,px-10,y+5,hl?INK:MU,'right',13,a);
  if(lo===hi){dot(X(lo),y,4,hl?AC:INK,a)}else{line([[X(lo),y],[X(lo)+(X(hi)-X(lo))*a,y]],i===2||i===4?GR:AC,a,3);dot(X(lo),y,2.5,INK,a);if(a>=1)dot(X(hi),y,2.5,INK,a)}});
 const ay=y0+rows.length*rh;line([[px,ay],[px+pw,ay]],AX,1,1);[0,25,50,75,100].forEach(v=>txt(v,X(v),ay+18,AX,'center',13,1));
 const sx=X(17.0);line([[sx,y0-10],[sx,ay]],AC,.35+.15*Math.sin(T*1.2),1);
 txt(n?'older prices from the third audit; headline today $12.63M vs $11.00M':'older prices from the third audit; today\'s headline is SMES $12.63M, supercap $11.00M',R.x,ay+(n?40:44),GR,'left',13,k(6,.6,1.2))}
// beat 1, live: spin the rim up; hoop stress σ = ρv² climbs to the strength and the rim bursts. Same law E/m = σ/2ρ as the
// magnet's steel (M ≥ ρE/σ). ρ 7,900 kg/m³ and σ 500 MPa are the model's magnet steel (archs.py, physics.md).
const fw={v:0,sig:500,burst:0};
function fwSpin(T,R,n){const a=k(1,0,.8),x=R.x,w=R.w,rho=7900;
 GAP.knob('fwSig',{label:'rim strength σ',min:200,max:2000,log:true,get:()=>fw.sig,set:v=>{fw.sig=v;fw.burst=0;fw.v=0},fmt:v=>Math.round(v)+' MPa',x,y:R.y+8,w:Math.min(w*.45,240),a,col:INK});
 const vb=Math.sqrt(fw.sig*1e6/rho);if(fw.burst){fw.burst+=1/60;if(fw.burst>2.2){fw.burst=0;fw.v=0}}else{fw.v+=vb/240;if(fw.v>=vb){fw.v=vb;fw.burst=1e-3;AUD.crack(.4);AUD.buzz(80)}}
 const v=fw.v,sig=rho*v*v/1e6,cx=x+(n?w*.28:w*.2),cy=R.y+R.h*.55,rr=Math.min(w*(n?.22:.15),R.h*.3),spin=(T*v/40)%TAU;
 if(!fw.burst){AUD.tone('fwS',{f:60+v*.9,g:.05,type:'sawtooth'});for(let i=0;i<36;i++){const q=spin+i/36*TAU,q2=q+TAU/36;line([[cx+rr*Math.cos(q),cy+rr*.45*Math.sin(q)],[cx+rr*Math.cos(q2),cy+rr*.45*Math.sin(q2)]],INK,a*(i%6?.6:1),i%6?1:2)}}
 else{const f=Math.min(1,fw.burst*1.5);for(let i=0;i<12;i++){const q=spin+i/12*TAU,d=rr*(1+f*.5);line([[cx+d*Math.cos(q),cy+d*.45*Math.sin(q)],[cx+d*Math.cos(q+.3),cy+d*.45*Math.sin(q+.3)]],Rd,a*(1-f*.6),1.5)}
  txt('burst',cx,cy+4,Rd,'center',14,a*(1-f*.5))}
 const gx=x+(n?0:w*.42),gy=R.y+(n?R.h*.86:R.h*.24),gw=n?w:w*.56;line([[gx,gy],[gx+gw,gy]],AX,a,6);line([[gx,gy],[gx+gw*Math.min(1,sig/fw.sig),gy]],sig/fw.sig>.85?Rd:O,a,6);
 txt('hoop stress σ = ρv² = '+sig.toFixed(0)+' / '+Math.round(fw.sig)+' MPa',gx,gy-12,MU,'left',12,a,"'JetBrains Mono',monospace");
 if(n)return;
 const py=gy+44,ph=R.h*.5,pw=gw,vmax=Math.sqrt(2000e6/rho),X=u=>gx+u/vmax*pw,Y=e=>py+ph-e/130*ph;
 line([[gx,py],[gx,py+ph],[gx+pw,py+ph]],AX,a,1);txt('energy per kg of rim, kJ/kg',gx,py-6,AX,'left',12,a);txt('rim speed, 0 to '+vmax.toFixed(0)+' m/s',gx+pw,py+ph+16,AX,'right',12,a);
 const cv=[];for(let i=0;i<=60;i++){const u=i/60*vb;cv.push([X(u),Y(u*u/2/1e3)])}line(cv,INK,a*.6,1.2);
 const cap=fw.sig*1e6/2/rho/1e3;line([[gx,Y(cap)],[gx+pw,Y(cap)]],G,a,1);txt('σ/2ρ = '+cap.toFixed(1)+' kJ/kg',gx+pw,Y(cap)-6,G,'right',12,a);
 const st=500e6/2/rho/1e3;line([[gx,Y(st)],[gx+pw,Y(st)]],GR,a*.6,1);if(Math.abs(fw.sig-500)>60)txt('magnet steel, 500 MPa',gx+4,Y(st)+(fw.sig>500?16:-8),GR,'left',12,a);
 dot(X(v),Y(v*v/2/1e3),4,fw.burst?Rd:O,a)}
function draw(T){const n=narrow(),R=box();
 if(b===0){const a=k(0,0,2),cx=R.x+R.w*(n?.5:.48),cy=R.y+R.h*.45,sc=Math.min(R.w*.42,R.h*.5),rot=T*1.6;
  const pts=RIM.map(([r,th,z])=>pr(r*Math.cos(th+rot),z,r*Math.sin(th+rot),cx,cy,sc,0,.55));
  for(const q of pts)dot(q[0],q[1],1.3,INK,a*(q[2]<0?.8:.3));
  line([pr(0,.6,0,cx,cy,sc,0,.55),pr(0,-.6,0,cx,cy,sc,0,.55)],GR,a,1);
  const th=-.6,q=pr(1.05*Math.cos(th),.12,1.05*Math.sin(th),cx,cy,sc,0,.55),z=pr(1.05*Math.cos(th+.5),.12,1.05*Math.sin(th+.5),cx,cy,sc,0,.55);arrow(q[0],q[1],z[0],z[1],AC,a,1.5);
  ST.floor(cx,cy+sc*.75,sc*1.2,sc*.2,a);const hb=pr(0,0,0,cx,cy,sc,0,.55);ST.tag('E = ½ I ω²',hb[0],hb[1],R.x,R.y+R.h*.95,INK,k(0,1.4,2.2),'left',n?13:16,"'JetBrains Mono',monospace");const lx=n?R.x+R.w*.75:R.x+R.w*.85,ly=R.y+R.h*.1;line([[z[0]+4,z[1]-4],[lx-4,ly+4]],AX,a,1);txt('rim speed ω',lx,ly,MU,'left',13,a)}
 if(b===1)fwSpin(T,R,n);
 if(b===2)fwSize(T,R,n);
 if(b===6)fwAll(T,R,n);
 if(b===3){const a=k(3,0,2.5),y=fwBars(R,[['supercaps',17.0],['SMES, REBCO',18.8],['flywheels, $600/kW',34.0,1],['$1,200/kW',56.2,1],['$2,400/kW',100.6,1],['your price',fwAt(FWK.p),1]],a,100.6);
  GAP.knob('fwP',{x:R.x+150,y:y+24,w:Math.min(260,R.w*.5),label:'flywheel price, drive included',min:140,max:2400,log:true,get:()=>FWK.p,set:v=>FWK.p=Math.round(v/10)*10,fmt:v=>'$'+v.toFixed(0)+'/kW',a,col:INK})}
 if(b===4||b===5){const a=k(4,0,1.5),sh=b===5?k(5,0,1.5):0,ea=a*(1-sh),lx=R.x,lw=n?R.w:R.w*.9,ly=R.y+10,lh=R.h*.7;
  if(ea>0){for(let i=0;i<7;i++){const y=ly+lh*(i+.5)/7;line([[lx,y],[lx+lw*.3,y]],GR,ea*.6,1)}
   for(let i=0;i<6;i++)for(let j=0;j<5;j++)dot(lx+lw*(.72+j*.06),ly+lh*(i+.5)/6,1.8,GR,ea*.8);
   line([[lx+lw*.5,ly],[lx+lw*.5,ly+lh]],AX,ea,1);
   for(const io of ION){const p=.5+.42*Math.sin(T*.7+io.p),x=lx+lw*mix(.1,.9,p),y=ly+lh*(.06+.88*io.y);dot(x,y,2.4,AC,ea)}
   txt('graphite',lx+lw*.15,ly+lh+20,MU,'center',13,ea);txt('LiFePO₄',lx+lw*.84,ly+lh+20,MU,'center',13,ea);txt('Li⁺',lx+lw*.5,ly-8,AC,'center',13,ea)}
  if(sh>0){const px=R.x+(n?36:50),pw=R.w-(n?50:80),py=R.y+14,ph=R.h*.72,X=r=>px+pw*r,Y=v=>py+ph*(1-v/35),PTS=[[.05,4],[.3,11],[1,32]];
   fwTitle('cost of sharing a site battery, $M',R.x,R.y-6,sh);
   line([[px,py],[px,py+ph],[px+pw,py+ph]],AX,sh,1);
   [0,.5,1].forEach(r=>txt(String(r),X(r),py+ph+16,AX,'center',13,sh));[0,17,32].forEach(v=>txt(String(v),px-6,Y(v)+4,AX,'right',13,sh));
   txt('wear ratio r',px+pw,py+ph+34,AX,'right',13,sh);
   line([[px,Y(17)],[px+pw,Y(17)]],GR,sh,1);txt('supercaps',px+pw,Y(17)+16,MU,'right',13,sh);
   const dr=cl(sh*1.2),seg=PTS.filter(([r])=>r<=dr+.001);if(seg.length>1)line(seg.map(([r,v])=>[X(r),Y(v)]),AC,sh,1.8);
   seg.forEach(([r,v])=>dot(X(r),Y(v),3,AC,sh));
   if(dr>.5)line([[X(.5),py+ph],[X(.5),Y(17)]],AX,sh,1)}}}
scene(10.8,{t:'Flywheels and batteries',d:ST.wrap(draw),beats:[
 {h:'what about a flywheel?',p:'A flywheel stores energy in a spinning rotor. Rotors are sold by power, and our swing needs 19 MW for about 1.5 s, so we would buy 57 modules.',e:'E = ½ I ω²',f:['57','flywheel modules'],n:'They are small UPS modules, bought just to get the power. This scene runs on older prices from the third audit, from before we rebuilt converter prices and markups from the bottom up, so its totals sit about $6M above the $12.6M and $11.0M headline on both sides. Model results from alternatives.py: 333 kW, 1.5 kWh modules; module price alone is about $23M. Caveats: the rotor drawing is a cartoon; fatigue was checked (125,000 full-cycle life outlasts 20 years for exponents 3 to 10).'},
 {h:'why not spin it faster?',p:'Watch the rim spin up and listen to the pitch rise. Energy grows as v², but so does the hoop stress, and at the strength of the rim it bursts. Energy per kilogram stops at σ/2ρ, the same law that sizes our magnet steel. Drag the strength to try a stronger rim.',i:true,e:'E = ½ m v²,  σ = ρ v²   ⇒   E / m = σ / 2ρ',f:['σ / 2ρ','energy per kg limit'],n:'Computed live: v rises until ρv² reaches σ, with ρ 7,900 kg/m³; the curve is ½v² per kg and the ceiling σ/2ρ. The steel line uses the model\'s magnet steel at 500 MPa (archs.py; the headline coil has a virial floor of 0.83 t). The rim must hold itself together, so we push the speed until the stress hits what the material can take. Textbook thin-rim result (no model numbers); the magnet version, M ≥ ρE/σ, is from act III, the field pushes back. Caveats: real rotors are thick, composite and shaped, with a shape factor below 1/2, which moves σ and ρ but not the law.'},
 {h:'why the module count is set by power',p:'Each module delivers 333 kW, so 19 MW takes 57. They hold 85.5 kWh, yet one swing moves about 7.9 kWh. We bought eleven times the energy we use.',e:'N = P / P_module = 19 MW / 333 kW ≈ 57',f:['11×','energy bought vs used'],n:'The swing is 19 MW for 1.5 s. Module rating, count and 1.5 s duration from RESULTS.md "Flywheels and batteries". The 7.9 kWh and 11× are back-of-envelope (19 MW × 1.5 s = 28.5 MJ). Caveats: usable depth of discharge of each rotor is not drawn.'},
 {h:'paying for power we barely use',p:'Even at the cheapest sourced price, $600 per kW, flywheels cost twice the supercap bank. To tie, they would need about $140 per kW, drive included.',e:'cost grows with P, while we need little E',f:['$34.0M','cheapest flywheels'],n:'Same duty, margins, converter prices, replacement and salvage for every option. Caveats: standby loss of 0.5 to 3 % of rating moves totals by $1M to $4M.'},
 {h:'a battery shuffles lithium',p:'Each swing pushes lithium ions between graphite and iron phosphate. A battery bought only for smoothing costs $19.9M to $35.0M, more than the $17.0M supercaps on the same older prices.',e:'LiFePO₄ ⇌ FePO₄ + Li⁺ + e⁻',f:['$19.9M','best dedicated LFP'],n:'Every shallow cycle wears the electrodes a little. Range spans slow, medium and fast shallow-cycle wear. The audit added converter replacement and salvage to LFP, moving it from $34.3M to $35.0M. Caveats: the ion motion is a cartoon.'},
 {h:'what if the site already owns one?',p:'Many AI sites own a big backup battery. If it also smooths, we pay only for extra wear, and it ties when shallow cycles wear half as much.',e:'$4M at r = 0.05, $11M at r = 0.3, $32M at r = 1',f:['r ≈ 0.5','break-even wear ratio'],n:'The tie point is a shallow cycle wearing about half as much as a full one, and the best data so far say shallow cycles are not that gentle. r is a shallow cycle’s wear per full-equivalent cycle relative to a full cycle (wear workstream). Caveats: straight lines between the three model points are a guide only; Naumann 2020 reports unexpectedly large loss from shallow mid-charge cycles; this is a lower bound that assumes the battery converter follows 1 s swings and never clashes with other jobs.'},
 {h:'every option on one axis',p:'Side by side on older prices from the third audit, supercaps sit at $17.0M and SMES at $18.8M; on today\'s headline basis those two read $11.00M and $12.63M. Batteries start just above and flywheels run off the chart. Next we ask whether a reserve for grid sags changes the order.',e:'supercap 17.0  <  SMES 18.8  <  LFP 19.9–35.0  <  flywheels 34.0–100.6',f:['$17.0M','cheapest dedicated'],n:'Supercaps and SMES are close enough that the details decide. Only a battery that the site already owns can beat them all, and only if shallow cycles are gentle. All values are earlier model results on older prices from the third audit from RESULTS.md "Flywheels and batteries" and the beats above; the shared-battery range is $4M to $32M across r = 0.05 to 1. Caveats: these totals sit about $6M above the current headline on both sides.'}]});
})();
