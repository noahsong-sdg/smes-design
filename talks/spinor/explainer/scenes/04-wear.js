// Scene 4: wear. Why the supercapacitor ages and the superconductor does not, at the atomic scale.
(()=>{
const TAU=6.2832,GR='#8a908d',AX='#5b615e';
// ---- layout ----
function box(){const n=narrow(),x0=n?20:Math.max(24,W*.07),w=n?W-40:Math.min(W*.5,640),y0=H*(n?.2:.2),h=n?Math.min(H*.26,220):Math.min(H*.44,352);return{n,x0,w,y0,h}}

// ---- precomputed data ----
// side-reaction events: rate doubles per +10 C; temperature ramps 25 -> 45 C between 4 s and 7 s of beat 2
const temp=t=>25+20*cl((t-4)/3);
const NEV=40,EV=[];{let acc=0,t=0,i=0;while(i<NEV&&t<60){t+=.02;acc+=.02*.9*2**((temp(t)-25)/10);if(acc>=1){acc-=1;EV.push({t,top:i%2,u:.04+.9*(1-Math.sqrt(hs(i+400))*.98),r:2.6+hs(i+420)*2.2,s:hs(i+440)});i++}}}

// ---- small drawing helpers ----
function solvated(x,y,col,a,rot,scale=1){dot(x,y,4.2*scale,col,a);for(let q=0;q<6;q++){const an=rot+q*TAU/6;dot(x+Math.cos(an)*9*scale,y+Math.sin(an)*9*scale,1.7*scale,MU,a*.55)}}
function callout(x,y,tx,ty,str,a,al='left'){if(a<=0)return;line([[x,y],[tx,ty]],GR,a,1);dot(x,y,1.8,INK,a);txt(str,tx+(al==='left'?4:-4),ty+4,INK,al,13,a)}
function thermo(x,y,hgt,tC,a){if(a<=0)return;const f=cl((tC-15)/40);line([[x-4,y],[x-4,y-hgt],[x+4,y-hgt],[x+4,y]],D,a,1);dot(x,y+6,7,Rd,a);c.globalAlpha=a;c.fillStyle=Rd;c.fillRect(x-2,y-hgt*f,4,hgt*f+2);c.globalAlpha=1;txt(Math.round(tC)+' °C',x-12,y-hgt*f+4,INK,'right',13,a)}

// ---- beat 1: zoom from a cell into a pore ----
function drawCell(cx,cy,sc,a,T){if(a<=0)return;const rot=T*.35,R=.9,Hc=2.2,ring=(yy)=>{const p=[];for(let i=0;i<=40;i++){const an=i/40*TAU,q=pr(R*Math.cos(an),yy,R*Math.sin(an),cx,cy,sc,rot,.35);p.push([q[0],q[1]])}return p};
 line(ring(Hc/2),MU,a,1.2);line(ring(-Hc/2),MU,a*.7,1.2);for(let i=0;i<10;i++){const an=i/10*TAU+.1,p1=pr(R*Math.cos(an),Hc/2,R*Math.sin(an),cx,cy,sc,rot,.35),p2=pr(R*Math.cos(an),-Hc/2,R*Math.sin(an),cx,cy,sc,rot,.35);line([[p1[0],p1[1]],[p2[0],p2[1]]],D,a*.6,1)}
 // jelly roll spiral on the top face
 const sp=[];for(let i=0;i<=160;i++){const u=i/160,an=u*TAU*5,r=.12+.72*u,q=pr(r*Math.cos(an),Hc/2,r*Math.sin(an),cx,cy,sc,rot,.35);sp.push([q[0],q[1]])}line(sp,GR,a*.55,1);
 txt('one supercapacitor cell',cx,cy+sc*1.55+8,GR,'center',13,a)}
// ---- beats 1-2: cutaway slit pore in carbon, drawn to scale in nanometres ----
// geometry in nm: wall 1 nm (three graphene sheets), gap 3 nm, depth 2.4 nm; double layer ~1 nm on each wall
const PW=1,PG=3,PD=2.4,PSITE=[];for(let r=0;r<2;r++)for(let i=0;i<7;i++)PSITE.push({x:.6+i*1.05+(r%2)*.5,z:.45+r*1.1,ph:hs(i*5+r+900)*.35,bx:hs(i*7+r+930),by:hs(i*3+r+960),bz:hs(i+r*9+990),sp:hs(i+r*11+1020)*TAU});
const PAN=Array.from({length:9},(_,i)=>({bx:hs(i+1101),by:hs(i+1131),bz:hs(i+1161),sp:hs(i+1191)*TAU}));
function poreGeo(L,T){const{x0,w,y0,h,n}=L,s=h/5.95,ox=.44,oy=.3,Lx=w*(n?.6:.6)/s-PD*ox,by=y0+h-4,X0=x0+(n?6:14);
 return{s,Lx,P:(x,y,z)=>[X0+x*s+z*s*ox,by-y*s-z*s*oy],Rx:(w-(n?6:14))/s-PD*ox}}
function quad(P,a,col,al,stroke,sa){c.globalAlpha=al;c.fillStyle=col;c.beginPath();a.forEach((p,i)=>{const q=P(...p);i?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1])});c.closePath();c.fill();c.globalAlpha=1;if(stroke){const pts=a.map(p=>P(...p));pts.push(pts[0]);line(pts,stroke,sa,1)}}
function slab(G,y0n,pa,topLit,T){const{P,Lx,s}=G,y1=y0n+PW;
 quad(P,[[0,y1,0],[Lx,y1,0],[Lx,y1,PD],[0,y1,PD]],'#151918',pa);                       // upper face
 quad(P,[[Lx,y0n,0],[Lx,y1,0],[Lx,y1,PD],[Lx,y0n,PD]],'#0e1110',pa);                    // pore-mouth end face
 quad(P,[[0,y0n,0],[Lx,y0n,0],[Lx,y1,0],[0,y1,0]],'#0b0d0c',pa);                        // cut face
 // graphene sheets seen edge-on on the cut face, atoms every 0.25 nm
 for(let l=0;l<3;l++){const yy=y0n+.17+l*.33,pts=[P(0,yy,0),P(Lx,yy,0)];line(pts,'#3a403e',pa,1);for(let xx=.12;xx<Lx;xx+=.25){const q=P(xx,yy,0);dot(q[0],q[1],Math.max(1.2,s*.035),'#7b8582',pa*(.55+.25*l))}}
 // graphene on the upper face, fading with depth
 for(let zz=.2;zz<PD;zz+=.42){const fa=1-zz/PD*.6,a1=P(0,y1,zz),a2=P(Lx,y1,zz);line([a1,a2],'#2c3230',pa*fa,1);for(let xx=.12+(Math.round(zz/.42)%2)*.12;xx<Lx;xx+=.25){const q=P(xx,y1,zz);dot(q[0],q[1],Math.max(1,s*.028),'#6a7471',pa*fa*.8)}}
 // rim light on the edges that face the viewer
 line([P(0,y1,0),P(Lx,y1,0),P(Lx,y1,PD)],INK,pa*(topLit?.55:.3),1.1);line([P(Lx,y0n,0),P(Lx,y1,0)],INK,pa*.25,1)}
