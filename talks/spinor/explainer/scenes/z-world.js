// Scene -1: the zoom world. One continuous place, from the grid down to Cooper pairs and ions.
// World units are metres; the camera is (x, y, lw) with lw = log10(view width in metres).
(()=>{
const AX='#5b615e',GR='#8a908d',LG=Math.log10,TAU=6.2832;
let cam={x:-4000,y:-2000,lw:4.4},ppm=1,FX=0,FY=0,fly=null,lastB=-1,active=false,lastT=0,drag=0,pinch=null,hits=[];
// label collision avoidance: every drawn label claims its screen box; later, lower-priority labels nudge or drop
let occ=[];const claim=b=>occ.push(b),clash=b=>occ.some(o=>b.x0<o.x1&&b.x1>o.x0&&b.y0<o.y1&&b.y1>o.y0);
const tw_=(s_,sz,font="'Chakra Petch',sans-serif")=>{if(sz<18)sz=Math.round(sz*(W<700?1.1:1.3));c.font=`${sz}px ${font}`;return c.measureText(s_).width};
const X=x=>FX+(x-cam.x)*ppm,Y=y=>FY+(y-cam.y)*ppm;
const sm=x=>x<=0?0:x>=1?1:x*x*(3-2*x);
// GPU rhythm: compute ~70 % of a step, then wait on the all-reduce
const sq=t=>{const f=(t*.55)%1;return sm(f/.04)*(1-sm((f-.7)/.04))};
// ---------- world drawing helpers (world coords in, screen out) ----------
function Ln(p,col,a,lw=1){if(a<=0)return;c.globalAlpha=Math.min(1,a);c.strokeStyle=col;c.lineWidth=lw;c.beginPath();for(let i=0;i<p.length;i++){const x=X(p[i][0]),y=Y(p[i][1]);i?c.lineTo(x,y):c.moveTo(x,y)}c.stroke();c.globalAlpha=1}
function Rc(x0,y0,x1,y1,col,a,lw=1,fill=0){if(a<=0)return;c.globalAlpha=Math.min(1,a);const sx=X(x0),sy=Y(y0),w=(x1-x0)*ppm,h=(y1-y0)*ppm;if(fill){c.fillStyle=col;c.fillRect(sx,sy,w,h)}else{c.strokeStyle=col;c.lineWidth=lw;c.strokeRect(sx,sy,w,h)}c.globalAlpha=1}
function Ci(x,y,r,col,a,lw=1,fill=0){if(a<=0)return;const R=r*ppm;if(R<.3)return;c.globalAlpha=Math.min(1,a);c.beginPath();c.arc(X(x),Y(y),R,0,TAU);if(fill){c.fillStyle=col;c.fill()}else{c.strokeStyle=col;c.lineWidth=lw;c.stroke()}c.globalAlpha=1}
const onS=(x0,y0,x1,y1)=>X(x1)>-20&&X(x0)<W+20&&Y(y1)>-20&&Y(y0)<H+20;
// visible world range
const vx0=()=>cam.x-FX/ppm,vx1=()=>cam.x+(W-FX)/ppm,vy0=()=>cam.y-FY/ppm,vy1=()=>cam.y+(H-FY)/ppm;
// dots flowing along a world polyline at a calm screen speed (px/s)
function flow(p,col,a,sp=34,v=30,r=1.6,dir=1){if(a<=0)return;let L=0;const seg=[];for(let i=1;i<p.length;i++){const d=Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]);seg.push(d);L+=d}
 const Lp=L*ppm;if(Lp<20||Lp>40000)return;const n=Math.floor(Lp/sp),off=((T*v*dir)%sp+sp)%sp;
 for(let k=0;k<n;k++){let d=(k*sp+off)/ppm,i=0;while(i<seg.length-1&&d>seg[i]){d-=seg[i];i++}const u=seg[i]?d/seg[i]:0,x=p[i][0]+(p[i+1][0]-p[i][0])*u,y=p[i][1]+(p[i+1][1]-p[i][1])*u,sx=X(x),sy=Y(y);if(sx>-5&&sx<W+5&&sy>-5&&sy<H+5)dot(sx,sy,r,col,a)}}
// ---------- the places ----------
// trunk
const RX=10.8,RY=-15.3,GX=RX,GY=RY-.12;
// SMES: coil centre, the chosen turn (pancake 166, turn 1500), its REBCO layer
const CX=2,CY=22,R1=.525,R2=1.424,HZ=.274,XT=CX+R1+(1500+.5)*1e-4,YT=CY-HZ+67*.0042+.0021,XR=XT-25.1e-6;
// supercap: chosen cell, the electrode at spiral turn 33, a carbon particle in its first coating
const SCX=24+1.5*.62,SCY=22-.3-.5*.075,R0=.004,PIT=4.9e-4,RB=R0+33*PIT,PX0=SCX+RB+70e-6,PY0=SCY;
const N={};let NL=[];
function node(id,p,x,y,w,h,lab,num,col,ch,d){N[id]={id,p,x,y,w,h,lab,num,col,ch,d,sz:Math.max(w,h)};NL.push(N[id])}
// precomputed scenery for the grid
const HILLS=[[-9000,5000,3],[6000,6500,4],[-12000,-9000,3],[11000,-7000,3],[2000,-9000,2]].map(([x,y,n],h)=>{const rings=[];for(let r=0;r<n;r++){const R=900+r*800+hs(h)*600,pts=[];for(let i=0;i<=56;i++){const t=i/56*TAU,q=R*(1+.16*Math.sin(3*t+h)+.08*Math.sin(5*t+2*h));pts.push([x+q*Math.cos(t),y+q*.7*Math.sin(t)])}rings.push(pts)}return rings}).flat();
const RIVER=[];for(let i=0;i<=60;i++){const u=i/60;RIVER.push([-16000+u*32000,2500+1800*Math.sin(u*7)+500*Math.sin(u*19)])}
const LINES=[[[-16000,-8000],[-9500,-4400],[-4200,-2600],[-55,-15]],[[-16000,7600],[-6000,3400],[3000,1300],[9500,-2600],[16000,-8800]]];
const TOWNS=[];[[-9300,-4600,60],[9300,-2300,70],[-2500,7500,40],[12500,3500,30]].forEach(([x,y,n],t)=>{for(let i=0;i<n;i++){const a=hs(t*99+i)*TAU,r=Math.sqrt(hs(t*77+i))*900;TOWNS.push([x+r*Math.cos(a),y+r*.7*Math.sin(a)])}});
const AP=[-55-3945*.06,-15-2485*.06]; // feeder approach direction from the grid line
// carbon particle crack network (unit coords) and pore slits (unit coords)
const CRK=[];for(let i=0;i<26;i++){const a=hs(i*3.1)*TAU,r=.2+.7*hs(i*5.7),l=.15+.25*hs(i*8.3),b=a+(hs(i*2.2)-.5)*2;CRK.push([[r*Math.cos(a),r*Math.sin(a)],[r*Math.cos(a)+l*Math.cos(b),r*Math.sin(a)+l*Math.sin(b)]])}
const SLIT=[];for(let i=0;i<70;i++){const x=hs(i*1.7)-.5,y=hs(i*2.9)-.5,an=hs(i*4.4)*3.14,l=.04+.12*hs(i*6.1);if(Math.abs(x)<.06)continue;SLIT.push([x,y,an,l,2+8*hs(i*9.3)])}

