// Scene 7.3: real magnets vs break-even. Every built magnet in the dataset, a live least-squares fit, and a factory that
// learns along Wright's law with progress-ratio and starting-multiple knobs.
(()=>{
const GR='#8a908d',AX='#5b615e',JM="'JetBrains Mono',monospace";
// studies/magnet/inputs/data.csv: 34 solenoids digitised from Green & Strauss 2007 Fig. 2, E MJ, cost M 2007 USD (names not given there)
const rmD=[[1180.4,187.07],[2526.1,119.51],[118.5,33.76],[781.7,30.84],[106.3,24.89],[127.2,24.68],[122,21.7],[113,19.58],[391.6,19.54],[39.5,18.15],[77.7,15.67],[53.8,12.95],[70.5,12.33],[17.8,11.46],[27.4,10.91],[34.4,10.2],[23.3,10.15],[29.7,8.75],[24.7,8.41],[32.3,8.57],[11.9,7.71],[53.9,7.72],[19.7,6.07],[11.8,5.35],[11.9,4.05],[3.9,3.94],[10.8,3.93],[3,3.49],[10.8,3.29],[6.9,2.65],[92.2,.8],[5.5,.73],[3.2,.7],[7.5,.36]];
// Re-evaluated at the 52.6 MJ headline coil (live/headline_design.py cost_musd, mf 1, ×1.56 MULT as series.py does):
// tape $1.869M + rest $1.064M = bottom-up $2.933M; fit median first unit $16.21M (magnet_cost.fit.predict(52.6, .5)) = 5.53× bottom-up, mf 13.48. MFT is the series-study target.
const CPI=1.56,E0=52.60,BU=2.933,TAPE=1.869,REST=1.064,MF1=13.485,MFT=2.35;
const pts=rmD.map(([e,c])=>[e,c*CPI]);
const fit=(()=>{const n=pts.length,X=pts.map(p=>Math.log(p[0])),Y=pts.map(p=>Math.log(p[1])),mx=X.reduce((a,b)=>a+b)/n,my=Y.reduce((a,b)=>a+b)/n;
 let sxy=0,sxx=0;for(let i=0;i<n;i++){sxy+=(X[i]-mx)*(Y[i]-my);sxx+=(X[i]-mx)**2}const b=sxy/sxx,a=my-b*mx;return{a,b,at:e=>Math.exp(a+b*Math.log(e))}})();
const rm={pr:.8,mf1:MF1,rate:10,n:1,t0:0};
// series.py rounds the unit count up (math.ceil), so the browser does too
const units=(pr,mf1)=>mf1<=MFT?1:Math.ceil(Math.pow(MFT/mf1,1/Math.log2(pr))-1e-9);
function b0(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.52),y0=H*(nw?.2:.22),h=H*(nw?.3:.42),py=y0+16;
 const X=e=>x+(Math.log10(e)-.3)/(3.6-.3)*w,Y=c=>py+h-(Math.log10(c)+.5)/(2.6+.5)*h;
 line([[x,py],[x,py+h],[x+w,py+h]],AX,a,1);txt('cost of one built magnet, $M 2026 (log)',x,py-8,AX,'left',12,a);txt('stored energy, MJ (log)',x+w,py+h+30,AX,'right',12,a);
 [[2,'2'],[10,'10'],[100,'100'],[1000,'1000']].forEach(([v,s])=>txt(s,X(v),py+h+16,AX,'center',12,a,JM));[1,10,100].forEach(v=>txt(String(v),x-6,Y(v)+4,AX,'right',12,a,JM));
 const gl=k(0,.6,1.6);line([[X(2),Y(fit.at(2))],[X(3000),Y(fit.at(3000))]],INK,a*gl*.5,1);
 let hv=-1,hd=12;pts.forEach((p,i)=>{const px=X(p[0]),pyy=Y(p[1]),s=k(0,.2+i*.03,.6+i*.03);dot(px,pyy,3,GR,a*s);const d=Math.hypot(M.x-px,M.y-pyy);if(d<hd){hd=d;hv=i}});
 // ours: bottom-up and the break-even ceiling
 const ox=X(E0),la=k(0,1.6,2.4)*a;dot(ox,Y(BU),4,G,la);dot(ox,Y(fit.at(E0)),4,INK,la);line([[ox,Y(BU)],[ox,Y(fit.at(E0))]],AX,la,1);
 line([[ox,Y(BU+(MFT-1)*REST)],[ox+60,Y(BU+(MFT-1)*REST)]],G,la,1);txt('series target $'+(BU+(MFT-1)*REST).toFixed(1)+'M',ox+64,Y(BU+(MFT-1)*REST)+4,G,'left',12,la);
 txt('our bottom-up $'+BU.toFixed(2)+'M',ox+8,Y(BU)+16,G,'left',12,la);
 if(hv>=0){const p=pts[hv],px=X(p[0]),pyy=Y(p[1]);c.globalAlpha=a;c.strokeStyle=O;c.beginPath();c.arc(px,pyy,6,0,6.283);c.stroke();c.globalAlpha=1;
  txt('magnet #'+(hv+1)+': '+p[0]+' MJ, $'+p[1].toFixed(1)+'M',px+10,pyy-10,O,'left',12,a,JM)}
}
const rmQ={q:'Starting at 13.5× bottom-up and learning at 0.8 per doubling, how many coils until one reaches the series target?',unit:'units',min:1,max:1e5,log:true,truth:units(.8,MF1),fmt:v=>Math.round(v).toLocaleString()};
function b1(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.5);
 const sl=PRED.slot();PRED.ask('rmUnits',nw?{...rmQ,x,y:H*.36,w:Math.min(w,400),a}:{...rmQ,x:sl.x,y:sl.y,w:sl.w,a})}