function ion(q,r,col,a,rot){dot(q[0],q[1],r,'#0b0d0c',a*.9);c.globalAlpha=a*.5;c.strokeStyle=MU;c.lineWidth=1;c.beginPath();c.arc(q[0],q[1],r,0,TAU);c.stroke();c.globalAlpha=1;
 for(let k6=0;k6<6;k6++){const an=rot+k6*TAU/6;dot(q[0]+Math.cos(an)*r*.72,q[1]+Math.sin(an)*r*.72,r*.16,MU,a*.6)}dot(q[0],q[1],r*.38,col,a)}
function scenePore(T,L,pa){if(pa<=0)return{frac:0};const{x0,w,y0,h,n}=L,G=poreGeo(L,T),{P,s,Lx,Rx}=G,yb=PW,yt=PW+PG;
 const chg=.5-.5*Math.cos(T*.9);
 const tb1=b===1?tb:b>1?99:-1,deps=EV.filter(e=>tb1>=e.t),frac=deps.length/NEV;

 slab(G,0,pa,1,T);                                          // lower wall: its upper face is the pore surface A
 // A: the wetted pore wall, lit in turn with d while held
 const cyc=(T*.16)%1,lA=b===0?cl(Math.sin(cyc*TAU)*2):0,lD=b===0?cl(-Math.sin(cyc*TAU)*2):0,la0=pa*(b===0?k(0,3.6,4.6):0);
 if(la0>0){quad(P,[[.1,yb,.05],[Lx-.1,yb,.05],[Lx-.1,yb,PD-.05],[.1,yb,PD-.05]],INK,la0*.05*(1+lA),INK,la0*(.25+.5*lA))}
 // negative charge on the surface breathes with the charge cycle
 for(let i=0;i<10;i++){const q=P(.4+i*(Lx-.6)/9,yb,.2+((i*.37)%1)*(PD-.4));txt('−',q[0]-3,q[1]+4,GR,'left',13,pa*chg*.7)}
 // deposits from side reactions sit on the pore wall
 deps.forEach((e,i)=>{const xx=e.u*Lx,zz=.2+e.s*(PD-.4),ag=cl((tb1-e.t)/.6),rr=(.1+e.r*.025)*s,q=P(xx,yb,zz);dot(q[0],q[1]-rr*.35,rr,'#6f6a63',pa*ag);dot(q[0]+rr*.3,q[1]-rr*.6,rr*.6,'#8a847b',pa*ag*.8)});
 // ions, depth sorted: solvated radius ~0.45 nm, so the first layer sits ~0.5 nm off the wall
 const items=[],ri=.45*s;
 PSITE.forEach((o,i)=>{if(o.x>Lx-.3)return;const blk=deps.some(e=>Math.abs(e.u*Lx-o.x)<.7&&Math.abs(.2+e.s*(PD-.4)-o.z)<.6),m=blk?0:cl(chg*1.35-o.ph),wob=(1-m)*.12+.03;
  const rx=Lx+.6+o.bx*Math.max(.5,Rx-Lx-1.1),ry=yb+.6+o.by*(PG-1.2),rz=o.bz*PD;
  items.push([mix(rz,o.z,m),O,mix(rx,o.x,m)+Math.sin(T*1.3+o.sp)*wob,mix(ry,yb+.52,m)+Math.cos(T*1.1+o.sp)*wob,o.sp])});
 PAN.forEach(o=>items.push([o.bz*PD,GR,mix(Lx*.55,Rx-.5,o.bx)+Math.sin(T*.6+o.sp)*.15,yb+1.6+o.by*(PG-2.1)+Math.cos(T*.5+o.sp)*.12,o.sp]));
 let anQ=null;items.sort((A,Bb)=>Bb[0]-A[0]).forEach(it=>{const fa=1-it[0]/PD*.45,q=P(it[2],it[3],it[0]);ion(q,ri*(1-it[0]/PD*.12),it[1],pa*fa,T*.4+it[4]);if(it[1]===GR&&(!anQ||q[1]<anQ[1]))anQ=q});
 // side-reaction events: a solvent molecule drifts to the wall, flashes, breaks up
 EV.forEach(e=>{const d=tb1-e.t;if(d<-1.4||d>.5)return;const zz=.2+e.s*(PD-.4),tq=P(e.u*Lx,yb+.15,zz);
  if(d<0){const u=1+d/1.4,st=P(Rx-.4,yb+PG*.5,zz),mx=mix(st[0],tq[0],u),my=mix(st[1],tq[1],u);for(let q=0;q<3;q++)dot(mx+Math.cos(q*2.1+T*3)*s*.12,my+Math.sin(q*2.1+T*3)*s*.12,s*.06,INK,pa*.9)}
  else{glow(tq[0],tq[1],s*.5,'rgba(241,243,242,.5)',pa*(1-d/.5));for(let q=0;q<5;q++){const an=q*1.26+e.s*6;dot(tq[0]+Math.cos(an)*d*s,tq[1]+Math.sin(an)*d*s,1.4,INK,pa*(1-d/.5))}}});
 // upper wall last, so it hides what lies behind it: real occlusion
 slab(G,PW+PG,pa,0,T);
 // labels
 if(b===0&&la0>0){
  // A: leader from the lit pore wall down to its symbol under the slab
  const sa=P(Lx*.7,yb,.08),sl=P(Lx*.7,0,0);line([[sa[0],sa[1]],[sl[0]+8,sl[1]+(n?22:30)]],lA>.3?INK:GR,la0*.8,1);dot(sa[0],sa[1],2,INK,la0);
  txt('A',sl[0]+12,sl[1]+(n?34:44),lA>.3?INK:MU,'left',n?20:28,la0,"'Newsreader',Georgia,serif");
  txt('wetted pore wall',sl[0]+(n?28:36),sl[1]+(n?33:42),GR,'left',13,la0);
  // d: the double layer, one solvent shell thick, dimensioned on the cut face in front of the ions
  const dx=Lx*.06,p1=P(dx,yb,0),p2=P(dx,yb+1,0),dc=lD>.3?INK:GR;line([[p1[0]-4,p1[1]],[p1[0]+4,p1[1]]],dc,la0,1.2);line([[p1[0],p1[1]],[p2[0],p2[1]]],dc,la0,1.2);line([[p2[0]-4,p2[1]],[p2[0]+4,p2[1]]],dc,la0,1.2);
  c.globalAlpha=la0*.07*(1+2*lD);c.fillStyle=O;const f1=P(0,yb,0),f2=P(Lx,yb+1,0);c.fillRect(f1[0],f2[1],f2[0]-f1[0],f1[1]-f2[1]);c.globalAlpha=1;
  txt('d ≈ 1 nm',p2[0]-2,p2[1]-10,lD>.3?INK:MU,'left',n?14:16,la0,"'Newsreader',Georgia,serif");
  if(anQ)callout(anQ[0],anQ[1]-ri*.6,x0+w-4,y0-(n?14:20),'ion in its solvent shell',la0*(n?0:1),'right');
  // the equation sits on the pore it describes, its terms lit with their parts
  const ey=y0+h+(n?30:40),ex=x0+(n?6:14),fs=n?20:26,fnt="'Newsreader',Georgia,serif",ea=pa*k(0,4.2,5.2);
  c.font=`italic ${fs}px ${fnt}`;let xx=ex;[['C = ε',MU],['A',lA>.3?INK:GR],[' / ',MU],['d',lD>.3?INK:GR]].forEach(([t,col])=>{c.globalAlpha=ea;c.fillStyle=col;c.textAlign='left';c.fillText(t,xx,ey);xx+=c.measureText(t).width});c.globalAlpha=1}
 return{frac,Lx}}