node('grid',null,0,0,30000,20000,'the grid','20 MW from the grid',INK,[9.7],a=>{
 HILLS.forEach(p=>Ln(p,'#3a3f3d',a*.8,1));Ln(RIVER,'#4d5a60',a*.7,2);
 TOWNS.forEach(([x,y])=>{const sx=X(x),sy=Y(y);if(sx>0&&sx<W&&sy>0&&sy<H)dot(sx,sy,1.1,MU,a*.45)});
 LINES.forEach((p,j)=>{Ln(p,INK,a*.55,1.1);flow(p,INK,a*.7,40,22,1.4,1);
  for(let i=1;i<p.length;i++){const L=Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]),n=Math.floor(L/380);if(380*ppm<5)break;for(let q=0;q<n;q++){const x=p[i-1][0]+(p[i][0]-p[i-1][0])*q/n,y=p[i-1][1]+(p[i][1]-p[i-1][1])*q/n;line([[X(x)-2,Y(y)-2],[X(x)+2,Y(y)+2]],GR,a*.6,1);line([[X(x)-2,Y(y)+2],[X(x)+2,Y(y)-2]],GR,a*.6,1)}}});
 const f=1-fin(N.site);Rc(-80,-55,80,55,INK,a*f,1.2);glow(X(0),Y(0),24,'rgba(241,243,242,.35)',a*f*(.6+.4*sq(T)))});
node('site','grid',0,0,160,110,'the site',null,INK,[10.85,5],a=>{
 if(5*ppm>14){const x0=Math.max(-80,Math.ceil(vx0()/5)*5),x1=Math.min(80,vx1()),y0=Math.max(-55,Math.ceil(vy0()/5)*5),y1=Math.min(55,vy1());if((x1-x0)*(y1-y0)/25<4000)for(let x=x0;x<=x1;x+=5)for(let y=y0;y<=y1;y+=5)dot(X(x),Y(y),1,AX,a*.5)}
 Rc(-80,-55,80,55,AX,a,1);c.setLineDash([4,4]);Rc(-78,-53,78,53,'#3a3f3d',a,1);c.setLineDash([]);
 Ln([AP,[-55,-15]],INK,a*.8,1.2);flow([AP,[-55,-15]],INK,a,30,22);
 Ln([[-80,38],[80,38]],'#3a3f3d',a,3);Ln([[-30,38],[-30,-55]],'#3a3f3d',a,3);
 const fe=[[-41,-15],[-4,-15]];Ln(fe,INK,a*.7,1.2);flow(fe,INK,a,26,24);
 const by=[[12,-9],[12,14]];Ln(by,INK,a*.5,1);flow(by,MU,a*.8,22,14*Math.sin(T*.55*TAU),1.4);
 Rc(-69,-26,-41,-4,INK,a*(1-fin(N.substation)),1);Rc(-4,-21,28,-9,INK,a*(1-fin(N.hall)),1);Rc(-8,14,32,30,INK,a*(1-fin(N.yard)),1)});
node('substation','site',-55,-15,28,22,'substation','20 MW',INK,[9.7],a=>{
 Rc(-69,-26,-41,-4,AX,a,1);
 [-62,-55,-48].forEach((x,i)=>{Rc(x-2,-21,x+2,-16,INK,a*.85,1);for(let q=0;q<5;q++)Ln([[x-2.6,-20.4+q],[x-2,-20.4+q]],GR,a,1);
  Ln([[x,-26],[x,-21]],INK,a*.6,1);Rc(x-.6,-13.5,x+.6,-12.3,MU,a,1);Ln([[x,-16],[x,-13.5]],INK,a*.6,1);Ln([[x,-12.3],[x,-9]],INK,a*.6,1)});
 Ln([[-66,-9],[-41,-9]],INK,a*.9,1.6);flow([[-66,-9],[-41,-9],[-41,-15]],INK,a,20,26,1.5)});
node('hall','site',12,-15,32,12,'data hall','168 racks · 11,389 GPUs',INK,[0],a=>{
 Rc(-4,-21,28,-9,AX,a,1.2);const s=sq(T),pf=fin(N.rack);
 if(.6*ppm<1.2){Rc(-3,-19.5,27,-10.5,INK,a*.12,1,1);return}
 for(let r=0;r<12;r++)for(let q=0;q<14;q++){const x=-1.2+r*2.4,y=-18.9+q*.6;let al=a*(.28+.4*s)*(.85+.15*hs(r*14+q));if(r===5&&q===6)al*=1-pf;
  Rc(x-.6,y-.28,x+.6,y+.28,INK,al,1)}
 Ln([[-4,-9],[28,-9]],INK,a*.4,1)});
node('rack','hall',RX,RY,1.2,.6,'one rack','~110 kW swing',INK,[9.8],a=>{
 Rc(RX-.6,RY-.3,RX+.6,RY+.3,INK,a,1.2);Rc(RX-.56,RY-.27,RX+.5,RY+.27,AX,a,1);
 Rc(RX-.58,RY-.28,RX-.46,RY+.28,GR,a*.6,1);// power shelf at the back
 const s=sq(T);for(let i=0;i<4;i++)for(let j=0;j<2;j++){const x=RX-.3+i*.15,y=RY+(j?.12:-.12),me=i===2&&j===0;
  const al=a*(me?1-fin(N.gpu):1);Rc(x-.05,y-.04,x+.05,y+.04,INK,al*.9,1);Rc(x-.014,y-.013,x+.014,y+.013,INK,al*(.25+.6*s),1,1);
  Ln([[x-.05,y],[RX-.46,y]],'#3a3f3d',al,1)}
 for(let i=0;i<6;i++){const y=RY-.22+i*.088,x=RX+.54,an=T*6+i;Ci(x,y,.035,GR,a*.8,1);Ln([[x-.03*Math.cos(an),y-.03*Math.sin(an)],[x+.03*Math.cos(an),y+.03*Math.sin(an)]],GR,a*.6,1)}});
node('gpu','rack',GX,GY,.1,.08,'one GPU','~70 % compute, then wait',INK,[0],a=>{
 Rc(GX-.05,GY-.04,GX+.05,GY+.04,'#141716',a,1,1);Rc(GX-.05,GY-.04,GX+.05,GY+.04,INK,a*.9,1);
 for(let i=0;i<3;i++)for(const sd of[-1,1])Rc(GX+sd*.022-.004,GY-.0185+i*.0125-.0055,GX+sd*.022+.004,GY-.0185+i*.0125+.0055,GR,a*.8,1);
 for(let i=0;i<24;i++){const x=GX-.046+i*.004;Rc(x,GY+.034,x+.002,GY+.036,AX,a,1,1);Rc(x,GY-.036,x+.002,GY-.034,AX,a,1,1)}
 const s=sq(T);Rc(GX-.014,GY-.013,GX+.014,GY+.013,INK,a*(.08+.18*s),1,1);Rc(GX-.014,GY-.013,GX+.014,GY+.013,INK,a,1.2);
 glow(X(GX),Y(GY),.03*ppm,'rgba(241,243,242,.25)',a*s*(1-fin(N.trace)))});
node('trace','gpu',GX,GY,.012,.008,'its power trace','synchronised: swings add as N·σ',INK,[1.5,0],a=>{
 const x0=GX-.006,x1=GX+.006,y0=GY-.004,y1=GY+.004;Rc(x0,y0,x1,y1,'#000',a*.85,1,1);
 for(let i=0;i<=8;i++)Ln([[x0+i*.0015,y0],[x0+i*.0015,y1]],'#2a2e2c',a,1);for(let i=0;i<=6;i++)Ln([[x0,y0+i*.008/6],[x1,y0+i*.008/6]],'#2a2e2c',a,1);
 Ln([[x0,GY],[x1,GY]],AX,a,1);const p=[];for(let i=0;i<=220;i++){const u=i/220,t=u*3.6-T*.3+10,v=sq(t/.55*.55),ring=.06*Math.sin(u*90)*Math.exp(-((t*.55)%1)*12);p.push([x0+u*.012,y1-.0012-(.0015+.0042*v+ring*.004)])}
 Ln(p,INK,a,1.6);const t=(-T*.3+10+3.6);dot(X(x1),Y(p[220][1]),3,INK,a)});
