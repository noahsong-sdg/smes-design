// Scene 5.7: grid interconnection rules and what they demand of the buffer.
(()=>{
const AX='#5b615e',GR='#8a908d',fs=13;
// 20 MW differences SMES − supercap, $M (gridrules.md §4, usable rules; 1 %/min omitted)
const D20=[['ramp 0.1 MW/s',.3],['ramp 1 MW/s',1.0],['ramp 10 MW/s',.2],['ramp 30 MW/s',-.4],['ramp 10 %/min',-.8],['ramp 20 MW/min',1.3],['low-pass 0.01 Hz',1.4],['low-pass 0.1 Hz',.2],['low-pass 1 Hz',.1],['band 0.1–2 Hz',.1],['notch 0.3–0.7 Hz',.6],['band 0.05–5 Hz',.4],['ERCOT 10 MW / 5 s',1.0],['flicker, weak bus',1.3]];
const BE=[['ERCOT 10 MW / 5 s',1.62],['low-pass 0.1 Hz',3.19],['notch 0.3–0.7 Hz',2.05],['ride-through duty',1.67]];
// schematic compute/idle square wave, 1.2 s period, MW
const grLoad=t=>{const ph=(t/1.2)%1;return ph<.7?17:5};
function grS(){const n=narrow();if(n)return{n,x:20,y:H*.2,w:W-40,h:H*.4};const x=Math.max(40,W*.06);return{n,x,y:H*.18,w:Math.min(W-500-x-30,W*.6),h:H*.7}}
function grVig(s,a){glow(s.x+s.w*.5,s.y+s.h*.5,Math.max(s.w,s.h)*.75,'rgba(150,175,165,.07)',a)}
function grLab(str,x,y,tx,ty,al,col=G,aa=1){line([[x,y],[tx,ty]],AX,aa,1);txt(str,tx+(al==='left'?4:-4),ty+4,col,al,fs,aa)}
// vertical bracket with a term beside it
function grBrace(x,y1,y2,str,col,a,al='left'){line([[x-5,y1],[x,y1],[x,y2],[x-5,y2]],col,a,1.2);txt(str,x+(al==='left'?8:-8),(y1+y2)/2+5,col,al,fs,a)}

// live ramp beat: grid draw rate-limited to R over modelled S1; the store covers the shaded gap. Costs from
// evidence/ws_gridrules_ramp.json (20 MW ramp rules, NbTi SMES vs supercap $12k k 1.5), interpolated in log R.
const grRows=[[.1,1053.7,28.62,28.33],[.3,651.2,32.5,31.16],[1,192.4,22.12,21.17],[3,76.3,21.22,20.59],[10,22.5,19.13,18.97],[30,8.4,14.51,14.87]];
const gr={R:1};
function grInterp(R,j){const l=Math.log10(R);for(let i=0;i<grRows.length-1;i++){const a=Math.log10(grRows[i][0]),z=Math.log10(grRows[i+1][0]);if(l<=z||i===grRows.length-2){const f=cl((l-a)/(z-a));return grRows[i][j]+(grRows[i+1][j]-grRows[i][j])*f}}}
function grRamp(T){const s=grS(),n=s.n,a=k(1,0,.8),x=s.x,w=s.w,tr=SIM.trace('S1');if(!tr)return;
 GAP.knob('grR',{label:'grid ramp limit',min:.1,max:30,log:true,get:()=>gr.R,set:v=>gr.R=v,fmt:v=>v.toFixed(v<1?2:1)+' MW/s',x,y:s.y+8,w:Math.min(w,300),a,col:INK});
 const dur=60,n4=dur*tr.lo_hz,dt=1/tr.lo_hz,py=s.y+56,ph=s.h*(n?.38:.46),X=i=>x+i/n4*w,Y=v=>py+ph-(v-5)/16*ph;
 let g=tr.lo[0],e=0,emin=0,emax=0;const L1=[],G1=[];c.globalAlpha=a*.25;c.fillStyle=G;
 for(let i=0;i<n4;i++){const P=tr.lo[i],st=gr.R*dt;const gp=g;g=g+cl(P-g,-st,st);e+=(g-P)*dt;emin=Math.min(emin,e);emax=Math.max(emax,e);L1.push([X(i),Y(P)]);G1.push([X(i),Y(g)]);
  c.beginPath();c.moveTo(X(i),Y(P));c.lineTo(X(i+1),Y(tr.lo[Math.min(n4-1,i+1)]));c.lineTo(X(i+1),Y(g));c.lineTo(X(i),Y(gp));c.fill()}c.globalAlpha=1;
 line([[x,py],[x,py+ph],[x+w,py+ph]],AX,a,1);txt('MW',x+8,py-12,AX,'left',fs,a);txt('60 s of modelled S1',x+w,py+ph+18,AX,'right',fs,a);
 [5,21].forEach(v=>txt(String(v),x-6,Y(v)+4,AX,'right',fs,a));line(L1,GR,a*.7,1);line(G1,INK,a,1.4);
 txt('load',x+w+8,Y(19.5)+4,GR,'left',fs,a);
 const E=emax-emin,sm=grInterp(gr.R,2),sc=grInterp(gr.R,3),Em=grInterp(gr.R,1),ty=py+ph+(n?40:46);
 txt('store swings '+E.toFixed(0)+' MJ · gap '+(sm-sc>=0?'+':'−')+'$'+Math.abs(sm-sc).toFixed(2)+'M',x,ty,INK,'left',fs,a,"'JetBrains Mono',monospace")}
function draw0(T){
 const s=grS(),n=s.n,px=s.x+(n?30:56),pw=s.w-(n?40:70),y0=s.y+(n?30:44),y1=s.y+s.h-(n?30:46),hh=y1-y0,a=k(b,0,1);grVig(s,a);
 if(b<=1){
  const span=b===0?12:6,Y=v=>y1-hh*.85*v/20,X=t=>px+pw*t/span,a0=k(0,0,1);
  txt(b===0?'site load over 12 seconds':(n?'load and ramp-limited grid draw':'site load and ramp-limited grid draw over 6 seconds'),s.x,s.y,INK,'left',fs,a0);
  line([[px,y0],[px,y1],[px+pw,y1]],AX,a0,1);txt('MW',px+6,y0+4,AX,'left',fs,a0);txt('time (s)',px+pw,y1+(n?32:40),AX,'right',fs,a0);
  [0,10,20].forEach(v=>txt(v,px-8,Y(v)+4,AX,'right',fs,a0));
  for(let t=0;t<=span;t+=span/6)txt(t,X(t),y1+20,AX,'center',fs,a0);
  const pts=[];for(let i=0;i<=360;i++){const t=i/360*span;pts.push([X(t),Y(grLoad(t))])}
  line(pts,INK,a0*.15,5);line(pts,INK,a0,1.4);
  if(b===0){const ws=((T*.6)%(span-5)),aw=k(0,.8,1.8);
   c.globalAlpha=aw*.1;c.fillStyle=G;c.fillRect(X(ws),y0,X(ws+5)-X(ws),hh);c.globalAlpha=1;
   line([[X(ws),y0],[X(ws),y1]],G,aw,1);line([[X(ws+5),y0],[X(ws+5),y1]],G,aw,1);
   const xb=X(ws+5)+10;arrow(xb,Y(11),xb,Y(17),G,aw,1.2);arrow(xb,Y(11),xb,Y(5),G,aw,1.2);
   // the rule's two numbers sit on the window they constrain
   txt('5 s',(X(ws)+X(ws+5))/2,y0+22,G,'center',fs,aw);
   txt('≤ 10 MW',Math.min(xb+8,px+pw-(n?60:90)),Y(19.5)+5,G,'left',fs,aw)}
  else{
   // grid follows at a fixed ramp R; store supplies the difference (shaded)
   const R=40,st=[];let g=11;const tt=cl(tb/2.5)*span,dt=span/360;
   for(let i=0;i<=360;i++){const t=i/360*span,L_=grLoad(t);if(i){const d=L_-g;g+=Math.sign(d)*Math.min(Math.abs(d),R*dt)}st.push([t,L_,g])}
   c.globalAlpha=.22;c.fillStyle=G;c.beginPath();let f=1;st.forEach(([t,l])=>{if(t>tt)return;f?c.moveTo(X(t),Y(l)):c.lineTo(X(t),Y(l));f=0});for(let i=st.length-1;i>=0;i--){if(st[i][0]>tt)continue;c.lineTo(X(st[i][0]),Y(st[i][2]))}c.fill();c.globalAlpha=1;
   const gp=st.filter(p=>p[0]<=tt).map(([t,,g])=>[X(t),Y(g)]);line(gp,G,.2,6);line(gp,G,1,1.8);
   // terms: ΔP on the step, R on the ramp, E on the shaded gap
   const aa=k(1,2.6,3.4),t0=1.2*2+.84;
   grBrace(X(t0)-6,Y(17),Y(5),'ΔP',INK,aa,'right');
   const ri=st.findIndex(p=>p[0]>1.2*3+.1);if(ri>0)grLab('R',X(st[ri][0]),Y(st[ri][2]),X(st[ri][0])+(n?14:24),Y(st[ri][2])+(n?20:30),'left',G,aa);
   grLab('E, the store',X(1.2*4+.15),Y(13),X(1.2*4+.15)+(n?-6:-10),Y(19.5),'right',G,k(1,3,3.8))}
  return}
 if(b===2){
  const R=[.5,1,2,5,10],Xr=r=>px+pw*Math.log10(r/.3)/Math.log10(12/.3),Ye=e=>y1-hh*.85*e/150,sw=k(2,.6,3);
  txt(n?'energy for a 12 MW step':'textbook energy for a 12 MW step vs ramp limit',s.x,s.y,INK,'left',fs,a);line([[px,y0],[px,y1],[px+pw,y1]],AX,a,1);
  R.forEach(r=>txt(r,Xr(r),y1+20,AX,'center',fs,a));txt('ramp limit R (MW/s)',px+pw,y1+(n?32:40),AX,'right',fs,a);[0,50,100,150].forEach(e=>txt(e,px-8,Ye(e)+4,AX,'right',fs,a));txt('MJ',px+6,y0+4,AX,'left',fs,a);
  // after the sweep, R drifts slowly between 1 and 10 so the triangle keeps breathing
  const jE=sw<1?80*sw:80*(.23+.77*(.5+.5*Math.sin((tb-3)*.35-1.57))),pts=[];for(let j=0;j<=80;j++){const r=.5*Math.pow(20,j/80),e=144/(2*r);pts.push([Xr(r),Ye(Math.min(e,150))])}
  line(pts.slice(0,Math.round(80*sw)+1),G,a*.18,6);line(pts.slice(0,Math.round(80*sw)+1),G,a,1.8);
  const r=.5*Math.pow(20,jE/80),e=72/r,cx=Xr(r),cy=Ye(Math.min(e,150));glow(cx,cy,n?20:30,'rgba(61,255,154,.35)',a);dot(cx,cy,4,INK,a);
  // the triangle the formula integrates, drawn to scale in time, top right of the plot
  const tw=n?pw*.55:pw*.5,tx=px+pw-tw,ty=y0+(n?14:24),th=n?hh*.32:hh*.36,sx=tw/24,dur=12/r,w_=dur*sx,ta=k(2,.3,1.3);
  c.globalAlpha=ta*.22;c.fillStyle=G;c.beginPath();c.moveTo(tx,ty);c.lineTo(tx,ty+th);c.lineTo(tx+w_,ty);c.closePath();c.fill();c.globalAlpha=1;
  line([[tx,ty],[tx,ty+th],[tx+w_,ty],[tx,ty]],G,ta,1.2);
  txt('ΔP = 12 MW',tx-8,ty+th*.6,INK,'right',fs,ta);
  txt('ΔP/R = '+dur.toFixed(dur<10?1:0)+' s',tx+Math.max(4,w_*.5-(n?36:50)),ty-10,INK,'left',fs,ta);
  // inside the triangle when it is wide enough, just right of it when narrow: always visible
  const eIn=w_>(n?96:120);txt('E = '+e.toFixed(0)+' MJ',eIn?tx+8:tx+w_+8,ty+th*.42,G,'left',fs,ta);
  return}
 if(b===3){
  const lo=-1.5,hi=2,Xv=v=>px+pw*(v-lo)/(hi-lo),py=y1-10;
  txt(n?'20 MW: SMES minus supercap ($M)':'20 MW: SMES minus supercap, one dot per grid rule ($M)',s.x,s.y,INK,'left',fs,a);
  const pb=.08+.02*Math.sin(T*.7);c.globalAlpha=a*pb;c.fillStyle=G;c.fillRect(Xv(-1.5),y0,Xv(1.5)-Xv(-1.5),py-y0);c.globalAlpha=1;
  line([[px,py],[px+pw,py]],AX,a,1);[-1,0,1,2].forEach(v=>{line([[Xv(v),py],[Xv(v),py+4]],AX,a,1);txt((v>0?'+':'')+v,Xv(v),py+20,AX,'center',fs,a)});
  line([[Xv(0),y0],[Xv(0),py]],AX,a,1);
  D20.forEach(([nm,v],i)=>{const t=k(3,.4+i*.12,1+i*.12),yy=mix(y0+10,py-34,i/(D20.length-1)),x=Xv(v*t)+Math.sin(T*.6+i)*1.2;line([[Xv(0),yy],[x,yy]],GR,t*.35,1);dot(x,yy,n?3.5:5,INK,t)});
  grLab('ERCOT draft',Xv(1),mix(y0+10,py-34,12/13),Xv(1)+(n?16:30),mix(y0+10,py-34,12/13)-(n?18:26),'left',INK,k(3,2.2,3));
  txt('tie band ±1.5',Xv(-1.5)+6,py-10,G,'left',fs,k(3,2.4,3.2));
  return}
 // beat 4: 100 MW NbTi break-even magnet factor vs a built coil (~4x)
 const lo=0,hi=5,Xv=v=>px+pw*(v-lo)/(hi-lo),top=y0+10,rh=(hh-40)/BE.length,py=top+rh*BE.length+6;
 txt(n?'100 MW NbTi: break-even magnet factor':'100 MW NbTi: magnet cost factor at which SMES breaks even',s.x,s.y,INK,'left',fs,a);
 BE.forEach(([nm,v],i)=>{const t=k(4,.3+i*.3,1.1+i*.3),yy=top+rh*(i+.5),bh=n?8:14;txt(nm,px,yy-bh/2-10,MU,'left',fs,a);
  c.globalAlpha=t*.85;c.fillStyle=GR;c.fillRect(px,yy-bh/2,Xv(v*t)-px,bh);c.globalAlpha=1;line([[px,yy-bh/2],[Xv(v*t),yy-bh/2]],INK,t*.5,1);txt(v.toFixed(2)+'×',Xv(v*t)+8,yy+6,INK,'left',fs,t)});
 line([[px,py],[px+pw,py]],AX,a,1);for(let v=0;v<=5;v++)txt(v+'×',Xv(v),py+20,AX,'center',fs,a);
 const ab=k(4,1.8,2.6);glow(Xv(4),(top+py)/2,n?30:60,'rgba(61,255,154,.12)',ab*(.7+.3*Math.sin(T*.9)));line([[Xv(4),top-4],[Xv(4),py]],G,ab,1.8);
 grLab(n?'built coil, ~4× materials':'a built coil, about 4× materials',Xv(4),top+rh*.15,Xv(4)-8,top-(n?14:20),'right',G,ab)}
function draw(T){if(b===1){grRamp(T);return}if(b>=2){const sb=b;b=sb+1;try{draw0(T)}finally{b=sb}return}draw0(T)}
scene(2.7,{t:'Grid rules',d:draw,beats:[
 {h:'what will the grid actually demand?',p:'The cost scene split the swing at 1 Hz. A stricter grid would push more of it onto the store. Grid operators are just starting to write rules for swinging loads. The hardest draft comes from ERCOT, the operator that runs most of the Texas grid: in any 5 s window, a site may swing by at most 10 MW.',e:'max − min over any 5 s  ≤  10 MW',f:['10 MW','per 5 s, draft'],n:'Most other operators only ask that we ride through faults. This scene runs on older prices from the third audit, from before we rebuilt converter prices and markups from the bottom up, so its dollar figures are on that older footing. gridrules.md §2. ERCOT large-load variation limit is a draft NOGRR; NPRR 1191 ramp limits were a 2023 draft with no sign of adoption; no body has adopted a frequency-band rule. The load wave is schematic (1.2 s compute/idle cycle).'},
 {h:'the shape of the rule sets the energy',p:'Suppose the rule caps how fast the grid draw may ramp. Drag the limit: the grid chases the load at that rate, and our store covers the shaded gap. A slow ramp limit turns into a huge energy job.',e:'E = max − min of ∫ (P_grid − P_load) dt',f:['ramp → MJ','the rule sets the energy'],i:true,
  n:'On canvas: store energy over the 60 s shown, and the gap. The model energy over the full trace and the two side totals (SMES, supercap) are in the same interpolation. Computed live: the grid draw follows SIM.trace(S1) at most R MW/s, and the store energy is the running integral of the difference, over 60 s of the modelled trace. The costs are not LIVE (the headline grid has no duty input): they are interpolated in log R between the six 20 MW ramp-rule runs in studies/economics/evidence/ws_gridrules_ramp.json (NbTi SMES and supercap $12k/kWh k 1.5, full trace), which is also where the model energies come from. The textbook triangle ΔP²/2R runs 1.3 to 6 times low on traces (gridrules.md §6). Caveats: those runs are on older prices from the third audit; optimiser noise is about ±$1M.'},
 {h:'at 20 MW, every rule is a tie',p:'We priced both stores against fourteen usable rules at 20 MW. Every difference falls within about $1.5M, inside the noise of these runs, so no rule makes SMES clearly cheaper. These ramp-rule runs use a coarser optimiser on a full-year trace (±$1M); the $1.63M headline uses the tight re-optimisation (±$0.05M).',e:'|SMES − supercap| ≲ $1.5M',f:['14','rules, all ties'],n:'gridrules.md §4, NbTi SMES vs supercap ($12k/kWh, k 1.5). Omitted: ramp 1 %/min (−$24.6M), where the store holds about 1.4 MWh and a battery is the real competitor; pp ≤ 5 % or 2 % rules had no complying corner. Caveats: one synthetic trace; ±$1M optimiser noise.'},
 {h:'at 100 MW, it depends on the magnet',p:'At 100 MW an NbTi coil built near materials cost wins on most rules, but only while the magnet costs under 1.6 to 3.2 times materials. Built coils sit near 4 times materials (see the build-cost table in real magnets).',e:'win only if  mf < 1.6–3.2',f:['~4×','built coil'],n:'At about 4 times materials SMES loses on every rule. gridrules.md §5. The 4× comes from wbs.py\'s first-unit median ($4.5M vs $1.05M bottom-up) and is a rough match. A REBCO coil loses at 100 MW too (+$15.4M on the ride-through duty).'}]});
})();
