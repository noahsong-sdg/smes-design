// Scene 6: chopper. Registers itself with scene(index, spec).
// Asymmetric half bridge: S1 (+rail to A), D1 (−rail up to A), S2 (B to −rail), D2 (B up to +rail).
// Coil from A to B. Current always flows A→B; only the voltage across it changes sign.
(()=>{

// stage: the free area left of the caption panel and below the title
function chS(){const n=narrow();if(n)return{n,x:20,y:H*.2,w:W-40,h:H*.4};const x=Math.max(40,W*.06);return{n,x,y:H*.18,w:Math.min(W-500-x-30,W*.6),h:H*.7}}
function chVig(s,a){glow(s.x+s.w*.5,s.y+s.h*.45,Math.max(s.w,s.h)*.75,'rgba(150,175,165,.07)',a)}
function chLab(str,x,y,tx,ty,col,a,al='left'){line([[x,y],[tx,ty]],'#5b615e',a,1);txt(str,tx+(al==='left'?4:-4),ty+4,col,al,13,a)}
// a big pseudo-3D coil along x: depth-cued windings, end flanges, current packets on the winding, field glow in the bore
function chCoil(cx,cy,half,R,turns,a,T,fill,spd){const NP=turns*28,P=(x,y,z)=>pr(x,y,z,cx,cy,half,.0,.35),r=R/half,hel=[];
 for(let i=0;i<=NP;i++){const u=i/NP,th=u*turns*6.2832;hel.push(P(u*2-1,Math.cos(th)*r,Math.sin(th)*r))}
 c.globalAlpha=a*.5;c.fillStyle='rgba(170,190,180,.12)';c.beginPath();c.ellipse(cx,cy+R*1.9,half*1.1,R*.3,0,0,6.283);c.fill();c.globalAlpha=1;
 glow(cx,cy,half*.9*(.6+.4*fill),'rgba(61,255,154,.22)',a*fill);
 for(let i=1;i<=NP;i++){const f=hel[i][2]<0;if(!f)line([hel[i-1],hel[i]],INK,a*.22,1)}
 for(const e of[-1,1]){const ring=[];for(let j=0;j<=40;j++){const th=j/40*6.2832;ring.push(P(e*1.02,Math.cos(th)*r*1.15,Math.sin(th)*r*1.15))}line(ring,'#8a908d',a*.6,1.2)}
 for(let i=1;i<=NP;i++){const f=hel[i][2]<0;if(f)line([hel[i-1],hel[i]],INK,a*.9,1.6)}
 for(let q=0;q<turns*2;q++){const u=((T*spd+q/(turns*2))%1),p=hel[Math.floor(u*NP)];if(p[2]<0)dot(p[0],p[1],2.2,G,a*.9)}
 return hel}
// ---- beat 4: live chopper (SIM.chop). L = 6.35 H on a 7.17 kV bus. D and f on knobs; the ripple is measured from the
// simulated sawtooth and compared with 2V·D(1−D)/(L·f) (the coil sees ±V). Each switch position is a stack of two devices, so the
// current always crosses four device drops, as in the cost scene.
const IMAX=4070,IMIN=2690;   // A: I_max and s_min 0.661 × I_max
const cl6={st:SIM.chopInit({L:6.35,V:7170,I:4070}),D:.5,f:1000,last:-1};
function chLive(T){const S_=chS(),n=S_.n,a=k(4,0,1),dt=cl6.last<0?0:Math.min(.05,T-cl6.last);cl6.last=T;
 const st=cl6.st;SIM.chop(st,cl6.D,cl6.f,dt);if(st.I>IMAX){st.I=IMAX}if(st.I<IMIN){st.I=IMIN}
 // zoom: three switching periods, simulated on a copy of the state. The ripple is measured over the last period after
 // subtracting the straight line from its first to its last sample (the net charge or discharge ramp), so max − min
 // is the ripple alone and matches 2V·D(1−D)/(L·f) at any D.
 const cp={...st},NPt=360,per=1/cl6.f,pts=[],vs=[],P0=NPt*2/3;let r0=0,r1=0;for(let i=0;i<NPt;i++){SIM.chop(cp,cl6.D,cl6.f,3*per/NPt);pts.push(cp.I);vs.push(cp.on?1:-1)}
 r0=pts[P0-1];r1=pts[NPt-1];let mn=1e9,mx=-1e9;const det=[];for(let i=P0-1;i<NPt;i++){const u=(i-(P0-1))/(NPt-P0),v=pts[i]-(r0+(r1-r0)*u);mn=Math.min(mn,v);mx=Math.max(mx,v)}
 const slope=(r1-r0)/(NPt-P0),dIm=mx-mn,dIf=2*7170*cl6.D*(1-cl6.D)/(6.35*cl6.f);
 const x0=S_.x+(n?20:40),w=n?S_.w-30:Math.min(S_.w-60,520),y0=S_.y+(n?20:40),h=n?50:80;
 txt('coil voltage and current, three switching periods',x0,y0-12,INK,'left',13,a);
 line(vs.map((v,i)=>[x0+i/NPt*w,y0+h*.25-v*h*.2]),GR,a,1.2);txt('±7.2 kV',x0-8,y0+h*.25+4,AX,'right',13,a);
 // current trace, detrended and zoomed so the ripple fills the panel: full height = 1/0.9 of the measured ripple
 const iy=y0+h*.6,ih=h*.8,sp=Math.max(dIm,1e-9),mid=i=>pts[P0-1]+slope*(i-(P0-1));let dm=0;for(let i=0;i<NPt;i++)dm+=pts[i]-mid(i);dm/=NPt;
 line(pts.map((v,i)=>[x0+i/NPt*w,iy+ih/2-(v-mid(i)-dm)/sp*ih*.45]),G,a,1.6);line([[x0,iy],[x0,iy+ih]],AX,a,1);
 txt('I',x0-8,iy+ih/2+4,G,'right',13,a);
 const ty=iy+ih+(n?34:42),M="'JetBrains Mono',monospace";
 txt('ripple ΔI = '+dIm.toFixed(3)+' A',x0,ty,G,'left',n?13:15,a,M);
 // device stacks: S1, D2 above, D1, S2 below; the conducting pair lights up
 const dy=ty+(n?44:60),dw=n?16:20,on=st.on;
 [['S1',on],['D2',!on],['D1',!on],['S2',on]].forEach(([l,cnd],i)=>{const bx=x0+i*(n?60:90);for(let j=0;j<2;j++){c.globalAlpha=a*(cnd?.9:.35);c.strokeStyle=cnd?G:GR;c.lineWidth=1.2;c.strokeRect(bx,dy+j*(dw+4),dw,dw);c.globalAlpha=1}txt(l,bx+dw+6,dy+dw+8,cnd?G:GR,'left',13,a)});
 const ky=dy+2*(dw+4)+(n?30:40),kw=n?(S_.w-40)/2-8:200;
GAP.knob('chF',{x:x0,y:ky,w:kw,label:'switching',min:100,max:20000,log:true,get:()=>cl6.f,set:v=>cl6.f=Math.round(v),fmt:v=>(v/1000).toFixed(2)+' kHz',a});
 GAP.knob('chC',{k:'chop',x:x0+kw+(n?12:30),y:ky,w:kw,a});
 if(AUD.on)AUD.tone('chPwm',{f:cl(cl6.f/8,60,2500),g:.03+.05*cl(dIf/2),type:'square'})}
let lastT=-1,I=.55,hist=[],lastBeat=-1;
// ledger: the chopper $/kVA knob moves LIVE.chop live; on release it is committed as a ledger entry
let chSent=LIVE.x.chop;function chCommit(){const v=LIVE.x.chop;if(Math.abs(v-chSent)<1e-6||!window.LEDGER)return;chSent=v;if(Math.abs(v-LIVE.x0.chop)<.05){LEDGER.clear('chop.price');return}
 LEDGER.set('chop.price',{x:{chop:v},label:'chopper at $'+v.toFixed(0)+'/kVA (29 MVA)',scene:9})}
addEventListener('pointerup',chCommit);addEventListener('keyup',chCommit);
const HN=300,GR='#8a908d',AX='#5b615e'; // samples kept (5 s at 60 Hz)

// switching state for this beat: 1 = both switches on (+V), 0 = both off (−V)
function duty(T){return b===2?.5:b===3?.5+.42*Math.sin(T*.45):b===0?1:0}
function sw(T){
 if(b===0)return I<.98?1:(T*2%1)<.5?1:0;
 if(b===1)return I>.3?0:(T*2%1)<.5?1:0;
 const f=b===2?.9:1.4;return (T*f%1)<duty(T)?1:0}

function polyLen(p){const d=[0];for(let i=1;i<p.length;i++)d.push(d[i-1]+Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1]));return d}
function at(p,d,s){const L=d[d.length-1];s=((s%L)+L)%L;let i=1;while(i<d.length-1&&d[i]<s)i++;const t=(s-d[i-1])/((d[i]-d[i-1])||1);return[mix(p[i-1][0],p[i][0],t),mix(p[i-1][1],p[i][1],t)]}

