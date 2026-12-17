// Scene 3.5: counting wear. Live rainflow on a modelled charge trace (or one the reader draws), the two-term wear law with
// knobs, a prediction, and the 120 real wear-model sample rows from evidence/ws_wear.json (live/wear.js).
(()=>{
const GR='#8a908d',AX='#5b615e',JM="'JetBrains Mono',monospace";
if(!window.WEAR&&!document.querySelector('script[src="live/wear.js"]')){const s=document.createElement('script');s.src='live/wear.js';document.head.append(s)}
const inB=(p,x,y,w,h)=>p&&p.x>=x&&p.x<=x+w&&p.y>=y&&p.y<=y+h;
// ---- modelled charge trace: stored energy of an ideal buffer following S1 (integral of P - mean), 4 Hz, first 300 s
let wmQ=null;function wmCharge(){if(wmQ)return wmQ;const tr=SIM.trace('S1');if(!tr)return null;const n=1200,q=new Float32Array(n);let e=0,mu=0;for(let i=0;i<n;i++)mu+=tr.lo[i]/n;
 for(let i=0;i<n;i++){e+=(tr.lo[i]-mu)/tr.lo_hz;q[i]=e}let lo=1e9,hi=-1e9;q.forEach(v=>{lo=Math.min(lo,v);hi=Math.max(hi,v)});for(let i=0;i<n;i++)q[i]=(q[i]-lo)/(hi-lo);return wmQ={q,mj:hi-lo}}
const wm={drawn:[],drawing:false,ph:0,w:.5,m:3,lastN:0};
function hist(x,y,w,h,ranges,a){const bins=new Float32Array(10);ranges.forEach(r=>{bins[Math.min(9,Math.floor(r.range*10))]+=r.count});const mx=Math.max(1,...bins);
 line([[x,y+h],[x+w,y+h]],AX,a,1);bins.forEach((v,i)=>{const bh=v/mx*h;c.globalAlpha=a*.8;c.fillStyle=O;c.fillRect(x+i*w/10+1,y+h-bh,w/10-2,bh);c.globalAlpha=1});
 txt('depth of each cycle, share of the full swing',x,y+h+16,AX,'left',12,a);txt('0',x,y+h+30,AX,'center',12,a,JM);txt('1',x+w,y+h+30,AX,'center',12,a,JM);txt('cycles counted',x,y-8,AX,'left',12,a)}
function b0(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.52),y0=H*(nw?.2:.22),Q=wmCharge();if(!Q)return;
 const h=H*(nw?.15:.2),py=y0+20,dr=wm.drawn.length>8;
 // drawing: press and drag inside the plot to draw a charge trace of your own
 if(M.down&&inB({x:M.x,y:M.y},x,py,w,h)){if(!wm.drawing){wm.drawing=true;wm.drawn=[]}const u=(M.x-x)/w,v=1-(M.y-py)/h;if(!wm.drawn.length||u>wm.drawn[wm.drawn.length-1][0])wm.drawn.push([u,cl(v)])}
 else if(!M.down)wm.drawing=false;
 const series=dr?wm.drawn.map(p=>p[1]):Array.from(Q.q);
 txt(dr?'your charge trace':'stored charge following modelled S1, 300 s',x,y0,INK,'left',13,a);
 line([[x,py],[x,py+h],[x+w,py+h]],AX,a,1);txt('full',x-6,py+4,AX,'right',12,a);txt('empty',x-6,py+h+4,AX,'right',12,a);
 if(!dr)wm.ph=(wm.ph+1/60*60)%series.length;const upto=dr?series.length:Math.max(2,Math.floor(wm.ph)),X=i=>x+(dr?wm.drawn[i][0]:i/series.length)*w,Y=v=>py+h-v*h;
 const pts=[];for(let i=0;i<series.length;i+=dr?1:2)pts.push([X(i),Y(series[i])]);line(pts,GR,a*.45,1);
 const cur=[];for(let i=0;i<upto;i+=dr?1:2)cur.push([X(i),Y(series[i])]);line(cur,O,a,1.4);if(!dr)line([[X(upto),py],[X(upto),py+h]],INK,a*.3,1);
 const rf=SIM.rainflow(series.slice(0,upto)),N=rf.reduce((s,r)=>s+r.count,0);if(Math.floor(N)>wm.lastN){AUD.click(.06,1400+800*Math.random())}wm.lastN=Math.floor(N);
 hist(x,py+h+(nw?50:56),Math.min(w,nw?w:360),H*(nw?.1:.13),rf,a);
 txt(N.toFixed(1)+' cycles so far',x+w,py+h+(nw?42:48),MU,'right',12,a,JM)}
function b1(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.52),y0=H*(nw?.2:.22),kw=Math.min(nw?w:w*.46,240);
 GAP.knob('wmW',{label:'w, throughput share',min:0,max:1,get:()=>wm.w,set:v=>wm.w=v,fmt:v=>v.toFixed(2),x,y:y0+8,w:kw,a,col:INK});
 GAP.knob('wmM',{label:'m, fatigue exponent',min:2,max:4,get:()=>wm.m,set:v=>wm.m=v,fmt:v=>v.toFixed(2),x:nw?x:x+kw+40,y:nw?y0+52:y0+8,w:kw,a,col:INK});
 const py=y0+(nw?96:60),ph=H*(nw?.22:.3),pw=Math.min(w,420),lo=-3,hi=0,X=d=>x+(Math.log10(d)-lo)/(hi-lo)*pw,Y=v=>py+ph-(Math.log10(v)+12)/12*ph;
 line([[x,py],[x,py+ph],[x+pw,py+ph]],AX,a,1);txt('wear per cycle, share of life (log)',x,py-8,AX,'left',12,a);txt('depth D, 0.1 % to 100 % (log)',x+pw,py+ph+16,AX,'right',12,a);
 const f1=d=>wm.w*d,f2=d=>(1-wm.w)*Math.pow(d,wm.m),c1=[],c2=[],ct=[];
 for(let i=0;i<=80;i++){const d=Math.pow(10,lo+i/80*(hi-lo));if(f1(d)>1e-12)c1.push([X(d),Y(f1(d))]);if(f2(d)>1e-12)c2.push([X(d),Y(f2(d))]);ct.push([X(d),Y(Math.max(1e-12,f1(d)+f2(d)))])}
 line(c1,GR,a*.7,1);line(c2,GR,a*.7,1);line(ct,O,a,1.6);line([[X(.01),py],[X(.01),py+ph]],INK,a*.3,1);
 {const q=c1.length?c1[Math.floor(c1.length*.25)]:[x,py];txt('throughput w·D',q[0],q[1]+18,GR,'left',12,a)}
 const r=f2(.01)>0?f1(.01)/f2(.01):Infinity;
 txt('at D = 1 %, throughput : fatigue  =  '+(isFinite(r)?(r>=1?r.toExponential(1)+' : 1':'1 : '+(1/r).toExponential(1)):'all throughput'),x,py+ph+(nw?40:42),INK,'left',13,a,JM)}