node('yard','site',12,22,40,16,'buffer yard','~10 MW fast swing',INK,[1,2],a=>{
 c.setLineDash([3,4]);Rc(-8,14,32,30,AX,a,1);c.setLineDash([]);
 const v=14*Math.sin(T*.55*TAU),sp=[[12,14],[12,18],[2,18],[2,20]],sc=[[12,18],[24,18],[24,20.7]];
 Ln([[12,14],[12,18]],INK,a*.6,1.2);Ln(sp.slice(1),G,a*.7,1.2);Ln(sc,O,a*.7,1.2);flow(sp,G,a,18,v,1.5);flow(sc,O,a,18,v,1.5);
 Ci(2,22,2,G,a*(1-fin(N.cryostat)),1.2);Rc(18,20.7,30,23.3,O,a*(1-fin(N.cabinet)),1.2);
 Rc(-1,26,5,28.5,AX,a,1);Rc(8,25,11,27,AX,a,1);Rc(14,25,17,27,AX,a,1)});
// --- SMES branch (green) ---
node('cryostat','yard',CX,CY,4,2.6,'SMES cryostat','20 K',G,[10.6],a=>{
 const o=[[CX-1.9,CY-.75],[CX+1.9,CY-.75],[CX+1.9,CY+.8],[CX-1.9,CY+.8],[CX-1.9,CY-.75]];Rc(CX-1.9,CY-.75,CX+1.9,CY+.8,'#0b0d0c',a,1,1);Ln(o,INK,a*.9,1.3);
 Rc(CX-1.667,CY-.434,CX+1.667,CY+.434,GR,a*.7,1);
 const f=1-fin(N.coil);Rc(CX+R1,CY-HZ,CX+R2,CY+HZ,G,a*f*.8,1);Rc(CX-R2,CY-HZ,CX-R1,CY+HZ,G,a*f*.8,1);
 const bob=.04*Math.sin(T*2.4);Rc(CX+.75,CY-1.4+bob,CX+1.05,CY-.75,INK,a*.8,1);Rc(CX+.82,CY-1.6+bob,CX+.98,CY-1.4+bob,GR,a,1);
 Ln([[CX-1.4,CY+.434],[CX-1.4,CY+.8]],GR,a,1);Ln([[CX+1.4,CY+.434],[CX+1.4,CY+.8]],GR,a,1);
 for(let i=0;i<14;i++){const u=(hs(i)+T*.03)%1;dot(X(CX-1.6+3.2*hs(i*7)),Y(CY+.4-u*.8),1,G,a*.35*Math.sin(u*3.14))}});
node('coil','cryostat',CX,CY,3.2,1.6,'SMES coil','superconducting magnetic energy storage',G,[6,8],a=>{
 c.setLineDash([6,8]);c.lineDashOffset=-T*14;
 for(let k=0;k<6;k++){const xi=.06+.08*k,xo=1.62+.28*k,ys=.82+.24*k;for(const sd of[-1,1]){const p=[];for(let i=0;i<=64;i++){const t=i/64*TAU;const co=Math.cos(t),si=Math.sin(t);p.push([CX+sd*((xi+xo)/2+(xo-xi)/2*Math.sign(co)*Math.abs(co)**.45),CY+ys*Math.sign(si)*Math.abs(si)**.8*sd])}Ln(p,G,a*(.5-.06*k),1)}}
 c.setLineDash([]);c.lineDashOffset=0;
 for(const sd of[-1,1]){const x0=sd>0?CX+R1:CX-R2;Rc(x0,CY-HZ,x0+R2-R1,CY+HZ,G,a*.16*(1-fin(N.winding)*.6),1,1);Rc(x0,CY-HZ,x0+R2-R1,CY+HZ,G,a*(1-fin(N.winding)*.5),1.2);
  for(let i=0;i<5;i++){const x=x0+(R2-R1)*(.1+.2*i),y=CY,r=.05*ppm;if(r<2)continue;c.globalAlpha=a*.8;c.strokeStyle=INK;c.lineWidth=1;c.beginPath();c.arc(X(x),Y(y),r,0,TAU);c.stroke();
   if(sd<0)dot(X(x),Y(y),r*.25,INK,a*.8);else{line([[X(x)-r*.6,Y(y)-r*.6],[X(x)+r*.6,Y(y)+r*.6]],INK,a*.8,1);line([[X(x)-r*.6,Y(y)+r*.6],[X(x)+r*.6,Y(y)-r*.6]],INK,a*.8,1)}c.globalAlpha=1}}
 const wp=N.coil.sz*ppm;if(wp>W*.4&&wp<W*3){const ea=a*cl((wp/W-.4)*8)*(1-cl((wp/W-2)*2)),s_='u = B²/2μ₀ ≈ 19 MJ/m³';let sz=narrow()?16:20;c.font=`italic ${sz}px Newsreader,Georgia,serif`;const fit=(2*R1*ppm-16)/c.measureText(s_).width;if(fit<1){sz=Math.max(12,Math.floor(sz*fit));c.font=`italic ${sz}px Newsreader,Georgia,serif`}const tw=c.measureText(s_).width,ex=X(CX),ey=Y(CY)+5;
  if(ea>.02){c.globalAlpha=ea*.8;c.fillStyle='#000';c.fillRect(ex-tw/2-8,ey-sz,tw+16,sz+8);c.globalAlpha=1;c.globalAlpha=Math.min(1,ea*1.2);c.fillStyle=G;c.textAlign='center';c.fillText(s_,ex,ey);c.globalAlpha=1;claim({x0:ex-tw/2-8,y0:ey-sz,x1:ex+tw/2+8,y1:ey+8})}}});
node('winding','coil',CX+(R1+R2)/2,CY,R2-R1,2*HZ,'winding','superconducting tape',G,[8.2,9],a=>{
 const x0=CX+R1,x1=CX+R2,y0=CY-HZ,y1=CY+HZ;Rc(x0,y0,x1,y1,G,a*.12,1,1);Rc(x0,y0,x1,y1,G,a,1.2);
 const P=.0042;if(P*ppm>3){const m0=Math.max(0,Math.floor((vy0()-y0)/P)),m1=Math.min(135,Math.ceil((vy1()-y0)/P));for(let m=m0;m<=m1;m++){const y=y0+m*P;Ln([[x0,y],[x1,y]],G,a*.6,1)}}
 if(1e-4*ppm>3){const n0=Math.max(0,Math.floor((vx0()-x0)/1e-4)),n1=Math.min(10070,Math.ceil((vx1()-x0)/1e-4));for(let n=n0;n<=n1;n++){const x=x0+n*1e-4;Ln([[x,Math.max(y0,vy0())],[x,Math.min(y1,vy1())]],G,a*.35,1)}}
 for(let i=0;i<30;i++){const x=x0+(R2-R1)*hs(i*3),y=y0+2*HZ*hs(i*5),tw=.5+.5*Math.sin(T*1.7+i);dot(X(x),Y(y),1.6,G,a*.6*tw)}
 if(4e-3*ppm>3){Rc(XT-5e-5,YT-.002,XT+5e-5,YT+.002,G,a*.9*(1-fin(N.tape)),1.4)}});