// ---- beat 2 extras: fade curve + thermometer ----
function drawFade(L,frac,a,tC){if(a<=0)return;const{x0,w,y0,h,n}=L,gx=x0+30,gy=y0+h+70,gw=n?w-90:Math.min(w*.55,340),gh=n?54:70;
 line([[gx,gy],[gx,gy+gh],[gx+gw,gy+gh]],AX,a,1);txt('capacitance fade',gx,gy-12,INK,'left',13,a);txt('cycles',gx+gw,gy+gh+18,GR,'right',13,a);txt('100%',gx-6,gy+gh*.06+4,AX,'right',13,a);
 const C=u=>gy+gh*(.06+.6*u),pts=[];for(let i=0;i<=40;i++){const u=i/40*frac;pts.push([gx+i/40*frac*gw,C(u)])}if(frac>0){line(pts,O,a,1.8);dot(pts[pts.length-1][0],pts[pts.length-1][1],3,O,a)}
 if(!n)thermo(x0+w+26,y0+h-8,h*.7,tC,a)}

// ---- beats 5-6: a block of metal lattice with depth; scattering vs Cooper pairs ----
const LX=8,LY=4,LZ=3,LT=[];for(let i=0;i<LX;i++)for(let j=0;j<LY;j++)for(let z=0;z<LZ;z++)LT.push({x:i-(LX-1)/2,y:j-(LY-1)/2,z:z-(LZ-1)/2,p:hs(i*13+j*7+z*3+1300)*TAU,i,j,k:z});
const LBOND=[];LT.forEach((o,a)=>LT.forEach((q,bq)=>{if(bq>a&&Math.abs(o.x-q.x)+Math.abs(o.y-q.y)+Math.abs(o.z-q.z)===1)LBOND.push([a,bq])}));
const LEL=Array.from({length:6},(_,e)=>({y:(hs(e+500)-.5)*2.6,z:(hs(e+520)-.5)*2.6,ph:hs(e+540),v:.06+hs(e+560)*.025}));
function elPos(e,i,T,cold){const u=((T*e.v+e.ph)%1+1)%1,X=-4.4+u*8.8,seg=Math.floor(u*7),f=u*7-seg,cy=Math.floor(T*e.v+e.ph),kink=s=>hs(i*37+s+cy*11)-.5;
 return{X,f,y:mix(e.y+mix(kink(seg),kink(seg+1),f)*1.1,e.y,cold),z:mix(e.z+mix(kink(seg+20),kink(seg+21),f)*1.1,e.z,cold)}}
function sphere(x,y,r,a,warm){const g=c.createRadialGradient(x-r*.35,y-r*.4,r*.1,x,y,r);g.addColorStop(0,warm>0?`rgb(${170+60*warm|0},${170-40*warm|0},${165-50*warm|0})`:'#b9c0bd');g.addColorStop(.6,'#4d5452');g.addColorStop(1,'#151918');
 c.globalAlpha=a;c.fillStyle=g;c.beginPath();c.arc(x,y,r,0,TAU);c.fill();c.strokeStyle=INK;c.globalAlpha=a*.35;c.lineWidth=1;c.beginPath();c.arc(x,y,r,-2.6,-1.1);c.stroke();c.globalAlpha=1}
