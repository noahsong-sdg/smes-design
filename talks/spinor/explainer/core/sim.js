// SIM: shared numerical kernels. Pure JS, no DOM. Every function here computes; nothing is canned.
(function(root){
const MU0=4e-7*Math.PI;

// Complete elliptic integrals K(m), E(m) with parameter m = k^2, by the arithmetic-geometric mean.
function ellipKE(m){let a=1,b=Math.sqrt(1-m),c2=m,sum=c2/2,p=.5;
 for(let i=0;i<30&&Math.abs(a-b)>1e-15;i++){const an=(a+b)/2,cn=(a-b)/2;b=Math.sqrt(a*b);a=an;p*=2;sum+=p*cn*cn}
 const K=Math.PI/(2*a);return[K,K*(1-sum)]}

// biot(rings, r, z): field of coaxial circular loops at (r = radius from axis, z = axial), in tesla.
// rings: [{r, z, I}] or [[r, z, I]] in metres and amperes (I is the loop's total ampere-turns).
function biot(rings,x,y){let Br=0,Bz=0;const rho=Math.abs(x);
 for(const g of rings){const a=g.r??g[0],z0=g.z??g[1],I=g.I??g[2],z=y-z0;
  const s=a*a+rho*rho+z*z,al2=Math.max(s-2*a*rho,1e-18),be2=s+2*a*rho,be=Math.sqrt(be2),m=1-al2/be2;
  const[K,E]=ellipKE(Math.min(m,1-1e-15)),C=MU0*I/Math.PI;
  Bz+=C/(2*al2*be)*((a*a-rho*rho-z*z)*E+al2*K);
  if(rho>1e-12)Br+=C*z/(2*al2*be*rho)*(s*E-al2*K)}
 if(x<0)Br=-Br;return{Br,Bz,B:Math.hypot(Br,Bz)}}

// stream(rings, x0, y0, {h, n, dir, box:[x0,y0,x1,y1]}): RK4 field line through (x0,y0) in the (r,z) plane.
// Steps a fixed arc length h along B/|B|. Returns [[x,y],...]. Stops at the box edge or when it closes on itself.
function stream(rings,x0,y0,o={}){const h=o.h??.02,n=o.n??400,dir=o.dir??1,bx=o.box,pts=[[x0,y0]];
 const f=(x,y)=>{const b=biot(rings,x,y),m=b.B||1e-30;return[dir*b.Br/m,dir*b.Bz/m]};let x=x0,y=y0;
 for(let i=0;i<n;i++){const k1=f(x,y),k2=f(x+h/2*k1[0],y+h/2*k1[1]),k3=f(x+h/2*k2[0],y+h/2*k2[1]),k4=f(x+h*k3[0],y+h*k3[1]);
  x+=h/6*(k1[0]+2*k2[0]+2*k3[0]+k4[0]);y+=h/6*(k1[1]+2*k2[1]+2*k3[1]+k4[1]);pts.push([x,y]);
  if(bx&&(x<bx[0]||y<bx[1]||x>bx[2]||y>bx[3]))break;
  if(i>10&&Math.hypot(x-x0,y-y0)<h*.6)break}
 return pts}

// ---- heat1d: quench along a tape. Stabiliser treated as copper (Wiedemann-Franz k, Debye-like cp); the
// superconductor carries min(I, Ic(T)) with Ic falling linearly to 0 at Tc; the copper carries the rest and heats.
const CU={rho:T=>2e-10+6.1e-11*T, cp:T=>385*T*T/(T*T+1e4), d:8960, L:2.44e-8};
function heat1dInit(o={}){const n=o.n??200,len=o.len??1,T=new Float64Array(n).fill(o.Tb??20);
 const st={n,dx:len/n,T,I:o.I??120,A:o.A??4e-7,Ic0:o.Ic0??240,Tc:o.Tc??90,Tb:o.Tb??20,h:o.h??0,P:o.P??.012,t:0,mat:o.mat||CU};
 if(o.spot){const[i0,w,Tp]=o.spot;for(let i=0;i<n;i++)if(Math.abs(i-i0)<=w)T[i]=Tp}
 return heat1d(st,0)}
function heat1d(st,dt){const{n,dx,T,A,mat}=st,q=new Float64Array(n),k=new Float64Array(n),C=new Float64Array(n);let t=0;
 while(t<dt){let dtm=dt-t;
  for(let i=0;i<n;i++){const Ti=T[i],r=mat.rho(Ti);k[i]=mat.L*Ti/r;C[i]=mat.d*mat.cp(Ti);
   const Ic=st.Ic0*Math.max(0,(st.Tc-Ti)/(st.Tc-st.Tb)),Icu=Math.max(0,st.I-Ic);
   q[i]=r*Icu/A*st.I/A-st.h*st.P/A*(Ti-st.Tb);                // W/m^3: E*I/A, minus surface cooling
   dtm=Math.min(dtm,.4*dx*dx*C[i]/k[i])}
  const Tn=new Float64Array(n);
  for(let i=0;i<n;i++){const l=i?i-1:i,r=i<n-1?i+1:i,kl=2*k[i]*k[l]/(k[i]+k[l]),kr=2*k[i]*k[r]/(k[i]+k[r]);
   Tn[i]=Math.min(2000,Math.max(st.Tb*.5,T[i]+dtm*((kr*(T[r]-T[i])-kl*(T[i]-T[l]))/(dx*dx)+q[i])/C[i]))}
  T.set(Tn);t+=dtm}
 st.t+=dt;let nz=0,Tmax=0;for(let i=0;i<n;i++){if(st.Ic0*Math.max(0,(st.Tc-T[i])/(st.Tc-st.Tb))<st.I)nz++;Tmax=Math.max(Tmax,T[i])}
 st.normal=nz*dx;st.Tmax=Tmax;return st}

// ---- ladder: de Levie transmission line (porous electrode). n segments of series resistance R/n, shunt C/n.
// Implicit Euler on node voltages (unconditionally stable). Returns terminal voltage v0 (+ ESR drop).
function ladderInit(o={}){const n=o.n??24;return{n,R:o.R??1,C:o.C??1,esr:o.esr??0,v:new Float64Array(n),t:0}}
function ladder(st,I,dt){const{n}=st,r=st.R/n,c=st.C/n,a=new Float64Array(n),bb=new Float64Array(n),cc=new Float64Array(n),d=new Float64Array(n),g=dt/(r*c);
 // node i: c dv/dt = (v[i-1]-v[i])/r - (v[i]-v[i+1])/r, node 0 gets I; last node open.
 for(let i=0;i<n;i++){a[i]=i?-g:0;cc[i]=i<n-1?-g:0;bb[i]=1+(i?g:0)+(i<n-1?g:0);d[i]=st.v[i]+(i?0:I*dt/c)}
 for(let i=1;i<n;i++){const w=a[i]/bb[i-1];bb[i]-=w*cc[i-1];d[i]-=w*d[i-1]}
 st.v[n-1]=d[n-1]/bb[n-1];for(let i=n-2;i>=0;i--)st.v[i]=(d[i]-cc[i]*st.v[i+1])/bb[i];
 st.t+=dt;st.V=st.v[0]+I*st.esr;return st.V}

// ---- chop: two-quadrant chopper. Coil L (resistance Rc) on a DC bus V. Switches on -> +V across the coil,
// off -> diodes put -V across it. PWM at f with duty D, edges resolved exactly inside dt.
function chopInit(o={}){return{L:o.L??6.35,Rc:o.Rc??0,V:o.V??7170,I:o.I??4070,t:0,on:true,E:0}}
function chop(st,D,f,dt){const per=1/f;let t=0,vsum=0,psum=0;
 while(t<dt-1e-15){const ph=(st.t%per)/per,on=ph<D,nxt=on?(D-ph)*per:(1-ph)*per,h=Math.min(Math.max(nxt,1e-12),dt-t),v=on?st.V:-st.V;
  const I0=st.I;st.I+=(v-st.Rc*st.I)/st.L*h;if(st.I<0)st.I=0;vsum+=v*h;psum+=v*(I0+st.I)/2*h;st.on=on;st.t+=h;t+=h}
 st.v=vsum/dt;st.P=psum/dt;st.E=.5*st.L*st.I*st.I;return st}

// ---- seeded RNG and Monte Carlo over LIVE.bands, priced with the pure LIVE.eval.
function rng(seed){let s=seed>>>0||1;return()=>{s^=s<<13;s^=s>>>17;s^=s<<5;return(s>>>0)/4294967296}}
function ranks(v){const o=v.map((x,i)=>[x,i]).sort((p,q)=>p[0]-q[0]),r=new Array(v.length);o.forEach(([,i],j)=>r[i]=j);return r}
function solve(A,b){const n=b.length;A=A.map((r,i)=>[...r,b[i]]);
 for(let i=0;i<n;i++){let p=i;for(let j=i+1;j<n;j++)if(Math.abs(A[j][i])>Math.abs(A[p][i]))p=j;[A[i],A[p]]=[A[p],A[i]];
  for(let j=i+1;j<n;j++){const f=A[j][i]/A[i][i];for(let kk=i;kk<=n;kk++)A[j][kk]-=f*A[i][kk]}}
 const x=new Array(n);for(let i=n-1;i>=0;i--){let s=A[i][n];for(let j=i+1;j<n;j++)s-=A[i][j]*x[j];x[i]=s/A[i][i]}return x}
const pct=(s,p)=>{const i=(s.length-1)*p,a=Math.floor(i);return s[a]+(s[Math.min(s.length-1,a+1)]-s[a])*(i-a)};
// mc(n, bands, {seed, base, evalf}): Latin-hypercube draws. Returns {n, gaps (sorted), p5,p25,p50,p75,p95, pWin,
// draws:[{x,gap}], rank:[{k,label,srrc,share}], r2}. pWin = share of draws with gap < 0 (SMES cheaper).
function mc(n=3000,bands,o={}){const LV=root.LIVE;bands=bands||LV.bands;const ev=o.evalf||(x=>LV.eval(x)),R=rng(o.seed??11),m=bands.length;
 const U=bands.map(()=>{const p=[...Array(n).keys()];for(let i=n-1;i>0;i--){const j=Math.floor(R()*(i+1));[p[i],p[j]]=[p[j],p[i]]}return p.map(q=>(q+R())/n)});
 const draws=[];for(let i=0;i<n;i++){const x={...(o.base||{})};
  bands.forEach((b,j)=>{const u=U[j][i];x[b.k]=b.log?Math.exp(Math.log(b.lo)+u*Math.log(b.hi/b.lo)):b.lo+u*(b.hi-b.lo)});
  draws.push({x,gap:ev(x).gap})}
 const gap=draws.map(d=>d.gap),g=[...gap].sort((p,q)=>p-q);
 // standardised rank-regression coefficients
 const z=v=>{const mu=v.reduce((s,a)=>s+a,0)/v.length,sd=Math.sqrt(v.reduce((s,a)=>s+(a-mu)**2,0)/v.length)||1;return v.map(a=>(a-mu)/sd)};
 const X=bands.map((b,j)=>z(ranks(U[j]))),y=z(ranks(gap)),XtX=X.map(a=>X.map(c=>a.reduce((s,v,i)=>s+v*c[i],0))),Xty=X.map(a=>a.reduce((s,v,i)=>s+v*y[i],0));
 const beta=solve(XtX,Xty);let sse=0;for(let i=0;i<n;i++){let f=0;for(let j=0;j<m;j++)f+=beta[j]*X[j][i];sse+=(y[i]-f)**2}
 const b2=beta.reduce((s,v)=>s+v*v,0);
 const rank=bands.map((b,j)=>({k:b.k,label:b.label||b.k,srrc:beta[j],share:beta[j]**2/b2})).sort((p,q)=>Math.abs(q.srrc)-Math.abs(p.srrc));
 return{n,gaps:g,draws,p5:pct(g,.05),p25:pct(g,.25),p50:pct(g,.5),p75:pct(g,.75),p95:pct(g,.95),pWin:gap.filter(v=>v<0).length/n,rank,r2:1-sse/n}}

// rainflow(series): ASTM E1049 four-point rainflow on the turning points. Returns [{range, mean, count}] (count .5 or 1).
function rainflow(x){const tp=[];for(let i=0;i<x.length;i++){const v=x[i];
  if(tp.length<2){if(!tp.length||v!==tp[0])tp.push(v);continue}
  const a=tp[tp.length-2],b=tp[tp.length-1];if((b-a)*(v-b)>0)tp[tp.length-1]=v;else if(v!==b)tp.push(v)}
 const out=[],st=[];for(const v of tp){st.push(v);
  while(st.length>=3){const X=Math.abs(st[st.length-1]-st[st.length-2]),Y=Math.abs(st[st.length-2]-st[st.length-3]);if(X<Y)break;
   if(st.length===3){out.push({range:Y,mean:(st[0]+st[1])/2,count:.5});st.shift()}
   else{out.push({range:Y,mean:(st[st.length-2]+st[st.length-3])/2,count:1});st.splice(st.length-3,2)}}}
 for(let i=0;i<st.length-1;i++)out.push({range:Math.abs(st[i+1]-st[i]),mean:(st[i]+st[i+1])/2,count:.5});return out}

// trace(name): modelled site trace from live/traces.js ('S1'..'S6'). Returns {label, lo, hi, lo_hz, hi_hz, hi_t0,
// mean, min, max, at(t) (MW, linear interpolation of lo), atHi(t) (t in seconds from hi_t0)} or null.
const TC={};
function trace(name){const D=root.TRACES;if(!D)return null;const key=String(name).split('_')[0];if(TC[key])return TC[key];const t=D.traces[key];if(!t)return null;
 const lerp=(a,hz,s)=>{const u=Math.max(0,Math.min(a.length-1,s*hz)),i=Math.floor(u),j=Math.min(a.length-1,i+1);return a[i]+(a[j]-a[i])*(u-i)};
 return TC[key]={...t,dur:t.lo.length/t.lo_hz,at:s=>lerp(t.lo,t.lo_hz,s),atHi:s=>lerp(t.hi,t.hi_hz,s),names:Object.keys(D.traces)}}

root.SIM={MU0,ellipKE,biot,stream,heat1dInit,heat1d,ladderInit,ladder,chopInit,chop,rng,mc,rainflow,trace,pct};
})(typeof window!=='undefined'?window:globalThis);