node('tape','winding',XT,YT,1e-4,4e-3,'one turn of 4 mm tape','4 mm wide',G,[8.6],a=>{
 Rc(XT-4.785e-5,YT-.002,XT+4.785e-5,YT+.002,G,a*.18,1,1);Rc(XT-4.785e-5,YT-.002,XT+4.785e-5,YT+.002,G,a,1.2);glow(X(XT),Y(YT),.004*ppm,'rgba(61,255,154,.18)',a*(1-fin(N.layers)))});
const LAY=[['copper',20,GR,.22],['silver',2,MU,.4],['REBCO',1.5,G,.6],['buffer',.2,AX,.5],['Hastelloy',50,'#4a504d',.45],['silver',2,MU,.4],['copper',20,GR,.22]];
node('layers','tape',XT,YT,1.2e-4,1e-4,'tape layers','REBCO (rare-earth barium copper oxide) ≈ 1.5 µm of ~96 µm',G,[8.5],a=>{
 let x=XT-47.85e-6;const ya=Math.max(YT-.002,vy0()),yb=Math.min(YT+.002,vy1());
 LAY.forEach(([nm,t,col,al],i)=>{const x1=x+t*1e-6;Rc(x,ya,x1,yb,col,a*al,1,1);if(nm==='REBCO'){const sh=.5+.5*Math.sin(T*1.3);Rc(x,ya,x1,yb,G,a*.25*sh,1,1)}x=x1});
 const wp=N.layers.sz*ppm;if(wp>W*.4&&wp<W*3){const la=a*cl((wp/W-.4)*3)*(1-cl(wp/W-2));
  [['copper',XT-37.85e-6],['Hastelloy',XT-.6e-6],['REBCO',XR]].forEach(([s_,xx],i)=>{const sx=X(xx),sy=FY-H*.2+i*30;line([[sx,sy+6],[sx,FY-H*.08]],AX,la,1);txt(s_,sx+5,sy,s_==='REBCO'?G:MU,'left',13,la)})}});
node('grains','layers',XR,YT,4e-6,4e-6,'aligned grains','grains line up along c',G,[],a=>{
 const x0=XR-.75e-6,x1=XR+.75e-6,ya=vy0(),yb=vy1();Rc(x0,ya,x1,yb,G,a*.12,1,1);Ln([[x0,ya],[x0,yb]],G,a,1.2);Ln([[x1,ya],[x1,yb]],G,a,1.2);
 Rc(x0-2e-6,ya,x0,yb,MU,a*.12,1,1);Rc(x1,ya,x1+.2e-6,yb,AX,a*.3,1,1);Rc(x1+.2e-6,ya,x1+5e-6,yb,'#4a504d',a*.2,1,1);
 const g=.35e-6,m0=Math.floor((ya-YT)/g)-1,m1=Math.ceil((yb-YT)/g)+1;if(g*ppm>4)for(let m=m0;m<=m1;m++){const y=YT+(m+.5+.3*(hs(m+500)-.5))*g,y2=y+.08e-6*(hs(m+90)-.5);Ln([[x0,y],[x1,y2]],G,a*.45,1)}
 for(let i=0;i<24;i++){const u=(hs(i*7)+T*.02)%1;dot(X(x0+1.5e-6*hs(i*13)),Y(ya+(yb-ya)*u),1.2,G,a*.4)}});
node('planes','grains',XR,YT,6e-8,6e-8,'CuO₂ planes','c ≈ 1.17 nm per cell',G,[],a=>{
 const cc=1.17e-9,n0=Math.floor((vx0()-XR)/cc)-1,n1=Math.ceil((vx1()-XR)/cc)+1,ya=vy0(),yb=vy1();if(cc*ppm<4)return;
 for(let n=n0;n<=n1;n++)for(const f of[.36,.64]){const x=XR+(n+f)*cc;Ln([[x,ya],[x,yb]],G,a*(.5+.2*Math.sin(T+n))*(1-.8*fin(N.lattice)),1.2)}
 for(let n=n0;n<=n1;n++){const x=XR+n*cc;Ln([[x,ya],[x,yb]],AX,a*.6,1)}});
node('lattice','planes',XR,YT,2.6e-9,2.6e-9,'Cooper pairs','paired electrons below Tc ≈ 90 K · ξ ≈ 1.5 nm',G,[7,7.2],a=>{
 const cc=1.17e-9,aa=.385e-9,n0=Math.floor((vx0()-XR)/cc)-1,n1=Math.ceil((vx1()-XR)/cc)+1,m0=Math.floor((vy0()-YT)/aa)-1,m1=Math.ceil((vy1()-YT)/aa)+1,r=.028e-9*ppm;
 if(aa*ppm<6)return;const vib=.012e-9;
 for(let n=n0;n<=n1;n++)for(let m=m0;m<=m1;m++){const y=YT+m*aa,j=(f,o=0)=>[X(XR+(n+f)*cc+vib*Math.sin(T*3+n*7+m*3+o)),Y(y+vib*Math.cos(T*2.6+m*5+n+o))];
  for(const f of[.36,.64]){const[p,q]=j(f);dot(p,q,r*1.3,G,a*.45);const[p2,q2]=j(f,1);dot(p2,q2+aa*ppm/2,r*.9,MU,a*.35)}
  {const[p,q]=j(.5,2);dot(p,q,r*1.1,GR,a*.6)}for(const f of[.18,.82]){const[p,q]=j(f,3);dot(p,q,r*1.6,AX,a*.7)}{const[p,q]=j(0,4);dot(p,q,r,MU,a*.5)}}
 // Cooper pairs: two electrons correlated over ~ξ, gliding without scattering
 for(let i=0;i<4;i++){const yc=YT+((hs(i*3)-.5)*5e-9+T*.12e-9*(1+hs(i)))%5e-9,yy=YT-2.5e-9+((yc-YT+2.5e-9)%5e-9+5e-9)%5e-9,xc=XR+(hs(i*9)-.5)*4e-9,ph=T*1.4+i*2,R=.45e-9;
  const p1=[X(xc+R*Math.cos(ph)),Y(yy+R*.45*Math.sin(ph))],p2=[X(xc-R*Math.cos(ph)),Y(yy-R*.45*Math.sin(ph))];
  c.setLineDash([3,4]);line([p1,p2],G,a*.8,1.2);c.setLineDash([]);dot(p1[0],p1[1],r*2.4,G,a);dot(p2[0],p2[1],r*2.4,G,a);glow((p1[0]+p2[0])/2,(p1[1]+p2[1])/2,R*ppm*1.2,'rgba(61,255,154,.12)',a)}});
// --- supercap branch (orange) ---
const MX=i=>24+(i-8.5)*.62,MY=j=>22+(j-1.5)*.6;
node('cabinet','yard',24,22,12,2.6,'supercap cabinet','cell bank',O,[2],a=>{
 Rc(18,20.7,30,23.3,'#0b0d0c',a,1,1);Rc(18,20.7,30,23.3,INK,a*.9,1.2);
 for(let i=0;i<18;i++)for(let j=0;j<4;j++){const x=MX(i),y=MY(j);if(!onS(x-.3,y-.3,x+.3,y+.3))continue;Rc(x-.27,y-.25,x+.27,y+.25,GR,a*.7,1);
  dot(X(x+.22),Y(y-.2),1.3,O,a*(.4+.6*(Math.sin(T*1.3+i*.7+j)>.6)));
  if(.075*ppm>3)for(let p=0;p<7;p++)for(let q=0;q<6;q++){const cx=x+(p-3)*.075,cy=y+(q-2.5)*.075,me=i===10&&j===1&&p===3&&q===2;Ci(cx,cy,.03,me?O:GR,a*(me?1-fin(N.cell):.5),1)}}});