function drawLattice(T,L,a,cold){if(a<=0)return;const{x0,w,y0,h,n}=L,cx=x0+w/2,cy=y0+h*.5,sc=w/(n?9:9.5),rot=-.42,tl=.36,jig=mix(.13,.02,cold),heat=1-cold;
 const PQ=LT.map(o=>pr(o.x+Math.sin(T*9+o.p)*jig,o.y+Math.cos(T*8.3+o.p*1.3)*jig,o.z+Math.sin(T*7.1+o.p*.7)*jig,cx,cy,sc,rot,tl));
 const dz=q=>cl(1-(q[2]+2)/4.5,.25,1);
 // bonds first (far layer faint), then atoms and electrons depth sorted
 LBOND.forEach(([i,j])=>{const p=PQ[i],q=PQ[j],f=(dz(p)+dz(q))/2;line([[p[0],p[1]],[q[0],q[1]]],'#5b615e',a*f*.55,1)});
 const items=PQ.map((q,i)=>[q[2],0,q,i]);
 LEL.forEach((e,i)=>{const P0=elPos(e,i,T,cold),q=pr(P0.X,P0.y,P0.z,cx,cy,sc,rot,tl);items.push([q[2],1,q,i,P0.f,cl((4.4-Math.abs(P0.X))/.8)]);if(cold>0){const q2=pr(P0.X-.85,P0.y+.3,P0.z,cx,cy,sc,rot,tl);items.push([q2[2],2,q2,i,q,cl((4.4-Math.abs(P0.X))/.8)])}});
 items.sort((A,Bb)=>Bb[0]-A[0]);let e0=null;const rA=(n?.12:.14)*sc;
 const a0=a;items.forEach(it=>{const q=it[2],f=dz(q);
  if(it[1]===0)sphere(q[0],q[1],rA*(.75+.35*f),a*(.35+.65*f),heat*.25*(.5+.5*Math.sin(T*5+it[3])));
  else if(it[1]===1){const i=it[3],e=LEL[i],a=a0*it[5];if(i===2&&it[5]>.9)e0=q;
   // a short trail shows the path: zigzag when hot, straight when cold
   const tr=[];for(let j=0;j<9;j++){const pp=elPos(e,i,T-j*.05,cold);if(j&&pp.X>-4.4+.01&&tr.length&&pp.X>elPos(e,i,T-(j-1)*.05,cold).X)break;const qq=pr(pp.X,pp.y,pp.z,cx,cy,sc,rot,tl);tr.push([qq[0],qq[1]])}
   const col=cold>.5?O:INK;if(tr.length>1)line(tr,col,a*.6,1.5);glow(q[0],q[1],n?8:12,cold>.5?'rgba(255,138,61,.35)':'rgba(241,243,242,.3)',a);dot(q[0],q[1],n?3:4,col,a);
   if(heat>0&&it[4]<.12){const r=(n?8:12)*(1-it[4]/.12);glow(q[0],q[1],r*1.6,'rgba(255,77,94,.55)',a*heat);dot(q[0],q[1],r*.35,Rd,a*heat*.7)}}
  else{const p=it[4],a=a0*it[5],pts=[];for(let s=0;s<=12;s++){const u=s/12;pts.push([mix(q[0],p[0],u),mix(q[1],p[1],u)+Math.sin(u*Math.PI*3+T*6)*2.2])}line(pts,O,a*cold*.7,1.2);dot(q[0],q[1],n?3:4,O,a*cold)}});
 if(cold>.5&&e0)glow(e0[0],e0[1],sc*.9,'rgba(255,138,61,.25)',a*(cold-.5)*2);
 // current arrow, thermometer, one leader label
 const ay=y0+h+(n?18:26);arrow(x0,ay,x0+w*.4,ay,cold>.5?O:GR,a,1.2);txt('current',x0+w*.42,ay+4,GR,'left',13,a);
 thermo(x0+w+(n?-14:26),y0+h-8,h*.7,mix(25+Math.min(20,(b===4?tb:20)*1.5),-196,cold),a*(n?0:1));
 if(e0){if(cold<.5)callout(e0[0],e0[1],x0+w*.9,y0-18,'electron',a*(1-cold*2),'right');else callout(e0[0],e0[1],x0+w*.9,y0-18,'Cooper pair',a*(cold*2-1),'right')}}