function knife(x,y1,y2,on,lbl,n){ // vertical knife switch between y1(top) and y2(bottom)
 const g=(y2-y1)*.3,ym=(y1+y2)/2,a=on?0:.55,len=g*1.15;
 line([[x,y1],[x,ym-g/2]],INK,1,1.6);line([[x,ym+g/2],[x,y2]],INK,1,1.6);
 dot(x,ym-g/2,3,INK);dot(x,ym+g/2,3,INK);
 line([[x,ym+g/2],[x+Math.sin(a)*len,ym+g/2-Math.cos(a)*len]],on?G:GR,1,2);
 txt(lbl,x-12,ym+4,on?G:GR,'right',13)}
function diode(x,y1,y2,cond,lbl,n){ // points up: anode below, cathode above
 const ym=(y1+y2)/2,s=n?7:9,col=cond?G:GR;
 line([[x,y1],[x,ym-s]],INK,1,1.6);line([[x,ym+s],[x,y2]],INK,1,1.6);
 c.fillStyle=cond?'rgba(61,255,154,.18)':'#000';c.strokeStyle=col;c.lineWidth=1.8;c.beginPath();c.moveTo(x-s,ym+s);c.lineTo(x+s,ym+s);c.lineTo(x,ym-s);c.closePath();c.fill();c.stroke();
 line([[x-s,ym-s],[x+s,ym-s]],col,1,2.2);
 txt(lbl,x-12,ym+4,cond?G:GR,'right',13)}