node('cell','cabinet',SCX,SCY,.07,.07,'one cell','2.7 V cell',O,[7.6],a=>{
 Ci(SCX,SCY,.031,'#0b0d0c',a,1,1);Ci(SCX,SCY,.031,INK,a,1.3);Ci(SCX,SCY,.003,GR,a,1);
 if(PIT*ppm>4.5){c.globalAlpha=a*.55;c.strokeStyle=O;c.lineWidth=1;c.beginPath();const n=Math.round((.0295-R0)/PIT);for(let i=0;i<=n*48;i++){const th=i/48*TAU,r=R0+PIT*th/TAU,x=X(SCX+r*Math.cos(th)),y=Y(SCY+r*Math.sin(th));i?c.lineTo(x,y):c.moveTo(x,y)}c.stroke();c.globalAlpha=1}
 else{Ci(SCX,SCY,.017,O,a*.3,.026*ppm)}
 const an=T*.4;c.globalAlpha=a*.5;c.strokeStyle=O;c.lineWidth=2;c.beginPath();c.arc(X(SCX),Y(SCY),.0305*ppm,an,an+.8);c.stroke();c.globalAlpha=1});
// jelly-roll unit across the radius, µm: Al foil, carbon, separator, carbon, Al, carbon, separator, carbon
const UNIT=[['Al',20],['C',100],['S',25],['C',100],['Al',20],['C',100],['S',25],['C',100]];
node('electrode','cell',SCX+RB+2.45e-4,SCY,7e-4,5e-4,'electrode','~100 µm of activated carbon',O,[7.5],a=>{
 const k0=Math.floor((vx0()-SCX-R0)/PIT)-1,k1=Math.ceil((vx1()-SCX-R0)/PIT)+1,ya=vy0(),yb=vy1();if(k1-k0>40)return;
 for(let k=k0;k<=k1;k++){let x=SCX+R0+k*PIT;UNIT.forEach(([m,t])=>{const x1=x+t*1e-6;
  if(m==='Al')Rc(x,ya,x1,yb,INK,a*.35,1,1);else if(m==='S'){c.setLineDash([3,3]);Ln([[x,ya],[x,yb]],AX,a,1);Ln([[x1,ya],[x1,yb]],AX,a,1);c.setLineDash([])}
  else{Rc(x,ya,x1,yb,'#2a2e2c',a*.6,1,1);
   // packed carbon particles, grid anchored on the chosen particle
   const g=9e-6;if(g*ppm>12){const i0=Math.ceil((x+3e-6-PX0)/g),i1=Math.floor((x1-3e-6-PX0)/g),j0=Math.floor((ya-PY0)/g)-1,j1=Math.ceil((yb-PY0)/g)+1;
    for(let i=i0;i<=i1;i++)for(let j=j0;j<=j1;j++){const me=i===0&&j===0&&Math.abs(x-(PX0-50e-6))<1e-7,jx=me?0:(hs(i*31+j*7)-.5)*1.5e-6,jy=me?0:(hs(i*13+j*17)-.5)*1.5e-6,r=me?4e-6:3.3e-6+.9e-6*hs(i*5+j*3);
     Ci(PX0+i*g+jx,PY0+j*g+jy,r,GR,a*(me?.9*(1-fin(N.particle)):.55),1)}}}
  x=x1})}
 for(let i=0;i<40;i++){const k=k0+Math.floor(hs(i)*(k1-k0+1)),x=SCX+R0+k*PIT+120e-6+25e-6*hs(i*3),y=ya+(yb-ya)*((hs(i*5)+T*.03*(hs(i)-.5))%1+1)%1;dot(X(x+3e-6*Math.sin(T*2+i)),Y(y),1.5,O,a*.7)}});
node('particle','electrode',PX0,PY0,1.2e-5,1.2e-5,'carbon particle','riddled with pores',O,[],a=>{
 const R=4e-6,p=[];for(let i=0;i<=72;i++){const t=i/72*TAU,q=R*(1+.05*Math.sin(5*t)+.03*Math.sin(11*t));p.push([PX0+q*Math.cos(t),PY0+q*Math.sin(t)])}
 c.globalAlpha=a*.35;c.fillStyle='#2a2e2c';c.beginPath();p.forEach(([x,y],i)=>i?c.lineTo(X(x),Y(y)):c.moveTo(X(x),Y(y)));c.fill();c.globalAlpha=1;Ln(p,MU,a*.9,1.2);
 CRK.forEach(([u,v])=>Ln([[PX0+u[0]*R,PY0+u[1]*R],[PX0+v[0]*R,PY0+v[1]*R]],'#000',a,1.4));
 Ln([[PX0,PY0-.6e-6],[PX0,PY0+.6e-6]],O,a*.7*(1-fin(N.porenet)),1.4);
 for(let i=0;i<30;i++){const t=hs(i)*TAU,rr=R*(1.05+.4*hs(i*3)),w=Math.sin(T*1.5+i)*.06;dot(X(PX0+rr*Math.cos(t+w)),Y(PY0+rr*Math.sin(t+w)),1.3,O,a*.6)}});
node('porenet','particle',PX0,PY0,8e-7,8e-7,'pore network','micropores under 2 nm wide',O,[],a=>{
 const S=1.2e-6;Rc(PX0-S/2,PY0-S/2,PX0+S/2,PY0+S/2,'#2a2e2c',a*.5,1,1);
 SLIT.forEach(([x,y,an,l,w])=>{const x0=PX0+x*S,y0=PY0+y*S,dx=Math.cos(an)*l*S/2,dy=Math.sin(an)*l*S/2;Ln([[x0-dx,y0-dy],[x0+dx,y0+dy]],'#000',a,Math.max(1,w*1e-9*ppm));Ln([[x0-dx,y0-dy],[x0+dx,y0+dy]],O,a*.25,1)});
 Ln([[PX0,PY0-.15e-6],[PX0,PY0+.15e-6]],'#000',a,Math.max(1.5,2e-9*ppm));Ln([[PX0,PY0-.15e-6],[PX0,PY0+.15e-6]],O,a*(1-fin(N.pore))*.8,1.2)});
