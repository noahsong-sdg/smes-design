// Scene -1: drag the swing. The reader shapes a toy GPU square wave (depth, period) and sees the power and energy the
// buffer must supply. Model numbers from the headline coil (facts.md): 18.95 MW buffer power, 19.7 MJ design duty,
// 52.6 MJ stored, 29.6 MJ usable. The toy: duty D = 0.7 compute share, the grid carries the mean, the buffer the rest.
(()=>{
const JM="'JetBrains Mono',monospace",GR='#8a908d';
const ds={dP:10,Tp:6,t:0},D=.7,DUTY=19.7,USE=29.6,STORE=52.6,PB=18.95;
const eBuf=()=>ds.dP*D*(1-D)*ds.Tp; // MJ: peak-to-peak of the running sum of a zero-mean square wave
function draw(T){const nw=narrow(),x0=L().x,w=Math.min(W*.5,W-x0-580),y0=H*.26,h=H*.28,y1=y0+h,Pmax=28,Y=p=>y1-p/Pmax*h,a=k(0,0,.8);
 ds.t+=1/60;const base=20-ds.dP*D,load=t=>{const ph=((t/ds.Tp)%1+1)%1;return ph<D?base+ds.dP:base},mean=base+ds.dP*D,span=Math.max(12,ds.Tp*2.2);
 for(const p of[0,10,20])txt(p+' MW',x0-6,Y(p)+4,GR,'right',11,a,JM),line([[x0,Y(p)],[x0+w,Y(p)]],'#1c201e',a,1);
 const pts=[];for(let i=0;i<=300;i++){const t=ds.t-span+i/300*span;pts.push([x0+i/300*w,Y(load(t))])}
 c.globalAlpha=a*.14;c.fillStyle=G;c.beginPath();c.moveTo(x0,Y(mean));pts.forEach(p=>c.lineTo(p[0],p[1]));c.lineTo(x0+w,Y(mean));c.fill();c.globalAlpha=1;
 line(pts,INK,a,2);line([[x0,Y(mean)],[x0+w,Y(mean)]],B,a,1.5);txt('grid: the mean',x0+w+10,Y(mean)+4,B,'left',12,a);
 txt('GPU hall draw',x0,y0-16,INK,'left',13,a);
 GAP.knob('ds_dP',{x:x0,y:y1+56,w:Math.min(260,w*.45),label:'swing depth',min:2,max:20,get:()=>ds.dP,set:v=>ds.dP=Math.round(v*2)/2,fmt:v=>v.toFixed(1)+' MW',a});
 GAP.knob('ds_Tp',{x:x0+Math.min(300,w*.52),y:y1+56,w:Math.min(260,w*.45),label:'step period',min:1,max:20,log:true,get:()=>ds.Tp,set:v=>ds.Tp=+v.toPrecision(2),fmt:v=>v.toFixed(1)+' s',a});
 // energy bar
 const E=eBuf(),bx=x0,by=y1+130,bw=w,sc=bw/60,X=e=>bx+Math.min(60,e)*sc;
 line([[bx,by],[bx+bw,by]],'#2a2e2c',a,10);line([[bx,by],[X(E),by]],E>USE?Rd:G,a,10);
 txt('buffer energy '+E.toFixed(1)+' MJ per step',bx,by-14,E>USE?Rd:INK,'left',13,a,JM);
 if(b>=1){const a1=k(1,.2,1);[[DUTY,'design duty 19.7 MJ',O,'right'],[USE,'coil usable 29.6 MJ',G,'left']].forEach(([e,l,cl_,al])=>{line([[X(e),by-8],[X(e),by+10]],cl_,a1,2);txt(l,X(e)+(al==='left'?6:-6),by+30,cl_,al,12,a1,JM)})}
 if(E>60)txt('off the scale',bx+bw,by+22,Rd,'right',12,a,JM)}
scene(-1,{t:'Drag the swing',d:draw,beats:[
 {i:true,h:'shape the load',p:'A hall of GPUs computes, then waits, together. Drag the depth of that swing and how often it repeats. The grid can carry the steady average. Everything above and below it, the green area, lands on a buffer.',e:'E_buffer = ΔP · D (1 − D) · T, with D = 0.7',f:['your swing','drag depth and period'],n:'Toy square wave: compute share D = 0.7 of each step, the grid supplies the mean, the buffer the zero-mean remainder. The energy the buffer cycles per step is the peak-to-peak of the running sum, ΔP·D(1−D)·T. The real study splits the load by frequency (about 1 Hz) rather than by mean; that is the split scene. The buffer swings from −ΔP·D to +ΔP·(1−D), so −7 to +3 MW at the defaults. Caveats: this is a toy square wave; the site trace comes later.'},
 {i:true,h:'what we will price',p:'The study sizes one coil for a 20 MW site. It must deliver about 19 MW and cycle 19.7 MJ. It stores 52.6 MJ but can only use 29.6 MJ, because the current never drops below two thirds of its peak. Drag the swing past that line and the buffer must grow.',e:'usable = (1 − 0.661²) × 52.6 MJ = 29.6 MJ',f:['18.95 MW','buffer power'],n:'Headline coil (live/headline_design.py, facts.md): E 52.6 MJ, I 4.07 kA, s_min 0.661, usable 29.6 MJ, buffer power 18.95 MW, design duty 19.7 MJ from the synthetic site load. Caveats: the duty comes from the modelled site load; the toy only illustrates it.'}]});
})();