// ---- beats 2-4: the 120 real sample rows
const wmAx=[['N_full',0,'rated full cycles',true,'rated cycles'],['L_cal',1,'calendar life, yr',false,'calendar life'],['w',2,'throughput share of wear',false,'throughput share'],['m',3,'fatigue exponent',false,'fatigue exponent'],['a_rms',4,'rms excess swing',false,'excess swing']];
const wmS={ax:2,shown:0,ticked:0};
function rowsPlot(T,a,{x,y,w,h},grow){const WR=window.WEAR;if(!WR){txt('loading live/wear.js',x,y,GR,'left',13,a);return}
 const C=WR.cases.central,rows=C.rows,ax=wmAx[wmS.ax],B=WR.meta.bands[ax[0]],lo=+B[0],hi=+B[1],tlo=15.5,thi=21,
  X=v=>x+(ax[3]?Math.log(v/lo)/Math.log(hi/lo):(v-lo)/(hi-lo))*w,Y=t=>y+h-(t-tlo)/(thi-tlo)*h;
 line([[x,y],[x,y+h],[x+w,y+h]],AX,a,1);txt('supercap 20-yr cost, $M (older prices from the third audit)',x,y-8,AX,'left',12,a);txt(ax[2],x+w,y+h+16,AX,'right',12,a);
 [16,18,20].forEach(t=>txt(String(t),x-6,Y(t)+4,AX,'right',12,a,JM));
 line([[x,Y(C.smes)],[x+w,Y(C.smes)]],G,a*.8,1);txt('SMES $'+C.smes.toFixed(2)+'M',x+w+8,Y(C.smes)+4,G,'left',12,a);
 const n=Math.min(rows.length,Math.floor(grow*rows.length));let wins=0;
 for(let i=0;i<n;i++){const r=rows[i],win=r[5]>C.smes;if(win){wins++;if(i>=wmS.ticked){AUD.click(.1,2200)}}dot(X(r[ax[1]]),Y(r[5]),win?3.6:2.4,win?G:GR,a*(win?1:.75))}
 wmS.ticked=Math.max(wmS.ticked,n);return{wins,n,rows}}
