// Scene 7: cost. Registers itself with scene(index, spec).
// Each coin = $0.1M of 20-year present-value cost. Only the published totals are drawn.
(()=>{
const NS=136,NC=110,GR='#8a908d',AX='#5b615e'; // coins: SMES $13.56M, supercap $11.01M, gap +$2.55M
const MONO="'JetBrains Mono',monospace";
// gap swing across each input's range, $M, on the headline basis (ws_headline central, SMES re-optimised with voltage costs, gap +1.63): ws_costs GROUPS
// swept low to high, median gap over the 120 wear-model banks (ws_headline 'reopt' mode, banks chosen at revised(1)). Computed read-only
// from src/; costs.md's swings are on the +2.2 basis.
const SW=[['SMES chopper',2.92,1],['supercap $/kWh',2.84,0],['supercap DC-DC',2.43,1],['dump + DC breaker',.93,0],['contingency × BOP',.61,0]];

function coin(x,y,rx,ry,th,col,a,topFace,ring){
 if(a<=0)return;
 c.strokeStyle=col;c.lineWidth=ring?1.6:.8;c.globalAlpha=a*(ring?1:.45);
 c.beginPath();c.ellipse(x,y+th,rx,ry,0,0,3.1416);c.stroke();
 c.globalAlpha=a*.9;c.lineWidth=1;c.beginPath();c.moveTo(x-rx,y);c.lineTo(x-rx,y+th);c.moveTo(x+rx,y);c.lineTo(x+rx,y+th);c.stroke();
 if(topFace){c.fillStyle='#050606';c.beginPath();c.ellipse(x,y,rx,ry,0,0,6.2832);c.fill();c.lineWidth=1.2;c.stroke()}
 c.globalAlpha=1}

let stHot=O;
const LAND={};
function stack(T,x,base,N,col,p,rx,ry,th,hotFrom,hotA,label,val,va,fo){
 const shown=p*N,glowT=Math.min(N,Math.ceil(shown)),landed=Math.floor(shown);
 // coin-drop tick: one click per newly landed coin (at most one per frame)
 if(landed>(LAND[label]||0)&&fo>.5&&p<1)AUD.click(.05,1900+400*((landed%7)/7));LAND[label]=landed;
 for(let i=0;i<glowT;i++){const f=cl(shown-i),drop=(1-f)*(1-f)*120,hot=i>=hotFrom&&hotA>.5;
  // held state: a slow glint travels up the gap coins
  const gl=hot?.75+.25*Math.sin(T*1.6-i*.45):1;
  coin(x,base-i*th-drop,rx,ry,th,hot?stHot:col,f*fo*gl,i===glowT-1||drop>1,i%10===9)}
 if(p>0){const top=base-glowT*th-ry-14,v=val*cl(p);
  txt('$'+v.toFixed(1)+'M',x,top,INK,'center',narrow()?15:19,va*fo,"'Michroma',sans-serif");
  txt(label,x,base+ry+th+24,GR,'center',13,va*fo)}}

// chopper beat: the equation alone, built term by term, with a bar of the always-on loss
function loop(T,a){if(a<=0)return;const n=narrow(),{x}=L(),ex=x+(n?0:20),ey=H*(n?.26:.34),fs=n?15:24,M2="'JetBrains Mono',monospace";
 const terms=[['P','',INK],[' = 6','3.3 kV drops',INK],[' × 2.6 V','per drop',INK],[' × 4.43 kA','coil current, rms',INK],[' ≈ 69 kW','every second',O]];
 let xx=ex;c.font=fs+'px '+M2;terms.forEach(([s,u,col],i)=>{const e=a*k(3,.3+i*.45,.9+i*.45),tw=c.measureText(s).width;
  txt(s,xx,ey,col,'left',fs,e,M2);if(u&&!n){const dy=i%2?0:18;line([[xx+tw*.55,ey+10],[xx+tw*.55,ey+28+dy]],AX,e,1);txt(u,xx+tw*.55,ey+44+dy,GR,'center',13,e)}xx+=tw;c.font=fs+'px '+M2});
 // the loss as a year of energy: 69 kW × 8,760 h
 const ba=a*k(3,2.6,3.4),bx=ex,by=ey+(n?50:110),bw=n?W-2*bx:440;
 txt('≈ 605 MWh a year',bx,by,GR,'left',13,ba);
 c.globalAlpha=ba*.8;c.fillStyle=Rd;c.fillRect(bx,by+12,bw*cl((tb-2.6)/2),8);c.globalAlpha=1}

// beat 4: which quotes move the gap
function swings(T,a){if(a<=0)return;const n=narrow(),{x}=L(),lw=n?128:170,bx=x+lw,bw=n?W-bx-60:360,ty=H*(n?.2:.32),rh=n?28:38,S=v=>bw*v/3;
 txt('how far each input swings the gap, $M',x,ty-18,INK,'left',13,a);
 SW.forEach(([lab,v,conv],i)=>{const y=ty+i*rh,p=k(4,.3+i*.2,1.3+i*.2),A=a;
  txt(lab,bx-10,y+rh*.42,conv?INK:GR,'right',13,A);
  c.globalAlpha=A*(conv?.9:.5);c.fillStyle=conv?O:AX;c.fillRect(bx,y+rh*.18,S(v)*p,rh*.38);c.globalAlpha=1;
  txt((v*p).toFixed(v<1?2:1),bx+S(v)*p+8,y+rh*.46,conv?INK:GR,'left',13,A*p)});
 // the whole gap, as a reference
 const gp=Math.abs(LIVEv().gap),ga=a*k(4,1.6,2.4),gx=bx+S(Math.min(3,gp)),y0=ty-6,y1=ty+SW.length*rh;
 c.setLineDash([3,5]);line([[gx,y0],[gx,y1]],INK,ga*.8,1);c.setLineDash([]);
 txt('the whole gap, $'+gp.toFixed(1)+'M',gx,y1+18,MU,'center',13,ga)}

// live values, eased so the stacks settle smoothly when an input moves
const cs={s:13.56,c:11.01,y:17};
const NOTE={x:0,y:0};const LIVEv=()=>window.LIVE?LIVE.rel():{smes:13.56,sc:11.01,gap:2.55,raw:null};
const setTx=str=>{const el=document.getElementById('tx');if(el&&el.textContent.trim()!==str)el.textContent=str};
function setFig(str){const fb=document.querySelector('#fig b');if(fb&&fb.textContent!==str)fb.textContent=str}
const ROWS=[['magnet vs cells',['storage']],['converters, controls',['converters','controls']],['running, replacements',['opex','replace','salvage']]];
function ledger(T,a,lx,ly,lw,rh,v){if(a<=0||!v.raw)return;const n=narrow(),M2="'JetBrains Mono',monospace";
 txt('where the gap comes from, $M',lx,ly-14,INK,'left',13,a);line([[lx,ly-4],[lx+lw,ly-4]],AX,a,1);
 let i=0;const row=(lab,val,col,bold)=>{const y=ly+i*rh+rh*.68,p=k(2,.4+i*.12,1+i*.12);
  txt(lab,lx,y,bold?INK:GR,'left',13,a*p);txt((val<0?'−':'+')+Math.abs(val).toFixed(2),lx+lw,y,col,'right',13,a*p,M2);
  line([[lx,ly+(i+1)*rh],[lx+lw,ly+(i+1)*rh]],'#1d201f',a*p,1);i++};
 ROWS.forEach(([lab,ks])=>{const d=ks.reduce((t,kk)=>t+v.raw.items.smes[kk]-v.raw.items.sc[kk],0);row(lab,d,Math.abs(d)>.6?O:MU)});
 const wd=v.world?v.world.smes-v.world.sc:0;
 row('bank wear model',v.gap-v.raw.gap-wd,GR);
 if(Math.abs(wd)>1e-6)row('your coil / bank',wd,wd>0?O:G);
 line([[lx,ly+i*rh+1],[lx+lw,ly+i*rh+1]],INK,a*k(2,1.4,2),1);i+=.15;row('gap',v.gap,v.gap<0?G:O,true)}

function draw(T){
 const n=narrow(),{x}=L(),v=LIVEv(),e=1-Math.exp(-.12*Math.max(1,60*.016));
 cs.s=mix(cs.s,v.smes,e);cs.c=mix(cs.c,v.sc,e);cs.y=mix(cs.y,Math.max(14,Math.ceil(Math.max(v.smes,v.sc)/2)*2+1),e*.6);
 const S10=Math.round(cs.s*10),C10=Math.round(cs.c*10);
 const base=n?H*.5:H*.78,top=n?H*.22:H*.2,th=(base-top)/(cs.y*10),rx=n?30:Math.min(62,W*.05),ry=rx*.3;
 const xs=x+(n?62:110),xc=xs+(n?150:rx*2+150),a=k(0,.2,3.4),bb=k(1,.2,3.2),g=k(2,0,1.6),fo=1-k(3,0,.9);
 if(b<=2&&window.LIVE&&LIVE.moved().length)setFig(b===0?'$'+v.smes.toFixed(1)+'M':b===1?'$'+v.sc.toFixed(1)+'M':(v.gap<0?'−':'+')+'$'+Math.abs(v.gap).toFixed(1)+'M');
 if(fo>0){
 const ax=x+(n?14:20);
 // ledger-paper rules behind the stacks
 for(let m=0;m<=cs.y;m+=2){const yy=base-m*10*th+th;line([[ax,yy],[xc+rx+20,yy]],'#141716',fo,1);if(m%4===0||n&&m%4===0){line([[ax-4,yy],[ax,yy]],AX,fo,1);txt('$'+m+'M',ax-8,yy+4,AX,'right',13,fo)}}
 line([[ax,base+th],[ax,top]],AX,fo,1);
 txt('20-year cost, present value',ax,top-(n?30:44),INK,'left',13,fo);txt('one coin = $0.1M',ax,top-(n?14:22),GR,'left',13,fo);
 const lo=Math.min(S10,C10);
 if(g>0){const yy=base-lo*th;c.setLineDash([3,5]);line([[xs-rx-10,yy],[xc+rx+10,yy]],GR,g*.7*fo,1);c.setLineDash([])}
 stHot=O;stack(T,xs,base,S10,INK,a,rx,ry,th,S10>C10?C10:999,g,'SMES',cs.s,a,fo);
 stHot=G;stack(T,xc,base,C10,GR,bb,rx,ry,th,C10>S10?S10:999,g,'supercap',cs.c,bb,fo);ghost(xc,base,th,rx,ry);
 if(g>0){const y1=base-S10*th,y2=base-C10*th,bx=xs+rx+16,gp=cs.s-cs.c,col=gp<0?G:O;
  line([[bx-6,y1],[bx,y1],[bx,y2],[bx-6,y2]],col,g*fo,1.2);
  txt((gp<0?'−':'+')+'$'+Math.abs(gp).toFixed(1)+'M',n?bx+4:bx+10,n?Math.max(y1,y2)+20:(y1+y2)/2+6,col,'left',n?13:18,g*fo,"'Michroma',sans-serif");
  if(gp<0)glow(xs,y1,rx*1.6,'rgba(61,255,154,.18)',g*fo*(.7+.3*Math.sin(T*1.5)));
  // direct manipulation: drag the magnet's build factor and the cell price under the stacks
  if(window.LIVE&&b===2){const ka=fo*k(2,1.2,2.2),yk=base+ry+th+(n?44:52),hw=n?44:rx+20;
   LIVE.knob('mf',xs-hw,yk,xs+hw,yk,{lo:0,hi:6,a:ka,label:'mf '+LIVE.fmt('mf')+' bottom-up',dy:22,dx:-40});
   LIVE.knob('sc_kwh',xc-hw,yk,xc+hw,yk,{a:ka,label:'cells '+LIVE.fmt('sc_kwh'),dy:22,dx:-30});
   line([[xs-hw,yk],[xs+hw,yk]],AX,ka*.6,1);line([[xc-hw,yk],[xc+hw,yk]],AX,ka*.6,1)}}
 if(!n)ledger(T,fo*g,xc+rx+70,top+30,Math.min(250,W*.6-(xc+rx+70)+W*.06),34,v);
 // one line for the reader's own ledger (entries from other scenes), under the table
 if(b===2&&!n&&window.LEDGER&&LEDGER.list().length){const r=LEDGER.rel();txt('your ledger '+LEDGER.fmt(r.gap)+' vs headline '+LEDGER.fmt(LIVE.head.gap),xc+rx+70,top+30+6*34,GR,'left',13,fo*k(2,2,2.8),MONO)}}
 if(b===2&&window.LIVE&&LIVE.moved().length){const gp=v.gap;setTx('With your settings the magnet stack ends '+(gp<0?'$'+Math.abs(gp).toFixed(1)+'M below':'$'+gp.toFixed(1)+'M above')+' the supercap stack, so '+(gp<0?'SMES wins':'supercaps still win')+'. Drag mf, the magnet build multiple, or the cell price and watch which ledger lines move.');setFig((gp<0?'−':'+')+'$'+Math.abs(gp).toFixed(1)+'M')}
 loop(T,b===3?k(3,0,.6):0);
 swings(T,b===4?k(4,0,.6):0)}

// Predictions. Beat 0 asks for the gap as the height difference between two empty coin columns; beat 1 draws the supercap
// stack that guess implies as a ghost. Beat 4 is the plain-English 20-year Bill of Materials (BOM).
const MAP=[-1,0,1,2,-2,3,4],GH={on:0,err:0},DR={id:null};
const ghostTruth=()=>LIVEv().sc,gapTruth=()=>LIVEv().gap;
const pk=id=>'swing.pred.'+id;
function putGuess(id,v){const r=STATE.ls.get(pk(id),null);if(r&&r.locked)return;STATE.ls.set(pk(id),{guess:v,t:0,truth:id==='cost_gap'?gapTruth():ghostTruth(),locked:false})}
const guessOf=(id,dflt)=>{const g=PRED.get(id);return g?g.guess:dflt};
// drag a horizontal edge: grab when the press starts within 14 px of it, then follow the pointer
function edge(id,x0,x1,y){if(PRED.locked(id)){DR.id=null;return false}
 if(M.down&&!DR.id&&M.x0>=x0-10&&M.x0<=x1+10&&Math.abs(M.y0-y)<14)DR.id=id;if(!M.down)DR.id=null;
 const near=M.x>=x0-10&&M.x<=x1+10&&Math.abs(M.y-y)<14;if(near||DR.id===id)c.canvas.style.cursor='ns-resize';return DR.id===id}
function lockBtn(id,x,y,a){const lk=PRED.locked(id),dfl=lk&&(STATE.ls.get(pk(id),null)||{}).dflt,lab=lk?(dfl?'default locked':'locked'):'lock ⏎',lc=lk?'#8a908d':G;c.font='12px '+MONO;const bw=c.measureText(lab).width;
 txt(lab,x,y+16,lc,'left',12,a,MONO);if(!lk)line([[x,y+19],[x+bw,y+19]],lc,a*.6,1);const q=M.click;if(!lk&&q&&q.x>=x-4&&q.x<=x+bw+4&&q.y>=y&&q.y<=y+24){M.click=null;PRED.lock(id)}}
function geo(){const n=narrow(),{x}=L(),base=n?H*.5:H*.78,top=n?H*.22:H*.2,th=(base-top)/(17*10),rx=n?30:Math.min(62,W*.05),ry=rx*.3,xs=x+(n?62:110),xc=xs+(n?150:rx*2+150);return{n,x,base,top,th,rx,ry,xs,xc}}
function column(x,base,top,rx,ry,col,a,dash){c.setLineDash(dash?[3,4]:[]);c.globalAlpha=a;c.strokeStyle=col;c.lineWidth=1.2;c.beginPath();c.ellipse(x,top,rx,ry,0,0,6.2832);c.stroke();
 c.beginPath();c.moveTo(x-rx,top);c.lineTo(x-rx,base);c.moveTo(x+rx,top);c.lineTo(x+rx,base);c.stroke();c.beginPath();c.ellipse(x,base,rx,ry,0,0,3.1416);c.stroke();c.setLineDash([]);c.globalAlpha=1}
// beat 0: two empty columns. The supercap column is a fixed reference of unknown height; drag the SMES top to set the gap.
function gapAsk(T){const{n,x,base,th,rx,ry,xs,xc}=geo(),a=k(0,0,.8),ref=base-80*th;
 PRED.ask('cost_gap',{q:'',unit:'',min:-5,max:5,truth:gapTruth,signed:true,fmt:v=>(v<0?'−':'+')+'$'+Math.abs(v).toFixed(1)+'M',a:0});
 let g=guessOf('cost_gap',0);const ys=ref-g*10*th;
 if(edge('cost_gap',xs-rx,xs+rx,ys)){g=cl((ref-M.y)/(10*th),-5,5);g=Math.round(g*10)/10;putGuess('cost_gap',g)}
 const lk=PRED.locked('cost_gap'),Y=ref-g*10*th;
 column(xc,base,ref,rx,ry,GR,a*.8,true);column(xs,base,Y,rx,ry,lk?G:INK,a,false);
 if(!lk){c.globalAlpha=a*(.3+.25*Math.sin(T*2.6));line([[xs-rx-6,Y],[xs+rx+6,Y]],INK,1,3);c.globalAlpha=1}
 c.setLineDash([3,5]);line([[xs-rx-10,ref],[xc+rx+10,ref]],GR,a*.7,1);c.setLineDash([]);
 const bx=xs+rx+16,col=g<0?G:O;line([[bx-6,Y],[bx,Y],[bx,ref],[bx-6,ref]],col,a,1.2);
 txt((g<0?'−':'+')+'$'+Math.abs(g).toFixed(1)+'M',bx+10,Math.min(Y,ref)-14,col,'left',n?14:18,a,"'Michroma',sans-serif");
 txt('SMES',xs,base+ry+24,GR,'center',13,a);txt('supercap',xc,base+ry+24,GR,'center',13,a);
 lockBtn('cost_gap',xc+rx+40,ref-12,a)}
// the ghost is the supercap stack your gap guess implies (SMES total minus your gap); one guess, drawn twice
function ghost(xc,base,th,rx,ry){if(!GH.on)return;const gv=cl(LIVEv().smes-guessOf('cost_gap',0),0,20),N=Math.round(gv*10),top=base-N*th;
 if(!GH.err){
  c.setLineDash([3,4]);c.globalAlpha=.85;c.strokeStyle=INK;c.lineWidth=1.2;c.beginPath();c.ellipse(xc,top,rx,ry,0,0,6.2832);c.stroke();
  c.beginPath();c.moveTo(xc-rx,top);c.lineTo(xc-rx,base);c.moveTo(xc+rx,top);c.lineTo(xc+rx,base);c.stroke();c.setLineDash([]);c.globalAlpha=1;
  txt('dashed: your guess, $'+gv.toFixed(1)+'M',xc,base+ry+44,MU,'center',13,1,MONO);return}
 c.setLineDash([3,4]);c.globalAlpha=.8;c.strokeStyle=GR;c.lineWidth=1;c.beginPath();c.ellipse(xc,top,rx,ry,0,0,6.2832);c.stroke();
 c.beginPath();c.moveTo(xc-rx,top);c.lineTo(xc-rx,base);c.moveTo(xc+rx,top);c.lineTo(xc+rx,base);c.stroke();c.setLineDash([]);c.globalAlpha=1;
}
function bomDraw(T){
 const n=narrow(),x=L().x,w=n?W-2*x:Math.min(W-x-530,660),y0=H*(n?.17:.19),a=k(4,0,.7);
 txt('20-YEAR BILL OF MATERIALS (20 MW AC, PRESENT VALUE $M)',x,y0-16,INK,'left',11,a,MONO);
 const rows=[
  ['Storage hardware',4.33,2.15,'68 km REBCO tape + steel/cryostat + BOP vs EDLC cell bank'],
  ['Power converters',4.41,4.19,'AC/DC inverter + chopper/DC-DC — ~40% of cost, nearly tied'],
  ['Cryo & controls',0.78,0.39,'3×25 W N+1 cryocoolers + quench safety vs cell BMS'],
  ['20-yr power & O&M',4.62,3.60,'69 kW always-on chopper + cryo wallplug vs 0 A idle'],
  ['Wear & residual',-0.59,0.67,'SMES zero chemical wear & salvage vs supercap cell wear']
 ];
 const c1=x,c2=x+w*.34,c3=x+w*.54,c4=x+w*.76,rh=n?58:62,gap=8;
 txt('LINE ITEM',c1+12,y0+6,GR,'left',11,a,MONO);txt('SMES',c2,y0+6,INK,'left',11,a,MONO);
 txt('SUPERCAP',c3,y0+6,GR,'left',11,a,MONO);txt('SMES − SC',c4,y0+6,GR,'left',11,a,MONO);
 line([[x,y0+15],[x+w,y0+15]],AX,a,1);
 rows.forEach(([nm,sm,sc,sub],i)=>{
  const ra=k(4,.08+i*.12,.5+i*.12),yy=y0+22+i*(rh+gap),d=sm-sc,col=d<0?G:Math.abs(d)<.3?GR:O;
  c.globalAlpha=ra*.92;c.fillStyle='#0a0d0c';c.fillRect(x,yy,w,rh);
  c.strokeStyle=col;c.lineWidth=1;c.globalAlpha=ra*.4;c.strokeRect(x+.5,yy+.5,w,rh);
  c.fillStyle=col;c.globalAlpha=ra;c.fillRect(x,yy,3,rh);c.globalAlpha=1;
  const f=v=>(v<0?'−$':'$')+Math.abs(v).toFixed(2)+'M',fd=(d<0?'−$':'+$')+Math.abs(d).toFixed(2)+'M';
  txt(nm,c1+12,yy+24,INK,'left',n?12:13,ra);
  txt(f(sm),c2,yy+24,INK,'left',n?12:13,ra,MONO);
  txt(f(sc),c3,yy+24,GR,'left',n?12:13,ra,MONO);
  txt(fd,c4,yy+24,col,'left',n?12:13,ra,MONO);
  txt(sub,c1+12,yy+46,GR,'left',n?11:12,ra);
 });
 const yt=y0+22+rows.length*(rh+gap)+12,ta=k(4,.65,1.1);
 line([[x,yt-8],[x+w,yt-8]],INK,ta*.7,1);
 txt('20-YR TOTAL PV',c1+12,yt+12,INK,'left',12,ta,MONO);
 txt('$13.56M',c2,yt+12,INK,'left',13,ta,MONO);
 txt('$11.01M',c3,yt+12,GR,'left',13,ta,MONO);
 txt('+$2.55M',c4,yt+12,O,'left',13,ta,MONO);
}
function draw2(T){const nb=b,ob=MAP[nb];const n=narrow();
 // keep the corner gap meter off until the gap guess has been revealed
 GAP.hidden=nb<=2&&!(nb===2&&tb>3.4);GHID.t=performance.now();
 if(nb===0){gapAsk(T);return}
 if(nb===4){bomDraw(T);return}
 b=ob;GH.on=nb===1||nb===2;GH.err=nb===2;try{draw(T)}finally{b=nb}
 if(nb===2){const done=tb>3.2,v=LIVEv();setFig(done?'$'+v.sc.toFixed(1)+'M':'…');
  const{xc,rx,top}=geo(),rxx=n?L().x:xc+rx+120,ry2=n?H*.62:top+120;if(tb>3.4){PRED.reveal('cost_gap',rxx,ry2,{w:n?W-2*rxx:Math.min(220,W-rxx-40),a:k(2,3.4,3.8)})}}}
const GHID={t:0};requestAnimationFrame(function gh(){if(GHID.t&&performance.now()-GHID.t>200){GAP.hidden=false;GHID.t=0}requestAnimationFrame(gh)});
scene(2,{t:'Twenty years of money',d:draw2,beats:[
 {q:'cost_gap',i:true,h:'who wins, and by how much?',p:'**The pitch for SMES is seductive:** AI training swings power millions of times a year. Supercapacitors chemically wear out; a superconducting magnet doesn’t. Over 20 years, shouldn’t endless cycle life pay for the magnet?\n\nWe are giving you the answer first and the physics after. Before any of it, **lock in your gut guess**: drag the SMES column below the dashed line if you think the magnet wins, or above it if supercaps win.',e:'gap = PV(SMES) − PV(supercap)',f:['?','your guess first'],n:'A prediction beat: drag the top of the SMES column against the empty supercap column; the height difference is the gap. Lock with Enter or the lock box. The truth is computed live from the ledger (LIVE.rel().gap) and revealed after both stacks are built, scored with its sign: dollars off, and whether you picked the right winner.'},
 {h:'the magnet system',p:'Here is every cost of the magnet system over twenty years, discounted to today and stacked as coins worth a hundred thousand dollars each. The dashed ghost is the supercap stack your gap guess implies: this stack minus your gap.',e:'PV = Σ cost(t) / (1 + r)ᵗ',f:['$13.6M','SMES'],n:'Full narration: Here is every cost of the magnet system over twenty years, discounted to today and stacked as coins worth a hundred thousand dollars each: coil, cryogenics (3 × 25 W N+1 coolers for 41.5 W cold load), chopper, grid converter, losses and upkeep. AC bus, 20 MW, end-to-end 3.3 kV-optimised headline coil (5.29 kV, 57.6 MJ, 5.57 kA, 11.6 T, 9.8 t FAT-90 steel, pack_void, radial delamination, 11.6 T Cu magnetoresistance, anisotropic Cu eddy loss, voltage adders with ledger markups and O&M).'},
 {h:'the supercap system',p:'Now the same job over the same twenty years with supercapacitors: the cells, their converter, some oversizing, and new cells as the old ones wear out. Act III shows why they wear. The line on the right scores your gap guess, with its sign.',e:'PV = Σ cost(t) / (1 + r)ᵗ',f:['…','supercap'],n:'The figure appears once the coins have landed. Total only, on the same basis as SMES.'},
 {h:'at today’s prices, supercaps win',p:'**Plot twist #1:** on today’s standard 20 MW AC bus, the magnet loses by **$2.55M** ($13.56M vs $11.01M) — about twenty-six coins taller.\n\nZero chemical wear wasn’t enough to overcome the upfront magnet cost and always-on power electronics. Drag **mf** (the magnet build multiple) or the supercap cell price under the stacks and watch which ledger lines move.',e:'ΔPV = 13.6 − 11.0 = +$2.6M',f:['+$2.6M','SMES over supercap'],n:'Full narration: The magnet stack comes out about $2.55M (23%) taller than supercaps at central prices ($13.56M vs $11.01M). Converters are the largest total cost line on both sides, while storage (magnet vs cells) drives most of the gap. Across 120 supercap wear-model bank samples at fixed central prices, the 90% interval is +$1.60M to +$3.55M (0% SMES win). Caveats: smoothing-only costs with zero credit for ancillary or grid-forming revenue.'},
 {h:'what you actually buy: the 20-year BOM',p:'Strip away the jargon and look at the receipt. **SMES really does save $1.26M** by avoiding chemical cell wear and keeping residual value at year 20.\n\n**Here is the catch:** on an AC bus, power converters (~$4.4M vs $4.2M) are ~40% of the bill and basically tied. Meanwhile SMES pays **+$2.18M more** for magnet hardware, **+$1.02M more** in 20-year electricity (its chopper burns ~69 kW 24/7 while supercaps idle at zero), and **+$0.39M** for cryocoolers. Net result: **+$2.55M** in the hole.',e:'SMES $13.56M vs Supercap $11.01M = +$2.55M',f:['5 lines','20-yr BOM'],n:'Exact 20-year PV Bill of Materials from LIVE.central (export_grid.py, revised(1), 5% real) plus the +$0.47M median supercap cell-wear delta across 120 wear-model banks: SMES = $4.33M storage (67.9 km REBCO tape $1.41M, winding/steel/cryostat $0.79M, voltage adders, 1.75× BOP/contingency) + $4.41M converters + $0.78M cryo/controls (3×25 W N+1 coolers) + $4.62M 20-yr power/O&M − $0.59M net refurb/salvage = $13.56M. Supercap = $2.15M cells/thermal + $4.19M converters + $0.39M controls + $3.60M 20-yr power/O&M + $0.67M net wear/refurb/salvage = $11.01M.'},
 {h:'why the chopper never rests',p:'Why do the converters burn so much power? A coil’s converter carries kiloamps every second, even when the site is calm, so it burns power for twenty years. With 3.3 kV IGBTs stacked for 5.29 kV (6 series drops), continuous conduction loss is about 69 kW. The chopper scene in act III opens the switch box.',e:'P_cond = n · V_drop · I_rms = 6 × 2.6 V × 4.43 kA ≈ 69 kW',f:['69 kW','chopper conduction, always on'],n:'Full narration: A coil stores energy only while current flows, so the chopper carries the full coil current every second. With the 3.3 kV IGBTs priced in ws_costs.py (1.815 kV DC working voltage per switch), the optimiser drops coil voltage to 5.29 kV so it needs 2 × ceil(5.29 / 1.815) = 6 conducting drops × 2.6 V × 4.43 kA rms ≈ 69 kW continuous conduction loss.'},
 {h:'the quotes worth getting',p:'Among the converter and cell prices, the chopper, the supercap price and the DC-DC each swing the answer by more than the whole gap. The magnet build cost, ranked in the next scene, matters most of all.',e:'after the magnet quote: chopper $/kVA ÷ DC-DC $/kVA',f:['$2.9M','gap swing, chopper price'],n:'Full narration: So which prices should we pin down? The chopper quote and the supercap DC-DC quote each swing the answer by more than the whole $1.63M gap, and so does the supercap price per kWh. Their ratio matters more than their level, so once the magnet-build quote is in hand, one vendor should quote both converters. The magnet build cost is left off this chart because the joint study ranks it first on its own (next scene). And every one of these dollars is a sum over twenty years; the discount scene in act IV asks how much a bill paid in year 19.5 really weighs today. Gap swings across each input’s range, on the same basis as the $1.63M headline (ws_headline central, SMES re-optimised with voltage costs: revised cost inputs plus the wear model, median over its 120 bank samples): chopper $2.92M, supercap $/kWh $2.84M, supercap DC-DC $2.43M, quench dump plus DC breaker $0.93M, contingency × BOP $0.61M. Computed read-only by sweeping the ws_costs.py input groups through the ws_headline ledger; it reproduces the +$1.63M base. workstreams/costs.md lists $2.6M, $2.4M, $2.4M, $0.9M and $0.85M on its older +$2.2M basis, before the wear model. Caveats: one-at-a-time swings; the joint study later combines them.'}]});
})();