// ---- beat 3: one side reaction at atomic scale. cause (ion and solvent arrive) -> electron hops -> molecule splits -> fragment sticks ----
const AT_P=3.2;
function drawAtom(T,L,a){if(a<=0)return;const{x0,w,y0,h,n}=L,sy=y0+h*(n?.95:.9),dx=n?14:18,N=Math.floor(w/dx);
 // graphene edge: two rows of hexagon vertices, rim lit
 for(let i=0;i<N;i++){const x=x0+i*dx,y1=sy+(i%2?4:0),y2=sy+dx*.9+(i%2?0:4);dot(x,y1,2.2,'#7b8582',a);dot(x,y2,2.2,'#5b615e',a);line([[x,y1],[x,y2]],'#3a3f3d',a,1);if(i)line([[x-dx,sy+((i-1)%2?4:0)],[x,y1]],'#3a3f3d',a,1)}
 const S=n?1:1.7,cyc=Math.max(0,tb-.6)/AT_P,ph=cyc%1,ncyc=Math.min(14,Math.floor(cyc)),sx=x0+w*.45;
 // deposit lumps already laid down by earlier cycles stack up near the active site
 for(let i=0;i<ncyc;i++){const xx=sx+(hs(i+700)-.5)*w*.5,rr=(3+hs(i+720)*2.5)*S;dot(xx,sy-rr*.7,rr,'#6f6a63',a*.95);dot(xx+rr*.3,sy-rr*.9,rr*.6,'#55514c',a)}
 // a solvated cation hovering in the double layer (it brings the field that drives the reaction)
 const cx=x0+w*.2+Math.sin(T*.7)*4,cy=sy-h*.32+Math.cos(T*.9)*3;solvated(cx,cy,O,a,T*.5,n?1.1:2);
 // free solvent drifting above, gentle
 for(let i=0;i<10;i++)dot(x0+hs(i+760)*w+Math.sin(T*.5+i)*5,y0+hs(i+780)*h*.45+Math.cos(T*.6+i)*4,1.6,MU,a*.35);
 // the reacting solvent molecule: three atoms
 const u1=cl(ph/.4),mx=mix(x0+w*.75,sx,wmEase(u1)),my=mix(y0+h*.15,sy-14,wmEase(u1));
 const split=cl((ph-.6)/.25),stick=cl((ph-.75)/.25);
 if(ph<.6){for(let q=0;q<3;q++)dot(mx+(q-1)*7*S,my+(q===1?-4*S:0),(q===1?3.4:2.6)*S,INK,a);line([[mx-7*S,my],[mx,my-4*S],[mx+7*S,my]],INK,a*.6,1)}
 else{// fragment A leaves as gas, fragment B falls onto the surface
  const fa=1-cl((ph-.85)/.15);dot(sx+split*30*S,sy-14-split*50*S,2.6*S,INK,a*fa);dot(sx+split*38*S,sy-18-split*58*S,2.6*S,INK,a*fa);
  dot(sx-split*4,mix(sy-14,sy-4*S,stick),3.4*S,stick>.9?'#6f6a63':INK,a)}
 // electron hop from the carbon into the molecule
 const e=cl((ph-.4)/.2);if(e>0&&e<1){const ey=mix(sy,sy-14,e);dot(sx,ey,2.4*S,B,a);glow(sx,ey,16*S,'rgba(120,180,255,.35)',a*Math.sin(e*Math.PI))}
 const la=a*k(2,1.6,2.6);callout(x0+w*.92,sy+2,x0+w*.92,sy+(n?32:40),'carbon surface',la,'right');
 callout(sx,sy-8,sx-(n?60:90),y0+h*.15,'one electron, one broken solvent molecule',la*(n?0:1),'left');
 txt('deposit layers '+ncyc,x0,n?y0+16:y0-10,GR,'left',13,la,"'JetBrains Mono',monospace")}
const wmEase=x=>x*x*(3-2*x);
// ---- beat 4: what the deposit costs in capacitance ----
function drawCap(T,L,a){if(a<=0)return;const{x0,w,y0,h,n}=L,np=n?6:9,pw=(n?w:w*.6)/np,ph=h*.75,cf=wmEase(k(3,.6,3.6));
 // a row of slit pores in carbon; pores seal one by one as the deposit grows. 20 % sealed = end of life
 for(let i=0;i<np;i++){const x=x0+i*pw,sealed=i<cf*np*.2?cl(cf*np*.2-i):0;
  line([[x,y0],[x,y0+ph]],'#5b615e',a,1);line([[x+pw*.7,y0],[x+pw*.7,y0+ph]],'#5b615e',a,1);
  // ions breathing in and out of open pores
  const fill=sealed>=1?0:(.5+.5*Math.sin(T*1.2+i*.4))*(1-sealed);for(let q=0;q<6;q++)dot(x+pw*.35,y0+ph*(.12+q*.15),n?2.6:3.6,O,a*(sealed>=1?0:.25+.75*fill));
  if(sealed>0){dot(x+pw*.35,y0+4,pw*.38*sealed,'#6f6a63',a);dot(x+pw*.2,y0+8,pw*.25*sealed,'#55514c',a)}}
 // C/C0 gauge counts down 100 -> 80 %
 const gx=n?x0:x0+w*.68,gy=n?y0+ph+40:y0+20,cc=100-20*cf;
 txt('C / C₀',gx,gy,GR,'left',13,a);txt(cc.toFixed(0)+' %',gx,gy+34,O,'left',n?20:28,a,"'Michroma',sans-serif");
 txt('C = ε A / d',gx,gy+70,MU,'left',16,a*k(3,1,2),"'JetBrains Mono',monospace");
 // the A term points at the pore wall it counts, the d term at the gap
 const la=a*k(3,1.6,2.6);callout(x0+pw*.7,y0+ph*.55,x0+pw*.7+30,y0+ph+26,'A: wetted pore wall',la*(n?0:1));
 line([[x0+pw*1.0,y0+ph*.3],[x0+pw*1.7,y0+ph*.3]],INK,la,1);txt('d',x0+pw*1.35,y0+ph*.3-6,INK,'center',13,la,"'JetBrains Mono',monospace")}

