// Scene 4.5: which magnet layout and which conductor. Registers itself with scene(key, spec).
(()=>{
const TAU=6.2832,NS=40,CIR=[...Array(NS+1)].map((_,i)=>[Math.cos(i/NS*TAU),Math.sin(i/NS*TAU)]),GR='#8a908d',AX='#5b615e',fs=13;
// stage: the free area left of the caption panel and below the title
const clBox=()=>{const n=narrow();if(n)return{n,x:20,y:H*.2,w:W-40,h:H*.4};const x=Math.max(40,W*.06);return{n,x,y:H*.18,w:Math.min(W-500-x-30,W*.6),h:H*.7}};
function clVig(bx,a){glow(bx.x+bx.w*.5,bx.y+bx.h*.45,Math.max(bx.w,bx.h)*.75,'rgba(150,175,165,.07)',a)}
// depth-cued ring: far half dim and thin, near half bright (rim light)
function clRing(P,r,y,col,a,lw,ox=0,oz=0){const p=CIR.map(([cs,sn])=>P(ox+r*cs,y,oz+r*sn));for(let i=1;i<p.length;i++){const f=p[i][2]<0;line([p[i-1],p[i]],col,a*(f?1:.35),f?lw*1.3:lw*.8)}}
function clSolenoid(P,col,a,s=1,ox=0,oz=0){for(let i=0;i<9;i++){const y=(-.5+i/8)*.5*s;clRing(P,s,y,col,a*(i%4?.5:.95),1,ox,oz)}clRing(P,s*1.18,-.25*s,col,a*.3,1,ox,oz);clRing(P,s*1.18,.25*s,col,a*.3,1,ox,oz)
 for(let j=0;j<12;j++){const th=j/12*TAU,x=Math.cos(th)*s,z=Math.sin(th)*s;line([P(ox+x,-.25*s,oz+z),P(ox+x,.25*s,oz+z)],col,a*.25,1)}}
function clToroid(P,col,a,n=12){for(let j=0;j<n;j++){const th=j/n*TAU,cs=Math.cos(th),sn=Math.sin(th),p=CIR.map(([u,v])=>{const R=.85+.38*u;return P(R*cs,.5*v,R*sn)});const z=P(.85*cs,0,.85*sn)[2];line(p,col,a*(z<0?1:.4),z<0?1.2:.9)}}
function clDraw(ty,P,col,a){if(ty==='sol')clSolenoid(P,col,a);if(ty==='sh'){clSolenoid(P,col,a,.8);for(const y of[-.22,.22])clRing(P,1.35,y,col,a*.6,1)}if(ty==='tor')clToroid(P,col,a)}
// a soft floor under each magnet so it sits on something
function clFloor(x,y,rx,a){c.globalAlpha=a*.5;c.fillStyle='rgba(170,190,180,.1)';c.beginPath();c.ellipse(x,y,rx,rx*.16,0,0,TAU);c.fill();c.globalAlpha=1}
function clLab(s,ax,ay,tx,ty,col,a,al='left'){line([[ax,ay],[tx+(al==='left'?-4:4),ty-4]],AX,a,1);txt(s,tx,ty,col,al,fs,a)}
function clTitle(s,x,y,a){txt(s,x,y,INK,'left',fs,a)}
// beat 4: each conductor only superconducts below its own critical temperature; colder operation means more current per strand
const CLM=[['NbTi',9.2,4,G],['MgB₂',39,10,GR],['REBCO',92,20,GR]];
function clJc(n,bx,a,T){if(a<=0)return;const x0=bx.x+(n?30:50),y0=bx.y+bx.h-(n?30:46),w=bx.w-(n?40:70),hh=bx.h-(n?70:100),X=t=>x0+w*t/100,Y=v=>y0-hh*v;
 clTitle(n?'current a wire carries vs temperature':'current a wire can carry against temperature',bx.x,bx.y,a);line([[x0,y0],[x0+w,y0]],AX,a,1);line([[x0,y0],[x0,y0-hh]],AX,a,1);
 for(const t of[0,20,40,60,80,100])txt(''+t,X(t),y0+20,AX,'center',fs,a);txt('temperature (K)',x0+w,y0+(n?34:42),AX,'right',fs,a);
 c.save();c.translate(x0-14,y0-hh/2);c.rotate(-Math.PI/2);txt('critical current',0,0,AX,'center',fs,a);c.restore();
 CLM.forEach(([nm,Tc,Top,col],i)=>{const e=b>3?1:cl((tb-.2-.5*i)/1),pts=[];for(let j=0;j<=40;j++){const t=Tc*j/40*e;pts.push([X(t),Y(Math.pow(1-t/Tc,1.5)*.95)])}
  // the superconducting region under each curve, faintly filled
  if(i===0&&e>0){c.globalAlpha=a*.12;c.fillStyle=G;c.beginPath();c.moveTo(x0,y0);pts.forEach(p=>c.lineTo(p[0],p[1]));c.lineTo(pts[pts.length-1][0],y0);c.closePath();c.fill();c.globalAlpha=1}
  line(pts,col,a*.18,i?4:6);line(pts,col,a,i?1.2:1.8);txt(nm+', Tc '+Math.round(Tc)+' K',x0+w,y0-hh+12+i*22,col,'right',fs,a*cl(e*2-1));
  const d=b>3?1:cl((tb-1.8)/.6),v=Math.pow(1-Top/Tc,1.5)*.95;dot(X(Top),Y(v),3.5,col,a*d);if(i===0){glow(X(Top),Y(v),n?20:30,'rgba(61,255,154,.35)',a*d);clLab('runs at 4 K',X(Top)+4,Y(v)+4,n?X(Top)+24:X(12),n?Y(v)+20:y0-10,G,a*d)}})}
const LAY=[['plain solenoid',19.33,'sol'],['shielded solenoid',20.91,'sh'],['toroid',27.54,'tor']];
// field particles: up the bore of a solenoid, around the ring of a toroid
function clFieldSol(P,a,T,s=1){for(let q=0;q<14;q++){const r=.25+.6*hs(q),th=hs(q+40)*TAU,y=((T*.25+hs(q+80))%1-.5)*.7*s;const p=P(r*s*Math.cos(th),y,r*s*Math.sin(th));dot(p[0],p[1],1.5,G,a*.75*Math.sin(Math.PI*((y/(.7*s))+.5)))}}
function clFieldTor(P,a,T){for(let q=0;q<22;q++){const ph=(T*.12+q/22)*TAU,R=.85+.2*(hs(q)-.5),yy=.25*(hs(q+9)-.5);const p=P(R*Math.cos(ph),yy,R*Math.sin(ph));dot(p[0],p[1],1.5,G,a*(p[2]<0?.9:.4))}}
function sceneLayout(T){const n=narrow(),bx=clBox(),a0=k(0,0,1.6),a1=k(1,0,1.6),a2=k(2,0,1.6),aJ=k(3,0,2.4),a3=k(4,0,1.6),rot=.6;clVig(bx,1);
 // beat 1: cost by layout. Each magnet stands over a plinth whose height is its 20-year cost
 const gA=a0*(1-a1);
 if(gA>0){clTitle(n?'20-year cost by layout, REBCO ($M)':'20-year cost by layout, REBCO at 20 K ($M)',bx.x,bx.y,gA);
  const cw=bx.w/3,base=bx.y+bx.h-(n?24:40),mh=bx.h*(n?.2:.24),top=bx.y+(n?22:34)+mh*2.1,Y=v=>base-(base-top)*v/30;
  line([[bx.x,base],[bx.x+bx.w,base]],AX,gA,1);
  LAY.forEach(([nm,v,ty],i)=>{const cx=bx.x+cw*(i+.5),e=cl(a0*1.4-i*.2),col=i?GR:G,my=bx.y+(n?22:34)+mh,sc=Math.min(cw*.3,mh*.75);
   clFloor(cx,my+sc*.75,sc*1.2,gA*e);
   clDraw(ty,(x,y,z)=>pr(x,y,z,cx,my,sc,rot+i,.55),i?GR:INK,gA*e);
   const pw=cw*.42,yv=mix(base,Y(v),e);
   const gr=c.createLinearGradient(0,yv,0,base);gr.addColorStop(0,col);gr.addColorStop(1,'rgba(0,0,0,0)');
   c.globalAlpha=gA*e*(i?.45:.6);c.fillStyle=gr;c.fillRect(cx-pw/2,yv,pw,base-yv);c.globalAlpha=1;line([[cx-pw/2,yv],[cx+pw/2,yv]],col,gA*e,2);
   if(!i)glow(cx,yv,pw*.7,'rgba(61,255,154,.25)',gA*e);
   txt((v*e).toFixed(2),cx,yv-10,col,'center',n?14:18,gA*e,"'Michroma',sans-serif");
   txt(n?nm.replace(' solenoid',''):nm,cx,base+(n?18:24),MU,'center',fs,gA*e)})}
 // beat 2: solenoid vs toroid, field particles show where the field lives
 const tA=a1*(1-a2);
 if(tA>0){const cx1=bx.x+bx.w*.27,cx2=bx.x+bx.w*.73,cy=bx.y+bx.h*.42,sc=Math.min(bx.w*.16,bx.h*.3);
  clFloor(cx1,cy+sc*.85,sc*1.2,tA);clFloor(cx2,cy+sc*.85,sc*1.4,tA);
  const P1=(x,y,z)=>pr(x,y,z,cx1,cy,sc,rot,.5),P2=(x,y,z)=>pr(x,y,z,cx2,cy,sc,rot,.5);
  clSolenoid(P1,INK,tA);clFieldSol(P1,tA,T);clToroid(P2,INK,tA*.8,18);clFieldTor(P2,tA,T);
  clLab(n?'solenoid: 65 km, 5.5 t':'solenoid: 65 km tape, 5.5 t steel',cx1,cy+sc*.5,bx.x,cy+sc*1.35,MU,tA);
  clLab(n?'toroid: 143 km, 24.4 t':'toroid: 143 km tape, 24.4 t steel',cx2,cy-sc*.55,n?bx.x+bx.w:bx.x+bx.w*.5,cy-sc*1.2,G,tA,n?'right':'left')}
 // beat 3: conductor choice on the plain solenoid
 const cA=a2*(1-aJ);clJc(n,bx,aJ*(1-a3),T);
 if(cA>0){const C=[['NbTi, 4 K',16.61],['MgB2, 10 K',18.79],['REBCO, 20 K',19.33]],lo=14,hi=20,x0=bx.x+(n?34:50),y0=bx.y+bx.h-(n?30:96),hh=bx.h-(n?80:160),bw=(bx.w-(n?50:70))/5,Y=v=>y0-hh*(v-lo)/(hi-lo),g=b===2?cl(tb*.6):1;
  clTitle('20-year cost of the plain solenoid ($M)',bx.x,bx.y,cA);line([[x0,y0],[x0,y0-hh]],AX,cA,1);line([[x0,y0],[x0+bw*4.6,y0]],AX,cA,1);
  for(const v of[14,17,20])txt(''+v,x0-8,Y(v)+4,AX,'right',fs,cA);
  C.forEach(([nm,v],i)=>{const x=x0+bw*(.5+i*1.5),vv=lo+(v-lo)*cl(g*1.4-i*.2),y=Y(vv),col=i?GR:G;
   const gr=c.createLinearGradient(0,y,0,y0);gr.addColorStop(0,col);gr.addColorStop(1,'rgba(0,0,0,0)');
   c.globalAlpha=cA*(i?.45:.6);c.fillStyle=gr;c.fillRect(x,y,bw,y0-y);c.globalAlpha=1;line([[x,y],[x+bw,y]],col,cA,2);
   if(!i)glow(x+bw/2,y,bw*.8,'rgba(61,255,154,.25)',cA);
   txt(vv.toFixed(2),x+bw/2,y-10,col,'center',n?14:18,cA,"'Michroma',sans-serif");txt(nm,x+bw/2,y0+20,MU,'center',fs,cA)});
  const yr=Y(17.03);c.setLineDash([4,4]);line([[x0,yr],[x0+bw*4.6,yr]],INK,cA*.7,1);c.setLineDash([]);txt('supercap 17.03',x0+bw*4.6,yr-8,INK,'right',fs,cA)}
 // beat 4: NbTi is cheap to buy and dear to build (log scale)
 if(a3>0){const vals=[['materials',1.05,GR],['build cost to tie',1.3,G],['typical built magnet',25,GR]],lw=n?0:190,x0=bx.x+lw,bw=bx.w-lw-(n?70:100),
   X=v=>x0+bw*Math.log10(v/.5)/Math.log10(50),y0=bx.y+(n?40:60),rh=n?(bx.h-90)/3:(bx.h-120)/3,bh=n?14:22;
  clTitle(n?'103 MJ NbTi coil ($M, log)':'103 MJ NbTi coil, first unit ($M, log scale)',bx.x,bx.y,a3);line([[x0,y0-10],[x0,y0+rh*2+bh+10]],AX,a3,1);
  for(const v of[1,10])txt('$'+v+'M',X(v),y0+rh*2+bh+32,AX,'center',fs,a3);
  vals.forEach(([nm,v,col],i)=>{const y=y0+i*rh,e=cl(a3*1.4-i*.3),w=(X(v)-x0)*e;
   if(n)txt(nm,x0+4,y-8,MU,'left',fs,e);else txt(nm,x0-12,y+bh*.7,MU,'right',fs,e);
   const gr=c.createLinearGradient(x0,0,x0+Math.max(1,w),0);gr.addColorStop(0,'rgba(0,0,0,0)');gr.addColorStop(1,col);
   c.globalAlpha=e*(i===1?.7:.5);c.fillStyle=gr;c.fillRect(x0,y,w,bh);c.globalAlpha=1;line([[x0+w,y],[x0+w,y+bh]],col,e,2);
   if(i===1)glow(x0+w,y+bh/2,n?22:36,'rgba(61,255,154,.3)',e);
   txt(v.toFixed(2),x0+w+10,y+bh*.7,col,'left',n?14:18,e,"'Michroma',sans-serif")});
  // the factor between "tie" and "typical" is the whole story
  const fa=k(4,1.6,2.6),ay=y0+rh*2+bh+(n?50:72);line([[X(1.3),y0+rh+bh],[X(1.3),ay]],AX,fa,1);line([[X(25),y0+rh*2+bh],[X(25),ay]],AX,fa,1);arrow(X(1.3),ay,X(25),ay,G,fa,1.2);txt(n?'about 20× tie':'about 20× the tie price',(X(1.3)+X(25))/2,ay+(n?20:26),G,'center',fs,fa)}}

// ledger: pick the conductor. Deltas from compete.log (plain solenoid, older prices from the third audit, mf 1), carried over to the
// headline as SMES-side deltas against REBCO 20 K. Commit on click.
const CLW=[['REBCO 20 K',19.33],['MgB₂ 10 K',18.79],['NbTi 4 K',16.61]];
function clPick(T){if(b!==2)return;const x=L().x,y=Math.min(H-70,H*.8+62),a=k(2,1.5,2.5),cur=window.LEDGER&&LEDGER.get('wire.choice'),sel=cur?cur.pick:0;
 txt('send a wire to your ledger:',x,y,GR,'left',13,a);CLW.forEach(([nm,v],i)=>{const bx=x+260+i*135;const ck=M.click;
  if(ck&&ck.x>bx-6&&ck.x<bx+125&&Math.abs(ck.y-y+4)<14){M.click=null;AUD.click(.1,1500);if(window.LEDGER){if(i===0)LEDGER.clear('wire.choice');else{const d=v-CLW[0][1];const e=LEDGER.set('wire.choice',{dSmes:d,label:nm+' wire: SMES '+(d<0?'−':'+')+'$'+Math.abs(d).toFixed(2)+'M (bottom-up build, delta from older prices)',scene:8.5});e.pick=i}}}
  txt(nm,bx,y,(cur&&cur.label.startsWith(nm))||(!cur&&i===0)?G:INK,'left',13,a)})}
scene(8.5,{t:'Which magnet, which wire',d:T=>{sceneLayout(T);clPick(T)},beats:[
 {h:'does the shape matter?',p:'Where the magnet wins (act II) pointed at an NbTi coil. Did we pick the right shape and wire? We optimised each magnet layout on the same duty and the same converter. The plain short, wide solenoid comes out cheapest, so our main runs picked the right shape.',e:'cost = magnet + converter + losses',f:['$19.33M','REBCO solenoid'],n:'This scene runs on older prices from the third audit, from before we rebuilt converter prices and markups from the bottom up, so its totals sit about $6M above the $12.6M and $11.0M headline on both sides. compete.log, REBCO 20 K, mf 1: plain $19.33M, shielded $20.91M, toroid $27.54M. Two modules were run only with NbTi ($18.64M), so they are left off this plot. Caveats: compete.py puts the REBCO solenoid $0.5M above the main runs ($18.84M) because it uses its own structure options.'},
 {h:'why the toroid loses',p:'A toroid keeps its field inside, which is lovely for the neighbours. But it needs about twice the tape and four times the steel, and tape is what costs money.',e:'E = ½ L I²',f:['+$6.8M','toroid over the gap'],n:'Both coils store the same energy. The green dots trace the field: up the solenoid bore, and round inside the toroid. geometry.md: free solenoid 65 km tape, 5.5 t steel, gap +$1.92M; 18-coil toroid 143 km, 24.4 t, gap +$6.79M. Caveats: the toroid uses worst-angle Ic everywhere, which favours the solenoid somewhat.'},
 {i:true,h:'colder wire is cheaper',p:'Now we keep the solenoid and swap the wire. On the older prices, at 20 MW and only at bottom-up build cost, NbTi at 4 K brings the 20-year cost under the supercap line. Click a wire below to send it to your ledger.',e:'Jc(B, T) sets the length of wire',f:['$16.61M','NbTi solenoid'],n:'compete.log plain solenoid row: NbTi 4 K $16.61M, MgB2 10 K $18.79M, REBCO 20 K $19.33M. Supercap $17.03M on the same bottom-up basis (mf 1). All are model results.'},
 {h:'why the cold wire wins',p:'Every superconductor works below its own critical temperature, and the colder we run it, the more current each strand carries. NbTi sits at 4 K, close to its 9 K limit.',e:'length = (A·m needed) / Ic(B, T)',f:['9 K','NbTi critical temperature'],n:'REBCO runs happily at 20 K, but NbTi wire is a mature commodity and costs far less per amp-metre, so the extra cooling is worth paying for. Critical temperatures are textbook values (NbTi ~9 K, MgB2 ~39 K, REBCO ~92 K). The curve shape (1 − T/Tc)^1.5 is a sketch at fixed field, scaled to the same height, so the heights are not comparable between wires. Caveats: real Ic also falls steeply with field, which this sketch leaves out. Cost per amp-metre: RESULTS.md gives NbTi materials $1.05M for a 103 MJ coil against REBCO tape alone at $2.08M.'},
 {h:'cheap to buy, dear to build',p:'The NbTi materials cost about a million dollars, so building the coil decides everything. To tie with supercaps it must be built for about $1.3M (central case, $12k/kWh, k 1.5, older prices from the third audit), and real magnets this size cost about 20× that tie price. Basis: the built-magnet fit at 103 MJ against the tie price, both at 20 MW on older prices from the third audit. The build-cost table in Real magnets vs break-even (act II) lays every multiple side by side.',e:'mf ≤ 1.32 × bottom-up to break even',f:['1.32×','break-even, × bottom-up'],n:'RESULTS.md: NbTi materials $1.05M bottom-up at 103 MJ; break-even mf 1.32 (central, $12k/kWh, k 1.5), 3.3 at $18k/kWh; the built-magnet fit gives mf 31 median, 7.9 at the 5th percentile, about $25M median. The "about 20×" arrow is $25M over the $1.3M tie price, rounded; against bottom-up the median is mf 31. Building the NbTi coil (act II) quotes $1.21M for the same coil: that is the whole-magnet budget from RESULTS.md "Magnet budget", solved linearly on total magnet cost, while $1.3M scales only the non-tape part by mf 1.32. The first-principles scene\'s $2.02M (act IV) is the REBCO coil, a different conductor. All three are older prices from the third audit.'}]});
})();
