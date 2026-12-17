// Break it yourself 1: quench. SIM.heat1d along an unrolled tape: a hot spot goes normal, the front spreads, the
// resistive voltage trips detection, and the dump resistor drains the current. Too slow and the tape burns.
(()=>{
const GR='#8a908d',AX='#5b615e',ST='#b7bdba',MONO="'JetBrains Mono',monospace",BIG="'Michroma',sans-serif";
const NC=200,LEN=1,I0=200,LH=.5,BURN=400,SLOW=.25,TCS=90-(I0/240)*70;   // current-sharing temperature at I0
const rho=T=>2e-10+6.1e-11*T;
let S,lastT=0,lastKey='',bt={};const Q={vth:.1,rd:2};
function qReset(){S={st:SIM.heat1dInit({n:NC,len:LEN,I:I0}),lit:false,det:-1,run:false,done:false,front:0,nzpv:0,V:0,t:0,hist:[],i0:100,cracked:false}}
qReset();
function frontOf(st,i0){let l=i0,r=i0;while(l>0&&st.T[l-1]>TCS)l--;while(r<NC-1&&st.T[r+1]>TCS)r++;
 const fr=i=>i+(i<NC-1&&st.T[i]>TCS?(st.T[i]-TCS)/Math.max(1e-9,st.T[i]-st.T[i+1]):0);return st.T[i0]>TCS?(fr(r)-i0)*st.dx:0}
function qStep(dt){const st=S.st;if(!S.lit||S.done)return;const h=dt*SLOW;let Rn=0;
 for(let i=0;i<NC;i++){const Ic=st.Ic0*Math.max(0,(st.Tc-st.T[i])/(st.Tc-st.Tb));if(Ic<st.I)Rn+=rho(st.T[i])*st.dx/st.A}
 S.V=st.I*Rn;if(S.det<0&&S.V>Q.vth){S.det=S.t;AUD.crack()}
 st.I*=Math.exp(-(Rn+(S.det>=0?Q.rd:0))/LH*h);SIM.heat1d(st,h);S.t+=h;
 const f=frontOf(st,S.i0);if(h>0)S.nzpv+=((f-S.front)/h-S.nzpv)*.08;S.front=f;
 if(st.Tmax>=BURN&&!S.run){S.run=true;WORLD.quenched=true;WORLD.scar=Math.max(WORLD.scar,st.normal);AUD.thud();AUD.buzz(400)}
 if(st.I<1){S.done=true;if(!S.run)WORLD.quenched=true}
 const hs_=S.hist;if(!hs_.length||S.t-hs_[hs_.length-1][0]>.01)hs_.push([S.t,st.I,st.Tmax])}
function qDraw(T){const n=narrow(),dt=cl(T-lastT,0,.05);lastT=T;const key=s+'.'+b;if(key!==lastKey){qReset();lastKey=key;qc.lastKey=null}
 const live=b===1,a=k(0,0,1.5),{x:gx,w}=L(),px=gx+(n?0:20),pw=n?w:Math.min(W*.52,640),py=H*(n?.4:.5),th=n?16:22,gy=H*(n?.2:.22),gh=py-gy-(n?40:56);
 const X=i=>px+(i+.5)/NC*pw,YT=T=>gy+gh*(1-Math.log(T/15)/Math.log(2000/15));
 if(live){qCoil(T,dt,n,gx,w);return}
 if(!live&&!S.lit){S.st=SIM.heat1dInit({n:NC,len:LEN,I:I0,spot:[100,2,20+70*k(0,.5,2.5)]})}
 if(live){if(M.click){const m=M.click;M.click=null;
   if(Math.abs(m.x-bt.rx)<60&&Math.abs(m.y-bt.ry)<18)qReset();
   else if(!S.lit&&m.x>px&&m.x<px+pw&&Math.abs(m.y-(py+th/2))<30){S.i0=cl(Math.floor((m.x-px)/pw*NC),5,NC-6);S.st=SIM.heat1dInit({n:NC,len:LEN,I:I0,spot:[S.i0,2,95]});S.lit=true}}
  qStep(dt)}
 const st=S.st;
 // T profile above the tape, log scale, with the current-sharing line
 txt('temperature along the tape',px,gy-12,INK,'left',13,a);line([[px,gy],[px,gy+gh],[px+pw,gy+gh]],AX,a,1);
 [20,100,400,1000].forEach(t=>txt(String(t),px-8,YT(t)+4,AX,'right',13,a));txt('K',px-8,gy-12,GR,'right',13,a*(n?0:1));
 line([[px,YT(TCS)],[px+pw,YT(TCS)]],B,a*.6,1);if(!n)txt('superconducting below '+TCS.toFixed(0)+' K',px+pw,YT(TCS)-6,B,'right',13,a);
 line([[px,YT(BURN)],[px+pw,YT(BURN)]],Rd,a*.5,1);if(!n)txt('burn-out '+BURN+' K',px+pw,YT(BURN)-6,Rd,'right',13,a);
 const prof=[];for(let i=0;i<NC;i++)prof.push([X(i),YT(cl(st.T[i],15,2000))]);line(prof,INK,a,1.6);
 // the tape itself, coloured by temperature; the normal zone in red, its front marked
 for(let i=0;i<NC;i++){const T_=st.T[i],hot=T_>TCS,u=cl(Math.log(T_/20)/Math.log(BURN/20));c.globalAlpha=a*(hot?.35+.65*u:.25);c.fillStyle=S.run&&T_>BURN*.9?'#fff':hot?Rd:B;c.fillRect(px+i/NC*pw,py,pw/NC+.5,th);c.globalAlpha=1}
 line([[px,py],[px+pw,py]],ST,a,1);line([[px,py+th],[px+pw,py+th]],ST,a,1);
 if(S.front>0){for(const sg of[-1,1]){const xf=X(S.i0)+sg*S.front/LEN*pw;line([[xf,py-6],[xf,py+th+6]],INK,1,1.4)}}
 txt('tape, 1 m unrolled',px,py+th+20,GR,'left',13,a);
 // readouts
 const rx=px,ry=py+th+(n?44:52),f2=v=>v.toFixed(2);
 qFig('70 %','of critical current')}
// ---- beat 1: the real headline coil. The model's own protection check (common.hot_spot): the dump time constant is
// τ = 2E/(V·I) for one section, and the hot spot is the adiabatic copper temperature for MIITs = I²(t_det + τ/2) on the
// copper area per turn. ZG/TG: the model's Z(T) table (model._Zg/_Tg, every ~10 K, units 1e16 A²s/m⁴). A_cu = 19.16 mm²
// is backed out of the model's own 137.9 K at t_det 0.10 s and 7.17 kV (headline_design.pkl), so the knobs reproduce it.
const QE=52.6e6,QL=6.35,QI=4070,QV=7167,QA=19.16e-6,QLIM=150,
 ZG=[0,0.3895,1.2,2.243,3.284,4.231,5.063,5.789,6.429,7,7.516,7.988,8.422,8.827,9.204,9.56,9.896,10.21,10.52,10.81,11.08,11.35,11.6,11.85,12.08,12.31,12.53,12.74,12.94,13.14,13.33,13.51,13.69,13.86,14.02,14.18,14.33,14.47,14.61,14.74,14.87],
 TG=[20,30,39,49,58,68,77,87,96,106,115,125,134,144,153,163,172,182,191,201,210,220,229,239,248,258,267,277,286,296,305,315,324,334,343,353,362,372,381,391,400];
const qT=mi=>{const z=mi/QA/QA/1e16;if(z>=ZG[ZG.length-1])return 400+60*(z-ZG[ZG.length-1]);let i=1;while(ZG[i]<z)i++;return TG[i-1]+(TG[i]-TG[i-1])*(z-ZG[i-1])/(ZG[i]-ZG[i-1])};
const qc={td:.1,V:7.17,run:false,t:0,done:false,sent:false,hist:[]};
const qTau=()=>2*QE/(qc.V*1e3*QI),qI=t=>t<qc.td?QI:QI*Math.exp(-(t-qc.td)/qTau()),
 qMi=t=>QI*QI*(Math.min(t,qc.td)+(t>qc.td?qTau()/2*(1-Math.exp(-2*(t-qc.td)/qTau())):0)),qFinal=()=>qT(QI*QI*(qc.td+qTau()/2));
function qOutcome(Tf){return Tf<=QLIM?'ok':Tf<400?'scar':'burn'}
function qCommit(){const Tf=qFinal(),o=qOutcome(Tf);qc.sent=true;WORLD.quenched=true;
 if(o!=='ok')WORLD.scar=Math.max(WORLD.scar,o==='burn'?1:.3);else WORLD.scar=0;WORLD.save&&WORLD.save();AUD[o==='ok'?'thud':'crack']()}
function qCoil(T,dt,n,gx,w){const px=gx+(n?0:20),pw=n?w:Math.min(W*.5,600),py=H*(n?.2:.2),ph=H*(n?.22:.3),tmax=12,
  X=t=>px+t/tmax*pw,YT=v=>py+ph*(1-v/400),YI=v=>py+ph*(1-v/QI);
 // no quench button: the coil quenches on its own once the beat settles, and again each time a knob is released at a new value
 const qk=qc.td+','+qc.V;if(!M.down&&tb>.6&&qk!==qc.lastKey){qc.lastKey=qk;Object.assign(qc,{run:true,t:0,done:false,sent:false});AUD.click(.2,900)}
 if(qc.run&&!qc.done){qc.t+=dt;if(qc.t>Math.min(tmax,qc.td+5*qTau())){qc.done=true;qCommit()}}
 const tau=qTau(),Tf=qFinal(),o=qOutcome(Tf);
 line([[px,py],[px,py+ph],[px+pw,py+ph]],AX,1,1);[0,4,8,12].forEach(t=>txt(t,X(t),py+ph+18,AX,'center',13,1));txt('seconds after the quench',px+pw,py+ph+36,GR,'right',13,1);
 [0,150,400].forEach(v=>txt(v,px-8,YT(v)+4,AX,'right',13,1));txt('K',px-8,py-10,GR,'right',13,1);
 line([[px,YT(QLIM)],[px+pw,YT(QLIM)]],Rd,.6,1);txt('150 K hot-spot limit',px+pw,YT(QLIM)-12,Rd,'right',13,1);
 // the whole curve as a faint forecast, the run drawn over it
 const tE=qc.run?qc.t:tmax,fT=[],fI=[],rT=[],rI=[];for(let i=0;i<=200;i++){const t=tmax*i/200;fT.push([X(t),YT(Math.min(400,qT(qMi(t))))]);fI.push([X(t),YI(qI(t))]);if(t<=tE&&qc.run){rT.push(fT[i]);rI.push(fI[i])}}
 line(fI,B,.18,1);line(fT,Tf>QLIM?Rd:INK,.18,1);if(rI.length>1){line(rI,B,1,1.6);line(rT,Tf>QLIM?Rd:INK,1,1.8)}
 if(!n){const lt=Math.min(tmax*.55,qc.td+tau*.8);lab0(X(lt),YI(qI(lt)),X(lt)+30,YI(qI(lt))-26,'coil current',B);
  const ht=tmax*.12;lab0(X(ht),YT(Math.min(400,qT(qMi(ht)))),X(ht)+40,YT(Math.min(400,qT(qMi(ht))))+30,'hot spot',INK)}
 // knobs: detection delay and dump voltage (dump resistance = V / I)
 const ky=py+ph+(n?60:70),kw=n?(w-16)/2:220;
 GAP.knob('qTd',{x:px,y:ky,w:kw,label:'detection delay',min:.02,max:2,log:true,get:()=>qc.td,set:v=>{qc.td=+v.toPrecision(2);qc.sent=false},fmt:v=>v.toFixed(2)+' s'});
 GAP.knob('qVd',{x:px+kw+(n?16:50),y:ky,w:kw,label:'dump voltage',min:1,max:10,get:()=>qc.V,set:v=>{qc.V=Math.round(v*100)/100;qc.sent=false},fmt:v=>v.toFixed(2)+' kV'});
 const ry=ky+(n?40:46);
 const msg=o==='ok'?'the coil survives':o==='scar'?'past 150 K: one section must be rewound':'past 400 K: the tape burns through';
 txt('hot spot '+Tf.toFixed(0)+' K: '+msg,px,ry,o==='ok'?INK:Rd,'left',n?13:15,1,MONO);
 if(AUD.on&&qc.run&&!qc.done)AUD.noise('qHiss',{g:.12*qI(qc.t)/QI,f:2400,q:.6});
 qFig(Tf.toFixed(0)+' K','hot spot, your protection')}
const lab0=(px_,py_,lx,ly,s_,col,al='left')=>{line([[px_,py_],[lx,ly]],AX,1,1);dot(px_,py_,2,col,1);txt(s_,lx+(al==='left'?4:-4),ly+4,col,al,13,1)};
const qFig=(big,small)=>{const el=document.getElementById('fig');if(!el||el.textContent===big+small)return;el.innerHTML='';const q=document.createElement('b');q.textContent=big;el.append(q,small)};


scene(8.3,{t:'Break it: quench the coil',d:qDraw,beats:[
 {h:'how close is the edge?',p:'The quotes worth getting (act II) put the quench dump and DC breaker at $0.93M of gap swing. This is what they guard against. Our tape superconducts only below a critical current that falls as it warms. Warm one spot past the line where it can no longer carry the current, and that spot turns into an ordinary resistor.',e:'I < I꜀(T)',f:['70 %','of critical current'],n:'The model runs the coil at LOAD_FRAC = 0.70 of its critical current at 20 K (parameters.py). Here a short length of tape carries 200 A of a 240 A critical current at 20 K, with a hot spot growing in its middle (SIM.heat1d). Caveats: the strand is copper with a linear Ic(T) to 90 K, a stand-in for REBCO, because the model has no Ic(T) curve; the next beat uses the model\'s own protection numbers.'},
 {h:'now break it',p:'This is our real coil: 52.6 MJ at 4.07 kA. When a spot quenches, the detector waits a moment, then switches the current into a dump resistor. It quenches on its own; make the detector slower or the dump voltage lower, release, and it quenches again. Watch the hot spot pass 150 K. The damage goes into your ledger.',e:'τ = 2E / (V·I),   MIITs = I² (t_det + τ/2)',f:['138 K','hot spot, headline'],i:true,n:'Cut from the canvas: τ = 2E/(V·I) (3.61 s at the headline) and the dump resistor V/I (1.76 Ω); the ledger row (re-cool and inspect, or a one-section rewind) shows in the footer chip. Computed with the model\'s own protection check (common.hot_spot in src/smes/integrated/architectures): τ = 2E/(V·I) with one section, and the hot spot is the adiabatic copper temperature at MIITs = I²(t_det + τ/2), read from the model\'s Z(T) table. At the model\'s 0.10 s detection and 7.17 kV this gives 3.61 s and 138 K, matching headline_design. The copper area per turn, 19.2 mm², is backed out of that 138 K. Restart: recharging 6.35 H to 4.07 kA at 7.17 kV takes L·I/V = 3.6 s; how long the cold mass takes to re-cool is not modelled, so it is an open question. Ledger: below 150 K the coil is marked quenched, above it scarred; the costs are the WORLD assumptions in live/model.js (re-cool and inspect = 1 % of the magnet storage line; rewind one section = 10 %), since no repair cost is documented in studies/. Caveats: adiabatic and lumped, so the normal zone\'s spread and the dump voltage limit (10 kV) are not simulated; the hot spot above 400 K is extrapolated.'}]});
})();