function b2(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.52),y0=H*(nw?.19:.21),kw=Math.min(nw?w:w*.3,170);
 GAP.knob('rmPr',{label:'progress ratio',min:.7,max:.95,get:()=>rm.pr,set:v=>{rm.pr=v;rm.t0=T},fmt:v=>v.toFixed(2),x,y:y0+8,w:kw,a,col:INK});
 GAP.knob('rmMf',{label:'first unit mf',min:1,max:20,log:true,get:()=>rm.mf1,set:v=>{rm.mf1=v;rm.t0=T},fmt:v=>v.toFixed(1)+'×',x:nw?x:x+kw+28,y:nw?y0+48:y0+8,w:kw,a,col:INK});
 const nBE=units(rm.pr,rm.mf1),py=y0+(nw?130:64),ph=H*(nw?.2:.28),Nmax=Math.max(10,Math.min(1e6,nBE*4)),X=n=>x+Math.log10(n)/Math.log10(Nmax)*w,Y=m=>py+ph-Math.log10(m)/Math.log10(25)*ph;
 line([[x,py],[x,py+ph],[x+w,py+ph]],AX,a,1);txt('mf of unit n, × bottom-up on the non-tape part (log)',x,py-8,AX,'left',12,a);txt('unit number n (log), 1 to '+Math.round(Nmax).toLocaleString(),x+w,py+ph+16,AX,'right',12,a);
 [1,5,20].forEach(m=>txt(String(m),x-6,Y(m)+4,AX,'right',12,a,JM));
 line([[x,Y(MFT)],[x+w,Y(MFT)]],G,a*.8,1);txt('series target mf '+MFT,x+8,Y(MFT)+18,G,'left',12,a);
 const f=n=>rm.mf1*Math.pow(n,Math.log2(rm.pr)),cur=[];for(let i=0;i<=120;i++){const n=Math.pow(Nmax,i/120);cur.push([X(n),Y(Math.max(1,f(n)))])}line(cur,INK,a*.5,1.2);
 // the factory: unit count runs up the curve, one second of animation per log decade
 const run=Math.pow(10,cl((T-rm.t0)*.9,0,Math.log10(Nmax))),nn=Math.floor(run);if(nn!==rm.n){if(nn<=nBE)AUD.click(.04,600+400*Math.log10(nn+1));if(rm.n<nBE&&nn>=nBE)AUD.thud(.3);rm.n=nn}
 dot(X(run),Y(Math.max(1,f(run))),5,run>=nBE?G:O,a);
 const ty=py+ph+(nw?40:44);
 txt(isFinite(nBE)?'break-even at unit '+Math.round(nBE).toLocaleString():'no break-even',x,ty,run>=nBE?G:INK,'left',13,a,JM);
 const sl=PRED.slot();if(PRED.get('rmUnits'))PRED.reveal('rmUnits',nw?x:sl.x,nw?ty+78:sl.y,{w:nw?Math.min(w,320):sl.w,a,spec:rmQ})}
