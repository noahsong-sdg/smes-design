// Scene 12: what would have to be true for SMES. The finale (spine, end of the pitch path).
(()=>{
const GR='#8a908d',AX='#5b615e',MI="'Michroma',sans-serif",JM="'JetBrains Mono',monospace";
const wmR=()=>narrow()?{x:20,y:H*.22,w:W-40,h:H*.26}:{x:L().x,y:Math.max(250,H*.32),w:Math.min(W-530-L().x,660),h:H*.42};
const wmBox=(x,y,w,h,col,a,s,fs)=>{if(a<=0)return;c.globalAlpha=a;c.strokeStyle=col;c.lineWidth=1;c.strokeRect(x,y,w,h);c.globalAlpha=1;txt(s,x+w/2,y+h/2+fs*.35,col,'center',fs,a)};
const wmSh=[['magnet build cost',48.5],['SMES chopper',15.2],['supercap $/kWh',12.1],['isolated DC-DC',10.7],['cell wear',5.0]];

const wmLive=()=>window.LEDGER?LEDGER.rel():window.LIVE?LIVE.rel():{smes:13.56,sc:11.01,gap:2.55};
const wmTilt=g=>cl(.12*g/2.55,-.22,.22);let wmTh=.12,wmWon=0,wmWonT=-9;
function wmReticle(x,y,w,h,a){if(a<=0)return;for(let i=0;i<=8;i++){const xx=x+w*i/8,yy=y+h*i/8;line([[xx,y],[xx,y+h]],'#111413',a,1);line([[x,yy],[x+w,yy]],'#111413',a,1)}
 const cx=x+w/2,cy=y+h/2;line([[cx-10,cy],[cx+10,cy]],'#2a2e2c',a,1);line([[cx,cy-10],[cx,cy+10]],'#2a2e2c',a,1)}
function wmBalance(T,cx,cy,arm,ph,th,g,a0,fs){
 const L1=[cx-arm*Math.cos(th),cy+arm*Math.sin(th)],R1=[cx+arm*Math.cos(th),cy-arm*Math.sin(th)];
 line([[cx,cy],[cx-16,cy+ph],[cx+16,cy+ph],[cx,cy]],AX,a0,1);line([[cx-40,cy+ph],[cx+40,cy+ph]],AX,a0,1);line([L1,R1],INK,a0,1.4);dot(cx,cy,3,INK,a0);
 [[L1,'SMES $'+g.smes.toFixed(1)+'M',g.gap<0?G:INK,Math.sqrt(g.smes/13.56)],[R1,'supercap $'+g.sc.toFixed(1)+'M',GR,Math.sqrt(g.sc/13.56)]].forEach(([p,s2,col,m])=>{
  line([p,[p[0]-30*m,p[1]+40],[p[0]+30*m,p[1]+40],p],AX,a0*.6,1);line([[p[0]-40*m,p[1]+40],[p[0]+40*m,p[1]+40]],col,a0,2);
  for(let i=0;i<Math.min(14,Math.round(m*6));i++)line([[p[0]-30*m,p[1]+36-i*3],[p[0]+30*m,p[1]+36-i*3]],col,a0*.35,1);
  txt(s2,p[0],p[1]+62,col,'center',fs,a0)})}

// ---- reader's prediction record (PRED.all) ----
const wmNames={cost_gap:'20-year gap, SMES − supercap',cost_sc:'supercap 20-year cost',tape_be:'20-year SMES cost at $10/m tape',win_be:'break-even build multiple, 100 MW (× materials)',disc_pv:'$1 in year 19.5, today',rack_shelves:'shelves per rack',swing10k:'swing of 10,000 synced GPUs',dE:'buffer energy per swing',mc_share:'share of worlds SMES wins',rmUnits:'units before the magnet pays',life45:'supercap life at 45 °C',wearWin:'wear draws favouring SMES',auBig:'biggest audit fix'};
const wmName=id=>{const sp=PRED.spec(id);if(wmNames[id])return wmNames[id];if(sp&&sp.q){const q=sp.q.replace(/\?$/,'');return q.length>46?q.slice(0,44)+'…':q}return'guess '+id.replace(/[_-]/g,' ')};
function wmRecap(T,R,nw,fs){const a=k(1,0,.8),all=PRED.all(),ids=Object.keys(all).filter(id=>all[id]&&all[id].locked).sort((p,q)=>(all[p].t||0)-(all[q].t||0));
 txt('your predictions',R.x,R.y-10,INK,'left',14,a);
 if(!ids.length){txt('No guesses locked on this path yet. Shorter paths skip the guess beats.',R.x,R.y+24,GR,'left',fs,a);return}
 // any count: rows shrink to fit, then a second column
 const avail=H-R.y-150,cols=ids.length*24>avail&&!nw?2:1,per=Math.ceil(ids.length/cols),rh=Math.max(18,Math.min(30,avail/per)),cw=(cols>1?(W-R.x-480)/2:Math.min(R.w,W-R.x-560)),f2=rh<22?12:fs;let hits=0,dflt=0;
 ids.forEach((id,i)=>{const r=all[id],sp=PRED.spec(id),tr=sp?(typeof sp.truth==='function'?sp.truth():sp.truth):r.truth,cx=R.x+Math.floor(i/per)*(cw+24),y=R.y+20+(i%per)*rh,p=k(1,.2+Math.min(i,12)*.08,.8+Math.min(i,12)*.08)*a;
  const f=v=>v==null?'?':sp&&sp.fmt?sp.fmt(v):(Math.abs(v)>=100?v.toFixed(0):(+v).toPrecision(3)),u=sp&&sp.unit?' '+sp.unit:'';
  const rel=tr?Math.abs(r.guess-tr)/Math.abs(tr):(Math.abs(r.guess)<.25?0:1),ok=rel!=null&&rel<.25;if(ok)hits++;if(r.dflt)dflt++;
  c.font=f2+'px Chakra Petch';let nm=wmName(id);while(nm.length>8&&c.measureText(nm).width>cw*.42-8)nm=nm.slice(0,-2);if(nm!==wmName(id))nm+='…';
  txt(nm,cx,y,GR,'left',f2,p);txt((r.dflt?'default ':'you ')+f(r.guess)+u+' · model '+f(tr)+u,cx+cw*.44,y,INK,'left',f2-1,p,JM);
  if(rel!=null&&cols===1)txt(ok?'within 25 %':'off '+(rel*100).toFixed(0)+' %',cx+cw+130,y,ok?G:O,'right',f2,p,JM)});
 const yb=R.y+30+per*rh;txt(hits+' of '+ids.length+' within 25 %'+(dflt?' · '+dflt+' locked by default':''),R.x,yb,hits*2>=ids.length?G:MU,'left',nw?14:16,k(1,1.4,2.2),JM)}
// ---- nearest world where SMES wins: coordinate descent in sigma units over LIVE.eval ----
const wmS={run:0,used:new Set(),sig:{},res:null,msg:''};
const wmVal=(kx,sg)=>{const d=LIVE.ranges[kx].doc,c0=LIVE.x0[kx],r=LIVE.ranges[kx];let v=sg>=0?c0+sg*(d[2]-c0):c0+sg*(c0-d[0]);return Math.max(r.lo,Math.min(r.hi,v))};
const wmX=sig=>{const o={};for(const kx in sig)o[kx]=wmVal(kx,sig[kx]);return o};
function wmStart(fresh){if(fresh)wmS.used.clear();LIVE.reset();wmS.sig={};WMK.forEach(kx=>{if(!wmS.used.has(kx))wmS.sig[kx]=0});wmS.run=1;wmS.res=null;wmS.msg='';AUD.click(.15,1200)}
function wmStep(){const sig=wmS.sig,ks=Object.keys(sig);const g0=LIVE.eval(wmX(sig)).gap;if(g0<0)return wmDone(g0);
 const n0=ks.reduce((s,kx)=>s+sig[kx]**2,0);let best=null;
 ks.forEach(kx=>[.05,-.05].forEach(d=>{const sg=sig[kx]+d,v=wmVal(kx,sg);if(Math.abs(v-wmVal(kx,sig[kx]))<1e-9)return;const t={...sig,[kx]:sg},g=LIVE.eval(wmX(t)).gap,dg=g-g0;if(dg>=-1e-6)return;
  const dn=ks.reduce((s,q)=>s+t[q]**2,0)-n0,sc=dg/Math.max(1e-4,dn);if(!best||sc<best.sc)best={kx,sg,sc}}));
 if(!best)return wmDone(null);sig[best.kx]=best.sg;LIVE.set(best.kx,wmVal(best.kx,best.sg));if(Math.random()<.3)AUD.click(.03,2400)}
function wmDone(g){wmS.run=0;const mv=Object.keys(wmS.sig).filter(kx=>Math.abs(wmS.sig[kx])>1e-9);
 if(g==null){wmS.msg=mv.length?'no win within the grid ranges with these inputs':'no inputs left to move';wmS.res=null;return}
 const nrm=Math.sqrt(mv.reduce((s,kx)=>s+wmS.sig[kx]**2,0));wmS.res={mv,nrm,g};const mxs=Math.max(...mv.map(kx=>Math.abs(wmS.sig[kx])));mv.forEach(kx=>{if(Math.abs(wmS.sig[kx])>=.25*mxs)wmS.used.add(kx)});AUD.thud(.3);
 wmS.msg='nearest win, distance '+nrm.toFixed(2)+'σ:|'+mv.map(kx=>LIVE.meta[kx][0]+' '+LIVE.fmt(kx)+' ('+(wmS.sig[kx]>0?'+':'')+wmS.sig[kx].toFixed(2)+'σ)').join('|')}
// ---- clickable box (interactive beat: core puts the click in M.click) ----
const wmBtn=(x,y,w,h,s,on,a=1)=>{if(a<=.05)return false;c.globalAlpha=a;c.strokeStyle=on?G:'#3a3f3d';c.lineWidth=1;c.strokeRect(x+.5,y+.5,w,h);c.globalAlpha=1;
 txt(s,x+w/2,y+h/2+4,on?G:MU,'center',12,a,JM);const q=M.click;if(q&&q.x>=x-4&&q.x<=x+w+4&&q.y>=y-5&&q.y<=y+h+5){M.click=null;return true}return false};
// ---- "I have a quote": a real text box over the canvas, shown only on this beat ----
const wmQ={on:0,f:0,tags:{},seen:0,el:null,copied:-9};const wmQF=[['chop','SMES chopper $/kVA'],['dcdc','supercap DC-DC $/kVA'],['sc_kwh','supercap $/kWh']];
function wmQEl(){if(wmQ.el)return wmQ.el;const e=document.createElement('input');e.type='text';e.inputMode='decimal';e.placeholder='type a price, Enter';
 Object.assign(e.style,{position:'fixed',display:'none',background:'#000',color:'#e8ece9',border:'1px solid #3dff9a',font:"13px 'JetBrains Mono',monospace",padding:'4px 6px',width:'130px',zIndex:5});
 e.addEventListener('keydown',ev=>{ev.stopPropagation();if(ev.key==='Enter'){const v=parseFloat(e.value.replace(/[$,\s]/g,''));const kx=wmQF[wmQ.f][0];if(isFinite(v)&&v>0){LIVE.set(kx,v);wmQ.tags[kx]=LIVE.x[kx];e.value='';AUD.click(.2,1600)}}});
 document.body.appendChild(e);requestAnimationFrame(function hide(){if(performance.now()-wmQ.seen>200)e.style.display='none';requestAnimationFrame(hide)});return wmQ.el=e}
// beat 5: the viewer tries to make the magnet win. Each input is a rail with its documented band; the balance answers.
const WMK=['mf','tape','chop','sc_kwh','dcdc','disc','years'];
function wmTry(T,R,nw,fs){if(!window.LIVE){txt('live model not loaded',R.x,R.y,GR,'left',fs,1);return}
 if(wmS.run)for(let i=0;i<3&&wmS.run;i++)wmStep();
 const a=k(8,0,.8),g=wmLive(),JMf="'JetBrains Mono',monospace";wmTh=mix(wmTh,wmTilt(g.gap),.08);
 const bx=nw?R.x+R.w*.5:Math.max(R.x+R.w*.5+170,W-Math.min(W*.27,380)),by=nw?R.y-30:H*.27,arm=nw?90:Math.min(130,W*.1);
 // celebration: the gap crossing zero is the event
 const win=g.gap<0;if(win&&!wmWon){wmWonT=T}wmWon=win;
 wmBalance(T,bx,by,arm,nw?70:110,wmTh,g,a,fs);
 txt(win?'the magnet wins by $'+(-g.gap).toFixed(2)+'M':'gap +$'+g.gap.toFixed(2)+'M',bx,by+(nw?92:150),win?G:INK,'center',nw?15:18,a,"'Michroma',sans-serif");
 // rails
 const lx=R.x,lw=nw?0:160,rx=lx+lw,rw=nw?R.w*.42:Math.min(270,R.w*.42),top=nw?R.y+90:R.y-24,rh=nw?38:Math.min(38,(R.h+80)/7);
 if(!nw){c.globalAlpha=a;c.strokeStyle='#2a2e2c';c.lineWidth=1;c.strokeRect(lx-14.5,top-8.5,lw+rw+150,7*rh+14);c.globalAlpha=1}
 WMK.forEach((kx,i)=>{const r=LIVE.ranges[kx],y=top+i*rh+18,X=v=>rx+rw*(v-r.lo)/(r.hi-r.lo),p=k(4,.2+i*.1,.9+i*.1)*a,mv=Math.abs(LIVE.x[kx]-LIVE.x0[kx])>1e-6;
  line([[rx,y],[rx+rw,y]],'#2a2e2c',p,1);line([[X(r.doc[0]),y],[X(r.doc[2]),y]],AX,p,2.5);line([[X(LIVE.x0[kx]),y-4],[X(LIVE.x0[kx]),y+4]],GR,p,1);
  txt(LIVE.meta[kx][0],nw?rx:lx,nw?y-13:y+4,mv?INK:GR,'left',fs,p);
  LIVE.knob(kx,rx,y,rx+rw,y,{a:p,label:false,col:mv?G:INK});
  // how far against its documented range: 1.0 = at the documented low/high end
  const far=Math.abs(LIVE.sigma(kx))>1+1e-9,d=r.doc;
  const qt=wmQ.tags[kx]!=null&&Math.abs(LIVE.x[kx]-wmQ.tags[kx])<1e-9;if(wmQ.tags[kx]!=null&&!qt)delete wmQ.tags[kx];
  if(far){const r2=LIVE.ranges[kx];c.globalAlpha=p*.35;c.fillStyle=Rd;c.fillRect(rx,y-1,Math.max(0,X(d[0])-rx),3);c.fillRect(X(d[2]),y-1,Math.max(0,rx+rw-X(d[2])),3);c.globalAlpha=1}
  txt(LIVE.fmt(kx)+(qt?'  your quote':''),rx+rw+12,y+4,qt?B:mv?(far?O:G):GR,'left',fs,p,JMf);
  });
 const mvd=LIVE.moved(),hy=top+7*rh+(nw?4:22),nOut=WMK.filter(kx=>Math.abs(LIVE.sigma(kx))>1+1e-9).length;
 // red band: past the documented range the fixed SMES design is no longer the one the optimiser would pick
 if(nOut){const by2=top-(nw?30:34);c.globalAlpha=a*.16;c.fillStyle=Rd;c.fillRect(lx-6,by2-14,lw+rw+(nw?6:110),20);c.globalAlpha=1;txt('outside model validity: SMES design would be re-optimised',lx,by2,Rd,'left',nw?11:13,a)}
 // buttons: nearest win, another win, quote mode, copy link
 const bw2=nw?(R.w-18)/2:190,bh2=28,b1y=hy,b2y=hy+(nw?30:36),bx0=nw?rx:lx;
 if(wmBtn(bx0,b1y,bw2,bh2,wmS.run?'searching…':'find nearest win',wmS.run,a))wmStart(true);
 if(wmBtn(bx0+bw2+10,b1y,bw2,bh2,'find another',0,a*(wmS.used.size?1:.4))&&wmS.used.size)wmStart(false);
 if(wmBtn(bx0,b2y,bw2,bh2,wmQ.on?'quote: on':'I have a quote',wmQ.on,a))wmQ.on^=1;
 if(wmBtn(bx0+bw2+10,b2y,bw2,bh2,T-wmQ.copied<1.5?'copied':'copy link',T-wmQ.copied<1.5,a)){const u=location.origin+location.pathname+STATE.hash(pos+1);(navigator.clipboard?navigator.clipboard.writeText(u):Promise.reject()).catch(()=>prompt('Copy this link',u));wmQ.copied=T}
 let ty2=b2y+bh2+24;
 if(wmQ.on){const e=wmQEl();wmQ.seen=performance.now();if(wmBtn(bx0,ty2-14,nw?bw2:200,bh2,wmQF[wmQ.f][1]+' ▸',1,a))wmQ.f=(wmQ.f+1)%wmQF.length;
  const cr=c.canvas.getBoundingClientRect();Object.assign(e.style,{display:'block',left:(cr.left+bx0+(nw?bw2:200)+10)+'px',top:(cr.top+ty2-15)+'px'});ty2+=bh2+12}
 if(wmS.msg){txt(wmS.msg.split('|')[0].replace(/:\s*$/,'')+(wmS.res?'  (moved rails in green)':''),bx0,ty2,wmS.res?INK:O,'left',nw?12:13,a,JMf);ty2+=26}
 txt(mvd.length?'r resets · p opens a one-page brief':'the bright band is each input\'s documented range',bx0,ty2,GR,'left',nw?11:12,a)}
addEventListener('keydown',e=>{if(e.key==='r'&&window.LIVE&&SC[s]&&SC[s].key===12&&b===8&&e.target.tagName!=='INPUT'){wmS.run=0;LIVE.reset()}});
function wmSummary(T,R,nw,fs){
 const a=k(4,0,.7),x=R.x,w=nw?W-2*x:Math.min(W-x-530,660),y0=H*(nw?.18:.19);
 const rows=[
  ['Today’s AI site','20 MW · AC bus','+$2.55M','Supercaps',O,'tape alone ($0.37/m BE) can’t close it'],
  ['Industry DC','20 MW · 800 V DC','+$3.05M','Supercaps',O,'direct (+$6.87M with isolated step-up)'],
  ['MVDC bus (1× mat.)','20 MW · 10 kV DC','−$1.37M*','SMES (cond.)',G,'drops inverter; flips if stage <0.6× (stacked SC untested)'],
  ['100 MW · 0.1 Hz*','100 MW · AC · NbTi','−$11.1M*','SMES (1×)',G,'separate study: ~$1.2–3.6M at 10th unit (~2–4%)']
 ];
 txt('WHAT WINS, AND WHERE  (20-YR PV, SMES − SUPERCAP)',x,y0-16,INK,'left',12,a,JM);
 const c1=x,c2=x+w*.27,c3=x+w*.57,c4=x+w*.73,rh=nw?68:74,gap=10;
 txt('REGIME',c1+14,y0+6,GR,'left',11,a,JM);txt('BUS & SCALE',c2,y0+6,GR,'left',11,a,JM);
 txt('GAP',c3,y0+6,GR,'left',11,a,JM);txt('WINNER',c4,y0+6,GR,'left',11,a,JM);
 line([[x,y0+16],[x+w,y0+16]],AX,a,1);
 rows.forEach(([reg,bus,gp,win,col,why],i)=>{
  const ra=k(4,.1+i*.15,.55+i*.15),yy=y0+26+i*(rh+gap);
  c.globalAlpha=ra*.92;c.fillStyle='#0a0d0c';c.fillRect(x,yy,w,rh);
  c.strokeStyle=col;c.lineWidth=1;c.globalAlpha=ra*.45;c.strokeRect(x+.5,yy+.5,w,rh);
  c.fillStyle=col;c.globalAlpha=ra;c.fillRect(x,yy,3,rh);c.globalAlpha=1;
  txt(reg,c1+14,yy+28,INK,'left',nw?13:13,ra);
  txt(bus,c2,yy+28,GR,'left',nw?11:12,ra,JM);
  txt(gp,c3,yy+28,col,'left',nw?13:14,ra,JM);
  txt(win,c4,yy+28,col,'left',nw?12:12,ra,MI);
  txt(why,c1+14,yy+53,GR,'left',nw?12:12,ra);
 });
 const yb=y0+26+rows.length*(rh+gap)+14,ba=k(4,.7,1.2);
 line([[x,yb-8],[x+w,yb-8]],AX,ba*.6,1);
 txt('Rule of thumb: Supercaps win on AC and 800 V DC.',x,yb+12,INK,'left',nw?12:13,ba);
 txt('SMES needs MVDC (unstacked SC) or 100 MW + series builds (*preliminary runs).',x,yb+32,GR,'left',nw?12:13,ba);
}
function wmScenarios(T,R,nw,fs){
 const a=k(5,0,.7),x=R.x,w=nw?W-2*x:Math.min(W-x-530,660),y0=H*(nw?.17:.19);
 txt('BULL / BASE / BEAR CASES FOR SMES IN AI DATA CENTERS',x,y0-16,INK,'left',11,a,JM);
 const cases=[
  ['BEAR CASE · SUPERCAPS SWEEP','AI stays AC / 800 V DC (+$2.55–3.05M)',Rd,['Data centers stay AC or 800 V DC; software & rack caps shave peaks','FOAK magnets stay 3–10× materials; supercaps fall −3–6%/yr or stack','Outcome: SMES never clears AI TCO; stays in niche industrial markets']],
  ['BASE CASE · CONDITIONAL NICHE','MVDC flip (−$1.37M*) or thin 100 MW edge',O,['Supercaps win AC & 800 V DC; SMES flips only on MVDC (unstacked SC)','Must prove uptime in industrial beachheads & qualify real SST ports','Outcome: Narrow 2–4% edge (~$1.2–3.6M) at 100 MW; quotes decide it']],
  ['BULL CASE · GW CAMPUS STANDARD','Modular 100 MW blocks win GW sites',G,['300 MW–1 GW sites adopt MVDC/SST + strict 0.1 Hz variation rules','Series builds hit ≤2.5× materials on 100 MW NbTi; cell wear bites','Outcome: Zero chemical cycling wear wins multi-$M edge per hall']]
 ];
 const ch=nw?120:128,gap=14;
 cases.forEach(([tag,head,col,lines],i)=>{
  const ca=k(5,.08+i*.2,.55+i*.2),yy=y0+i*(ch+gap);
  c.globalAlpha=ca*.92;c.fillStyle='#0a0d0c';c.fillRect(x,yy,w,ch);
  c.strokeStyle=col;c.lineWidth=1;c.globalAlpha=ca*.6;c.strokeRect(x+.5,yy+.5,w,ch);
  c.fillStyle=col;c.globalAlpha=ca;c.fillRect(x,yy,3,ch);c.globalAlpha=1;
  txt(tag,x+16,yy+22,col,'left',11,ca,JM);
  txt(head,x+16,yy+44,INK,'left',nw?12:14,ca,MI);
  lines.forEach((ln,j)=>txt('· '+ln,x+16,yy+68+j*19,GR,'left',nw?11:12,ca));
 });
}
function wmTrap(T,R,nw,fs){
 const a=k(6,0,.7),x=R.x,w=nw?W-2*x:Math.min(W-x-530,660),y0=H*(nw?.2:.24);
 txt('THE HARDWARE COLD-START TRAP',x,y0-18,INK,'left',12,a,JM);
 const bw=nw?w*.44:w*.41,bh=nw?160:186,xL=x,xR=x+w-bw;
 // Left box: 20 MW AC
 const aL=k(6,.1,.65);
 c.globalAlpha=aL*.92;c.fillStyle='#0a0d0c';c.fillRect(xL,y0,bw,bh);
 c.strokeStyle=O;c.lineWidth=1;c.globalAlpha=aL*.65;c.strokeRect(xL+.5,y0+.5,bw,bh);
 c.fillStyle=O;c.globalAlpha=aL;c.fillRect(xL,y0,bw,3);c.globalAlpha=1;
 txt('START SMALL · 1–20 MW',xL+14,y0+26,O,'left',11,aL,JM);
 txt('Loses on AC/800V',xL+14,y0+52,INK,'left',nw?13:15,aL,MI);
 ['+$2.55M on 20 MW AC','+$3.05M on 800 V DC','FOAK build cost 3–10×','No cost-only AI pilot'].forEach((s2,i)=>txt('· '+s2,xL+14,y0+82+i*22,GR,'left',12,aL));
 // Right box: 100 MW scale
 const aR=k(6,.35,.9);
 c.globalAlpha=aR*.92;c.fillStyle='#0a0d0c';c.fillRect(xR,y0,bw,bh);
 c.strokeStyle=G;c.lineWidth=1;c.globalAlpha=aR*.65;c.strokeRect(xR+.5,y0+.5,bw,bh);
 c.fillStyle=G;c.globalAlpha=aR;c.fillRect(xR,y0,bw,3);c.globalAlpha=1;
 txt('WIN AT SCALE · 100 MW',xR+14,y0+26,G,'left',11,aR,JM);
 txt('Thin 10th-unit edge',xR+14,y0+52,INK,'left',nw?12:13,aR,MI);
 ['Needs ~420 MJ stored','~$1.2–3.6M at 10th unit','Needs proven uptime','Needs MVDC or 0.1 Hz duty'].forEach((s2,i)=>txt('· '+s2,xR+14,y0+82+i*22,GR,'left',12,aR));
 // Chasm in the middle
 const aC=k(6,.6,1.1),cx=xL+bw+(xR-(xL+bw))/2,my=y0+bh/2;
 c.setLineDash([4,4]);line([[xL+bw+8,my],[xR-8,my]],Rd,aC,1.5);c.setLineDash([]);
 txt('VALLEY',cx,my-14,Rd,'center',11,aC,JM);txt('OF DEATH',cx,my+22,Rd,'center',11,aC,JM);
 // Bottom callout
 const yb=y0+bh+28,ab=k(6,.85,1.3);
 line([[x,yb-8],[x+w,yb-8]],AX,ab*.6,1);
 txt('The market that could justify SMES requires a product not yet qualified —',x,yb+14,INK,'left',13,ab);
 txt('and 20 MW AC data centers will not fund the FOAK learning curve.',x,yb+34,GR,'left',13,ab);
}
function wmPath(T,R,nw,fs){
 const a=k(7,0,.7),x=R.x,w=nw?W-2*x:Math.min(W-x-530,660),y0=H*(nw?.17:.19);
 txt('STRATEGIC PATH: BRIDGING PILOT COILS TO GW CAMPUSES',x,y0-16,INK,'left',12,a,JM);
 const stages=[
  ['STAGE 1 · UNITS 1–5','Paid industrial beachheads (1–20 MW)',O,['Target proven SMES niches: fab sag ride-through ($1M+/hr; 10–20 MVA precedent)','Pulsed power (fusion, naval, rail) where cycle life & peak MW dominate','Goal: prove cryo uptime, quench safety, and real WBS (not FFR — 1.6 s too short)']],
  ['STAGE 2 · ARCHITECTURE','Storage-port architecture qualification',INK,['Audit vendor SST topologies (modular ~1 kV cells vs monolithic MVDC bus)','Price matched SMES chopper vs stacked supercap banks before a 20 MW pilot','Goal: verify whether the −$1.37M converter asymmetry survives real SST hardware']],
  ['STAGE 3 · 10+ UNITS','GW campus modular blocks (100 MW · ~420 MJ)',G,['Deploy 5–10× 100 MW modules per GW campus (avoids monolithic quench/virial limits)','Pick one conductor family (or partner with an NbTi OEM — 20 K REBCO ≠ 4 K NbTi)','Goal: hit 10th-unit series cost (~2–3× materials) before quoting GW campuses']]
 ];
 const ch=nw?118:128,gap=14;
 stages.forEach(([tag,head,col,lines],i)=>{
  const sa=k(7,.1+i*.22,.6+i*.22),yy=y0+i*(ch+gap);
  c.globalAlpha=sa*.92;c.fillStyle='#0a0d0c';c.fillRect(x,yy,w,ch);
  c.strokeStyle=col;c.lineWidth=1;c.globalAlpha=sa*.55;c.strokeRect(x+.5,yy+.5,w,ch);
  c.fillStyle=col;c.globalAlpha=sa;c.fillRect(x,yy,3,ch);c.globalAlpha=1;
  txt(tag,x+16,yy+22,col,'left',11,sa,JM);
  txt(head,x+16,yy+44,INK,'left',nw?13:15,sa,MI);
  lines.forEach((ln,j)=>txt('· '+ln,x+16,yy+68+j*19,GR,'left',nw?11:12,sa));
  if(i<2){const ay=yy+ch+2;line([[x+28,ay],[x+28,ay+gap-2]],col,sa*.7,1.4)}
 });
}
function draw(T){const R=wmR(),nw=narrow(),fs=13,{x,y:y0,w}=R;
 // beat 0: a balance, tipped by the live gap (+$2.55M at central inputs)
 if(b===0){const a0=k(0,0,.8),g=wmLive(),cx=x+w*.45,cy=y0+R.h*.22,arm=nw?110:190;wmTh=mix(wmTh,wmTilt(g.gap),.08);
  wmBalance(T,cx,cy,arm,R.h*.55,wmTh*k(0,.6,2.6),g,a0,fs);
  const hd=window.LIVE?LIVE.head.gap:2.555,n=window.LEDGER?LEDGER.n():0,mv=window.LIVE?LIVE.moved().length:0,fm=v=>(v<0?'−':'+')+'$'+Math.abs(v).toFixed(2)+'M';
  txt('headline '+fm(hd)+' over 20 years',cx,cy+R.h*.55+28,O,'center',fs,k(0,2.2,3),JM);
  if(n||mv){txt('your ledger '+fm(g.gap)+'  ('+(n?n+' entr'+(n>1?'ies':'y'):'')+(n&&mv?', ':'')+(mv?mv+' input'+(mv>1?'s':'')+' moved':'')+')',cx,cy+R.h*.55+50,g.gap<0?G:INK,'center',fs,k(0,2.6,3.4),JM);
   (window.LEDGER?LEDGER.list():[]).slice(0,5).forEach((e,i)=>txt(e.label,cx,cy+R.h*.55+72+i*18,GR,'center',12,k(0,3,3.8),JM))}
  else txt('your ledger matches the headline: nothing changed along the way',cx,cy+R.h*.55+50,GR,'center',12,k(0,2.6,3.4),JM)}
 if(b===4)wmSummary(T,R,nw,fs);
 if(b===5)wmScenarios(T,R,nw,fs);
 if(b===6)wmTrap(T,R,nw,fs);
 if(b===7)wmPath(T,R,nw,fs);
 if(b===8)wmTry(T,R,nw,fs);
 // beat 1: the reader's own prediction record, from PRED.all()
 if(b===1)wmRecap(T,R,nw,fs);
 // beat 2: the conditions as a logic tree
 if(b===2){const bw=nw?w*.47:w*.44,bh=nw?40:44,f=nw?11:13,col=t=>k(2,t,t+.8),xA=x,xB=x+w-bw,yy=y0+bh+50;
  wmBox(xA,y0,bw,bh,INK,col(.3),'MVDC bus (1× stage: −$1.4M)',f);
  txt('or',x+w/2,y0+bh/2+5,GR,'center',fs,col(.9));
  wmBox(xB,y0,bw,bh,INK,col(.9),nw?'100 MW + NbTi ≤ 3×':'100 MW NbTi ≤ 3× bottom-up',f);
  line([[xB+bw/2,y0+bh],[xB+bw/2,yy]],AX,col(1.5),1);txt('and',xB+bw/2+8,y0+bh+30,GR,'left',fs,col(1.5));
  const x2=x+w-bw;wmBox(x2,yy,bw,bh,INK,col(1.9),nw?'deep 1–3 s lockstep':'deep 1–3 s lockstep, no rack caps',f);
  txt('or',x2+bw/2,yy+bh+22,GR,'center',fs,col(2.4));
  wmBox(x2,yy+bh+34,bw,bh,INK,col(2.4),nw?'supercaps ≥ $18k/kWh':'supercaps ≥ $18k/kWh, fast wear',f);
  const la=k(2,3.2,4);line([[xB,y0+bh/2],[xB-14,y0+bh+20],[x,y0+bh+20]],AX,la,1);txt(nw?'best 5 % of builds':'only the best 5 % of past magnet builds',x,y0+bh+38,G,'left',fs,la);
  const yb=yy+2*bh+70,lb=k(2,4,4.8);wmBox(x,yb,bw,bh,O,lb,'industry builds: 800 V DC',f);wmBox(x+w-bw,yb,bw,bh,G,lb,'needed: MVDC / SST internal link',f);
  arrow(x+bw+6,yb+bh/2,x+w-bw-6,yb+bh/2,AX,lb);txt('at 800 V DC: loses by $3.1M direct ($6.9M with step-up)',x,yb+bh+22,GR,'left',12,lb)}
 // beat 3: the one opening
 if(b===3){const cx=x+w*(nw?.5:.28),cy=y0+R.h*.4,sc=nw?44:72,rot=.6,segs=[],gr=k(3,.2,2.2);
  for(let t=0;t<6;t++)for(let j=0;j<40;j++){const q=j/40*6.2832,q2=(j+1)/40*6.2832,y=(-1+t*.4)*.6;segs.push([pr(Math.cos(q)*1.3,y,Math.sin(q)*1.3,cx,cy,sc*gr,rot,.5),pr(Math.cos(q2)*1.3,y,Math.sin(q2)*1.3,cx,cy,sc*gr,rot,.5)])}
  segs.sort((p,q)=>q[0][2]-p[0][2]).forEach(([A,B2])=>line([[A[0],A[1]],[B2[0],B2[1]]],INK,A[2]>0?.22:.8,1));
  glow(cx,cy,sc*1.4,'rgba(61,255,154,.12)',gr*.85);
  const la=k(3,2.2,3),tx=nw?x:cx+sc*2.9,ty=nw?cy+sc*1.4:cy-30;
  if(!nw)line([[cx+sc*2.2,cy],[tx-8,ty]],GR,la,1);
  txt('NbTi, 4 K, ~420 MJ stored',tx,ty+4,INK,'left',fs,la);txt('100 MW, strict 0.1 Hz grid rule (AC study)',tx,ty+26,GR,'left',fs,la);
  txt('several units: first < ~$7M, tenth < ~$5M',tx,ty+48,G,'left',fs,k(3,3,3.8))}}
scene(12,{t:'What would have to be true',d:draw,beats:[
 {h:'where we landed',p:'On a 20 MW AC bus, a physically constrained, 3.3 kV-optimised magnet costs about $2.55M more than supercaps over 20 years. Below the headline is your own ledger: every change you committed along the way, from tape prices to a scarred coil.',e:'gap = $13.56M − $11.01M = +$2.55M',f:['+$2.55M','20 years, 20 MW AC'],n:'Full narration: On a 20 MW AC bus, the end-to-end 3.3 kV-optimised REBCO coil ($13.56M with 3×25 W N+1 cryocoolers for 41.5 W cold load) costs $2.55M more than supercaps ($11.01M). Converters are the largest total cost on both sides, while the magnet-vs-cells storage line drives most of the gap. Across 120 supercap wear samples at central prices the 90% interval is +$1.60M to +$3.55M (0% win). Caveats: smoothing-only costs (no ancillary revenue); converter $/kVA and build multiples are judgement rather than vendor quotes.'},
 {h:'how did your guesses do?',p:'Every guess you locked, next to what the model says. The big misses are the places worth a second look.',e:'error = |guess − model| / |model|',f:['you','vs the model'],n:'Read from the browser’s own store of your locked guesses (PRED.all, localStorage swing.pred.*). The model value is recomputed live where the asking scene has been visited this session, otherwise the value stored when you locked. Nothing leaves your browser.'},
 {h:'so what would flip it?',p:'**No, a SMES company doesn’t build the data center’s DC bus.** Hyperscalers are buying **800 V DC** at the rack level (even on GW sites), where SMES loses. And near-free REBCO tape alone ($0.37/m break-even) cannot save 20 MW AC.\n\n**What flips it is partnering upstream:** plugging into an OEM’s solid-state transformer (SST) **10 kV MVDC link** before power steps down to 800 V DC (−$1.37M at 1× materials) — or scaling up to **100 MW** series-built NbTi.',e:'MVDC bus (1× stage) → −$1.37M at 20 MW',f:['MVDC','flips the sign'],n:'On 20 MW AC, fixed winding labor gives a tape slope of $0.145M/($/m), so even $4/m tape leaves +$0.53M (break-even $0.37/m). On MVDC (rebased ws_dc with voltage adders), 20 MW SMES wins by −$1.37M at 1× isolated-stage cost, assuming non-stacked supercaps and 1× bottom-up materials. A SMES startup would partner with SST / power-infrastructure OEMs (Eaton, Schneider, Vertiv, Delta, Heron Power) rather than designing the data center bus itself.'},
 {h:'the one real opening',p:'At 20 MW MVDC, SMES wins at 1× bottom-up materials (−$1.37M), while FOAK magnet builds typically run 3–10× materials. In our separate 100 MW hypothetical 0.1 Hz grid-connected study, series-built 4 K NbTi (~420 MJ stored) at modeled 10th-unit multiples of 2.1–2.9× materials leaves ~$1.2–3.6M savings (~2–4% of $86M TCO).',e:'~420 MJ stored NbTi < $7M (first), $5M (tenth)',f:['100 MW','commercial opening'],n:'Full narration: 20 MW MVDC flips the sign at 1× bottom-up materials (−$1.37M, conditional on non-stacked supercaps), while FOAK builds typically run 3–10× materials. In the separate nbti-100mw.md study (hypothetical 0.1 Hz grid rule, grid-connected AC), modeled 10th-unit multiples of 2.1–2.9× materials yield ~$1.2–3.6M net savings (2–4% of ~$86M TCO, break-even ~3.3×). Caveats: 100 MW and MVDC figures are separate single optimiser runs pending multi-start verification.'},
 {h:'what wins, and where',p:'**The entire model on one slide.** Supercapacitors own today’s AC and 800 V DC halls — even near-free REBCO tape ($0.37/m break-even) can’t close 20 MW AC.\n\n**SMES only wins in two regimes:** conditionally on an upstream **10 kV MVDC** link (if supercaps aren’t series-stacked), or at **100 MW scale** with series-built NbTi coils.',e:'AC / 800 V DC → supercaps  ·  MVDC or 100 MW series → SMES',f:['Summary','what wins & where'],n:'One-slide synthesis across all rebased regimes: 20 MW AC (+$2.55M, 0% wear win, $0.37/m tape break-even), 20 MW 800 V DC (+$3.05M direct / +$6.87M isolated), 20 MW MVDC (−$1.37M at 1× isolated stage, 1× bottom-up materials, conditional on non-stacked supercaps), and a separate 100 MW 0.1 Hz AC NbTi study (−$11.1M at 1× materials, ~$1.2–3.6M or 2–4% at 10th unit). MVDC and 100 MW rows are preliminary single optimiser runs.'},
 {h:'bull, base, and bear cases',p:'**Every deep-tech bet comes down to which world shows up.** In the **Bear** case, AI stays AC/800 V DC, software shaves peaks, and supercaps sweep. In the **Base** case, SMES earns a narrow, quote-dependent 2–4% edge only on MVDC or 100 MW scale.\n\nIn the **Bull** case, 300 MW–1 GW campuses standardize on MVDC/SST substations under strict 0.1 Hz utility rules, and zero-wear modular 100 MW blocks win multi-million-dollar savings per hall.',e:'Bear: AC/800V  ·  Base: thin niche  ·  Bull: GW MVDC + 0.1 Hz',f:['3 cases','bull / base / bear'],n:'Scenario synthesis grounded in the model: Bear case reflects today\'s 20 MW AC (+$2.55M) and 800 V DC (+$3.05M) losses, 3–10× FOAK magnet builds, and −3–6%/yr supercap price declines. Base case reflects conditional 20 MW MVDC (−$1.37M at 1× materials, unstacked supercaps) and 100 MW 10th-unit modeled savings (~$1.2–3.6M, 2.1–2.9× materials). Bull case requires frontier 300 MW–1 GW campuses standardizing on MVDC/SST links, strict 0.1 Hz grid-variation rules, and ≤2.5× series magnet manufacturing.'},
 {h:'the cold-start trap',p:'**This is the real startup problem — not physics, sequencing.** Small 1–20 MW units lose on AI TCO today, yet no hyperscaler will bolt an unproven 420 MJ magnet onto a billion-dollar GW campus.\n\nThere is no cost-only ladder inside 20 MW AC data centers. **The market that could justify SMES requires a product that isn’t qualified yet.**',e:'small AC loses (+$2.55M)  ←  chasm  →  100 MW series edge (~$1.2–3.6M)',f:['The trap','valley of death'],n:'Strategic tension: hyperscalers will not buy a 20 MW AC pilot on smoothing TCO alone, yet will not deploy an unproven 420 MJ coil at a GW campus. Bridging this gap requires paid non-AI beachheads and architecture qualification before committing to 100 MW builds.'},
 {h:'a strategic path across the gap',p:'**If I were building this company, here is the three-stage bridge:**\n\n**(1) Paid industrial beachheads** (fab sag ride-through or pulsed power — not FFR, since 29.6 MJ lasts 1.6 s) to prove cryo uptime and real WBS cost. **(2) SST architecture audit** with power OEMs before building a 20 MW pilot. **(3) Modular 100 MW blocks** on one conductor family (or with an NbTi OEM) once series cost is proven.',e:'industrial beachheads → SST topology audit → 100 MW modular blocks',f:['3 stages','pilot to GW scale'],n:'Strategic roadmap: Stage 1 (units 1–5) targets paid non-AI beachheads where SMES has proven precedent (10–20 MVA Japanese semiconductor fab sag ride-through, fusion/naval pulsed power) to prove cryo/quench reliability and real WBS cost; ERCOT FFR is excluded because 29.6 MJ delivers 19 MW for only 1.56 s (far short of 15-min duration requirements). Stage 2 audits commercial SST architectures (which are typically modular ~1 kV cascaded cells rather than a monolithic 10 kV bus) and compares matched chopper vs series-stacked supercap quotes before building a pilot. Stage 3 deploys modular 100 MW / ~420 MJ blocks using a single conductor family or an established NbTi OEM partner, since 20 K dry REBCO tape experience does not transfer directly to 4 K liquid-helium NbTi wire.'},
 {i:true,h:'now you try',p:'Make the magnet win. Drag a rail, or let the search find the nearest winning world. Have a real quote? Type it in and it is tagged as yours. Copy the link to share this exact world.',e:'gap = ledger(mf, tape, chopper, cells, DC-DC, r, years)',f:['your turn','make the magnet win'],n:'Live ledger (live/model.js): the ws_costs ledger with both designs held at their central optimum, exact in the five price inputs, rate interpolated between 1 % nodes. Shown as the headline +$2.55M plus the ledger change. The search is coordinate descent in sigma units (σ = distance from central in units of the documented half-range): each step moves one input by 0.05σ, choosing the move that lowers the gap most per unit of added σ², until the gap is negative. It approximates the nearest win in that metric; find another excludes the inputs the earlier wins used. The red band appears past the documented range, where the fixed SMES design is no longer what the optimiser would choose. A typed quote is clamped to the grid range. Caveats: no re-optimisation, so a real redesign would help SMES a little more at extreme inputs; band edges for rate and horizon are explainer judgement; r resets.'}]});
})();