function trace(x,y,w,h,arr,col,lbl,lo,hi,step,n){
 line([[x,y+h],[x+w,y+h]],AX,1,1);line([[x,y],[x,y+h]],AX,1,1);
 txt(lbl,x-8,y+h*.5+4,col===G?G:GR,'right',13);
 c.strokeStyle=col;c.lineWidth=1.5;c.beginPath();
 for(let i=0;i<arr.length;i++){const xx=x+w*i/(HN-1),yy=y+h-(cl((arr[i]-lo)/(hi-lo)))*h;
  if(i===0)c.moveTo(xx,yy);else if(step&&arr[i]!==arr[i-1]){const yp=y+h-(cl((arr[i-1]-lo)/(hi-lo)))*h;c.lineTo(xx,yp);c.lineTo(xx,yy)}else c.lineTo(xx,yy)}
 c.stroke();if(arr.length)dot(x+w*(arr.length-1)/(HN-1),y+h-cl((arr[arr.length-1]-lo)/(hi-lo))*h,3,col)}

function draw(T){if(b===4){chLive(T);return}
 const n=narrow(),dt=lastT<0?0:Math.min(.05,T-lastT);lastT=T;
 if(b!==lastBeat){if(b===0&&tb<.5)I=.32;if(b===1&&tb<.5)I=.98;lastBeat=b}
 const s=sw(T),v=2*s-1;
 I=cl(I+v*.17*dt,.2,1); // never reaches zero: current does not reverse
 hist.push([v,I,I*I]);if(hist.length>HN)hist.shift();

 // layout
 const S_=chS(),x0=S_.x+(n?8:0),w=S_.w-(n?8:0),Yt=S_.y+(n?40:60),ch=n?H*.14:S_.h*.36,Yb=Yt+ch,Ym=(Yt+Yb)/2;chVig(S_,1);
 const Xc=x0+(n?10:20),X1=x0+w*.34,X2=x0+w*.92,a0=k(0,0,1.2);
 // DC bus capacitor
 line([[Xc,Yt],[Xc,Ym-6]],INK,a0,1.6);line([[Xc,Ym+6],[Xc,Yb]],INK,a0,1.6);
 line([[Xc-16,Ym-6],[Xc+16,Ym-6]],INK,a0,2.4);line([[Xc-16,Ym+6],[Xc+16,Ym+6]],INK,a0,2.4);
 txt('+',Xc+20,Yt+16,GR,'left',14,a0);txt('−',Xc+20,Yb-6,GR,'left',14,a0);
 if(b===0)txt('DC bus',Xc-4,Yt-14,GR,'left',13,a0);
 // rails
 line([[Xc,Yt],[X2,Yt]],INK,a0,1.6);line([[Xc,Yb],[X2,Yb]],INK,a0,1.6);
 c.globalAlpha=a0;
 knife(X1,Yt,Ym,s===1,'S1',n);diode(X1,Ym,Yb,s===0,'D1',n);
 diode(X2,Yt,Ym,s===0,'D2',n);knife(X2,Ym,Yb,s===1,'S2',n);
 c.globalAlpha=1;
 dot(X1,Ym,3.5,INK,a0);dot(X2,Ym,3.5,INK,a0);

 // coil: horizontal helix A→B, pseudo-3D
 const cA=X1+(n?14:24),cB=X2-(n?14:24),R=ch*.16,turns=n?7:10,NP=turns*24,sc=(cB-cA)/2,cx=(cA+cB)/2;
 const hel=[];for(let i=0;i<=NP;i++){const u=i/NP,th=u*turns*6.2832,p=pr((u*2-1),Math.cos(th)*R/sc,Math.sin(th)*R/sc,cx,Ym,sc,0,.35);hel.push(p)}
 line([[X1,Ym],[hel[0][0],hel[0][1]]],INK,a0,1.6);line([[hel[NP][0],hel[NP][1]],[X2,Ym]],INK,a0,1.6);
 for(let i=1;i<=NP;i++){const z=hel[i][2],front=z<0;line([hel[i-1],hel[i]],INK,a0*(front?.85:.25),front?1.5:1)}
 glow(cx,Ym,sc*.8,'rgba(61,255,154,.2)',a0*I*I);c.globalAlpha=a0*.5;c.fillStyle='rgba(170,190,180,.1)';c.beginPath();c.ellipse(cx,Ym+R*2.2,sc*.9,R*.3,0,0,6.283);c.fill();c.globalAlpha=1;
 if(b===0)txt('coil, L ≈ 6.35 H',cx,Ym+R+(n?20:30),GR,'center',13,a0);

 // current packets: loop path depends on state
 const pOn=[[Xc,Yt],[X1,Yt],[X1,Ym],...hel.filter((_,i)=>i%4===0).map(p=>[p[0],p[1]]),[X2,Ym],[X2,Yb],[Xc,Yb],[Xc,Yt]];
 const pOff=[[Xc,Yb],[X1,Yb],[X1,Ym],...hel.filter((_,i)=>i%4===0).map(p=>[p[0],p[1]]),[X2,Ym],[X2,Yt],[Xc,Yt],[Xc,Yb]];
 const path=s?pOn:pOff,d=polyLen(path),Lp=d[d.length-1],np=n?22:36,ph=(T*(60+120*I))%Lp;
 for(let q=0;q<np;q++){const [px,py]=at(path,d,ph+q*Lp/np);dot(px,py,n?1.8:2.2,G,a0*.9)}
 // direction label on coil
 arrow(cx-30,Ym-R-(n?12:18),cx+30,Ym-R-(n?12:18),GR,a0,1.2);
 if(b<=1)txt('I, always this way',cx,Ym-R-(n?18:26),INK,'center',13,a0);

 // state banner
 const big=n?13:16;
 txt(s?'+V across the coil: energy in':'−V across the coil: energy out',x0,Yt-(n?34:40),INK,'left',big,a0);

 // energy flow arrow between bus and coil (below rail)
 const ex1=Xc+30,ex2=X1-20,ey=Yb+(n?20:26);
 if(s)arrow(ex1,ey,ex2,ey,GR,a0,1.2);else arrow(ex2,ey,ex1,ey,GR,a0,1.2);

 // traces
 const tx=x0+(n?30:60),tw=w-(n?30:60),ty=Yb+(n?40:56),th=n?16:Math.max(26,Math.min(44,(S_.y+S_.h-ty-90)/3-12)),gap=n?7:12,a1=b>=1?1:k(0,1.5,3);
 if(a1>0){c.globalAlpha=a1;
  trace(tx,ty,tw,th,hist.map(h=>h[0]),GR,'V',-1.2,1.2,true,n);
  trace(tx,ty+th+gap,tw,th,hist.map(h=>h[1]),INK,'I',0,1.05,false,n);
  trace(tx,ty+2*(th+gap),tw,th,hist.map(h=>h[2]),G,'E ∝ I²',0,1.05,false,n);
  c.globalAlpha=1}

 // duty cycle and average power (beats 3,4)
 const a2=b>=3?1:k(2,.5,2);
 if(a2>0){const Dv=duty(T),mx=tx,my=ty+3*th+2*gap+(n?36:46),mw=Math.min(tw,n?W-90:300),mh=8;
  c.globalAlpha=a2;
  if(b===2)txt('one switching period',mx,my-8,GR,'left',13);
  c.fillStyle=G;c.globalAlpha=a2*.7;c.fillRect(mx,my,mw*Dv,mh);c.fillStyle=AX;c.fillRect(mx+mw*Dv,my,mw*(1-Dv),mh);c.globalAlpha=a2;
  const Pv=2*Dv-1;txt('D = '+Dv.toFixed(2)+'    P̄ = '+(Pv>=0?'+':'−')+Math.abs(Pv).toFixed(2)+' V·I',mx,my+mh+24,INK,'left',n?13:15);
  c.globalAlpha=1}
}