// ---- beat 7: Arrhenius worked example, life against temperature ----
function drawLife(T,L,a){if(a<=0)return;const{x0,w,y0,h,n}=L,gx=x0+(n?40:60),gw=w-(n?60:120),gy=y0+(n?24:0),gh=n?140:h+40;
 const X=t=>gx+(t-15)/40*gw,Y=v=>gy+gh*(1-v/2.2),life=t=>2**(-(t-25)/10);
 txt('cell life relative to 25 °C',gx,gy-14,INK,'left',13,a);
 line([[gx,gy],[gx,gy+gh],[gx+gw,gy+gh]],AX,a,1);
 [15,25,35,45,55].forEach(t=>{line([[X(t),gy+gh],[X(t),gy+gh+4]],AX,a,1);txt(t,X(t),gy+gh+18,AX,'center',13,a)});
 txt('cell temperature, °C',gx+gw,gy+gh+36,AX,'right',13,a);
 [[0.5,'½'],[1,'1'],[2,'2']].forEach(([v,s])=>txt(s,gx-8,Y(v)+4,AX,'right',13,a));
 const lk=PRED.locked('life45')||b>6,tmx=lk?55:36,p=k(6,.4,2.6),pts=[];for(let i=0;i<=80;i++){const t=15+(tmx-15)*i/80*p;pts.push([X(t),Y(life(t))])}line(pts,O,a,1.8);
 // a sweeping operating point breathes between 25 and 45 C once the curve is drawn
 const tc=p<1?15+(tmx-15)*p:tmx;dot(X(tc),Y(life(tc)),3.5,O,a);
 line([[X(tc),Y(life(tc))],[X(tc),gy+gh]],AX,a*.6,1);
 // step markers: each +10 C halves life
 const sa=a*k(6,2.4,3.4);(lk?[25,35,45]:[25,35]).forEach(t=>{dot(X(t),Y(life(t)),2.5,INK,sa)});
 if(lk&&b===6){const qa=a*k(6,2.4,3.4);txt('¼ life at 45 °C',X(45)+8,Y(.25)-10,O,'left',13,qa,"'JetBrains Mono',monospace")}
 // derivation lines, left aligned above the plot on wide screens
 const da=k(6,3.2,4.4);if(da>0){// the derivation sits on the 25 to 35 °C step it describes
  line([[X(25),Y(1)],[X(35),Y(1)]],INK,a*da*.7,1);line([[X(35),Y(1)],[X(35),Y(.5)]],INK,a*da*.7,1);txt('×½',X(35)+8,Y(.75)+5,INK,'left',13,a*da,"'JetBrains Mono',monospace");
  txt('+10 °C',(X(25)+X(35))/2,Y(1)-8,GR,'center',13,a*da);
  if(!n){const ex=X(35)+40,ey=Y(1.45);line([[ex-4,ey+8],[X(35)+4,Y(1)-4]],GR,a*da,1);
   txt('Eₐ ≈ 0.55 eV',ex,ey+14,O,'left',18,a*k(6,4.2,5.2),"'Michroma',sans-serif")}}}

function draw(T){const L=box();
 if(b===7){wrLadder(T,L);return}
 if(b===6){drawLife(T,L,k(6,0,1));const n=narrow(),o=n?{x:L.x0,y:H*.66,w:W-2*L.x0}:PRED.slot();
  // locked: answer the question here, on the same slider, and mark ¼ on the curve at 45 °C
  if(PRED.locked('life45'))PRED.reveal('life45',o.x,o.y,{spec:lifeSpec(),w:o.w,a:k(6,4.4,5.4)});else PRED.ask('life45',{...lifeSpec(),...o,a:k(6,4.4,5.4)});return}
 if(b===2){drawAtom(T,L,k(2,0,.8));return}
 if(b===3){drawCap(T,L,k(3,0,.8));return}
 if(b===0){const z=k(0,1.2,3.4);// cell, then zoom box grows into the pore view
  const ca=1-z;const cx=L.x0+L.w*.35,cy=L.y0+L.h*.5,sc=L.h*.42;drawCell(cx,cy,sc,ca,T);
  if(z>0&&z<1){const bx=mix(cx+sc*.3,L.x0,z),by=mix(cy-sc*.62,L.y0,z),bw=mix(8,L.w,z),bh=mix(6,L.h,z);line([[bx,by],[bx+bw,by],[bx+bw,by+bh],[bx,by+bh],[bx,by]],INK,.8*Math.sin(z*Math.PI)+.2,1)}
  if(z<.3){const bx=cx+sc*.3,by=cy-sc*.62;line([[bx,by],[bx+8,by],[bx+8,by+6],[bx,by+6],[bx,by]],INK,k(0,0,1)*(1-z/.3),1)}
  
  scenePore(T,L,k(0,2.6,3.8));return}
 if(b===1){const r=scenePore(T,L,1);drawFade(L,r.frac,k(1,.2,1.2),temp(tb));return}
 // beats 2-3: crossfade from pore to lattice
 const ap=b===4?1-k(4,0,1):0;if(ap>0){const r=scenePore(T,L,ap);drawFade(L,r.frac,ap,45)}
 drawLattice(T,L,b===4?k(4,.6,1.8):1,k(5,0,2.2))}


// ---- beat 7: a live de Levie ladder (SIM.ladder) driven by the fast residual of the modelled S1 trace at 1 Hz.
// Node voltages colour the pore by depth; C_eff(f) comes from the same ladder's impedance; I²R heat sets the clock.
const lifeSpec=()=>({q:'At 45 °C, the cell lasts what % of its 25 °C life?',unit:'%',min:3,max:100,log:true,truth:100*2**(-(45-25)/10),fmt:v=>v.toFixed(0)});
const WTR=SIM.trace('S1'),WN=24,WRES=(()=>{if(!WTR)return new Float64Array(1000);const x=WTR.hi,dt=1/WTR.hi_hz,a=1-Math.exp(-2*Math.PI*dt),y=Float64Array.from(x);
 for(let p=0;p<2;p++){let s=y[0];for(let i=0;i<y.length;i++){s+=a*(y[i]-s);y[i]=s}s=y[y.length-1];for(let i=y.length-1;i>=0;i--){s+=a*(y[i]-s);y[i]=s}}
 const r=x.map((v,i)=>v-y[i]),m=Math.max(...r.map(Math.abs));return Float64Array.from(r,v=>v/m)})();
const wl={st:SIM.ladderInit({n:WN,R:1,C:1,esr:.05}),t:0,last:-1,P:0,Tc:25,amb:25,dirty:false,sent:25,clock:0,vmax:.05,hist:[]};
// effective capacitance of the n-segment ladder at frequency f, from its input impedance (normalised R = C = 1)
function wlCeff(f){const w=2*Math.PI*f,r=1/WN,cc=1/WN;let zr=0,zi=-1/(w*cc);
 for(let i=WN-2;i>=0;i--){const ar=r+zr,ai=zi,d=ar*ar+ai*ai,yr=ar/d,yi=-ai/d+w*cc,d2=yr*yr+yi*yi;zr=yr/d2;zi=-yi/d2}return-1/(w*zi)}