node('pore','porenet',PX0,PY0,3.6e-9,3.6e-9,'ions in the double layer','double layer ≈ 1 nm',O,[7],a=>{
 const ya=vy0(),yb=vy1(),h=1e-9,gs=.335e-9;if(gs*ppm<5)return;
 for(const sd of[-1,1]){for(let i=0;i<14;i++){const x=PX0+sd*(h+i*gs);Ln([[x,ya],[x,yb]],GR,a*(.7-i*.04),1.2);const hp=.246e-9,m0=Math.floor((ya-PY0)/hp),m1=Math.ceil((yb-PY0)/hp);if(i<3)for(let m=m0;m<=m1;m++)dot(X(x),Y(PY0+(m+(i%2)*.5)*hp),1.2,MU,a*.5)}}
 // the left wall is charged negative: a row of cations lines up ~0.35 nm away, anions sit further out
 const m0=Math.floor((ya-PY0)/.55e-9)-1,m1=Math.ceil((yb-PY0)/.55e-9)+1,R=.2e-9*ppm;
 for(let m=m0;m<=m1;m++){const y=PY0+m*.55e-9,jx=.03e-9*Math.sin(T*5+m*3.1),jy=.04e-9*Math.cos(T*4.3+m*1.7);
  const cx=X(PX0-h+.38e-9+jx),cy=Y(y+jy);dot(cx,cy,R,O,a*.9);txt('+',cx,cy+5,'#000','center',13,a);txt('−',X(PX0-h-.12e-9),Y(y)+5,MU,'center',13,a*.7);
  if(hs(m+40)>.35){const ax=X(PX0+(.15+.5*hs(m*3))*1e-9+.06e-9*Math.sin(T*3+m)),ay=Y(y+.27e-9+.06e-9*Math.cos(T*3.7+m));c.globalAlpha=a*.8;c.strokeStyle=MU;c.lineWidth=1.2;c.beginPath();c.arc(ax,ay,R*.95,0,TAU);c.stroke();c.globalAlpha=1}
  for(let q=0;q<2;q++)dot(X(PX0+(hs(m*7+q)-.3)*1.2e-9+.08e-9*Math.sin(T*6+m+q)),Y(y+hs(m*11+q)*.5e-9),R*.35,GR,a*.6)}
 const bx=X(PX0-h),bx2=X(PX0-h+1e-9),by=Math.max(140,Y(PY0)-H*.26);line([[bx,by],[bx2,by]],O,a,1.2);line([[bx,by-5],[bx,by+5]],O,a,1.2);line([[bx2,by-5],[bx2,by+5]],O,a,1.2);txt('~1 nm',(bx+bx2)/2,by-10,O,'center',13,a)});
N.grid.fr=.5;NL.sort((p,q)=>q.sz-p.sz);
// ---------- visibility ----------
function wpx(n){return n.sz*ppm}
function fin(n){return cl((LG(wpx(n))-1.25)/.9)}
function fout(n){return 1-cl((LG(wpx(n)/W)-1.2)/.6)}
// ---------- camera ----------
function frameOf(id){const n=N[id],nw=narrow(),fx=nw?.86:.5,fy=nw?.34:.52;return{x:n.x,y:n.y,lw:LG(Math.max(n.w/fx,n.h*W/(H*fy))*(n.fr||1))}}
function seg(a,z){return{a,z}}
function flyTo(t){if(!t)return;const a={x:cam.x,y:cam.y,lw:cam.lw};if(RM){Object.assign(cam,t);fly=null;return}
 const w0=10**a.lw,w1=10**t.lw,d=Math.hypot(t.x-a.x,t.y-a.y),segs=[];
 if(d<.45*Math.max(w0,w1))segs.push(seg(a,t));else{const top={x:(a.x+t.x)/2,y:(a.y+t.y)/2,lw:LG(Math.max(w0,w1,d*1.7))};segs.push(seg(a,top),seg(top,t))}
 const dec=segs.reduce((s_,q)=>s_+Math.abs(q.z.lw-q.a.lw),0);fly={segs,dec,t:0,dur:Math.min(6.5,1+.38*dec)}}
function stepFly(dt){if(!fly)return;fly.t+=dt;const u=ease(cl(fly.t/fly.dur));let acc=u*fly.dec,q=fly.segs[0];
 for(const g of fly.segs){const L=Math.abs(g.z.lw-g.a.lw);q=g;if(acc<=L||g===fly.segs[fly.segs.length-1]){const v=L>1e-6?cl(acc/L):u;const lw=g.a.lw+(g.z.lw-g.a.lw)*v,w=10**lw,w0=10**g.a.lw,w1=10**g.z.lw;
  // zoom about the fixed point so the target slides in smoothly however many decades we cross
  const f=Math.abs(w0-w1)>1e-9*Math.max(w0,w1)?(w-w1)/(w0-w1):1-v;cam.x=g.z.x+(g.a.x-g.z.x)*f;cam.y=g.z.y+(g.a.y-g.z.y)*f;cam.lw=lw;break}acc-=L}
 if(fly.t>=fly.dur)fly=null}
function zoomAt(sx,sy,dl){const wx=cam.x+(sx-FX)/ppm,wy=cam.y+(sy-FY)/ppm;cam.lw=cl(cam.lw+dl,-8.8,4.7);const p2=W/10**cam.lw;cam.x=wx-(sx-FX)/p2;cam.y=wy-(sy-FY)/p2;fly=null}
// pinch to zoom on touch screens
cv.addEventListener('touchstart',e=>{if(active&&e.touches.length===2){const[a,z]=e.touches;pinch={d:Math.hypot(a.clientX-z.clientX,a.clientY-z.clientY)}}},{passive:true});
cv.addEventListener('touchmove',e=>{if(!active||e.touches.length!==2||!pinch)return;e.preventDefault();const[a,z]=e.touches,d=Math.hypot(a.clientX-z.clientX,a.clientY-z.clientY);zoomAt((a.clientX+z.clientX)/2,(a.clientY+z.clientY)/2,-LG(d/pinch.d));pinch.d=d;M.dx=M.dy=0},{passive:false});
cv.addEventListener('touchend',e=>{if(e.touches.length<2)pinch=null});
// leaving the scene hands the wheel back
(function watch(){if(active&&SC[s]!==me){active=false;MODE.wheel=false;cv.style.touchAction='';cv.style.cursor='';fly=null;lastB=-1}requestAnimationFrame(watch)})();
function jump(key){if(window.gotoKey)return gotoKey(key);const i=SC.findIndex(q=>q.key===key);if(i<0)return;pos=flat.findIndex(f=>f[0]===i);tb=0;show()}
// ---------- HUD: scale bar, breadcrumbs ----------
function fmt(m){const u=[[1e3,'km'],[1,'m'],[1e-3,'mm'],[1e-6,'µm'],[1e-9,'nm'],[1e-12,'pm']];for(const[v,s_]of u)if(m>=v*.999)return(+(m/v).toPrecision(3))+' '+s_;return m+' m'}
function hud(capTop){const nw=narrow(),x0=L().x,y=nw?capTop-20:H-104;
 // candidate bars at 1,2,5 × 10^n; each fades in log space around a 120 px target so the bar morphs without jumps
 const tgt=nw?90:130,m=tgt/ppm,e=Math.floor(LG(m));const cands=[];for(let d=e-1;d<=e+1;d++)for(const f of[1,2,5])cands.push(f*10**d);
 const wts=cands.map(v=>Math.max(0,1-Math.abs(LG(v*ppm/tgt))/.3)),tot=wts.reduce((p,q)=>p+q,0)||1;
 cands.forEach((v,i)=>{const al=wts[i]/tot;if(al<.02)return;const L_=v*ppm;line([[x0,y],[x0+L_,y]],INK,al,1.5);line([[x0+L_,y-5],[x0+L_,y+5]],INK,al,1.2);txt(fmt(v),x0+L_+8,y+5,MU,'left',13,al,"'JetBrains Mono',monospace")});
 line([[x0,y-5],[x0,y+5]],INK,1,1.2);
 if(!nw)txt('view ≈ '+fmt(10**cam.lw)+' across',x0,y+26,AX,'left',12,1,"'JetBrains Mono',monospace");
 // breadcrumbs: the chain of places that contain the centre of view
 let f=null;for(const n of NL){const w=wpx(n);if(w<W*.18)continue;if(Math.abs(cam.x-n.x)<=n.w*.75&&Math.abs(cam.y-n.y)<=n.h*.75)f=n}
 const chain=[];for(let n=f;n;n=N[n.p])chain.unshift(n);let cx=x0;const cy=nw?y-26:y-30;c.font=`${Math.round(13*(nw?1.1:1.3))}px 'Chakra Petch',sans-serif`;
 const show_=chain.slice(nw?-2:-5);show_.forEach((n,i)=>{const s_=n.lab.replace(/^(one|its|the) /,''),tw=c.measureText(s_).width,col=i===show_.length-1?(n.col===INK?INK:n.col):GR;txt(s_,cx,cy,col,'left',13,.95);hits.push({x0:cx-4,y0:cy-18,x1:cx+tw+4,y1:cy+6,go:n.id});cx+=tw+(i<show_.length-1?26:0);if(i<show_.length-1)txt('›',cx-17,cy,AX,'left',13,1)});
 return f}