function chips(x,y,a,w){const ck=M.click;c.font='12px Inter, sans-serif';let bx=x;wmAx.forEach((q,i)=>{const cw=c.measureText(q[4]).width*1.15+22;if(ck&&ck.x>bx-4&&ck.x<bx+cw-6&&Math.abs(ck.y-y+4)<12){wmS.ax=i;M.click=null;AUD.click(.08,1500)}txt(q[4],bx,y,i===wmS.ax?O:AX,'left',12,a);bx+=cw})}
function b2(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.5);
 PRED.ask('wearWin',{q:'Out of 120 wear draws, what share favour SMES?',unit:'%',min:0,max:100,truth:()=>{const C=window.WEAR&&WEAR.cases.central;return C?100*C.rows.filter(r=>r[5]>C.smes).length/C.rows.length:5},fmt:v=>v.toFixed(0),...(nw?{x,y:H*.34,w:Math.min(w,380)}:PRED.slot()),a})}
function b3(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0-90:Math.min(w0,W*.44),y0=H*(nw?.2:.22);
 if(k(3,0,.1)<1)wmS.ticked=0;chips(x,y0,a,w);const r=rowsPlot(T,a,{x,y:y0+58,w,h:H*(nw?.24:.32)},k(3,.4,4));if(!r)return;
 const yb=y0+58+H*(nw?.24:.32)+(nw?40:44);txt('SMES wins:  '+r.wins+' / '+r.n,x,yb,r.wins?G:INK,'left',nw?14:16,a,JM);
 const sl=PRED.slot();if(PRED.get('wearWin'))PRED.reveal('wearWin',nw?x+110:sl.x,nw?yb+40:sl.y,{w:nw?Math.min(w-130,300):sl.w,a})}
const wmCut={w:1,sent:1,dirty:false};
function b4(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0-90:Math.min(w0,W*.44),y0=H*(nw?.2:.22),WR=window.WEAR;if(!WR)return;
 GAP.knob('wmCut',{label:'a cell test caps w at',min:0,max:1,get:()=>wmCut.w,set:v=>{if(v!==wmCut.w){wmCut.w=v;wmCut.dirty=true}},fmt:v=>v.toFixed(2),x,y:y0+8,w:Math.min(w,300),a,col:INK});
 const C=WR.cases.central,keep=C.rows.filter(r=>r[2]<=wmCut.w),wins=keep.filter(r=>r[5]>C.smes).length;wmS.ax=2;
 rowsPlot(T,a,{x,y:y0+60,w,h:H*(nw?.24:.32)},1);const cx=x+wmCut.w*w;c.globalAlpha=a*.5;c.fillStyle='#000';c.fillRect(cx,y0+58,x+w-cx,H*(nw?.24:.32)+2);c.globalAlpha=1;
 const yb=y0+60+H*(nw?.24:.32)+(nw?40:44);txt('SMES wins in '+wins+' of '+keep.length+' draws left',x,yb,MU,'left',13,a,JM)}
// ledger: bounding w with a cell test shifts the median supercap cost of the surviving draws (older prices; the delta is carried over)
const wmMed=a=>{const s=a.map(r=>r[5]).sort((p,q)=>p-q);return s.length?s[Math.floor(s.length/2)]:null};
function wmCutD(){const WR=window.WEAR;if(!WR)return null;const R=WR.cases.central.rows,k2=R.filter(r=>r[2]<=wmCut.w);if(!k2.length)return null;return wmMed(k2)-wmMed(R)}
function wmCommit(){if(!wmCut.dirty)return;wmCut.dirty=false;wmCut.sent=wmCut.w;if(!window.LEDGER)return;const d=wmCutD();
 if(d==null||wmCut.w>=.999){LEDGER.clear('wear-w');return}LEDGER.set('wear-w',{dCap:d,label:'cell test caps w at '+wmCut.w.toFixed(2)+': supercap '+(d>=0?'+':'−')+'$'+Math.abs(d).toFixed(2)+'M (median of surviving wear draws, delta from older prices)',scene:7.5})}