const WCE=[];for(let i=0;i<=60;i++){const f=Math.pow(10,-2+4*i/60);WCE.push([f,wlCeff(f)])}
function wrLadder(T,L){const{x0,w,y0,h,n}=L,a=k(7,0,1),dt=wl.last<0?0:Math.min(.05,T-wl.last);wl.last=T;
 // step the ladder at the trace's 50 Hz rate; dissipation = I²·ESR + Σ (Δv)²/r over the series resistors
 const N=WRES.length;let steps=Math.round(dt*50);while(steps-->0){const I=WRES[Math.floor(wl.t*50)%N];SIM.ladder(wl.st,I,.02);wl.t+=.02;
  let p=I*I*wl.st.esr;const v=wl.st.v,r=1/WN;for(let i=1;i<WN;i++)p+=(v[i-1]-v[i])**2/r;wl.P+=(p-wl.P)*.01}
 wl.Tc=wl.amb+40*wl.P;const rate=2**((wl.Tc-25)/10);wl.clock+=dt*rate*.4;
 // the pore, unrolled: depth runs left to right, each segment coloured by its local voltage swing
 const px=x0+(n?0:10),pw=n?w:Math.min(w*.62,380),py=y0+(n?8:10),ph=n?36:56,v=wl.st.v;let vm=0;for(let i=0;i<WN;i++)vm=Math.max(vm,Math.abs(v[i]-v[WN-1]));wl.vmax=Math.max(vm,wl.vmax*.995,1e-4);
 txt('pore depth, mouth to bottom',px,py-10,INK,'left',13,a);
 for(let i=0;i<WN;i++){const u=(v[i]-v[WN-1])/wl.vmax;c.globalAlpha=a*(.12+.85*Math.sqrt(Math.abs(u)));c.fillStyle=u>0?O:'#8a908d';c.fillRect(px+i*pw/WN+1,py,pw/WN-2,ph);c.globalAlpha=1}
 line([[px,py],[px+pw,py]],INK,a,1.2);line([[px,py+ph],[px+pw,py+ph]],INK,a,1.2);line([[px+pw,py],[px+pw,py+ph]],INK,a,1.2);
 // C_eff(f) from the ladder impedance; the residual's band is shaded
 const gx=px+(n?30:40),gy=py+ph+(n?50:70),gw=pw-(n?30:40),gh=n?70:Math.min(130,h*.38),FX=f=>gx+(Math.log10(f)+2)/4*gw,CY=v=>gy+gh*(1-v);
 txt('effective capacitance, C_eff / C',gx,gy-10,INK,'left',13,a);line([[gx,gy],[gx,gy+gh],[gx+gw,gy+gh]],AX,a,1);
 c.globalAlpha=a*.08;c.fillStyle=G;c.fillRect(FX(1),gy,FX(25)-FX(1),gh);c.globalAlpha=1;
 [[.01,'0.01'],[1,'1'],[100,'100 Hz']].forEach(([f,l])=>txt(l,FX(f),gy+gh+16,AX,'center',13,a));['0','1'].forEach((l,i)=>txt(l,gx-6,CY(i)+4,AX,'right',13,a));
 line(WCE.map(([f,cv])=>[FX(f),CY(cl(cv))]),O,a,1.6);
 // I²R heat into the Arrhenius clock
 const cx=n?x0+w-50:px+pw+(n?0:110),cy=n?gy+gh+80:py+60,cr=n?30:46;
 c.globalAlpha=a*.6;c.strokeStyle=AX;c.lineWidth=1;c.beginPath();c.arc(cx,cy,cr,0,TAU);c.stroke();c.globalAlpha=1;
 const an=-Math.PI/2+wl.clock;line([[cx,cy],[cx+cr*.85*Math.cos(an),cy+cr*.85*Math.sin(an)]],wl.Tc>30?Rd:INK,a,1.6);
 txt('ageing clock ×'+rate.toFixed(2),cx,cy+cr+20,wl.Tc>30?Rd:INK,'center',13,a,"'JetBrains Mono',monospace");
 GAP.knob('wlAmb',{x:n?x0:cx-cr-20,y:n?cy+cr+66:cy+cr+80,w:n?w*.6:160,label:'ambient',min:15,max:55,get:()=>wl.amb,set:v=>{const r=Math.round(v);if(r!==wl.amb){wl.amb=r;wl.dirty=true}},fmt:v=>v.toFixed(0)+' °C',a,col:Rd});
 const dc=wlCost(wl.amb);txt((dc>=0?'+':'−')+'$'+Math.abs(dc).toFixed(2)+'M supercap',n?x0+w*.6+12:cx-cr-20,n?cy+cr+92:cy+cr+112,Rd,'left',13,a*(wl.amb===25?.4:1),"'JetBrains Mono',monospace");
 txt(wl.sent===wl.amb?'':'release to send to ledger',n?x0+w*.6+12:cx-cr-20,n?cy+cr+110:cy+cr+130,GR,'left',13,a*.8);
 if(AUD.on)AUD.tone('wlTick',{f:220*rate,g:.02,type:'sine'})}
// ledger: a hotter bank ages faster. First-order: the model's bank life is taken at 25 °C, and the PV of replacements
// scales with the Arrhenius clock 2^((T-25)/10). Assumption, stated in the ledger label.
function wlCost(T){const g=LIVE.get();return g.items.sc.replace*(2**((T-25)/10)-1)}
function wlCommit(){if(!wl.dirty)return;wl.dirty=false;if(!window.LEDGER)return;wl.sent=wl.amb;
 if(wl.amb===25){LEDGER.clear('wear-temp');return}const v=wlCost(wl.amb);
 LEDGER.set('wear-temp',{dCap:v,label:'bank at '+wl.amb+' °C: supercap '+(v>=0?'+':'−')+'$'+Math.abs(v).toFixed(2)+'M (assumption: replacements scale with Arrhenius life from 25 °C)',scene:7})}
addEventListener('pointerup',wlCommit);addEventListener('keyup',wlCommit);
// presence: a slow far layer of dust behind, a soft vignette in front
const prDust=Array.from({length:70},(_,i)=>[hs(i+71),hs(i+133),hs(i+197)]);
function prAmb(T){for(const[u,v,z]of prDust)dot(((u+T*.003*(1+2*z))%1)*W,v*H,.5+z*.9,INK,.04+.08*z)}
function prVig(){const g=c.createRadialGradient(W*.4,H*.45,Math.min(W,H)*.3,W*.4,H*.45,Math.hypot(W,H)*.62);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=g;c.fillRect(0,0,W,H)}

