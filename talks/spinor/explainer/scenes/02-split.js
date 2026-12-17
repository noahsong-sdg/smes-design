// Scene 2: split. Registers itself with scene(key, spec). One accent: G (the fast residual the buffer handles).
// Data: the modelled S1 site trace (SIM.trace), 20 s at 50 Hz. The low-pass, residual, spectrum and ΔE are computed here.
(()=>{
const AX='#5b615e',GR='#8a908d',MONO="'JetBrains Mono',monospace";
const TR=SIM.trace('S1'),RAW=TR?Float64Array.from(TR.hi):new Float64Array(1000).fill(15),NP=RAW.length,DT=TR?1/TR.hi_hz:.02,DUR=NP*DT;
const sp={fc:1,lo:null,fast:null,E:null,mn:0,mx:0,imn:0,imx:0,key:-1};
// zero-phase low-pass: two forward-backward passes of a one-pole filter (4th order magnitude, no lag)
function lowpass(x,fc){const a=1-Math.exp(-2*Math.PI*fc*DT),y=Float64Array.from(x);
 for(let p=0;p<2;p++){let s=y[0];for(let i=0;i<NP;i++){s+=a*(y[i]-s);y[i]=s}s=y[NP-1];for(let i=NP-1;i>=0;i--){s+=a*(y[i]-s);y[i]=s}}return y}
// ΔE for a crossover: the buffer absorbs P − P̄; its energy falls as it gives power out
function split(fc){const lo=lowpass(RAW,fc),fast=new Float64Array(NP),E=new Float64Array(NP);let e=0,mn=0,mx=0,imn=0,imx=0;
 for(let i=0;i<NP;i++){fast[i]=RAW[i]-lo[i];e-=fast[i]*DT;E[i]=e;if(e<mn){mn=e;imn=i}if(e>mx){mx=e;imx=i}}
 return{lo,fast,E,mn,mx,imn,imx,dE:mx-mn}}
function upd(){if(sp.key===sp.fc)return;Object.assign(sp,split(sp.fc));sp.key=sp.fc}
const dE1=split(1).dE;
// amplitude spectrum of the window by direct DFT, then log-binned for the plot (computed once)
const NB=44,FLO=.05,FHI=25,SPEC=(()=>{const m=new Float64Array(NP),half=NP>>1,amp=new Float64Array(half);let mu=0;for(let i=0;i<NP;i++)mu+=RAW[i];mu/=NP;
 for(let i=0;i<NP;i++)m[i]=(RAW[i]-mu)*(.5-.5*Math.cos(2*Math.PI*i/(NP-1)));
 for(let kq=1;kq<half;kq++){let re=0,im=0;const w=2*Math.PI*kq/NP;for(let i=0;i<NP;i++){re+=m[i]*Math.cos(w*i);im-=m[i]*Math.sin(w*i)}amp[kq]=Math.hypot(re,im)}
 const out=new Float64Array(NB),cnt=new Float64Array(NB);for(let kq=1;kq<half;kq++){const f=kq/(NP*DT),j=Math.floor(Math.log(f/FLO)/Math.log(FHI/FLO)*NB);if(j>=0&&j<NB){out[j]+=amp[kq]*amp[kq];cnt[j]++}}
 let mxv=0;for(let j=0;j<NB;j++){out[j]=cnt[j]?Math.sqrt(out[j]/cnt[j]):0;mxv=Math.max(mxv,out[j])}
 const lg=[];for(let j=0;j<NB;j++)lg.push(out[j]>0?Math.log10(out[j]/mxv):-9);return lg.map(v=>cl((v+3)/3))})();

function frame(x,y,w,h,title,yl,a){if(a<=0)return;line([[x,y],[x,y+h],[x+w,y+h]],AX,a,1);txt(title,x,y-10,INK,'left',13,a);if(yl)txt(yl,x-8,y+8,AX,'right',13,a)}
function lay(){const n=narrow(),{x:x0,w}=L(),x=x0+(n?30:40),tw=n?w-40:Math.min(W*.46,600),h=n?H*.09:b===0?Math.min(H*.36,290):Math.min(H*.17,136),y0=H*(n?.22:.24),y2=y0+h+(n?48:70);return{n,x,tw,h,y0,y2}}
const setFig=(big,small)=>{const el=document.getElementById('fig');if(!el||el.textContent===big+small)return;el.innerHTML='';const n=document.createElement('b');n.textContent=big;el.append(n,small)};
const cur=T=>((T*.999)%DUR)/DT|0;
function plotSeries(arr,x,y,w,h,lo,hi,col,a,lw,i1=NP){const pts=[];const st=Math.max(1,Math.floor(NP/(w*1.2)));for(let i=0;i<i1;i+=st)pts.push([x+i/NP*w,y+h*(1-(arr[i]-lo)/(hi-lo))]);line(pts,col,a,lw)}
function timeAxis(x,y,w,a){[0,5,10,15,20].forEach(t=>txt(String(t),x+t/DUR*w,y+16,AX,'center',13,a));txt('s',x+w+12,y+16,AX,'left',13,a)}
function fcKnob(Lr,y,a){GAP.knob('spFc',{x:Lr.x,y,w:Lr.n?Lr.tw:260,label:'crossover frequency',min:.05,max:10,log:true,get:()=>sp.fc,set:v=>sp.fc=+v.toPrecision(3),fmt:v=>(v<1?v.toFixed(2):v.toFixed(1))+' Hz',a,col:G})}
function cursor(x,y,h,w,T,a){const i=cur(T);line([[x+i/NP*w,y],[x+i/NP*w,y+h]],GR,a*.5,1)}

// row 1: site draw with the slow part; row 2 changes per beat
function draw(T){const Lr=lay(),{n,x,tw,h,y0,y2}=Lr;upd();
 const a0=k(0,0,1)*(b===2?.3:1),sp1=b>=1?(b===1?k(1,0,1.5):1):0;
 if(b<3){frame(x,y0,tw,h,'site draw, MW','',a0);
  [10,20].forEach(v=>txt(String(v),x-8,y0+h*(1-v/22)+4,AX,'right',13,a0*.8));
  plotSeries(RAW,x,y0,tw,h,0,22,INK,a0*(1-.5*sp1),1.2);
  if(sp1>0)plotSeries(sp.lo,x,y0,tw,h,0,22,INK,sp1,2.2,Math.floor(NP*cl(sp1*1.05)));
  if(sp1>.5&&!n&&b===1)txt('slow part: to the grid',x+tw+12,y0+h*(1-sp.lo[NP-1]/22)+4,INK,'left',13,sp1)
  cursor(x,y0,h,tw,T,a0);if(b===0)timeAxis(x,y0+h,tw,a0)}
 if(b===1)drawSpec(Lr,T);
 if(b===2)drawFast(Lr,T,y2,k(2,0,1.5));
 if(b===3)drawEnergy(Lr,T);
 spAudio(T)}
function drawSpec({n,x,tw,h,y2},T){const a=k(1,.4,1.6),sh=h*1.1,fx=f=>x+Math.log(f/FLO)/Math.log(FHI/FLO)*tw,bw=tw/NB;
 frame(x,y2,tw,sh,'power by frequency, this window','',a);
 for(const[f,l]of[[.1,'0.1'],[1,'1'],[10,'10']])txt(l,fx(f),y2+sh+16,AX,'center',13,a);txt('Hz',x+tw+12,y2+sh+16,AX,'left',13,a);
 const xc=fx(sp.fc);for(let j=0;j<NB;j++){const bx=x+j*bw,lo=bx+bw/2<xc;c.globalAlpha=a*(lo?.5:.85);c.fillStyle=lo?GR:G;const hh=SPEC[j]*sh*.92;c.fillRect(bx+.5,y2+sh-hh,bw-1.5,hh);c.globalAlpha=1}
 line([[xc,y2-2],[xc,y2+sh]],INK,a,1);
 fcKnob({n,x,tw},y2+sh+(n?52:62),a);if(b===1)setFig(sp.fc<1?sp.fc.toFixed(2)+' Hz':sp.fc.toFixed(1)+' Hz','crossover')}
function drawFast({n,x,tw,h},T,y2,fa){if(fa<=0)return;const mid=y2+h*.5,A=Math.max(1,...sp.fast.map(Math.abs)),fs=h*.5/A;
 frame(x,y2,tw,h,'fast residual P − P̄: to the buffer','',fa);txt('+'+A.toFixed(0)+' MW',x-8,y2+8,AX,'right',13,fa);txt('−'+A.toFixed(0),x-8,y2+h,AX,'right',13,fa);
 line([[x,mid],[x+tw,mid]],AX,fa*.6,1);const cut=Math.floor(NP*cl(fa*1.1)),st=Math.max(1,Math.floor(NP/tw));
 c.globalAlpha=.18*fa;c.fillStyle=G;for(let i=0;i<cut;i+=st){const v=sp.fast[i],Y1=mid-v*fs;c.fillRect(x+i/NP*tw,Math.min(mid,Y1),tw/NP*st+.6,Math.abs(Y1-mid))}c.globalAlpha=1;
 plotSeries(sp.fast,x,y2,tw,h,-A,A,G,fa,1.3,cut);timeAxis(x,y2+h,tw,fa);if(b===2)setFig('±'+A.toFixed(0)+' MW','fast swing, '+(sp.fc<1?sp.fc.toFixed(2):sp.fc.toFixed(1))+' Hz split');
 if(b===2){const px=x,pw=n?tw:Math.min(380,W*.34);PRED.ask('dE',{...predSpec(),x:px,y:n?H*.68:H*.86,w:pw,a:k(2,1.6,2.6)})}}
const predSpec=()=>({q:'How much energy must the buffer hold, with a 1 Hz split?',unit:'MJ',min:.1,max:100,log:true,truth:dE1,fmt:v=>v<1?v.toFixed(2):v.toFixed(1)});
function drawEnergy({n,x,tw,y0},T){const a=k(3,0,1),dr=k(3,.4,2.4),br=k(3,2,2.8),h=n?H*.2:Math.min(H*.3,240),y2=y0;
 frame(x,y2,tw,h,'energy in the buffer, running sum of −(P − P̄)','MJ',a);
 const{E,mn,mx}=sp,span=Math.max(mx-mn,1e-3),Ye=v=>y2+h*.92-(v-mn)/span*h*.84,cut=Math.floor(NP*dr),st=Math.max(1,Math.floor(NP/tw));
 const pts=[];for(let i=0;i<=cut&&i<NP;i+=st)pts.push([x+i/NP*tw,Ye(E[i])]);line(pts,INK,a,1.6);
 const xa=x+tw+14;line([[xa-4,Ye(mx)],[xa+4,Ye(mx)]],G,br,1);line([[xa,Ye(mx)],[xa,Ye(mn)]],G,br,1);line([[xa-4,Ye(mn)],[xa+4,Ye(mn)]],G,br,1);
 dot(x+sp.imx/NP*tw,Ye(mx),3,G,br);dot(x+sp.imn/NP*tw,Ye(mn),3,G,br);
 txt('ΔE = '+(sp.dE<1?sp.dE.toFixed(2):sp.dE.toFixed(1))+' MJ',xa+8,(Ye(mx)+Ye(mn))/2+5,G,'left',n?13:16,br,MONO);
 timeAxis(x,y2+h,tw,a);cursor(x,y2,h,tw,T,a);
 fcKnob({n,x,tw},y2+h+(n?48:64),a);
 setFig((sp.dE<1?sp.dE.toFixed(2):sp.dE.toFixed(1))+' MJ','buffer swing at '+(sp.fc<1?sp.fc.toFixed(2):sp.fc.toFixed(1))+' Hz');
 const ra=k(3,1.4,2.2);if(ra>0)PRED.reveal('dE',x,n?y2+h+96:PRED.slot().y,{spec:predSpec(),w:n?tw:Math.min(300,tw),a:ra})}
// sound: the slow part as a low tone on the left, the fast residual as noise on the right, played at the cursor
function spAudio(T){if(!AUD.on||b<1)return;const i=cur(T),slow=sp.lo[i],fast=sp.fast[i];
 AUD.tone('spLo',{f:50+4*slow,g:.05,type:'triangle',pan:-.9});
 AUD.noise('spHi',{g:cl(Math.abs(fast)/8)*.12,f:1800,q:.8,pan:.9})}

function prVig(){const g=c.createRadialGradient(W*.4,H*.45,Math.min(W,H)*.3,W*.4,H*.45,Math.hypot(W,H)*.62);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=g;c.fillRect(0,0,W,H)}

scene(1,{t:'Split the swing by speed',d:T=>{draw(T);prVig()},beats:[
 {h:'one trace, two jobs',p:'Here is twenty seconds of our modelled site: one big training job drawing up to about 19 MW, with deep dips every time the GPUs stall together. That is the 62% swing you just guessed, about 12 MW from top to bottom. Can one machine handle both the drift and the dips?',f:['20 MW','site'],n:'The curve is the modelled S1 trace (one big sync job) from ws_traces.py, exported to live/traces.js: 20 s at 50 Hz starting 60 s into the 1,200 s run. Caveats: it is a modelled scenario with a parametric GPU square wave; no measured trace is used.'},
 {h:'the grid takes the slow part',p:'Sort the load by frequency. Below about one hertz it changes gently enough for generators to follow, so a low-pass filter peels that part off for the grid. Drag the split and watch what the grid keeps.',e:'P̄(t) = P(t) filtered below f꜀',f:['1 Hz','crossover'],i:true,n:'Live: the spectrum is a Hann-windowed DFT of this 20 s window, log-binned; the bold line is a zero-phase low-pass (two forward-backward passes of a one-pole filter) at the knob frequency. Caveats: a 20 s window cannot resolve content below about 0.1 Hz.'},
 {h:'the buffer takes the rest',p:'What is left averages to zero. With a 1 Hz split it swings only about 3 MW either side of zero, because the grid follows the slow edges of each 12 MW dip and the buffer gets the sharp corners. The shaded area is energy the buffer swallows and gives back, millions of times a year. So how big must the buffer be?',e:'E_buffer = −∫ (P − P̄) dt',f:['±3 MW','fast swing, 1 Hz split'],q:'dE',i:true,n:'Residual = trace minus the low-pass at the chosen crossover. Shading above the line is the buffer discharging, below it charging. The guess is for the 1 Hz split.'},
 {h:'how big must the buffer be?',p:'The running sum of the residual is the energy in the buffer, and the gap between its highest and lowest point is what we must hold. This 20 s window needs about 1.7 MJ. A full year has worse stretches, so the design duty is 19.7 MJ. Drag the split lower and the buffer has to grow.',e:'ΔE = max E(t) − min E(t)',f:['ΔE','sets the size'],i:true,n:'Live: ΔE is recomputed from the modelled S1 window each time the crossover moves. Over this 20 s window a 1 Hz split needs about 1.7 MJ; the design duty in workstreams/traces.md, over a longer synthetic load, needs 19.7 MJ, The headline coil stores 52.6 MJ but can only use the energy between 66% and full current: (1 − 0.661²) × 52.6 = 29.6 MJ, which covers the 19.7 MJ duty with headroom. The 62% swing in the sync scene is the whole S1 trace top to bottom (about 12 MW); the ±3 MW here (peak of the residual, computed live) is only the part above the split. Sound: the slow part is a low tone in the left ear, the fast residual noise in the right. The y scale of the energy plot is set by this window, about 1.7 MJ full scale at 1 Hz. Caveats: one 20 s window understates the worst case over a year.'}]});
})();