// ---------- per-frame ----------
const me={t:'Powers of ten',d(T_){
 const dt=Math.min(.05,Math.max(0,T_-lastT));lastT=T_;const nw=narrow();FX=nw?W*.5:W*.36;FY=nw?H*.36:H*.45;
 if(!active){active=true;MODE.wheel=true;cv.style.touchAction='none';const k0=me.beats[b].cam;if(k0){const t=frameOf(k0);Object.assign(cam,t);if(b===0){cam.lw+=.6;flyTo(frameOf(k0))}}lastB=b}
 if(b!==lastB){lastB=b;const k0=me.beats[b].cam;if(k0)flyTo(frameOf(k0))}
 // input: wheel zooms about the pointer, drag pans, click flies
 if(M.wheel){zoomAt(M.x<0?FX:M.x,M.y<0?FY:M.y,M.wheel*.0012);M.wheel=0}
 if(M.down&&!pinch){if(M.dx||M.dy){cam.x-=M.dx/ppm;cam.y-=M.dy/ppm;drag+=Math.abs(M.dx)+Math.abs(M.dy);fly=null}}else if(!M.down&&!M.click)drag=0;
 M.dx=M.dy=0;stepFly(dt);ppm=W/10**cam.lw;
 // draw the places near this zoom, biggest first
 hits=[];occ=[];const vis=[];for(const n of NL){const w=wpx(n);if(w<2||w>W*70)continue;if(!onS(n.x-n.w/2,n.y-n.h/2,n.x+n.w/2,n.y+n.h/2))continue;const a=fin(n)*fout(n);if(a>.01){n.d(a);vis.push(n)}}
 // labels with leaders, numbers anchored to their object, links into chapters
 const capTop=($('hd').parentElement.getBoundingClientRect().top||H)-12,capL=W-Math.min(440,W-40)-Math.max(20,Math.min(72,W*.05));
 const free=(x,y)=>!(x>capL-10&&y>capTop-10)&&y>(nw?70:96)&&!(y>(nw?capTop-62:H-112)&&x<L().x+340);
 let fo=null;for(const n of vis)if(wpx(n)/W>=.2&&Math.abs(cam.x-n.x)<=n.w*.6&&Math.abs(cam.y-n.y)<=n.h*.6)fo=n;
 const pad=nw?3:5,step=nw?18:24;
 // 1) the focused place's number and chapter links: highest priority, laid out as one block
 if(fo){const n=fo,r=wpx(n)/W,col=n.col,bx0=X(n.x-n.w/2),by1=Y(n.y+n.h/2),na=cl((r-.2)/.12)*(1-cl((r-4)/3));
  if(na>.02&&n.num){const nsz=nw?13:16,chs=(n.ch||[]).map(k_=>SC.find(q=>q.key===k_)).filter(Boolean).slice(0,nw?1:2),lh=nw?22:24;
   const ws=[tw_(n.num,nsz,"'Michroma',sans-serif"),...chs.map(sc=>tw_('→ '+sc.t,13))],bw=Math.max(...ws),bh=(nw?18:22)+chs.length*lh;
   const tx=cl(bx0,L().x,Math.max(L().x,(nw?W-16:capL-20)-bw)),ty0=cl(by1+(nw?24:34),nw?110:130,nw?capTop-108:H*.7);
   for(const dy of[0,step,-step,2*step,-2*step,3*step,4*step]){const ty=ty0+dy,b={x0:tx-pad,y0:ty-(nw?16:20),x1:tx+bw+pad,y1:ty-(nw?16:20)+bh+pad};
    if(!free(tx,ty)||!free(tx,b.y1)||b.y1>H-8||clash(b))continue;claim(b);txt(n.num,tx,ty,col,'left',nsz,na,"'Michroma',sans-serif");
    chs.forEach((sc,i)=>{const s_='→ '+sc.t,yy=ty+(nw?22:26)+i*lh;txt(s_,tx,yy,GR,'left',13,na);hits.push({x0:tx-4,y0:yy-18,x1:tx+ws[i+1]+4,y1:yy+6,ch:sc.key})});break}}}
 // 2) place names with leaders: the focus chain first, then smaller (more specific) places; nudge vertically, else drop
 const chainIds=new Set();for(let q=fo;q;q=N[q.p])chainIds.add(q.id);
 const labs=[];for(const n of vis){const w=wpx(n),r=w/W,la=cl((LG(w)-1.3)/.35)*(1-cl((r-.35)/.3));if(r<.6&&r>.01)hits.push({x0:X(n.x-n.w/2),y0:Y(n.y-n.h/2),x1:X(n.x+n.w/2),y1:Y(n.y+n.h/2),go:n.id,box:1});if(la>.02)labs.push({n,la,pr:(chainIds.has(n.id)?2:0)+la-r*.5})}
 labs.sort((p,q)=>q.pr-p.pr);
 for(const{n,la}of labs){const bx0=X(n.x-n.w/2),by0=Y(n.y-n.h/2),col=n.col,w_=tw_(n.lab,13),hgt=nw?15:18,tx=cl(bx0,nw?10:16,W-w_-(nw?10:16)),ty0=cl(by0-(nw?7:12),nw?84:110,H-20);
  for(const dy of[0,-step,step,-2*step,2*step]){const ty=ty0+dy,b={x0:tx-pad,y0:ty-2-hgt-pad,x1:tx+w_+pad,y1:ty+pad};
   if(ty<(nw?84:110)||ty>H-20||!free(tx,ty)||clash(b))continue;claim(b);line([[bx0,by0],[tx+2,ty+4]],AX,la,1);txt(n.lab,tx,ty-2,col===INK?MU:col,'left',13,la);hits.push({x0:tx-6,y0:ty-24,x1:tx+w_+6,y1:ty+6,go:n.id});break}}
 // vignette, and a dark band under the title so it stays legible over dense levels
 const tg=c.createLinearGradient(0,0,0,H*.2);tg.addColorStop(0,'rgba(0,0,0,.75)');tg.addColorStop(1,'rgba(0,0,0,0)');c.fillStyle=tg;c.fillRect(0,0,W,H*.2);
 const g=c.createRadialGradient(W/2,H/2,Math.min(W,H)*.35,W/2,H/2,Math.hypot(W,H)*.6);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=g;c.fillRect(0,0,W,H);
 hud(capTop);
 // hover cursor and clicks
 const over=hits.find(h_=>!h_.box&&M.x>=h_.x0&&M.x<=h_.x1&&M.y>=h_.y0&&M.y<=h_.y1)||hits.filter(h_=>h_.box&&M.x>=h_.x0&&M.x<=h_.x1&&M.y>=h_.y0&&M.y<=h_.y1).pop();cv.style.cursor=M.down&&drag>4?'grabbing':over?'pointer':'grab';
 if(M.click){const k_=M.click;M.click=null;if(drag<6){const h_=hits.find(q=>!q.box&&k_.x>=q.x0&&k_.x<=q.x1&&k_.y>=q.y0&&k_.y<=q.y1)||hits.filter(q=>q.box&&k_.x>=q.x0&&k_.x<=q.x1&&k_.y>=q.y0&&k_.y<=q.y1).pop();
  if(h_&&h_.ch!==undefined)jump(h_.ch);else if(h_)flyTo(frameOf(h_.go))}drag=0}
},beats:[
 {cam:'grid',i:true,h:'where the swing starts',p:'Start far away. One AI campus draws about 20 MW from the grid, and about 10 MW of that lurches up and down faster than once a second.',e:'P ≈ 20 MW, fast swing ≈ 10 MW',f:['20 MW','one campus'],n:'Scroll or pinch to zoom, drag to pan, click any label to fly there; arrows run the tour. 20 MW and the ~10 MW residual above a 1 Hz split are model results (RESULTS.md). Caveats: the landscape, towns, line routes and site layout are invented scenery.'},
 {cam:'site',i:true,h:'the site',p:'Power arrives at a substation and feeds one data hall. Below the hall sits a buffer yard, and that is where our story will fork.',e:'20 MW in, about 10 MW of it swinging',f:['20 MW','site draw'],n:'Caveats: building sizes are plausible but schematic; the hall-to-yard link is drawn as one feeder with power flowing both ways.'},
 {cam:'hall',i:true,h:'168 racks, one rhythm',p:'The hall holds 168 racks and 11,389 GPUs. They all train one model, so they compute together and pause together. Watch them blink in step.',e:'N = 11,389',f:['11,389','GPUs'],n:'Rack and GPU counts are from rackcaps.md. Each rack swings by about 110 kW. Caveats: the 12 × 14 layout and the 1.2 × 0.6 m rack footprint are schematic.'},
 {cam:'gpu',i:true,h:'one GPU, one square wave',p:'Each GPU computes for about 70% of a step, then waits for the all-reduce. In lockstep the swings add as N·σ; random timing would give only √N·σ.',e:'σ_total = N·σ (synchronised), √N·σ (random)',f:['~70%','compute share'],n:'We looked down into the rack with the lid off: one tray, eight GPUs. The trace drawn on the die is a metaphor for its power draw. Caveats: the step period and ringing are illustrative; only the ~70% duty comes from the brief.'},
 {cam:'yard',i:true,h:'the fork',p:'That swing has to land somewhere. We can park it in a magnetic field (green), with SMES, superconducting magnetic energy storage: a cold coil whose current circles without loss. Or we can park it in a layer of ions on carbon (orange), in a supercapacitor.',e:'store ≈ 10 MW for under a second, millions of times',f:['two','ways to buffer'],n:'Two branches from here: the SMES cryostat and the supercap cabinet. Caveats: the yard layout, cryostat size and cabinet size are schematic; the design does not set them.'},
 {cam:'coil',i:true,h:'store it in a field',p:'Inside the cryostat sits the SMES coil: superconducting tape wound into a solenoid and held at 20 K. Current circles through it, and the energy sits in the field it makes. How much it holds comes later.',e:'E = ½ L I²',f:['20 K','coil temperature'],n:'The winding box (bore 0.525 m, outer radius 1.42 m, height 0.55 m) is the 20 MW headline design (ws_headline central, re-optimised with voltage costs; live/headline_design.py). Energy, field and current are held back for the field scene. The cold vessel is the model\'s cryostat box, 0.15 m clear of the winding (archs.py). Caveats: the outer vacuum vessel, the cryocooler and the per-tape turn and pancake pitch in the zoom are schematic (the model winds cables of parallel tapes, about 22 turns per pancake); field lines are qualitative.'},
 {cam:'lattice',i:true,h:'inside the tape',p:'Zoom into one turn of 4 mm tape, then its 1.5 µm superconducting layer of REBCO, a ceramic of rare earth, barium, copper and oxygen. Below about 90 K it superconducts, and we run it at 20 K.',e:'Tc ≈ 90 K, run at 20 K',f:['1.5 µm','superconducting layer'],n:'Tape layers (copper, silver, REBCO, buffer, Hastelloy) use typical commercial thicknesses from textbooks; the project does not set them. YBCO cell c ≈ 1.17 nm, a ≈ 0.39 nm, Tc ≈ 90 K, ξ ≈ 1.5 nm are textbook. Caveats: Cooper pairs are drawn as orbiting dots, which is a cartoon; AC losses and cryocooler power are small but real and are in the model.'},
 {cam:'pore',i:true,h:'or store it at a surface',p:'A supercap holds charge as ions packed about 1 nm from carbon walls, inside pores far too small to see. What that does to the cell over years comes later.',e:'C ≈ ε A / d, with d ≈ 1 nm',f:['~1 nm','double layer'],n:'Path: cabinet, one cell (jelly roll), electrode, carbon particle, pore network, one slit pore. 2.7 V, 100 µm carbon, ~8 µm particles, graphite 0.335 nm spacing and the ~1 nm double layer are textbook. Caveats: ion sizes and positions are schematic.'},
 {cam:null,i:true,h:'now wander',p:'Scroll or pinch to zoom, drag to pan, and click a label to fly there. Each place links into its chapter, and c opens the full map.',e:'',f:['explore','scroll · drag · click'],n:'Free exploration. The links under each number jump to that place’s chapter. Caveats: anything sized in the notes as schematic stays schematic here.'}]};