const rmT=[['central duty, $18k k1, 20 yr',2.35,222,1659,1],['no rack caps, $18k k1, 40 yr',2.67,149,963,1],['3 s lockstep, $12k k1.5',1.63,690,7895,3],['1 s lockstep, $12k k1.5',2.74,138,862,1],['1 s lockstep, 40 yr',3.19,86,451,1]];
function b3(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.52),y0=H*(nw?.2:.22),rh=nw?44:40,lw=nw?0:230,X=n=>x+lw+Math.log10(n)/4*(w-lw);
 txt('units to break even, series study at 63 MJ (pr 0.80)',x,y0,INK,'left',13,a);
 [1,10,100,1000,10000].forEach(n=>txt(String(n),X(n),y0+30+rmT.length*rh+6,AX,'center',12,a,JM));
 rmT.forEach((r,i)=>{const yy=y0+30+i*rh,p=k(3,.3+i*.2,1.1+i*.2);txt(r[0],x,yy+(nw?-6:4),GR,'left',12,a);
  line([[X(1),yy],[X(1)+(X(r[2])-X(1))*p,yy]],INK,a*.6,2);dot(X(r[2])*p+X(1)*(1-p),yy,3.5,INK,a);dot(X(r[4]),yy,3.5,G,a*p);
  txt(String(r[2]),X(r[2])+8,yy+4,INK,'left',12,a*p,JM)});
 txt('white: median first unit,  green: best 5 % of builders',x,y0+30+rmT.length*rh+28,GR,'left',12,a)}
// beat 4: the build-cost table. Every other mention of a magnet cost multiple in the deck points here.
const TBL=[['coil','basis','first unit','SMES wins below'],
 ['REBCO 52.6 MJ, 20 MW','× bottom-up, whole magnet','5.5×','never (< 1×)'],
 ['REBCO 52.6 MJ, 20 MW','mf, non-tape part','13.5','never'],
 ['NbTi 420 MJ, 100 MW','× materials','3.1–4.6×','3.3×'],
 ['NbTi 20 MW, older prices','$M','$4.5M','$1.21M']];