scene(7,{t:'Why one buffer wears out',d:T=>{draw(T);prVig()},beats:[
 {h:'a supercapacitor stores ions',p:'In Twenty years of money (act II) the supercap stack paid for a second set of cells, because the first set wears out. Here is why they wear. Zoom into the carbon electrode. Charging pulls ions, each in a shell of solvent, into nanometre pores against the charged surface. Discharging lets them drift back out.',e:'C = ε A / d,   d ≈ 1 nm',f:['~1 nm','double layer'],n:'Orange: cations; grey: anions; small dots: solvent shell. Only the negative electrode is drawn. Caveats: the zoom and ion counts are schematic.'},
 {h:'why does a capacitor age?',p:'Every so often a solvent molecule breaks down on the carbon. The product sticks, pores close, and we lose area and capacitance. Each +10 °C roughly halves the life.',e:'rate ∝ exp(−Eₐ / kT)',f:['½ life','per +10 °C'],n:'Heat speeds the reaction up. White burst: electrolyte decomposition; grey lumps: deposited product. The rate doubles per +10 °C, the datasheet rule that life halves per +10 °C, and this is the wear term in the cost model. Caveats: the fade curve and event counts are schematic.'},
 {h:'one broken molecule at a time',p:'Zoom down to the surface. Now and then an electron jumps from the carbon into a solvent molecule, which falls apart: one piece leaves as gas, the other sticks.',e:'solvent + e⁻  →  gas + deposit',f:['1 e⁻','per broken molecule'],n:'The charged electrode pulls the electrolyte hard. Each event is tiny, but the deposit grows layer on layer, cycle after cycle. Blue: the electron transferred from carbon; white: a solvent molecule; grey lumps: deposit. Caveats: the molecule, the products and the timing are drawn for illustration; real electrolytes (acetonitrile or propylene carbonate with a salt) have several reaction paths.'},
 {h:'what the deposit costs',p:'Why does a little crust matter? Capacitance is εA/d, so each sealed pore takes its area with it. Lose a fifth and the cell is dead at 80 %.',e:'C / C₀ = A_open / A₀   ⇒   20 % sealed  →  end of life',f:['80 %','end-of-life capacitance'],n:'C scales with the wetted area A, so the bank has to be bought oversized from day one. Back-of-envelope: 80 % of rated capacitance is the usual datasheet end-of-life criterion; the cost model sizes the bank with oversize for fade. Caveats: real fade also comes from resistance rise and partly blocked pores, which this cartoon of fully sealed pores leaves out.'},
 {h:'a normal wire loses energy too',p:'In ordinary metal, electrons keep bumping into atoms that shake with heat. Each collision turns a little of the current into more heat.',e:'P = I² R',f:['I²R','heat'],n:'Red marks are scattering events. Caveats: the collision rate is schematic.'},
 {h:'a superconductor does not',p:'Below its critical temperature the electrons pair into one quantum state the lattice cannot scatter. Nothing in the conductor is used up per cycle, so the coil has no chemical wear. Its steel does feel every cycle, and in act III (the field pushes back) that fatigue is what sets the 5.65 t of steel.',e:'R = 0  for  T < T꜀',f:['0','chemical wear per cycle'],n:'The coil runs at 20 K, the model\'s operating point for REBCO at 7.3 T. The steel\'s per-cycle fatigue is designed out: the structure is sized at the fatigue allowable for 100 million cycles. Caveats: small AC losses appear whenever the current changes, and the cryocooler draws power; both are in the cost model.'},
 {h:'so the supercap carries a clock',p:'If the rate doubles from 25 to 35 °C, Arrhenius gives Eₐ ≈ 0.55 eV. So how long does it last at 45 °C? 45 °C is two doublings above 25 °C, so the cell lasts a quarter of its life.',pq:'If the rate doubles from 25 to 35 °C, Arrhenius gives Eₐ ≈ 0.55 eV. So how long does it last at 45 °C? Lock a guess and the curve answers.',q:'life45',i:true,e:'ln 2 = (Eₐ / k)(1/T₁ − 1/T₂)   ⇒   Eₐ ≈ 0.55 eV',f:['0.55 eV','activation energy'],n:'About half an electron volt is a typical value for a chemical side reaction. After the lock, the canvas shows the arithmetic: 45 °C is two doublings above 25 °C, so a quarter of the life. Back-of-envelope: Eₐ follows from the datasheet doubling rule with k = 8.62×10⁻⁵ eV/K. The model uses the halving rule directly and has no Eₐ input. Caveats: real cells deviate from a single activation energy; voltage also matters and is in act III, break it: overcharge.'},
 {h:'inside the pore, live',i:true,p:'Now we drive one pore with the fast residual from our modelled trace. The swings only reach the mouth, so the fast part sees a fraction of the capacitance, while the resistance turns current into heat. Heat speeds up the ageing clock. Drag the ambient temperature and release: the extra bank replacements go into your ledger, and the act II gap moves with them.',e:'Z(ω) of an RC ladder,  P = Σ I²R,  rate = 2^((T − 25)/10)',f:['¼','life at 45 °C'],n:'Live: a 24-segment de Levie ladder (SIM.ladder, implicit Euler) with normalised R = C = 1 and a small ESR, stepped at 50 Hz with the 1 Hz residual of the modelled S1 trace, scaled to unit peak current. Colour is each node voltage relative to the pore bottom. C_eff(f) = −1/(ω·Im Z) from the same ladder\'s input impedance; the green band marks the residual\'s 1 to 25 Hz band. Current enters at the left (the pore mouth). Dissipation feeds a cell temperature and the clock runs at 2^((T − 25)/10), so 45 °C gives one quarter of the 25 °C life. Caveats: R, C, the pore time constant and the heat-to-temperature mapping are schematic and normalised; the halving rule is the datasheet rule the cost model uses.'}]});
})();