// The zoom world is no longer a scene (the opener at -1 is 01a-drag-swing.js); core keeps ZW.render for act transits.
void me;
// render(from,to,u): draw the world only (no labels, no input) on a log-zoom path between two places, u 0..1.
// Core uses it as the act-boundary transit: out from one place, through the scales, into the next.
function render(from,to,u){const a=frameOf(from),z=frameOf(to),sv={...cam},sfx=FX,sfy=FY,sp=ppm,top=Math.max(a.lw,z.lw,LG(Math.hypot(a.x-z.x,a.y-z.y)*1.7||1));
 const e=ease(u),up=top-a.lw,dn=top-z.lw,L_=up+dn||1,acc=e*L_;
 if(acc<=up){const v=up?acc/up:1,lw=a.lw+up*v;const w=10**lw,w0=10**a.lw,w1=10**top,f=w1>w0?(w-w1)/(w0-w1):0;cam={x:(a.x+z.x)/2+(a.x-(a.x+z.x)/2)*f,y:(a.y+z.y)/2+(a.y-(a.y+z.y)/2)*f,lw}}
 else{const v=dn?(acc-up)/dn:1,lw=top-dn*v;const w=10**lw,w0=10**top,w1=10**z.lw,f=w0>w1?(w-w1)/(w0-w1):0;cam={x:z.x+((a.x+z.x)/2-z.x)*f,y:z.y+((a.y+z.y)/2-z.y)*f,lw}}
 FX=W/2;FY=H/2;ppm=W/10**cam.lw;occ=[];hits=[];
 for(const n of NL){const w=wpx(n);if(w<2||w>W*70)continue;if(!onS(n.x-n.w/2,n.y-n.h/2,n.x+n.w/2,n.y+n.h/2))continue;const al=fin(n)*fout(n);if(al>.01)n.d(al)}
 const lw=cam.lw;cam=sv;FX=sfx;FY=sfy;ppm=sp;return fmt(10**lw)}
window.ZW={cam:()=>cam,fly:()=>fly,flyTo:id=>flyTo(frameOf(id)),N,render};
})();
