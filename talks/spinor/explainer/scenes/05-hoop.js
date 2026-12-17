// Scene 5: the field pushes the winding outward; steel holds it; virial floor. Registers itself with scene(index, spec).
(()=>{
const TAU=6.2832,SEG=96,NR=4,NA=48;
const ring=[...Array(SEG+1)].map((_,i)=>[Math.cos(i/SEG*TAU),Math.sin(i/SEG*TAU)]);
// winding cross-section: NR layers x NA conductors around the bore (top view of the solenoid)
const CON=[];for(let l=0;l<NR;l++)for(let a=0;a<NA;a++){const th=(a+(l%2)*.5)/NA*TAU;CON.push([1+l*.045,th])}
// B inside the bore: arrows pointing out of the page, drawn as dots in a grid
const BG=[];for(let x=-.8;x<=.81;x+=.2)for(let y=-.8;y<=.81;y+=.2)if(x*x+y*y<.7)BG.push([x,y]);
function sceneHoop(T){if(b===4){hpSN(T);return}const n=narrow(),f=k(0,0,2),pp=k(1,0,1.5),st=k(2,0,2.5),v=k(3,0,3),fa=k(4,0,1),
 R=n?Math.min(W*.22,H*.1):Math.min(W*.17,H*.25)*(1-.15*v),cx=W*(n?.5:mix(.3,.25,v)),cy=H*(n?.29:.53),
 tilt=.95,P2=(x,y,z=0)=>pr(x,z,y,cx,cy,R,0,tilt);
 // how far the winding would bulge without steel, then pulled back as steel takes load
 const free=f*(1-st)*.07,hold=st*.006;
 const rw=1+free+hold;
 const GR='#8a908d',AX='#5b615e',ST='#b7bdba';
 const lab=(px,py,lx,ly,str,a,al='left')=>{if(a<=0)return;line([[px,py],[lx,ly]],GR,a,1);dot(px,py,1.8,INK,a);txt(str,lx+(al==='left'?4:-4),ly+4,INK,al,13,a)};
 // bore field: B along the axis (out of the page), small rings with centre dots
 for(const[x,y]of BG){const q=P2(x,y);dot(q[0],q[1],1.3,GR,.3+.5*f)}
 // steel band (beat 2+)
 if(st>0){const ri=rw+.26;for(const r of[ri,ri+.06]){const rp=ring.map(([cs,sn])=>P2(r*cs,r*sn));line(rp,ST,st*.1,5);line(rp,ST,st*.9,1.6)}
  for(let i=0;i<6;i++){const th=i/6*TAU+.26,r=ri+.2,a=P2(r*Math.cos(th-.12),r*Math.sin(th-.12)),z=P2(r*Math.cos(th+.12),r*Math.sin(th+.12)),m=P2(r*Math.cos(th),r*Math.sin(th));arrow(m[0],m[1],a[0],a[1],GR,st*.7,1);arrow(m[0],m[1],z[0],z[1],GR,st*.7,1)}}
 // conductors with current flowing around
 for(const[r0,th0]of CON){const q=P2(r0*rw*Math.cos(th0),r0*rw*Math.sin(th0));dot(q[0],q[1],1.6,INK,.7)}
 for(let i=0;i<20;i++){const th=(i/20+T*.04)%1*TAU,q=P2(1.07*rw*Math.cos(th),1.07*rw*Math.sin(th));dot(q[0],q[1],1.4,INK,.9)}
 // J x B force: radial arrows outward from the winding
 if(f>0){const L0=.22*(1-.55*st);for(let i=0;i<16;i++){const th=i/16*TAU+.1,r1=1.18*rw,r2=r1+L0,
   a=P2(r1*Math.cos(th),r1*Math.sin(th)),z=P2(r2*Math.cos(th),r2*Math.sin(th));arrow(a[0],a[1],z[0],z[1],O,f*(1-.4*st),1.5)}}
 const lx=n?cx-R*1.4:cx+R*1.75;
 if(b===0&&f>0){const c0=P2(.2,-.25),fa=P2(1.3*Math.cos(-.4),1.3*Math.sin(-.4));
  lab(c0[0],c0[1],n?cx-R*.4:lx,cy-R*.95,'field B, along the axis',f);lab(fa[0],fa[1],n?cx+R*.2:lx,cy+R*.15,'outward force, J × B',f)}
 if(b===2&&st>0){const q=P2((rw+.29)*Math.cos(-.5),(rw+.29)*Math.sin(-.5));lab(q[0],q[1],n?cx:lx,n?cy-R*1.1:cy-R*.4,'steel band in tension',st)}
 // beat 3: virial floor vs design, a small bar chart
 hpPress(n,cx,cy,R,P2,pp*(1-st),T);const vA=v*(1-fa);
 if(vA>0){const v=vA,bx=n?36:cx+R*1.8,by=n?H*.44:H*.3,bw=n?W-90:Math.min(W*.27,340),bh=n?12:22,des=5.65,floor=.83,
   cnt=cl(v*1.2),fl=floor*cnt,ds=des*cl(v*1.2-.2),X=m=>bx+bw*m/6;
  txt('steel mass',bx,by-14,INK,'left',13,v);
  line([[bx,by],[bx,by+bh*2+30]],AX,v,1);line([[bx,by+bh*2+30],[bx+bw,by+bh*2+30]],AX,v,1);
  [0,2,4,6].forEach(t=>txt(t,X(t),by+bh*2+48,AX,'center',13,v));txt('tonnes',bx+bw,by+bh*2+66,GR,'right',13,v);
  c.globalAlpha=v;c.fillStyle=O;c.fillRect(bx,by+8,X(fl)-bx,bh);c.fillStyle=ST;c.fillRect(bx,by+18+bh,X(ds)-bx,bh);c.globalAlpha=1;
  txt('virial floor '+fl.toFixed(2),X(fl)+6,by+8+bh-3,O,'left',13,v);txt('our design '+ds.toFixed(1),n?X(ds)-6:X(ds)+6,by+18+2*bh-3,n?'#000':INK,n?'right':'left',13,v)}}

const hpStep=(bt,i)=>b>bt?1:b<bt?0:cl((tb-.3-.55*i)/.6),MONO="'JetBrains Mono',monospace";
// a label with a dark backing so it reads on top of the drawing it names
function hpTag(str,x,y,col,sz,a,al='center'){if(a<=0)return;const s2=Math.round(sz*(W<700?1.1:1.3));c.font=`${s2}px ${MONO}`;const w=c.measureText(str).width,x0=al==='center'?x-w/2:al==='right'?x-w:x;
 c.globalAlpha=a*.72;c.fillStyle='#000';c.fillRect(x0-6,y-s2*.85,w+12,s2*1.25);c.globalAlpha=1;txt(str,x,y,col,al,sz,a,MONO)}
function hpPress(n,cx,cy,R,P2,a,T){if(a<=0)return;const e=i=>a*hpStep(1,i),GR='#8a908d';
 // pressure pulses: rings expanding from the winding outward, cause then effect
 for(let j=0;j<3;j++){const u=(T*.35+j/3)%1,r=1.2+.35*u;line(ring.map(([cs,sn])=>P2(r*cs,r*sn)),O,a*.35*(1-u),1)}
 // the pressure lives in the bore field
 const c0=P2(0,0);hpTag('p = B²/2μ₀',c0[0],c0[1]-(n?8:12),O,n?13:15,e(0));hpTag('≈ 21 MPa ≈ 210 atm',c0[0],c0[1]+(n?12:18),INK,n?12:13,e(1));
 // r: a radius drawn from the axis to the winding
 const th=2.4,rp=P2(Math.cos(th),Math.sin(th));line([c0,rp],INK,e(2)*.8,1);const rm=P2(.78*Math.cos(th),.78*Math.sin(th));hpTag('r',rm[0],rm[1]-6,INK,n?13:15,e(2));
 // t: the winding build, and the hoop stress that runs around it
 const t0=P2(1.0*Math.cos(-.5),1.0*Math.sin(-.5)),t1=P2(1.14*Math.cos(-.5),1.14*Math.sin(-.5));line([t0,t1],INK,e(3),2);
 const lx=n?cx:cx+R*1.75,ly=n?cy+R*.95:cy-R*.7;line([t1,[lx-4,ly-6]],GR,e(3),1);hpTag('σ = p·r/t ≈ 23 MPa',lx,ly,O,n?13:15,e(3),n?'center':'left');
}
// ---- beat 4: S-N fatigue with Miner's sum. Peak hoop stress scales as 1/steel mass from the 110 MPa average at 5.65 t.
// Duty A, the model's design basis: 5×10⁶ full-depth cycles a year for 20 years, energy 25 % → 100 % (s_min = 0.5).
// Duty B: rainflow cycles of the stored energy under the modelled S1 trace (1 Hz split), scaled from 20 s to 20 years.
const SN=dS=>dS>=93.6?2e6*(160/dS)**3:1e7*(93.6/dS)**22;          // IIW FAT 160, slope 3 then 22 past 10⁷ (model.py iiw_allow)
const hpRF=(()=>{const t=SIM.trace('S1');if(!t)return[];const x=t.hi,dt=1/t.hi_hz,a=1-Math.exp(-2*Math.PI*dt),y=Float64Array.from(x);
 for(let p=0;p<2;p++){let s=y[0];for(let i=0;i<y.length;i++){s+=a*(y[i]-s);y[i]=s}s=y[y.length-1];for(let i=y.length-1;i>=0;i--){s+=a*(y[i]-s);y[i]=s}}
 let e=0,mx=-1e9;const E=[];for(let i=0;i<x.length;i++){e-=(x[i]-y[i])*dt;E.push(e);mx=Math.max(mx,e)}
 return SIM.rainflow(E.map(v=>52.6-(mx-v)))})(),SC20=20*3.156e7/20,NDES=5e6*20;
const hp={m:5.65,sent:5.65,dirty:false},SMIN=.661,SR=1-SMIN*SMIN,SPK=160*Math.cbrt(.2)*Math.pow(.1,1/22)/SR;   // peak stress at 5.65 t: the model's fatigue allowable iiw_allow(1e8)/(1 - s_min²) at the headline s_min 0.661 (archs.py), assumed active at the design
function hpSN(T){const n=narrow(),{x:gx,w}=L(),a=k(4,0,1),GR='#8a908d',AX='#5b615e',MONO="'JetBrains Mono',monospace";
 const s55=SPK*5.65/hp.m,dA=s55*SR,DA=NDES/SN(dA);let DB=0;for(const c0 of hpRF){const ds=c0.range/52.6*s55;if(ds>0)DB+=c0.count*SC20/SN(ds)}
 const px=gx+(n?30:50),pw=n?w-40:Math.min(W*.4,480),py=H*(n?.22:.25),ph=n?H*.26:H*.36,X=N=>px+(Math.log10(N)-4)/6*pw,Y=S=>py+ph*(1-(Math.log10(S)-.5)/2.5);
 txt('stress range (MPa) vs cycles to failure, steel',px,py-14,INK,'left',13,a);line([[px,py],[px,py+ph],[px+pw,py+ph]],AX,a,1);
 [[4,'10⁴'],[6,'10⁶'],[8,'10⁸'],[10,'10¹⁰']].forEach(([e,l])=>txt(l,X(10**e),py+ph+18,AX,'center',13,a));
 txt('cycles',px+pw,py+ph+38,GR,'right',13,a);[10,100,1000].forEach(S=>txt(String(S),px-8,Y(S)+4,AX,'right',13,a));
 const pts=[];for(let i=0;i<=60;i++){const N=10**(4+6*i/60);let S=N<=1e7?160*(2e6/N)**(1/3):93.6*(1e7/N)**(1/22);pts.push([X(N),Y(S)])}line(pts,INK,a,1.6);
 // duty B: every rainflow cycle as a dot at its applied count; duty A: one point
 dot(X(NDES),Y(dA),5,DA>1.001?Rd:O,a);glow(X(NDES),Y(dA),16,DA>1.001?Rd:O,a*.4);
 // leader from the design point up-left to a label above the curve; legend in the empty upper right
 if(!n){const lx=X(NDES)-14,ly=py+16;line([[X(NDES)-3,Y(dA)-4],[lx+4,ly+22]],AX,a,1);txt('design duty, 10⁸ cycles',lx,ly+18,O,'right',13,a)}
 // Miner's sums and the steel knob
 const ky=py+ph+(n?60:78);GAP.knob('hpM',{x:px,y:ky,w:n?pw:260,label:'steel mass',min:.83,max:8,get:()=>hp.m,set:v=>{const r=Math.round(v*20)/20;if(r!==hp.m){hp.m=r;hp.dirty=true}},fmt:v=>v.toFixed(2)+' t',a});
 const f=v=>v<1e-3?v.toExponential(0):v.toPrecision(2);
 txt("Miner's sum, design duty  D = "+f(DA),px,ky+(n?36:44),DA>1.001?Rd:INK,'left',n?13:15,a,MONO);
 // the mass ladder: static virial floor, the same floor at the fatigue allowable, the design
 if(!n){const bx=px+pw+40,bw=Math.min(150,W*.6-bx),bars=[['floor at fatigue limit',.83*500/SPK,O],['design',5.65,'#b7bdba'],['your steel',hp.m,DA>1.001?Rd:INK]],XM=m=>bx+bw*m/8;
  if(bw>60){txt('tonnes of steel',bx,py-14,INK,'left',13,a);bars.forEach(([l,m,col],i)=>{const y=py+10+i*52;c.globalAlpha=a*.85;c.fillStyle=col;c.fillRect(bx,y,XM(m)-bx,10);c.globalAlpha=1;txt(l+'  '+m.toFixed(1),bx,y+28,col===GR?GR:INK,'left',13,a)})}}
 if(hp.sent!==hp.m)txt('release to send to ledger',px,ky+(n?56:68),GR,'left',13,a,MONO);
 if(AUD.on&&DA>1)AUD.tone('hpGrind',{f:90,g:.03*cl(Math.log10(DA)),type:'sawtooth'})}

// ledger: steel at the model's $15/kg (parameters steel_strip_usd_kg; the headline structure line is $0.117M for 5.65 t). Below the
// fatigue design point the steel cracks at year 20/D: priced as rebuilding the magnet then (storage line, discounted at 5 %), an ASSUMPTION.
const hpD=m=>{let D=0;const s=SPK*5.65/m*SR;return NDES/SN(s)};
const hpCost=m=>{const D=hpD(m);return(m-5.65)*15e3/1e6+(D>1.001?LIVE.get().items.smes.storage*Math.pow(1.05,-20/D):0)};
function hpCommit(){if(!hp.dirty)return;hp.dirty=false;hp.sent=hp.m;if(!window.LEDGER)return;if(Math.abs(hp.m-5.65)<.01){LEDGER.clear('hoop.steel');return}
 const v=hpCost(hp.m),D=hpD(hp.m);LEDGER.set('hoop.steel',{dSmes:v,label:'steel '+hp.m.toFixed(2)+' t: '+(v>=0?'+':'−')+'$'+Math.abs(v).toFixed(3)+'M at $15/kg'+(D>1.001?' (cracks in year '+(20/D).toFixed(1)+'; assumption: rebuild the magnet then, at its storage line, discounted)':''),scene:8})}
addEventListener('pointerup',hpCommit);addEventListener('keyup',hpCommit);
// presence: a slow far layer of dust behind, a soft vignette in front
const prDust=Array.from({length:70},(_,i)=>[hs(i+71),hs(i+133),hs(i+197)]);
function prAmb(T){for(const[u,v,z]of prDust)dot(((u+T*.003*(1+2*z))%1)*W,v*H,.5+z*.9,INK,.04+.08*z)}
function prVig(){const g=c.createRadialGradient(W*.4,H*.45,Math.min(W,H)*.3,W*.4,H*.45,Math.hypot(W,H)*.62);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=g;c.fillRect(0,0,W,H)}

scene(8,{t:'The field pushes back',d:T=>{sceneHoop(T);prVig()},beats:[
 {h:'current in a field feels a force',p:'Each turn carries current through the field of all the others, so it feels an outward push. We stored 53 MJ; now the field wants to tear the coil apart. This is the steel line in the magnet ledger.',e:'f = J × B',f:['7.3 T','peak field'],n:'We look down the coil axis; the push is like gas pressure in a tank. Top view of the solenoid. White dots: conductor turns and current; grey dots: axial field; orange arrows: J × B force, radially outward. Caveats: arrow lengths are schematic.'},
 {h:'how hard is the push?',p:'The field acts like gas pressure on the winding, B²/2μ₀ again: about 21 MPa at 7.3 T, about two hundred atmospheres. A ring holding pressure carries hoop stress pr/t.',e:'p = B² / 2μ₀ ≈ 21 MPa',f:['21 MPa','magnetic pressure'],n:'The pressure is the same expression as the energy density. Textbook relations with the model peak field. Mean radius 0.97 m and build 0.90 m are the headline design (live/headline_design.py), so the hand hoop estimate p·r/t is about 23 MPa; physics.md flags that the thin-shell formula is invalid when build ≈ radius, so treat it as order of magnitude. 210 atm is back-of-envelope. Caveats: peak field overstates the average pressure on the winding.'},
 {h:'steel holds it in',p:'So we wrap the winding in a band of structural steel. The outward push becomes tension running around the band, the same way a barrel hoop holds the staves.',e:'σ_θ ≈ B · J · R',f:['5.65 t','steel'],n:'Thin-winding hoop-stress estimate. Grey arrows show tension along the band. Caveats: the bulge before the steel appears is exaggerated for the picture.'},
 {h:'physics sets a minimum',p:'How little steel could we get away with? The virial theorem sets a floor of ρE/σ, under a tonne. Our design uses about six times as much. Is that waste?',e:'M ≥ ρ E / σ_allow',f:['6.8×','over the floor'],n:'Any structure holding magnetic energy E needs at least ρE/σ of material. Floor 0.83 t = 7,900 kg/m³ × 52.6 MJ / 500 MPa, the static allowable in archs.py. Design mass 5.65 t is a model output (headline design, live/headline_design.py), 6.8× the floor. The earlier 10 kV pick had 0.86 t and 5.34 t, 6.2× (ws_physics.json).'},
 {h:'why six times the floor',i:true,p:'The steel has to survive about a hundred million deep load cycles, and steel tires long before it breaks. Drag the steel down and watch Miner\'s sum cross one; release, and the steel bill goes into your ledger. Fatigue alone pushes the floor up more than threefold.',e:'D = Σ nᵢ / Nᵢ(Δσᵢ) < 1',f:['3.3×','from fatigue'],n:'Live: peak hoop stress = 150 MPa × 5.65 t / your mass, taking the design to sit exactly at the model\'s fatigue allowable, iiw_allow(10⁸)/(1 − s_min²) = 84.3/0.563 MPa at the headline s_min of 0.661 (archs.py uses the operating s_min). S-N curve: IIW FAT 160 for plain plate, slope 3 to 10⁷ cycles then 22 (iiw_allow in model.py, used by archs.py). Design duty: 5×10⁶ cycles a year for 20 years (100 million, cycles_per_yr in model.py APPS ai_smoothing) between 44 % and 100 % energy (s_min = 0.661), so the stress range is 0.563 × peak and D = 1 at 5.65 t by construction. What changes from the old s_min = 0.5 reading: the cycles are shallower, so the steel may run at 150 MPa peak instead of 112 MPa, and the fatigue floor drops from 3.7 t to 0.83 t × 500 / 150 = 2.8 t (3.3× the static floor, not 4.5×); the rest of the 6.8× is the 15 % for bobbin and supports and the solenoid not reaching the virial ideal. Second sum: ASTM rainflow (SIM.rainflow) of the stored energy under the modelled S1 trace with a 1 Hz split, 20 s scaled to 20 years; it stays far below one, so this sample trace alone would not tire the steel. The static virial floor at 500 MPa is 0.83 t; the curve is the IIW FAT 160 S-N curve. Caveats: D = 1 at the design is an assumption that the fatigue constraint is the active one, consistent with the steel being 6.8× the static floor; the design-basis cycle count is a model assumption; stress is taken proportional to stored energy; mean-stress effects are ignored.'}
]});
})();