addEventListener('pointerup',wmCommit);addEventListener('keyup',wmCommit);
function draw(T){const A=i=>k(i,.2,.8)*(1-k(i+1,0,.5));[b0,b1,b2,b3,b4].forEach((f,i)=>{const a=i===4?k(4,.2,.8):A(i);if(a>0)f(T,a)})}
scene(7.5,{t:'Counting wear',d:draw,beats:[
 {h:'how we count the swings',p:'The act II supercap stack bought its second bank in year 19.5. That date comes from counting wear. A real load never repeats neatly, so we count its swings with rainflow: every turning point closes a cycle, and its height is the depth. Watch the count build on a modelled site, or press and drag to draw your own trace.',e:'each closed loop: one cycle of depth D',f:['rainflow','ASTM E1049'],i:true,
  n:'Computed live: SIM.rainflow on the stored charge of an ideal buffer following modelled S1 (running integral of P − mean of SIM.trace(S1), first 300 s, normalised to its own range), or on the drawn trace. Caveats: the model counts on the bank\'s own state of charge after the split filter, so depths here are shares of this trace\'s swing and say nothing direct about the bank.'},
 {h:'are shallow swings free?',p:'Wear per cycle has two parts: one tracks the charge pushed through, the other is fatigue that grows steeply with depth. Drag w and m and watch which part wins at a 1 % swing.',e:'wear per cycle = w·D + (1 − w)·Dᵐ',f:['k ≈ 1','unless w is near 0'],i:true,
  n:'The two terms at D = 1 % (w·D and (1−w)·Dᵐ) are no longer printed; the ratio line carries them. Computed: the law from workstreams/wear.md and src/smes/integrated/economics/ws_wear.py. The model samples w from 0 to 1 (judgement, never measured) and m from 2 to 4 (judgement). With the older one-exponent law the supercap bill spans $16.22M to $18.34M (evidence/ws_wear.json old_law, central duty). Caveats: no published fade data exist below about 50 % depth.'},
 {h:'your guess first',p:'The wear model draws all five unknowns at once, 120 times, and re-chooses the supercap bank for each draw. In what share of those draws does the magnet come out cheaper?',e:'P(SMES cheaper) over 120 draws',f:['?','share favouring SMES'],q:'wearWin',i:true,
  n:'Three of the five bands are judgement or guess. The five unknowns and their bands: rated full cycles 5×10⁵ to 2×10⁶ (log, sourced), calendar life 7 to 15 yr (sourced), w 0 to 1 and m 2 to 4 (judgement), rms excess swing 0 to 0.5 (guess). Source: ws_wear.py sample(120, seed=7).'},
 {h:'every draw, plotted',p:'Each dot is one real draw from the wear model; green dots beat the magnet. Pick which unknown runs along the bottom and see what drives the rare wins. These totals use older prices from the third audit, so read the gap between the dots and the line, which carries over.',e:'SMES − supercap = +$1.2M median  (p5 to p95: +$0.2M to +$2.4M)',f:['6 / 120','draws favour SMES'],i:true,
  n:'Data: all 120 rows of evidence/ws_wear.json cases.central.samples, exported by live/export_wear.py to live/wear.js. SMES is the fixed $18.84M for the same duty on the same older prices (the $12.63M headline uses today\'s prices). The counter is computed from the rows (6 of 120, matching p_smes_wins 0.05). Caveats: these totals use older prices from the third audit, about $6M above the headline on both sides; in the compliant-duty case SMES wins 0 of 120.'},
 {h:'one experiment would settle it',p:'Nobody has measured w. A cell cycled at 1 % depth for nine to twelve months would bound it. Slide the bound and see which draws survive; release, and the shift in the median supercap cost goes into your ledger.',e:'fade rate at D = 1 %  ⇒  w',f:['$150–250k','to measure w'],i:true,
  n:'On release the shift in the median supercap cost of the surviving draws goes to the ledger (footer chip). Computed: the counter filters the same 120 rows by w ≤ bound. Test cost and duration from workstreams/wear.md. Caveats: filtering the existing draws is a conditional look at the sample; the model was not rerun.'}]});
})();