function b4(T,a){const{x}=L(),nw=narrow(),y0=H*(nw?.2:.24),cw=nw?[130,0,80,100]:[215,200,80,150],rh=nw?30:36;let cx=x;const xs=cw.map(w=>{const r=cx;cx+=w;return r});
 txt('what a built magnet costs, on each basis',x,y0-18,INK,'left',13,a);
 TBL.forEach((r,i)=>{const yy=y0+i*rh+16,p=k(4,.2+i*.15,.8+i*.15);r.forEach((v,j)=>{if(!cw[j])return;txt(v,xs[j]+(j===2?cw[j]-10:j===3?28:0),yy,i===0?GR:j===3?G:INK,j===2?'right':'left',i===0?12:13,a*p,j>=2&&i?JM:undefined)});
  line([[x,yy+rh*.45],[cx,yy+rh*.45]],'#1d201f',a*p,1)});
}
function draw(T){const A=i=>k(i,.2,.8)*(1-k(i+1,0,.5));[b0,b1,b2,b3,b4].forEach((f,i)=>{const al=i===4?k(4,.2,.8):i===3?k(3,.2,.8)*(1-k(4,0,.5)):A(i);if(al>0)f(T,al)})}
scene(4.6,{t:'Real magnets vs break-even',d:draw,beats:[
 {h:'what do real magnets cost?',p:'Every SMES figure so far assumed the magnet costs its bottom-up price. Is that realistic? Here are 34 magnets people actually built, priced in 2026 dollars. The line through them puts a typical first 52.6 MJ coil at about five and a half times our bottom-up estimate. Hover a point to read it.',e:'ln C = a + b ln E',f:['5.5×','median first unit, × bottom-up'],i:true,
  n:'Data: studies/magnet/inputs/data.csv, digitised from Green and Strauss 2007 Fig. 2 (magnet and cryostat, mostly without refrigeration), ×1.56 CPI to 2026, as src/smes/integrated/magnet_cost/fit.py. The source plots unnamed markers, so points carry only an index. The line is a least-squares fit computed in the browser, C = a·E^b over 34 magnets. The white dot is the fit at 52.6 MJ, $16.2M. Re-evaluated at the 52.6 MJ headline coil (re-optimised with voltage costs, live/headline_design.py): bottom-up $2.93M (tape $1.87M, rest $1.06M, from its cost_musd at mf 1 with the 1.56 contingency as series.py applies it), median first unit $16.2M from the fit.py fit at 52.6 MJ, so 5.5× bottom-up in total and mf 13.5 on the non-tape part. The series model prices the first unit from fit.json, so the browser fit and the $16.2M need not coincide exactly. Caveats: reading error about 2 %, raw costs good to 15 to 20 %; the 1.56 contingency is the series-study basis, while the headline ledger marks the magnet up 1.75×.'},
 {h:'your guess first',p:'A factory gets cheaper with every doubling of output. If the first coil costs 13.5 times bottom-up on its non-tape part and each doubling cuts that to 0.8, how many coils until it reaches the series study\'s target of 2.35?',e:'mf(n) = mf₁ · n^(log₂ pr)',f:['?','units to the series target'],q:'rmUnits',i:true,
  n:'Target mf 2.35 is the series study\'s break-even for the central duty at $18k/kWh, k 1 (evidence/series.json), set on the earlier 63 MJ cost basis. mf scales only the non-tape part of the magnet, as series.py does.'},
 {h:'run the factory',p:'Drag the progress ratio and the starting multiple, and watch the counter run up the learning curve. A typical builder at 0.8 needs over two hundred coils to reach the series target, and at 0.85 about seventeen hundred. On today\'s headline costs no number of coils is enough, because even a bottom-up magnet leaves SMES behind.',e:'n* = ⌈(mf_target / mf₁)^(1 / log₂ pr)⌉',f:['228','units at pr 0.80, 52.6 MJ'],i:true,
  n:'Computed: n* from the knobs, rounded up as series.py does. At 52.6 MJ, pr 0.80 and mf 13.5 it gives 228 (pr 0.85: 1,723). The next beat shows 222 because series.log evaluated the same target at the older 63 MJ design with mf 13.4; the 6-unit difference is the design change. Headline basis, back-of-envelope: the ledger adds $1.86M of SMES cost per $1M of bottom-up magnet, so closing the +$1.63M gap needs a marked-up magnet near $1.9M, below the $2.9M bottom-up floor that learning stops at. At 10 coils a year (an assumption with no source), 228 units take about 23 years. Caveats: Wright\'s law is applied to the non-tape magnet cost only, with tape fixed.'},
 {h:'or start out best in class',p:'These counts come from the series study on the earlier 63 MJ design. A best-in-class builder breaks even on the first or third unit there, but only for these duties. With $12k supercaps at k 1.5 on the central duty, SMES never breaks even at all.',e:'',f:['never','central duty, $12k k 1.5'],
  n:'All counts from evidence/series.log (median and p05 first unit, pr 0.80; pr 0.85 counts: 1659, 963, 7895, 862, 451), at E 63 MJ and bottom-up $3.29M. Caveats: lockstep loads are built to favour SMES; the series study has not been rerun on the re-optimised coil.'},
 {h:'the build-cost table',p:'Magnet cost multiples turn up all over this deck, each on its own basis. Here they are side by side. The 20 MW tape coil would need to cost less than its own bottom-up price, so it never wins. The 100 MW NbTi coil wins below 3.3× materials, and only a short series gets under that.',e:'win ⇔ built cost < break-even, same basis',f:['3.3×','NbTi break-even, × materials'],
  n:'Columns cut from the table: bottom-up (REBCO whole $2.93M, non-tape $1.06M; NbTi 20 MW $1.05M) and tenth unit (NbTi 100 MW 2.0–2.8× materials, NbTi 20 MW $2.8M; REBCO not run). Fit: least squares through 34 built magnets; line by line: priced work breakdown. Rows: REBCO from the fit in this scene (fit.py at 52.6 MJ; 5.5× of the whole bottom-up, mf 13.5 on the non-tape part, which is how series.py and mf define it). NbTi 100 MW from nbti-100mw.md (break-even 3.30×; built 3.1–4.6× first unit, 2.0–2.8× at ten). NbTi 20 MW from RESULTS.md work-breakdown medians on older prices from the third audit (first unit $4.5M, ten units $2.8M each, tie budget $1.21M). Grid rules quotes about 4× materials for a built coil, inside the first-unit range here. Caveats: the bases differ, so compare across a row and never down a column.'}]});
})();
