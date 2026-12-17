// Scene 8: uncertainty. A live Monte Carlo (SIM.mc over LIVE.eval) rains into a histogram split at zero.
// Every draw on screen is a real priced world from the live ledger. Band widths, pins and the ranking are computed here.
(()=>{
const GR='#8a908d',AX='#5b615e',MONO="'JetBrains Mono',monospace";
const R=(x,y,w,h,col,a=1)=>{if(a<=0||w<=0)return;c.globalAlpha=Math.min(1,a);c.fillStyle=col;c.fillRect(x,y,w,h);c.globalAlpha=1};
// clickable box; works on interactive beats (core puts the click in M.click)
const btn=(x,y,w,h,s,on,a=1)=>{if(a<=.05)return false;c.globalAlpha=a;c.strokeStyle=on?G:'#3a3f3d';c.lineWidth=1;c.strokeRect(x+.5,y+.5,w,h);c.globalAlpha=1;
 txt(s,x+w/2,y+h/2+4,on?G:MU,'center',12,a,MONO);const q=M.click;if(q&&q.x>=x&&q.x<=x+w&&q.y>=y&&q.y<=y+h){M.click=null;return true}return false};
// band state: width multiplier around the central value (1 = the joint-study band) and a pin flag per input
const ST={w:{},pin:{},res:null,base:null,key:'',dirty:0,t:0,shown:0,hist:null,disp:null,pinRef:null};
const cen=k=>k==='magx'?1:(window.LIVE?LIVE.x0[k]:1);
function bands(){return LIVE.bands.filter(bd=>!ST.pin[bd.k]).map(bd=>{const cc=cen(bd.k),w=ST.w[bd.k]??1;return{...bd,lo:cc*Math.pow(bd.lo/cc,w),hi:cc*Math.pow(bd.hi/cc,w)}})}
function base(){const o={};LIVE.bands.forEach(bd=>{if(ST.pin[bd.k])o[bd.k]=cen(bd.k)});return o}
const keyOf=()=>JSON.stringify([ST.w,ST.pin,LIVE.x]);
// re-run: 800 draws while something is moving, 3,000 once it settles (3,000 take ~25 ms, so never every frame)
function run(n){const bs=bands();if(!bs.length){const g=LIVE.eval(base()).gap;ST.res={n:1,gaps:[g],draws:[{x:{},gap:g}],p5:g,p50:g,p95:g,p25:g,p75:g,pWin:g<0?1:0,rank:[],r2:1};}
 else ST.res=SIM.mc(n,bs,{seed:11,base:base()});ST.n=n}
function update(){if(!window.SIM||!window.LIVE)return;const kk=keyOf(),now=performance.now();
 if(!ST.res){run(3000);ST.key=kk;return}
 if(kk!==ST.key){ST.key=kk;ST.pinRef=null;ST.t=now;run(800);ST.dirty=1;return}
 if(ST.dirty&&now-ST.t>300){run(3000);ST.dirty=0}}
const LOX=-5,HIX=8,BW=.5,NB=Math.round((HIX-LOX)/BW);
function hist(){const h=new Float32Array(NB);const r=ST.res,sc=3000/r.n;r.draws.forEach(d=>{const i=Math.floor((cl(d.gap,LOX,HIX-1e-6)-LOX)/BW);h[i]+=sc});return h}
function setFig(s,sub){const fb=document.querySelector('#fig b');if(fb&&fb.textContent!==s)fb.textContent=s;if(sub&&fb&&fb.nextSibling&&fb.nextSibling.textContent!==sub)fb.nextSibling.textContent=sub}
let lastLand=0,lkAt=null,lkPos=-1;
const setTx=str=>{const el=document.getElementById('tx');if(el&&el.textContent.trim()!==str)el.textContent=str};
const shareSpec=()=>({q:'In what share of these worlds will SMES come out cheaper?',unit:'%',min:0,max:100,truth:()=>ST.res?100*ST.res.pWin:20,signed:true,fmt:v=>v.toFixed(0)});
// beat 0 rains only after the share guess is locked; tr = seconds since the lock (or since entry when it was locked earlier)
function rainT(){if(lkPos!==pos){lkPos=pos;lkAt=PRED.locked('mc_share')?0:null}if(lkAt===null&&PRED.locked('mc_share'))lkAt=tb;return lkAt===null?-1:tb-lkAt}
function draw(T){update();if(!ST.res){txt('live model not loaded',L().x,H*.4,GR,'left',13,1);return}
 const r=ST.res,{x}=L(),nw=narrow(),w=nw?L().w:Math.min(L().w,W*.6-x-10),y0=H*(nw?.2:.25),yb=H*(nw?.36:.6),hh=yb-y0-30,VX=v=>x+(v-LOX)/(HIX-LOX)*w,bw=w/NB;
 // histogram target and an eased display copy, so a width change re-forms the shape smoothly
 const tgt=hist();if(!ST.disp)ST.disp=new Float32Array(NB);
 // rain: on beat 0 the draws stream in at ~900 per second, each one a priced world
 const tr=b===0?rainT():99,nShow=b===0?Math.min(r.draws.length,Math.floor(Math.max(0,tr-.3)*900*r.draws.length/3000)):r.draws.length;
 const part=new Float32Array(NB),sc=3000/r.n;for(let i=0;i<nShow;i++){const g=r.draws[i].gap;part[Math.floor((cl(g,LOX,HIX-1e-6)-LOX)/BW)]+=sc}
 for(let i=0;i<NB;i++)ST.disp[i]=mix(ST.disp[i],part[i],.25);
 if(b===0&&nShow>lastLand+40){AUD.click(.04,1000+1200*cl((r.draws[nShow-1].gap-LOX)/(HIX-LOX)));lastLand=nShow}if(nShow<lastLand)lastLand=0;
 const mx=Math.max(60,...tgt),sh=hh/mx,fa=b>=2?1-k(2,0,1):1,split=b>=1?k(1,0,1.2):0;
 // falling marks: the latest draws, drawn as dots on their way down
 if(b===0&&nShow<r.draws.length)for(let i=Math.max(0,nShow-60);i<nShow;i++){const g=r.draws[i].gap,f=(nShow-i)/60,bi=Math.floor((cl(g,LOX,HIX-1e-6)-LOX)/BW);dot(VX(LOX+(bi+.5)*BW),mix(yb-ST.disp[bi]*sh,y0-20,f*f),1.6,g<0?G:INK,.8*(1-f)+.2)}
 line([[x,yb+1],[x+w,yb+1]],AX,fa);
 for(let v=-4;v<=8;v+=2){line([[VX(v),yb+1],[VX(v),yb+5]],AX,fa);txt((v>0?'+':v<0?'−':'')+Math.abs(v),VX(v),yb+20,AX,'center',13,fa)}
 txt('cost gap, SMES − supercap, $M',x+w,yb+38,GR,'right',13,fa);
 for(let i=0;i<NB;i++){const v=LOX+(i+.5)*BW,neg=v<0,h=ST.disp[i]*sh;R(VX(LOX+i*BW)+bw*.14,yb-h,bw*.72,h,split>0&&neg?G:INK,(split>0?(neg?.95:.4):.7)*fa)}
 const z=VX(0);line([[z,y0+2],[z,yb+6]],INK,fa*(.3+.5*split),1);
 if(!(b<=1&&nShow))txt(`${Math.round(nShow*sc).toLocaleString('en-US')} live draws`,x,y0-14,INK,'left',13,fa);
 // honest scope line, always visible on beats 0-1
 if(b===0&&tr<0)PRED.ask('mc_share',{...shareSpec(),x,y:nw?yb+110:PRED.slot().y,w:nw?w:PRED.slot().w,a:fa*k(0,.3,1)});
 if(b===1){const ra=k(1,1,1.8);if(ra>0)PRED.reveal('mc_share',x,nw?yb+150:PRED.slot().y,{spec:shareSpec(),w:nw?w:300,a:ra})}
 // overflow bins: the end bins also hold every draw past the axis ends
 // live readout, counted from the draws on screen
 if(b<=1&&nShow){let wn=0;for(let i=0;i<nShow;i++)if(r.draws[i].gap<0)wn++;const pc=100*wn/nShow,gu=PRED.get('mc_share');txt('SMES cheaper in '+pc.toFixed(0)+'% of '+Math.round(nShow*sc).toLocaleString('en-US')+' draws'+(gu&&b===0?'  ·  your guess '+gu.guess.toFixed(0)+'%':''),x,y0-16,G,'left',nw?13:15,fa,MONO);if(b===1||nShow>=r.draws.length)setFig(pc.toFixed(0)+'%')}
 if(split>0&&fa>.05&&!nw){txt('median '+(r.p50<0?'−':'+')+'$'+Math.abs(r.p50).toFixed(2)+'M',x+w,y0-16,GR,'right',13,split*fa)}
 // beat 0: band width handles, one per input (1× = the joint-study band). Beat 1: same handles, now read against P.
 if(b===1){const ky=yb+(nw?70:76),kw=nw?w-20:w*.5;
  LIVE.bands.slice(0,1).forEach((bd,i)=>{const cx=x,cy=ky;
   GAP.knob('unc_w_'+bd.k,{x:cx,y:cy,w:kw,label:bd.label+' band',min:.1,max:2,get:()=>ST.w[bd.k]??1,set:v=>ST.w[bd.k]=v,fmt:v=>'×'+v.toFixed(2),a:fa*k(b,.8,1.6)})});
  }
 // beat 2: rank scatter from the real draws: rank of the magnet draw against rank of the gap
 if(b===2&&r.draws.length>10){const a=k(2,1,1.8),S=Math.min(yb-y0+10,nw?w*.78:w*.5),px=x+(nw?34:44),py=y0,n=r.draws.length,step=Math.max(1,Math.floor(n/400));
  const ord=(f)=>{const ix=r.draws.map((d,i)=>[f(d),i]).sort((p,q)=>p[0]-q[0]),rk=new Float32Array(n);ix.forEach(([,i],j)=>rk[i]=j/(n-1));return rk};
  if(!ST.rk||ST.rk.res!==r){ST.rk={res:r,mg:ord(d=>d.x.magx??1),gp:ord(d=>d.gap)}}
  txt('rank of the gap',px-6,py-10,GR,'left',13,a);line([[px,py],[px,py+S],[px+S,py+S]],AX,a,1);txt('rank of the magnet cost draw',px+S,py+S+20,GR,'right',13,a);
  for(let i=0;i<n;i+=step)dot(px+ST.rk.mg[i]*S,py+(1-ST.rk.gp[i])*S,1.6,r.draws[i].gap<0?G:INK,a*.55);
  const m=r.rank.find(q=>q.k==='magx');if(m){const s=m.srrc,fit=k(2,1.4,2.4);line([[px,py+S*(.5+s/2)],[px+S*fit,py+S*(.5+s/2-s*fit)]],G,a,1.6);txt('slope β = '+s.toFixed(2),px+S,py-10,G,'right',13,a);setFig(s.toFixed(2))}}
 // beat 3: live shares with pins. Pinning an input fixes it at its central value; the spread bar shows what is left.
 if(b===3){const a=k(3,0,.8),lw=nw?118:190,bx=x+lw,bwid=w-lw-(nw?60:150),ty=y0+(nw?0:6),rh=nw?40:46;
  txt('share of the spread, computed from these draws',x,ty,INK,'left',13,a);
  LIVE.bands.forEach((bd,i)=>{const yy=ty+22+i*rh,q=r.rank.find(z=>z.k===bd.k),sh2=q?q.share:0,pinned=!!ST.pin[bd.k],p=k(3,.3+i*.15,1.1+i*.15);
   txt(bd.label,x,yy+12,pinned?AX:INK,'left',12,a);R(bx,yy+4,bwid*sh2*p,10,i===0&&!pinned?G:GR,a*(pinned?.3:.85));
   txt(pinned?'pinned':(sh2*100).toFixed(0)+'%',bx+bwid*sh2*p+8,yy+13,pinned?AX:INK,'left',12,a,MONO);
   if(i<2&&btn(x+w-(nw?52:64),yy-2,nw?52:64,22,pinned?'unpin':'pin',pinned,a)){ST.pin[bd.k]=!pinned;AUD.click(.15,pinned?900:1500)}});
  // spread bar: p5..p95 now, against the unpinned spread
  if(!ST.pinRef){const sv=ST.pin;ST.pin={};const bs=bands();ST.pinRef=SIM.mc(1500,bs,{seed:11});ST.pin=sv}
  const sy=ty+22+4*rh+28,SX=v=>bx+(v-LOX)/(HIX-LOX)*bwid;txt('middle 90% of the gap',x,sy+4,GR,'left',12,a);
  R(SX(ST.pinRef.p5),sy-10,SX(ST.pinRef.p95)-SX(ST.pinRef.p5),6,AX,a);R(SX(r.p5),sy+2,Math.max(2,SX(r.p95)-SX(r.p5)),6,G,a);
  line([[SX(0),sy-14],[SX(0),sy+12]],INK,a*.6,1);
  txt('$'+(ST.pinRef.p95-ST.pinRef.p5).toFixed(1)+'M → $'+(r.p95-r.p5).toFixed(1)+'M',x,sy+26,G,'left',13,a,MONO);
  const s0=ST.pinRef.p95-ST.pinRef.p5,s1=r.p95-r.p5,np=LIVE.bands.filter(bd=>ST.pin[bd.k]).map(bd=>bd.label);
  if(!np.length){const m=r.rank.find(q=>q.k==='magx');setFig(m?(m.share*100).toFixed(0)+'%':'…','magnet cost share, live');setTx('Here is the ranking from these draws. The magnet build cost carries '+(m?(m.share*100).toFixed(0):'most')+'% of the spread. Pin it, or any input, at its central value and watch the middle 90% shrink.')}
  else{setFig('$'+s1.toFixed(1)+'M','middle 90% of the gap, pinned');setTx('With '+np.join(', ')+' pinned, the middle 90% of the gap shrinks from $'+s0.toFixed(1)+'M to $'+s1.toFixed(1)+'M, '+Math.round(100*(1-s1/s0))+'% narrower. SMES is now cheaper in '+(100*r.pWin).toFixed(0)+'% of worlds.')}}}

scene(3,{t:'How sure are we?',d:draw,beats:[
 {i:true,q:'mc_share',h:'draw every price at once',p:'We do not know the prices exactly, so we draw the four biggest uncertain inputs together, 3,000 times, and price each world in the live ledger. First a guess: in what share of those worlds is the magnet cheaper? Lock it, then watch the worlds fall in.',e:'gap = C_SMES − C_supercap',f:['3,000','live draws'],n:'Full narration: We do not know any of the prices exactly, so we sample the uncertain inputs together, 3,000 times. Each falling mark is one possible world, priced by the live ledger, and it lands wherever its cost gap falls. Computed in the browser: SIM.mc draws Latin-hypercube samples, log-uniform within each band of LIVE.bands (magnet cost ×0.5 to ×2, chopper, supercap $/kWh, DC-DC at their revised low to high), and prices each with LIVE.eval. The handles scale each band’s log-width about its central value (×1 = the joint-study band). Caveats: (1) only four inputs are sampled and cell wear is not sampled; they carry about 87% of the full joint study’s spread, whose median is +$1.9M and P(SMES cheaper) 21%; (2) the ledger holds both designs fixed, with no per-draw re-choice of the supercap bank; (3) 800 draws while you drag, 3,000 once you let go; (4) the end bins also hold every draw past the axis ends (below −5 or above +8). Only the magnet band has a handle here; the other three stay at ×1, and the wider-bands side study stretches them.'},
 {i:true,h:'split the worlds at zero',p:'Left of zero the magnet is cheaper. Each run varies something different: the headline’s 1 in 120 (0.8%) varied only cell wear, this live run varies four prices and lands near 20%, and the wider bands later give 10.6 to 21.5%. So the supercap verdict holds in most worlds. Widen the magnet band and watch the share move.',e:'P(gap < 0) = share of draws left of zero',f:['…','worlds SMES wins, live'],n:'AC bus, 20 MW, 20-year PV. The percentage on screen is counted from the live draws. With all bands at ×1 the four-input run gives about 20% (median +$1.61M), close to the full study’s 21%. Your guess is scored with its sign: how far off, and whether you put SMES on the right side of half.'},
 {h:'how we rank the inputs',p:'Which input matters most? Rank every world by its magnet cost and by its gap. The cloud leans hard, so a dear magnet almost always means a dear SMES.',e:'rank(gap) ≈ Σ βᵢ · rank(xᵢ)',f:['0.76','magnet slope, rank units'],n:'Full narration: Rank every world twice, once by the magnet cost it drew and once by its cost gap. If the magnet price did not matter, the cloud would be round. Every dot is a real draw from the live run, and the slope is the standardised rank-regression coefficient computed from those draws. The full joint study (30 inputs) gives 0.68; with only four inputs sampled, the magnet takes a bigger slice. Why squares add up: for independent inputs and a linear fit in ranks, Σ βᵢ² equals the explained share R², so each input’s share is βᵢ² / Σ β². In the joint study 0.68² + 0.38² + 0.34² + 0.32² + 0.22² + 0.18² + 0.15² = 0.93, and the magnet’s 0.46 of that is the quoted 49%. Caveats: the identity is exact only for independent inputs and a linear fit in ranks.'},
 {i:true,h:'pin an input, watch the spread collapse',p:'Here is the ranking from these draws. Pin the magnet cost at its central value and watch the middle 90% shrink.',e:'shareᵢ = βᵢ² / Σ βⱼ²',f:['60%','magnet cost share, live'],n:'Full narration: Here is the ranking computed from the live draws. Press pin on an input to fix it at its central value and re-run; the green bar shows the spread of the middle 90% of draws (5th to 95th percentile) that is left, against the grey unpinned spread. Pinning the magnet cost collapses most of it, so the magnet build cost is the number that most needs pinning down. Full joint study (30 inputs, ws_joint.py, R² 0.93): magnet build 48.5%, chopper 15.2%, supercap $/kWh 12.1%, isolated DC-DC 10.7%, cell wear 5.0%, rest 8.5%. The R² of the live rank fit is about 0.96. Pins are offered for the two largest inputs; the other two stay sampled. Caveats: four inputs only, so live shares run higher than the study’s; input ranges are judgement calls (RFQ item 4).'}]});
})();