scene(9,{t:'The chopper',d:draw,beats:[
 {h:'close both switches: charge',p:'In act II the chopper price swung the gap more than any other converter quote. Here is what it does. The coil sits between two legs on the DC bus. Close S1 and S2, and the whole bus voltage lands across it, so the current climbs and energy flows in.',e:'V = L · dI/dt',f:['+V','across the coil'],n:'Asymmetric half bridge: S1 and D1 form one leg, D2 and S2 the other. Current path: bus + → S1 → coil → S2 → bus −.'},
 {h:'open them: discharge',p:'The coil current cannot just stop. It finds the two diodes and pushes back into the bus, so the coil now sees −V while the current keeps its direction.',e:'P = V · I < 0',f:['−V','same I'],n:'The current keeps its direction while the voltage flips, and energy flows back out. Path: bus − → D1 → coil → D2 → bus +. The current never reverses; only V does, which is why a converter for one current direction is enough.'},
 {h:'switch fast',p:'Now flick between the two states many times a second. The voltage becomes a square wave and the current a gentle sawtooth that never touches zero.',e:'Ī changes only with the average voltage',f:['4.07 kA','never reverses'],n:'Caveats: the animation runs at about 1 Hz so we can see it, while the real converter switches at kilohertz; the ripple is exaggerated.'},
 {h:'duty cycle sets the power',p:'The fraction of time the switches spend closed, D, sets the average. Above one half the coil charges, below it discharges, and at one half it holds. The buffer must deliver 18.95 MW even at the lowest current, s = 0.661 of full, so the chopper is rated about 29 MVA.',e:'P̄ = V · I · (2D − 1)',f:['D','sets P̄'],n:'Rating: P / s_min = 18.95 MW / 0.661 = 28.6 MVA, close to V · I_max = 7.17 kV × 4.07 kA = 29.2 MVA (headline design: ws_headline central re-optimisation with voltage costs in the objective, live/headline_design.py). The catch is that the switches carry the full kiloamp current the whole time. Continuous kiloamp conduction is why the chopper is a big share of the SMES cost.'},
 {h:'run the chopper',i:true,p:'Now it is live. Drag the switching frequency. The ripple on the current is tiny, because 6.35 henries resist any fast change, and it shrinks as we switch faster. The price is the loss: the current always flows through four semiconductor drops of about 2.6 V, and at 3.39 kA, the coil current averaged over a cycle (rms), that is 4 × 2.6 V × 3.39 kA ≈ 35 kW, all day, every day. Drag the chopper price and release to send it to your ledger.',e:'ΔI = 2V · D(1 − D) / (L · f)',f:['4','drops in the path'],n:'Live: SIM.chop integrates L dI/dt = ±V with exact PWM edges, L = 6.35 H, V = 7.17 kV; the current is held between 2.69 and 4.07 kA (s_min = 0.661). The ripple is measured over the last of three simulated periods after subtracting the straight line from its first to its last sample (the net ramp when D ≠ ½), and printed as the readout; it matches 2V·D(1−D)/(L·f). The duty cycle is held at its default here (beat 3 sweeps it). The current trace is detrended and zoomed so the ripple fills the panel (panel height about 1.1 × the ripple). The three traces in earlier beats cover the last 5 s. The factor 2 is because this bridge swings the coil between +V and −V; the textbook V·D(1−D)/(L·f) is for a converter switching between V and 0. Each switch position is drawn as two series devices, so four drops carry the current at every instant, matching n_drop = 2 × ceil(7.17 kV / device rating) = 4 in the cost scene. The second knob is the chopper price in $/kVA and moves the gap meter. Sound: the PWM frequency divided by 8. Caveats: the device count per position is a drawing of the four series drops; the model gives n_drop = 4 for the whole path and no count for each leg.'}
]});
})();
