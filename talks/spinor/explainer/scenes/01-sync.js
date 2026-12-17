// Scene 1: sync. Registers itself with scene(key, spec). One accent: G (a GPU that is computing).
(()=>{
// Each GPU: on (computing) for 70% of a cycle, then idle while it waits on the all-reduce.
const RC=12,RR=5,PER=4,NG=RC*RR*PER,DUTY=.7,FQ=.55,HIST=150,NS=120,AX='#5b615e',GR='#8a908d';
const ph0=Array.from({length:NG},(_,i)=>hs(i+3));
const on=(i,t,sy)=>((t*FQ+ph0[i]*(1-sy))%1+1)%1<DUTY;
const G3=[];for(let r=0;r<RR;r++)for(let q=0;q<RC;q++)for(let p=0;p<PER;p++)G3.push([(q-(RC-1)/2)*.42,p*.2+.1,(r-(RR-1)/2)*.62]);

function hall(cx,cy,sc,rot,sy,solo,T){
 const items=[];
 for(let i=0;i<NG;i++){const[x,y,z]=G3[i],p=pr(x,y,z,cx,cy,sc,rot,.5);items.push([p[2],i,p])}
 items.sort((a,b)=>b[0]-a[0]);
 for(let r=0;r<=RR;r++){const z=(r-RR/2)*.62,a=pr(-RC*.21-.1,0,z,cx,cy,sc,rot,.5),e=pr(RC*.21+.1,0,z,cx,cy,sc,rot,.5);line([a,e],AX,.3,.8)}
 const s=sc*.07;
 for(const[d,i,[X,Y]]of items){const v=on(i,T,sy),fade=i===0?1:1-.9*solo,depth=cl(1-d*.12,.35,1);
  c.globalAlpha=fade*depth;if(v){c.fillStyle=G;c.fillRect(X-s,Y-s*.7,2*s,1.4*s)}else{c.strokeStyle=AX;c.lineWidth=.8;c.strokeRect(X-s+.5,Y-s*.7+.5,2*s-1,1.4*s-1)}
  c.globalAlpha=1}
 return pr(G3[0][0],G3[0][1],G3[0][2],cx,cy,sc,rot,.5)}

// thin axes with a title, used by both plots
function axes(x,y,w,h,title,xl,yl,a){line([[x,y],[x,y+h],[x+w,y+h]],AX,a,1);txt(title,x,y-14,INK,'left',13,a);txt(xl,x+w,y+h+(xl==='time'?18:40),GR,'right',13,a);
 c.save();c.translate(x-(yl==='power'?10:44),y+h/2);c.rotate(-Math.PI/2);txt(yl,0,0,GR,'center',13,a);c.restore()}

// Beat 4: the variance of a sum drawn as an N×N matrix of pair terms. The diagonal is N self-terms;
// the off-diagonal cells are the N(N−1) cross-terms, which wobble around zero until the phases lock.
function syncDeriv(T){const n=narrow(),{x:gx,w}=L(),N=12,S=n?Math.min(w*.62,H*.3):Math.min(H*.52,W*.31),cs=S/N,x0=gx+(n?0:60),y0=H*(n?.3:.24),
 lk=.5+.5*Math.sin(T*.4),lock=cl((lk-.55)/.35),F="'JetBrains Mono',monospace",aD=k(4,.2,1.3),aO=k(4,1.2,2.4),aR=k(4,2.4,3.4),lx=x0+S+(n?14:44);
 eqn('Var(ΣP) = Σ over every cell',x0,y0-16,INK,n?16:20,aD);
 let sum=0;
 for(let i=0;i<N;i++)for(let j=0;j<N;j++){const X=x0+j*cs,Y=y0+i*cs;
  if(i===j){c.globalAlpha=aD*.9;c.fillStyle=G;c.fillRect(X+1,Y+1,cs-2,cs-2);continue}
  const id=Math.min(i,j)*N+Math.max(i,j),v=mix(Math.sin(T*.35+hs(id)*6.283),1,lock);sum+=v;
  c.globalAlpha=aO*(.12+.55*Math.abs(v));c.fillStyle=v>0?G:'#8a908d';c.fillRect(X+1,Y+1,cs-2,cs-2);
  c.globalAlpha=aO*.25;c.strokeStyle='#5b615e';c.lineWidth=.6;c.strokeRect(X+.5,Y+.5,cs-1,cs-1)}
 c.globalAlpha=1;
 // diagonal term, tied to the diagonal
 const dc=[x0+(N-2.5)*cs,y0+(N-2.5)*cs];line([[dc[0]+cs*.4,dc[1]],[lx-6,dc[1]]],'#8a908d',aD,1);dot(dc[0],dc[1],2.2,INK,aD);
 txt('Nσ²',lx,dc[1]+6,G,'left',n?16:22,aD,F);
 // cross-term, tied to the off-diagonal block
 const oc=[x0+(N-3.5)*cs,y0+2.5*cs];line([[oc[0]+cs*.4,oc[1]],[lx-6,oc[1]]],'#8a908d',aO,1);dot(oc[0],oc[1],2.2,INK,aO);
 txt('+ N(N−1)·Cov',lx,oc[1]+6,INK,'left',n?14:22,aO,F);
 // the phase ring that drives the cross-terms, and the worked result where the sum lives
 const r=n?22:40,rx=lx+r,ry=y0+S*.5;
 if(aR>0){c.globalAlpha=aR*.5;c.strokeStyle='#5b615e';c.lineWidth=1;c.beginPath();c.arc(rx,ry,r,0,6.283);c.stroke();c.globalAlpha=1;
  for(let i=0;i<40;i++){const an=-Math.PI/2+6.283*(((T*FQ+ph0[i]*(1-lock))%1+1)%1);dot(rx+r*Math.cos(an),ry+r*Math.sin(an),1.8,lock>.8?G:'#8a908d',aR)}
  const cov=sum/(N*(N-1)),sw=Math.sqrt(Math.max(0,N+N*(N-1)*cov));
  txt('swing ≈ '+sw.toFixed(1)+' σ',x0,y0+S+(n?24:40),INK,'left',n?16:20,aR,F);
}}
function vig(){const g=c.createRadialGradient(W*.4,H*.45,Math.min(W,H)*.3,W*.4,H*.45,Math.hypot(W,H)*.62);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=g;c.fillRect(0,0,W,H)}
// Beat 3 (index 2): the hall stays scattered and the trace stays hidden until the guess is locked; then the tiles snap
// into phase over 1.6 s while the clicks pile up and a noise roar builds, and the reveal is drawn on the square wave.
let syLkAt=null,syLkPos=-1;
function syLk(){if(b<2)return 0;if(b>2)return 1;if(syLkPos!==pos){syLkPos=pos;syLkAt=null}
 if(!PRED.locked('swing10k'))return 0;if(syLkAt===null)syLkAt=tb;return ease(cl((tb-syLkAt)/1.6))}
const setFig=(big,small)=>{const el=document.getElementById('fig');if(!el||el.textContent===big+small)return;el.innerHTML='';const n=document.createElement('b');n.textContent=big;el.append(n,small)};
function sceneSync(T){syncBody(T);vig()}
function syncBody(T){syAudio(T);if(b>=4){const f=k(4,0,.8);if(f<1){b=3;tb=99+tb;try{syncOld(T)}finally{b=4;tb-=99}c.globalAlpha=f;c.fillStyle='#000';c.fillRect(0,0,W,H);c.globalAlpha=1}syncDeriv(T);return}syncOld(T);if(b===2)syPred();if(b===3)syLive(T)}
function syncOld(T){const n=narrow(),{x:gx,w}=L(),
 solo=1-k(1,0,1.2),sy=syLk(),sc4=k(3,0,1.6),top=H*(n?.22:.25);
 const rot=-.35+.08*Math.sin(T*.12),hw=n?w:Math.min(w*1.15,W*.62),sc=(n?W*.1:Math.min(hw/7,H*.1))*mix(1.25,1,1-solo),
  cx=gx+hw*.5,cy=top+(n?H*.1:H*.11);

 if(sc4<.5){const p0=hall(cx,cy,sc,rot,sy,solo,T);
  if(solo>.02){line([[p0[0]-10,p0[1]-8],[p0[0]-40,p0[1]-40]],GR,solo,1);txt('one GPU',p0[0]-44,p0[1]-44,INK,'right',13,solo)}}

 // lower band: phase clock (left) and power trace (right)
 const by=top+(n?H*.2:H*.26),bh=n?H*.11:H*.15,cr=Math.min(bh*.45,62),ccx=gx+cr+12,ccy=by+bh*.5;
 const pa=1-cl(sc4*2),ca=0;
 if(ca>0){c.globalAlpha=ca;c.strokeStyle=AX;c.lineWidth=1;c.beginPath();c.arc(ccx,ccy,cr,0,6.283);c.stroke();c.globalAlpha=1;
  let sx=0,sy2=0;for(let i=0;i<NS;i++){const ph=((T*FQ+ph0[i]*(1-sy))%1+1)%1,an=-Math.PI/2+ph*6.283;sx+=Math.cos(an);sy2+=Math.sin(an);dot(ccx+cr*Math.cos(an),ccy+cr*Math.sin(an),1.8,ph<DUTY?G:GR,ca*.8)}
  line([[ccx,ccy],[ccx+sx/NS*cr*.95,ccy+sy2/NS*cr*.95]],INK,ca,1.4);
  txt('GPU phases',ccx,ccy+cr+20,GR,'center',13,ca)}
 const wx=gx+40,ww=n?w-40:Math.min(600,W*.53-wx),wy=by,wh=bh,qa=pa,hide=b===2&&!PRED.locked('swing10k');
 syWave={wx,ww,wy,wh,n};
 if(hide&&qa>0){c.globalAlpha=qa*.5;c.strokeStyle=AX;c.setLineDash([4,5]);c.strokeRect(wx+.5,wy+.5,ww,wh);c.setLineDash([]);c.globalAlpha=1;
  txt('total power: hidden until you lock your guess',wx+ww/2,wy+wh/2+5,GR,'center',13,qa)}
 if(qa>0&&!hide){axes(wx,wy,ww,wh,solo>.5?'power of one GPU':'total power of the hall','time','power',qa);
  const pts=[];let mn=1,mx=0;for(let j=0;j<=HIST;j++){const tau=T-(HIST-j)*.02;let m=0;if(solo>.98)m=on(0,tau,0)?1:0;else{for(let i=0;i<NS;i++)m+=on(i,tau,sy);m/=NS;m=mix(m,on(0,tau,0)?1:0,solo)}mn=Math.min(mn,m);mx=Math.max(mx,m);pts.push([wx+j/HIST*ww,wy+wh*(1-.06-.88*m)])}
  line(pts,G,qa,1.6);
  if(b===1&&!n){const sw=Math.max(mx-mn,.002),y1=wy+wh*(1-.06-.88*mx),y2=wy+wh*(1-.06-.88*mn),xa=wx+ww+12;line([[xa-4,y1],[xa+4,y1]],INK,qa,1);line([[xa,y1],[xa,y2]],INK,qa,1);line([[xa-4,y2],[xa+4,y2]],INK,qa,1);
   txt(`swing ${(sw*100).toFixed(0)}%`,xa+8,(y1+y2)/2+4,INK,'left',13,qa)}}

 // beat 3: scaling plot, N vs sqrt N, log-log
 if(sc4>.5){const a=cl(sc4*2-1),px=gx+24,pw=n?w-40:Math.min(W*.5,640),py=top+(n?30:30),ph=n?H*.3:H*.36;
  axes(px,py,pw,ph,'how the swing grows with hall size','number of GPUs, N','swing, × one GPU',a);
  const X=d=>px+d/4*pw,Y=d=>py+ph-d/4*ph;
  for(let d=0;d<=4;d++){txt(['1','10','100','1k','10k'][d],X(d),py+ph+18,AX,'center',13,a);if(d)txt(['1','10','100','1k','10k'][d],px-6,Y(d)+4,AX,'right',13,a*.8)}
  const g=cl(sc4*2-1),lin=[],sq=[];for(let j=0;j<=40;j++){const d=4*j/40*g;lin.push([X(d),Y(d)]);sq.push([X(d),Y(d/2)])}
  line(sq,GR,a,1.4);line(lin,G,a,2);
  const e=4*g;dot(X(e),Y(e),3.5,G,a);dot(X(e),Y(e/2),3.5,GR,a);
  if(g>.98){txt('in step: grows like N',X(4)+26,Y(4)+5,G,'left',13,a);txt('independent: grows like √N',X(4)+26,Y(2)+5,GR,'left',13,a)}}}

// ---- live hall: up to 10k GPUs, each a 70 % duty square wave with its own phase; lock pulls the phases together.
const NMAX=10000,syR=SIM.rng(7),syPh=Float64Array.from({length:NMAX},()=>syR()),SIG1=Math.sqrt(DUTY*(1-DUTY)),NK=48;
const sy={N:1000,lock:0,last:-1,prevOn:null,sig:0,sw:0,samp:new Float64Array(NK)};
const syOn=(i,t,lk)=>((t*FQ+syPh[i]*(1-lk))%1+1)%1<DUTY;
// sample the summed draw at NK instants across one step; return the measured spread in units of one GPU's σ
function syMeasure(N,lk,t0){let m=0,mn=1e9,mx=-1e9;const per=1/FQ;
 for(let q=0;q<NK;q++){const t=t0+q/NK*per;let s=0;for(let i=0;i<N;i++)if(syOn(i,t,lk))s++;sy.samp[q]=s;m+=s;mn=Math.min(mn,s);mx=Math.max(mx,s)}
 m/=NK;let v=0;for(let q=0;q<NK;q++)v+=(sy.samp[q]-m)**2;return{sig:Math.sqrt(v/NK),sw:mx-mn}}
// one click per frame that has compute edges; loudness follows the measured σ on a log scale (1 GPU .. 10k locked)
function syAudio(T){const N=b===0?1:b<3?NS:Math.round(sy.N),lk=b===0?0:b<3?syLk():sy.lock,ph=b<3?ph0:null;
 // the roar: band noise that swells while the tiles snap into phase, then settles
 if(b===2&&syLkAt!==null){const u=tb-syLkAt,g=.2*cl(u/1.6)*cl(1-(u-2.2)/2.5);if(g>0)AUD.noise('syRoar',{g,f:180+500*cl(u/1.6),q:.7})}
 if(!AUD.on){sy.last=T;return}
 let edges=0;if(sy.last>=0&&T>sy.last){for(let i=0;i<N;i++){const a=ph?((sy.last*FQ+ph[i]*(1-lk))%1+1)%1<DUTY:syOn(i,sy.last,lk),z=ph?((T*FQ+ph[i]*(1-lk))%1+1)%1<DUTY:syOn(i,T,lk);if(z&&!a)edges++}}
 sy.last=T;if(!edges)return;
 const sg=b<3?(b===0?SIG1:syMeasure(Math.min(N,NS),lk,T).sig):sy.sig*SIG1,g=.02+.3*cl(Math.log10(1+sg/SIG1)/4);
 AUD.click(g,1400+400*cl(edges/N))}
// PRED before the reveal: how big is the swing of the modelled site trace?
const S1=SIM.trace('S1'),S1sw=S1?(Math.max(...S1.hi)-Math.min(...S1.hi))/20*100:null;
function syPredSpec(){return{q:'At 10k GPUs in step, the swing is what % of the 20 MW site?',unit:'%',min:1,max:100,log:true,truth:S1sw,fmt:v=>v.toFixed(0)}}
let syWave=null;
function syPred(){const n=narrow(),v=syWave,a=k(2,1.2,2.2);if(!v)return;const x=n?L().x:v.wx,y=n?H*.64:PRED.slot().y,w=n?W-2*x:PRED.slot().w;
 if(!PRED.locked('swing10k')){PRED.ask('swing10k',{...syPredSpec(),x,y,w,a});return}
 // the reveal sits on the square wave: a bracket for the modelled site swing, then guess -> truth under it
 const u=cl((tb-(syLkAt??0)-1.2)/1),sw=S1sw||0,yt=v.wy+v.wh*.06,yb=yt+v.wh*.88*sw/100,xb=v.wx+v.ww+14;
 if(u>0&&!n){line([[xb-5,yt],[xb+5,yt]],G,u,1.4);line([[xb,yt],[xb,yb]],G,u,1.4);line([[xb-5,yb],[xb+5,yb]],G,u,1.4);
  txt(sw.toFixed(0)+'%',xb+12,(yt+yb)/2+2,G,'left',16,u,"'JetBrains Mono',monospace");txt('of 20 MW',xb+12,(yt+yb)/2+20,GR,'left',13,u);
}
 if(u>0)PRED.reveal('swing10k',x,y,{spec:syPredSpec(),w,a:u})}
function syLive(T){const n=narrow(),{x:gx,w}=L(),a=k(3,1.2,2.2),px=gx+24,pw=n?w-40:Math.min(W*.5,640),top=H*(n?.22:.25),py=top+30,ph=n?H*.3:H*.36;
 const ky=n?H*.665:H*.84,kw=n?(w-40)/2-10:220;
 GAP.knob('syLock',{x:px,y:ky,w:kw,label:'phase lock',min:0,max:1,get:()=>sy.lock,set:v=>sy.lock=v,fmt:v=>(v*100).toFixed(0)+' %',a,col:G});
 GAP.knob('syN',{x:px+kw+(n?20:60),y:ky,w:kw,label:'GPUs, N',min:1,max:NMAX,log:true,get:()=>sy.N,set:v=>sy.N=Math.round(v),fmt:v=>Math.round(v).toLocaleString('en-US'),a});
 const N=Math.round(sy.N),r=syMeasure(N,sy.lock,T);sy.sig=r.sig/SIG1;sy.sw=r.sw;
 // the measured point on the scaling plot
 const X=d=>px+d/4*pw,Y=d=>py+ph-d/4*ph,lx=Math.log10(N),ly=Math.log10(Math.max(1e-3,sy.sig));
 if(a>0){line([[X(lx),py+ph],[X(lx),Y(cl(ly,0,4))]],AX,a*.6,1);dot(X(lx),Y(cl(ly,0,4)),5,INK,a);glow(X(lx),Y(cl(ly,0,4)),18,G,a*.4);
  txt('σ measured = '+(sy.sig<10?sy.sig.toFixed(2):Math.round(sy.sig).toLocaleString('en-US'))+' × one GPU',px,ky-(n?28:46),INK,'left',n?13:15,a,"'JetBrains Mono',monospace");
}
 setFig(Math.round(sy.sig/Math.sqrt(N))+'×','over random timing, N = '+N.toLocaleString('en-US'))}


scene(0,{t:'Thousands of GPUs, one heartbeat',d:T=>{sceneSync(T)},beats:[
 {h:'a GPU computes, then waits',p:'What does one chip do during training? It runs flat out for about 70% of each step, then idles while it swaps gradients. Its power is a square wave.',f:['~70%','time computing'],n:'Square wave per GPU: compute about 70% of a step, then idle on the all-reduce. Caveats: the 70% duty is a round figure for the picture; the hall layout is a sketch.'},
 {h:'random timing cancels',p:'If each chip switched at its own random moment, one chip’s high would fill another’s low. The total stays nearly flat, and the swing grows only like √N.',e:'σ_total = √N · σ',f:['√N','averaging'],n:'With random timing the phases scatter around the clock. The clock shows 120 sampled GPU phases; the white line is their mean phase vector. The swing label is the real spread of the plotted sum.'},
 {h:'training locks them in step',q:'swing10k',i:true,pq:'Now every chip waits for the same all-reduce before its next step. What happens to the phases, and how big does the swing get? Lock a guess and watch.',p:'Every chip waits for the same all-reduce, so all the phases pile onto one point. Nothing cancels, and the whole hall swings as one giant square wave.',f:['N×','no cancellation'],n:'The trace stays hidden until the guess is locked. Then the phases snap together, the clicks pile into one beat with a swelling roar, and the summed trace becomes the single-GPU square wave scaled by N. The green bracket on the wave is the modelled S1 site trace (one big sync job): (max − min) over its 20 s high-rate window divided by the 20 MW site, and the reveal compares your guess with it. Caveats: the S1 trace is a modelled scenario from ws_traces.py; no measured trace is used.'},
 {h:'why this is a new problem',i:true,p:'Drag the lock and the hall size, and watch the measured swing. Locked in step it grows like N, so at ten thousand GPUs it is a hundred times what random timing gives!',e:'σ_total = N · σ, so the gain is √N',f:['100×','at 10k GPUs'],n:'Live: up to 10,000 GPUs, each a 70 % duty square wave with its own random phase; the lock slider scales every phase offset toward zero. σ is the standard deviation of the summed draw, sampled at 48 instants across one step every frame, in units of one GPU (√(0.7 × 0.3)). The hero number is the measured σ divided by √N, the gain over random timing at your settings. Sound: one click per frame with compute edges, loudness on a log scale of the measured σ. Caveats: the 70 % duty is a round figure.'},
 {h:'where √N comes from',p:'Why exactly √N? The variance of a sum has N self-terms and N(N−1) cross-terms. Independent chips zero the cross-terms; chips in step fill them all, and the pairs swamp everything.',e:'Var(ΣP) = Nσ² + N(N−1)·Cov',f:['N²','pairs win'],n:'Write the hall’s power as a sum of N chips and take its variance. Independent: every cross-term is zero, so the spread grows like √N. In step: every cross-term equals a self-term, so the N² pairs win. The matrix shows N = 12; the ring cycles between scattered and locked phases (its dots turn green when locked); for N = 12, √N = 3.5 and N = 12 and the swing readout is computed live from the drawn cells. Caveats: textbook relation, no model numbers.'}]});
})();
