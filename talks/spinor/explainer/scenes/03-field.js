// Scene 3: energy lives in the magnetic field. Registers itself with scene(index, spec).
(()=>{
const TURNS=16,SEG=72,TAU=6.2832;
// precomputed geometry (unit solenoid: radius 1, half-length 1.1)
const turnY=[...Array(TURNS)].map((_,i)=>-1.1+2.2*i/(TURNS-1));
const ring=[...Array(SEG+1)].map((_,i)=>[Math.cos(i/SEG*TAU),Math.sin(i/SEG*TAU)]);
// field lines: closed loops in meridional planes, each encircling the winding (r=1,z=0)
// inside the bore they run straight along the axis; outside they return wide and weak
const FL=[];for(let m=0;m<8;m++){const an=m/8*TAU+.2;for(const ri of[.25,.6]){const pts=[];
 for(let i=0;i<=120;i++){const u=i/120;let r,z;
  if(u<.4){z=mix(-1.25,1.25,u/.4);r=ri}                                  // up the bore
  else if(u<.5){const a=(u-.4)/.1*Math.PI;r=mix(ri,1+(ri<.5?1.35:.75),(1-Math.cos(a))/2);z=1.25+(ri<.5?.75:.45)*Math.sin(a)}
  else if(u<.9){r=1+(ri<.5?1.35:.75);z=mix(1.25,-1.25,(u-.5)/.4)}        // down outside
  else{const a=(u-.9)/.1*Math.PI;r=mix(1+(ri<.5?1.35:.75),ri,(1-Math.cos(a))/2);z=-1.25-(ri<.5?.75:.45)*Math.sin(a)}
  pts.push([r*Math.cos(an),z,r*Math.sin(an),u])}FL.push(pts)}}
// energy-density particles: dense inside bore (u uniform, high), sparse outside (falls off)
const EP=[];for(let i=0;i<300;i++){const inside=i<240,an=hs(i)*TAU,r=inside?Math.sqrt(hs(i+900))*.95:1.15+hs(i+900)*1.3,
 z=inside?(hs(i+1700)*2-1)*1.15:(hs(i+1700)*2-1)*1.6,w=inside?1:Math.max(.05,.35-(r-1.15)*.25);EP.push([r*Math.cos(an),z,r*Math.sin(an),w,hs(i+2500)])}
const fmt=(x,d)=>x.toFixed(d);
function sceneField(T){if(b===4){fdLive(T);return}const n=narrow(),sc=n?Math.min(W*.15,H*.08):Math.min(W*.115,H*.155),cx=W*(n?.5:.27),cy=H*(n?.3:.56),
 rot=.55,cur=k(0,0,1.5),f=k(1,0,2.5),num0=k(2,0,3),dv=k(3,0,1),db=k(4,0,1),num=num0*(1-dv),P3=(x,y,z)=>pr(x,y,z,cx,cy,sc,rot,.38);
 // energy glow (volumetric): faint core glow + particles twinkling; brighter ×4 when the current doubles
 const gx4=1+3*fdStep(4,2);
 if(f>0){glow(cx,cy,sc*1.3,'rgba(61,255,154,.16)',f*(1+.8*dv*(1-db))*(db>0?.6+.4*gx4:1));
  for(const p of EP){const q=P3(p[0],p[1],p[2]),a=f*p[3]*.36*(b>=2?.5:1)*(db>0?.6+.25*gx4:1);dot(q[0],q[1],1.2,G,a)}}
 // field lines with flow dots (direction: up the bore)
 if(f>0)for(const pts of FL){const sp=pts.map(p=>P3(p[0],p[1],p[2]));line(sp,G,.2*f*(b>=2?.5:1),1);
  if(b===1)for(let q=0;q<2;q++){const u=(T*.1+q/2)%1,j=Math.floor(u*120),p=sp[j];
   const inB=u<.4;dot(p[0],p[1],inB?1.8:1.3,G,f*(inB?.8:.4))}}
 // beat 3: the volume the field fills, outlined so the V term has something to point at
 fdVol(P3,fdStep(3,2)*dv*(1-db),T);
 // winding: back halves first, then front halves with a faint rim bloom (pseudo depth sort)
 for(const pass of[0,1])for(let t=0;t<TURNS;t++){const y=turnY[t],seg=[];let run=[];
  for(const[cs,sn]of ring){const q=P3(cs,y,sn),front=q[2]<0;if(front===!!pass)run.push(q);else if(run.length){seg.push(run);run=[]}}if(run.length)seg.push(run);
  for(const s of seg){if(pass)line(s,INK,.08,4);line(s,INK,pass?.9:.22,pass?1.4:.8)}
  if(cur>0&&pass&&b===0)for(let q=0;q<3;q++){const th=((T*.25*cur+q/3+t*.05)%1)*TAU,p=P3(Math.cos(th),y,Math.sin(th));dot(p[0],p[1],1.9,INK,cur*(p[2]<0?.95:.25))}}
 // terms sit on the parts they describe
 const GR='#8a908d',wp=P3(Math.cos(-1.1),-.7,Math.sin(-1.1)),bp=P3(0,.15,0),rx=n?W/2:cx+sc*2.75,al=n?'center':'left';
 if(cur>0&&b===0){const p=P3(Math.cos(-1.1),.6,Math.sin(-1.1)),lx=n?cx:p[0]+sc*1.1,ly=n?cy-sc*2:p[1]-sc*.9;
  line([[p[0]+3,p[1]-3],[lx,ly+4]],GR,cur,1);txt('REBCO winding, R = 0',lx+(n?0:4),ly,INK,al,13,cur)}
 if(f>0&&b===1){tag('u ≈ 21 MJ/m³',bp[0],bp[1],G,n?13:16,f)}
 if(num>0){const I=4.07*cl(num*1.15),E=Math.min(.5*6.35*I*I,52.6);
  tag('B = '+fmt(7.3*I/4.07,1)+' T',bp[0],bp[1],G,n?13:16,num);
  fdTerm(wp,n?[cx,cy+sc*1.9]:[cx+sc*1.7,cy+sc*1.55],'I = '+fmt(I,2)+' kA',INK,num,n);
  const tp=P3(0,1.1,-1);fdTerm(tp,n?[cx,cy-sc*1.9]:[cx+sc*1.55,cy-sc*1.6],'L ≈ 6.35 H',INK,num,n);
  const ey=n?cy+sc*2.9:cy+10;if(!n){line([[bp[0]+sc*.5,bp[1]],[rx-10,ey-12]],'#5b615e',num,1)}
  eqn('E = ½ L I²',rx,ey-(n?30:46),INK,n?16:20,num,al);txt(E.toFixed(1)+' MJ',rx,ey,G,al,n?24:40,num,"'Michroma',sans-serif")}
 fdDeriv(n,cx,cy,sc,P3,bp,rx,dv*(1-db))}
// staged reveal: step i of beat bt appears at about 0.55 s spacing
const fdStep=(bt,i)=>b>bt?1:b<bt?0:cl((tb-.3-.55*i)/.6);
const MONO="'JetBrains Mono',monospace";
// a label with a dark backing so it reads on top of the field it names
function tag(str,x,y,col,sz,a,al='center',font=MONO){if(a<=0)return;const s2=Math.round(sz*(sz<18?(W<700?1.1:1.3):1));c.font=`${s2}px ${font}`;const w=c.measureText(str).width,x0=al==='center'?x-w/2:al==='right'?x-w:x;
 c.globalAlpha=a*.72;c.fillStyle='#000';c.fillRect(x0-6,y-s2*.85,w+12,s2*1.25);c.globalAlpha=1;txt(str,x,y,col,al,sz,a,font)}
function fdTerm(p,[lx,ly],str,col,a,n){if(a<=0)return;line([[p[0],p[1]],[lx,ly-6]],'#8a908d',a,1);dot(p[0],p[1],2.2,INK,a);tag(str,lx,ly,col,n?13:15,a,n?'center':'left')}
function fdVol(P3,a,T){if(a<=0)return;const pul=.7;for(const y of[-1.1,1.1]){const pts=ring.map(([cs,sn])=>P3(.95*cs,y,.95*sn));line(pts,G,a*pul,1.6)}
 for(const s of[-1,1]){let best=null;for(const[cs,sn]of ring){const q=P3(.95*cs,0,.95*sn);if(!best||s*(q[0]-best[0])>0)best=[q[0],cs,sn]}line([P3(.95*best[1],-1.1,.95*best[2]),P3(.95*best[1],1.1,.95*best[2])],G,a*pul,1.2)}}
function fdDeriv(n,cx,cy,sc,P3,bp,rx,a){if(a<=0)return;const GR='#8a908d',al=n?'center':'left',e=i=>fdStep(3,i)*a;
 // energy density lives in the bore
 tag('u = B²/2μ₀',bp[0],bp[1]-(n?16:16),G,n?13:16,e(0));
 // the volume term sits on the outlined cylinder
 const vp=P3(.95,-1.1,0);fdTerm(vp,n?[cx,cy+sc*1.9]:[cx+sc*1.6,cy+sc*1.7],'V ≈ 2.5 m³',G,e(2),n);
 // the sum, at the right of the glow
 const ey=n?cy+sc*2.9:cy+10;eqn('E = ∫ u dV',rx,ey-(n?30:46),INK,n?16:20,e(3),al);txt('52.6 MJ',rx,ey,G,al,n?24:40,e(3),"'Michroma',sans-serif");
}


// ---- beat 4: live field solve. A thick solenoid (build fixed at 0.90 m) as 6 × 12 filament loops, exact Biot–Savart.
// Two grids are filled a chunk per frame: an 80 × 80 display grid for the |B| map, and an 80 × 80 grid over 4(a+t)
// for ∫B²/2μ₀ dV. L comes from the filament mutual inductances (Lyle's method), so ½LI² is an independent check.
const TURNS_N=2030,BUILD=.90,NR=6,NZ=12,GD=80,GI=80,MU=SIM.MU0;
const fl={a:.525,h:.548,key:'',job:null,img:null,cv:null,lines:[],E1:0,L1:0,Bc1:0,Bpk1:0,done:false};
function flRings(a,h){const R=[];for(let i=0;i<NR;i++)for(let j=0;j<NZ;j++)R.push([a+BUILD*(i+.5)/NR,-h/2+h*(j+.5)/NZ,1/(NR*NZ)]);return R}
function flM(r1,z1,r2,z2){const k2=4*r1*r2/((r1+r2)**2+(z1-z2)**2),[K,E]=SIM.ellipKE(Math.min(k2,1-1e-12)),q=Math.sqrt(k2);return MU*Math.sqrt(r1*r2)*((2/q-q)*K-2/q*E)}
function flL(R){const g=.2235*(BUILD/NR+fl.h/NZ);let L=0;for(const p of R)for(const q of R)L+=p===q?MU*p[0]*(Math.log(8*p[0]/g)-2):flM(p[0],p[1],q[0],q[1]);return L/(R.length**2)}
function flStart(){const R=flRings(fl.a,fl.h),ext=1.5*(fl.a+BUILD)+.2,Ri=4*(fl.a+BUILD);
 fl.job={R,ext,Ri,i:0,Bd:new Float32Array(GD*GD),E:0,line:0};fl.lines=[];fl.done=false;fl.L1=flL(R)*TURNS_N*TURNS_N;
 fl.Bc1=SIM.biot(R,0,0).B;fl.key=fl.a+'|'+fl.h}
function flWork(budget){const j=fl.job;if(!j||fl.done)return;let ev=0;const nR=j.R.length;
 while(ev<budget&&j.i<GD*GD){const ix=j.i%GD,iz=(j.i/GD)|0,r=(ix+.5)/GD*j.ext,z=(iz+.5)/GD*j.ext;j.Bd[j.i]=SIM.biot(j.R,r,z).B;j.i++;ev+=nR}
 while(ev<budget&&j.i>=GD*GD&&j.i<GD*GD+GI*GI){const q=j.i-GD*GD,ix=q%GI,iz=(q/GI)|0,d=j.Ri/GI,r=(ix+.5)*d,z=(iz+.5)*d,B=SIM.biot(j.R,r,z).B;j.E+=B*B/(2*MU)*2*Math.PI*r*d*d*2;j.i++;ev+=nR}
 if(j.i>=GD*GD+GI*GI&&ev<budget){const seeds=[.2,.5,.8].map(u=>fl.a*u).concat([fl.a+BUILD*1.25,fl.a+BUILD*1.7]);
  if(j.line<seeds.length){const box=[-.01,-j.ext,j.ext,j.ext],p1=SIM.stream(j.R,seeds[j.line],0,{h:j.ext/90,n:420,dir:1,box}),p2=SIM.stream(j.R,seeds[j.line],0,{h:j.ext/90,n:420,dir:-1,box});
   fl.lines.push(p2.reverse().concat(p1));j.line++}else{fl.E1=j.E*TURNS_N*TURNS_N;fl.done=true}}}
// |B| map on a FIXED tesla scale (0 to BMAX), so more current visibly floods the map. Repainted when the current moves.
const BMAX=12,bCol=v=>{const u=Math.pow(cl(v/BMAX),.6);return[61*u,255*u,154*u]},ID=4070;   // ID: design current, A
function flPaint(I){const j=fl.job;let mx=0;for(const v of j.Bd)mx=Math.max(mx,v);fl.Bpk1=mx;const NI=TURNS_N*I;
 if(!fl.cv){fl.cv=document.createElement('canvas');fl.cv.width=fl.cv.height=2*GD}
 const g=fl.cv.getContext('2d'),im=g.createImageData(2*GD,2*GD);
 for(let y=0;y<2*GD;y++)for(let x=0;x<2*GD;x++){const ix=x<GD?GD-1-x:x-GD,iz=y<GD?GD-1-y:y-GD,[r,gg,bb]=bCol(j.Bd[iz*GD+ix]*NI),o=4*(y*2*GD+x);
  im.data[o]=r;im.data[o+1]=gg;im.data[o+2]=bb;im.data[o+3]=255}
 g.putImageData(im,0,0);fl.img=true;fl.paintI=I}
const fdSetFig=(big,small)=>{const el=document.getElementById('fig');if(!el||el.textContent===big+small)return;el.innerHTML='';const q=document.createElement('b');q.textContent=big;el.append(q,small)};
function fdLive(T){const n=narrow(),{x:gx,w}=L(),S=n?Math.min(W-48,H*.3):Math.min(H*.6,W*.36),x0=n?(W-S)/2:gx,y0=H*(n?.17:.2),a=k(4,0,1);
 if(fl.key!==fl.a+'|'+fl.h){fl.img=null;flStart()}flWork(36000);
 if(!fl.Ld)fl.Ld=flL(flRings(.525,.548))*TURNS_N*TURNS_N;   // filament L at the design geometry, to scale the model's 6.35 H
 if(WORLD.coilI===3500||WORLD.coilI===2830)WORLD.coilI=ID;   // untouched defaults of older designs; start at 4.07 kA
 const j=fl.job,ext=j.ext,X=r=>x0+S/2+r/ext*S/2,Y=z=>y0+S/2-z/ext*S/2,I=WORLD.coilI,NI=TURNS_N*I;
 if(j.i>=GD*GD&&(!fl.img||fl.paintI!==I))flPaint(I);
 // the |B| map, mirrored about the axis and midplane; a scan line shows the solve filling in
 if(fl.img){c.globalAlpha=a;c.imageSmoothingEnabled=true;c.drawImage(fl.cv,x0,y0,S,S);c.globalAlpha=1}
 else{const f=j.i/(GD*GD);c.globalAlpha=a*.4;c.strokeStyle=AXc;c.strokeRect(x0+.5,y0+.5,S-1,S-1);c.globalAlpha=1;line([[x0,y0+S*(1-f)],[x0+S,y0+S*(1-f)]],G,a,1);txt('solving the field '+(f*100|0)+' %',x0+10,y0+S-10,GRc,'left',13,a)}
 for(const p of fl.lines)for(const sg of[1,-1])line(p.map(([r,z])=>[X(sg*r),Y(z)]),INK,a*.5,1);
 // winding cross-sections
 c.globalAlpha=a;c.strokeStyle=INK;c.lineWidth=1.2;for(const sg of[1,-1]){const xa=X(sg*fl.a),xb=X(sg*(fl.a+BUILD));c.strokeRect(Math.min(xa,xb),Y(fl.h/2),Math.abs(xb-xa),Y(-fl.h/2)-Y(fl.h/2))}c.globalAlpha=1;
 line([[X(0),y0+4],[X(0),y0+S-4]],AXc,a*.6,1);
 txt('axis',X(0)+4,y0+16,GRc,'left',13,a);
 const sb=1,sx=x0+10,sy=y0+S+(n?16:20);line([[sx,sy],[sx+sb/ext*S/2,sy]],INK,a,1.4);txt('1 m',sx+sb/ext*S/2+6,sy+4,GRc,'left',13,a);
 // colour legend in tesla, fixed
 {const lw=n?S*.5:S*.5,lx=x0+S-lw,ly=sy-5,NB=40;for(let i=0;i<NB;i++){const[r,gg,bb]=bCol(BMAX*(i+.5)/NB);c.globalAlpha=a;c.fillStyle=`rgb(${r|0},${gg|0},${bb|0})`;c.fillRect(lx+i*lw/NB,ly,lw/NB+.5,10);c.globalAlpha=1}
  [0,4,8,12].forEach(t=>txt(String(t),lx+lw*t/BMAX,ly+26,GRc,'center',12,a,MONOc));txt('|B|, T',lx-8,ly+9,GRc,'right',12,a,MONOc)}
 // knobs and readouts in the column to the right (below on narrow)
 const cx=n?gx:x0+S+(n?0:34),kw=n?(w-20)/3-8:Math.min(180,W*.6-cx-16),ky=n?sy+60:y0+S*.62;
 const kn=(id,i,o)=>GAP.knob(id,{x:n?cx+i*(kw+12):cx,y:n?ky:ky+i*54,w:kw,a,...o});
 kn('flA',0,{label:'inner radius',min:.2,max:1.5,get:()=>fl.a,set:v=>fl.a=Math.round(v*50)/50,fmt:v=>v.toFixed(2)+' m'});
 // warning band on the current track past the design current
 {const kx=n?cx+1*(kw+12):cx,kyy=n?ky:ky+1*54,xd=kx+kw*ID/6000,over=I>ID;c.globalAlpha=a*(over?.35:.18);c.fillStyle=Rd;c.fillRect(xd,kyy-7,kx+kw-xd,14);c.globalAlpha=1;
  line([[xd,kyy-10],[xd,kyy+10]],Rd,a*.8,1);if(!n)txt('past design',kx+kw,kyy+26,over?Rd:GRc,'right',12,a,MONOc)}
 kn('flI',1,{label:'current',min:0,max:6000,get:()=>WORLD.coilI,set:v=>WORLD.coilI=Math.round(v/10)*10,fmt:v=>(v/1000).toFixed(2)+' kA',col:I>ID?Rd:G});
 // ONE energy number: ½LI² with the model's 6.35 H scaled by the loop solve's L for your geometry; the grid sum is a check
 const Lm=6.35*fl.L1/fl.Ld,El=.5*Lm*I*I/1e6,Ef=fl.E1*I*I/1e6,Ec=.5*fl.L1*I*I/1e6,Bc=fl.Bc1*NI,ty=n?ky+46:y0+8,tx=n?gx:cx,MJ=v=>v<10?v.toFixed(1):v<100?v.toFixed(1):v.toFixed(0);
 txt('E = ½ L I²',tx,ty+12,GRc,'left',13,a,MONOc);txt(MJ(El)+' MJ',tx,ty+(n?34:46),I>ID?Rd:G,'left',n?18:28,a,"'Michroma',sans-serif");
 fdSetFig(MJ(El)+' MJ','at '+(I/1000).toFixed(2)+' kA, ×'+((I/ID)**2).toFixed(2)+' of design');
 if(AUD.on)AUD.tone('flHum',{f:60+30*I/4070,g:.03+.04*cl(El/220),type:'sine'})}
const AXc='#5b615e',GRc='#8a908d',MONOc="'JetBrains Mono',monospace";
function prVig(){const g=c.createRadialGradient(W*.4,H*.45,Math.min(W,H)*.3,W*.4,H*.45,Math.hypot(W,H)*.62);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=g;c.fillRect(0,0,W,H)}
scene(6,{t:'Energy stored in a field',d:T=>{sceneField(T);prVig()},beats:[
 {h:'current that never stops',p:'In Twenty years of money (act II) the magnet stack came to $12.6M. Here is what that magnet is, and why it holds energy at all. Below its critical temperature the winding has zero resistance. So once we set a current going around the turns, it just keeps circulating, with nothing to slow it down.',e:'R = 0  →  I stays',f:['R = 0','superconducting'],n:'White dots are charge moving around the turns. Caveats: the dot speed is a display choice.'},
 {h:'where the energy lives',p:'The current makes a magnetic field, and the energy sits in that field. Most is in the bore, where the field is strongest; the wire holds almost none.',e:'u = B² / 2μ₀',f:['21 MJ/m³','at 7.3 T'],n:'Green lines run up the bore and return outside, closing around the winding. Dot density sketches energy density. Caveats: the field lines are a sketch drawn without a field solve; 21 MJ/m³ is B²/2μ₀ at the 7.26 T peak.'},
 {h:'our 20 MW coil',p:'The optimiser picked a solenoid wound from REBCO tape, a ceramic superconductor. Push 4.07 kiloamps through about 6.35 henries and the field holds 52.6 megajoules, about the energy in a litre and a half of petrol!',e:'E = ½ · 6.35 H · (4.07 kA)² ≈ 52.6 MJ',f:['52.6 MJ','stored'],n:'52.6 MJ, 7.26 T and 4.07 kA are the 20 MW headline design: the ws_headline central re-optimisation with the voltage costs (insulation, converter premium, feedthroughs) inside the optimiser (live/headline_design.py; 8.26 MA-turns over 2,030 turns at 7.17 kV). Petrol at about 34 MJ per litre is back-of-envelope. Caveats: L = 2E/I² ≈ 6.35 H is back-computed from E and I; B is shown scaling linearly with I as the counter runs.'},
 {h:'adding up the field',p:'Where does ½LI² come from? B²/2μ₀ gives about 21 MJ in each cubic metre, and about 2.5 cubic metres of full field gives our 52.6 MJ.',e:'E = ∫ B²/2μ₀ dV',f:['2.5 m³','of 7.3 T field'],n:'Square the field, divide by 2μ₀, and add it up over the volume the field fills. The steps are textbook; 2.5 m³ is back-of-envelope (52.6 MJ divided by the peak energy density), so it is an equivalent volume, about the volume of a small car. The real field is weaker away from the winding and spreads over more space. Caveats: the winding runs from 0.525 m to 1.42 m radius and is 0.55 m tall (headline design), so the bore holds only about 0.47 m³ and the winding itself about 3.0 m³.'},
 {h:'solve the field yourself',i:true,p:'Now the field is solved live from the current loops. Drag the inner radius and the current. The colours are fixed in tesla, so more current floods the map. Double the current and the energy goes up fourfold, and so does the push.',e:'E = ½ L I² = ∫ B²/2μ₀ dV',f:['52.6 MJ','at 4.07 kA'],n:'Live: the winding (inner radius on a knob, height fixed at the design 0.55 m, build fixed at the design 0.90 m, 2,030 turns) is lumped into 6 × 12 coaxial filament loops; B is exact Biot–Savart with elliptic integrals (SIM.biot), field lines are RK4 traces (SIM.stream). The map colour is |B| on a fixed 0 to 12 T scale. The energy shown is ½LI² with the model\'s 6.35 H scaled by the filament inductance of your geometry over that of the design (Lyle\'s method), so it reads 52.6 MJ at the design and 4.07 kA. The grid line is a check: B²/2μ₀ · 2πr dr dz summed over a quadrant out to 4 × (a + build), against the filament ½LI²; it runs a few % high because the filament lumps are singular at their own cells. The red band on the current knob is past the 4.07 kA design current. The current knob is shared with later scenes (WORLD.coilI). At the design the solve gives L about 6.3 H, B at the centre about 5.4 T and a magnetic pressure B²/2μ₀ of about 12 MPa there; the grid-sum check runs about +5 % on the coarse grid. Caveats: the real coil cannot run at any current, since its tape and steel are sized for 7.3 T.'}]});
})();
