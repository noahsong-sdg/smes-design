// Scene 9: where the magnet wins. Bus topology, gap vs isolated-stage price, scale to 100 MW.
(()=>{
// Iteration 5 stage: one big free-area box, act texture (far layer), vignette, ledger bars, rim-lit lines, floor shadow.
const ST=(()=>{const ACT=2;
 const box=()=>{if(narrow())return{x:20,y:H*.2,w:W-40,h:H*.31};const x=L().x,y=Math.max(190,H*.24);return{x,y,w:Math.max(320,Math.min(W-560-x,720)),h:Math.max(260,Math.min(H*.86-y-34,520))}};
 function bg(T){const R=box(),n=narrow(),px=0,x0=R.x-24,x1=R.x+R.w+24,y0=R.y-36,y1=R.y+R.h+40;
  // dark-field lift behind the graphic
  const cx=R.x+R.w*.5,cy=R.y+R.h*.5,g=c.createRadialGradient(cx,cy,0,cx,cy,Math.max(R.w,R.h)*.75);g.addColorStop(0,ACT===2?'rgba(214,206,186,.035)':'rgba(120,170,150,.035)');g.addColorStop(1,'rgba(0,0,0,0)');c.fillStyle=g;c.fillRect(0,0,W,H);
  c.save();c.beginPath();c.rect(x0,y0,x1-x0,y1-y0);c.clip();
  if(ACT===2&&b!==3){// ledger paper: thin ruled lines and a double margin rule, drifting a little (far layer)
   c.strokeStyle='#8a908d';c.lineWidth=.5;c.globalAlpha=.07;c.beginPath();for(let y=y0+((px+300)%28);y<y1;y+=28){c.moveTo(x0,y);c.lineTo(x1,y)}c.stroke();
   c.globalAlpha=.16;c.beginPath();c.moveTo(R.x-14+px*.3,y0);c.lineTo(R.x-14+px*.3,y1);c.moveTo(R.x-10+px*.3,y0);c.lineTo(R.x-10+px*.3,y1);c.stroke();
  }else{// instrument: fine reticle grid, major divisions, sweeping phosphor line
   c.strokeStyle='#8a908d';c.lineWidth=.5;const sp=n?16:22;c.globalAlpha=.045;c.beginPath();
   for(let x=R.x+(px%sp);x<x1;x+=sp){c.moveTo(x,y0);c.lineTo(x,y1)}for(let y=R.y;y<y1;y+=sp){c.moveTo(x0,y);c.lineTo(x1,y)}c.stroke();
   c.globalAlpha=.09;c.beginPath();for(let x=R.x+(px%sp);x<x1;x+=sp*5){c.moveTo(x,y0);c.lineTo(x,y1)}for(let y=R.y;y<y1;y+=sp*5){c.moveTo(x0,y);c.lineTo(x1,y)}c.stroke();
   const sx=x0+((T*.06)%1)*(x1-x0),sg=c.createLinearGradient(sx-60,0,sx,0);sg.addColorStop(0,'rgba(61,255,154,0)');sg.addColorStop(1,'rgba(61,255,154,.05)');c.globalAlpha=1;c.fillStyle=sg;c.fillRect(sx-60,y0,60,y1-y0);
  }
  c.restore();c.globalAlpha=1;
  if(ACT===3){// crosshair corner brackets
   const L2=n?10:16,cr=[[x0,y0,1,1],[x1,y0,-1,1],[x0,y1,1,-1],[x1,y1,-1,-1]];cr.forEach(([x,y,sx,sy])=>line([[x+sx*L2,y],[x,y],[x,y+sy*L2]],'#8a908d',.45,1))}}
 function vig(){const g=c.createRadialGradient(W*.42,H*.46,Math.min(W,H)*.35,W*.42,H*.46,Math.hypot(W,H)*.62);g.addColorStop(0,'rgba(0,0,0,0)');g.addColorStop(1,'rgba(0,0,0,.42)');c.fillStyle=g;c.fillRect(0,0,W,H)}
 // ledger bar: a filled bar cut into thin coin-edge slices, with a lit top edge
 function bar(x,y,w,h,col,a){if(a<=0||Math.abs(w)<.5||h<=0)return;const x0=Math.min(x,x+w),aw=Math.abs(w);c.globalAlpha=Math.min(1,a)*.82;c.fillStyle=col;c.fillRect(x0,y,aw,h);
  c.globalAlpha=Math.min(1,a)*.35;c.fillStyle='#000';const st=h>w&&w<40?Math.max(4,h/40):Math.max(4,aw/40);if(h>aw&&aw<60){for(let yy=y+h-st;yy>y;yy-=st)c.fillRect(x0,yy,aw,.8)}else{for(let xx=x0+st;xx<x0+aw;xx+=st)c.fillRect(xx,y,.8,h)}
  c.globalAlpha=Math.min(1,a);c.fillStyle='#ffffff';c.globalAlpha=Math.min(1,a)*.35;c.fillRect(x0,y,aw,1);c.globalAlpha=1}
 // rim-lit line: wide faint halo plus the crisp stroke
 function rim(pts,col,a,lw=1.4){line(pts,col,a*.12,lw+5);line(pts,col,a*.25,lw+2);line(pts,col,a,lw)}
 // soft floor shadow and light pool under an object
 function floor(cx,cy,rx,ry,a){if(a<=0)return;c.save();c.translate(cx,cy);c.scale(1,ry/rx);const g=c.createRadialGradient(0,0,0,0,0,rx);g.addColorStop(0,'rgba(200,210,205,.09)');g.addColorStop(.55,'rgba(120,130,125,.04)');g.addColorStop(1,'rgba(0,0,0,0)');c.globalAlpha=Math.min(1,a);c.fillStyle=g;c.fillRect(-rx,-rx,2*rx,2*rx);c.restore();c.globalAlpha=1}
 // a label tied to a part: leader + text; the part lights (returns glow strength) while the label is fresh
 function tag(s,ax,ay,tx,ty,col,a,al='left',sz=13,font){if(a<=0)return;line([[ax,ay],[tx+(al==='left'?-4:al==='right'?4:0),ty-5]],'#5b615e',a,1);dot(ax,ay,2,col,a);txt(s,tx,ty,col,al,sz,a,font)}
 const wrap=d=>T=>{bg(T);d(T);vig()};
 return{box,bg,vig,bar,rim,floor,tag,wrap}})();


function whDeep(T){const n=narrow(),R0=ST.box(),x=R0.x,w=R0.w,y=R0.y+10,a=k(3,0,1),px=x+(n?30:44),pw=n?w-40:w-70,ph=R0.h*(n?.7:.78),py=y+ph+10,X=p=>px+pw*(p-10)/100,Y=v=>py-ph*v;
 txt('cost per MW as the site grows',px,y-6,INK,'left',13,a);line([[px,py-ph],[px,py],[px+pw,py]],'#5b615e',a,1);
 [20,100].forEach(p=>{line([[X(p),py],[X(p),py+4]],'#5b615e',a,1);txt(p+' MW',X(p),py+18,'#5b615e','center',13,a)});
 txt('site power',px+pw,py+36,'#5b615e','right',13,a);
 const t=ease(cl((tb-.4)/1.8)),f=p=>.18+.9*(12/p),pts=[];for(let i=0;i<=60;i++){const p=12+98*i/60*t;pts.push([X(p),Y(Math.min(1,f(p)))])}line(pts,INK,a,1.5);
 const fl=k(3,.6,1.6);line([[px,Y(.18)],[px+pw,Y(.18)]],'#5b615e',fl*.8,1);
 const q=k(3,2.2,3);dot(X(20),Y(f(20)),4,INK,q);dot(X(100),Y(f(100)),4,G,q);
 const M="'JetBrains Mono',monospace",ea=k(3,1.2,2.2),p0=32,q0=[X(p0),Y(Math.min(1,f(p0)))];ST.rim(pts,INK,a*.6,1.5);
 ST.tag('F / P: the fixed lump, shared',q0[0],q0[1],n?px+pw:q0[0]+50,q0[1]-60,INK,ea,n?'right':'left',n?13:15,M);
 ST.tag('+ c per MW',X(48),Y(.18),X(48)+10,Y(.18)+42,'#c3c9c6',k(3,1.8,2.6),'right',n?13:15,M)}
const R=(x,y,w,h,col,a=1)=>{if(a<=0||w===0)return;c.globalAlpha=Math.min(1,a);c.fillStyle=col;c.fillRect(Math.min(x,x+w),y,Math.abs(w),h);c.globalAlpha=1};
const GR='#8a908d',AX='#5b615e';
const box=(x,y,w,h,col,a)=>{if(a<=0)return;c.globalAlpha=a;c.fillStyle='#000';c.fillRect(x,y,w,h);c.strokeStyle=col;c.lineWidth=1;c.strokeRect(x+.5,y+.5,w,h);c.globalAlpha=1};
function coil(x,y,a){for(let i=0;i<4;i++){c.globalAlpha=a;c.strokeStyle=INK;c.lineWidth=1;c.beginPath();c.ellipse(x+i*5,y,5,11,0,0,6.2832);c.stroke()}c.globalAlpha=1}
function bank(x,y,a){for(let i=0;i<3;i++){line([[x+i*8,y-10],[x+i*8,y+10]],INK,a,1.6);line([[x+i*8+4,y-10],[x+i*8+4,y+10]],INK,a,1)}}
function row(x0,x1,y,blocks,dev,a,nw,hi){line([[x0,y],[x1-28,y]],AX,a,1);
 const n=blocks.length,bw=nw?62:96,sp=(x1-40-x0)/(n+1);
 blocks.forEach((bl,i)=>{const cx=x0+sp*(i+1),iso=bl[1];box(cx-bw/2,y-13,bw,26,iso&&hi>0?G:GR,a);txt(bl[0],cx,y+5,iso&&hi>0?G:INK,'center',13,a)});
 dev==='coil'?coil(x1-26,y,a):bank(x1-24,y,a)}
function panel(x,y,w,title,rows,a,nw,hi){if(a<=0)return;
 txt(title,x,y,INK,'left',13,a);
 const by0=y+14,by1=y+14+rows.length*60;line([[x+4,by0],[x+4,by1]],GR,a,2);
 rows.forEach((r,i)=>{const yy=by0+28+i*60;txt(r[0],x+w,yy-20,GR,'right',13,a);row(x+4,x+w,yy,r[1],r[2],a,nw,hi)})}
function draw(T){if(b>=3){whDeep(T);return}const R0=ST.box(),x=R0.x,nw=narrow(),y0=R0.y,w=R0.w,zs=nw?1:Math.min(1.45,R0.h/330);
 const dg=1-k(1,0,.8),p1=k(0,0,1),p2=k(0,1,2),hi=k(0,2.2,3.2);
 // beat 0: topology
 if(dg>0){c.save();c.translate(x,y0);c.scale(zs,zs);c.translate(-x,-y0);const w=R0.w/zs;panel(x,y0,w,'AC bus, today’s design',[['SMES',[['AC/DC',0],['chopper',0]],'coil'],['supercap',[['AC/DC',0],['DC/DC',0]],'bank']],p1*dg,nw,0);
  panel(x,y0+(nw?160:172),w,'MVDC bus',[['SMES',[['chopper',0]],'coil'],['supercap',[[nw?'isolated':'isolated DC-DC',1]],'bank']],p2*dg,nw,hi);c.restore()}
 // beat 1: gap vs isolated-stage price
 const c1=k(1,.4,1.4)*(1-k(2,0,.8));
 if(c1>0){const cx0=x+(nw?40:56),cw=w-(nw?56:80),cy0=y0+24,ch=R0.h*(nw?.8:.78),pts=[[.25,1.23],[.5,.36],[1,-1.37],[2,-4.82]],
  PX=m=>cx0+(Math.log2(m)+2)/3*cw,PY=g=>cy0+(2.0-g)/7.4*ch;
  txt('cost gap on an MVDC bus, 20 MW',cx0,cy0-14,INK,'left',13,c1);
  line([[cx0,cy0],[cx0,PY(-6.2)],[cx0+cw,PY(-6.2)]],AX,c1,1);
  line([[cx0,PY(0)],[cx0+cw,PY(0)]],GR,c1*.6,1);
  [0,-2,-4,-6].forEach(g=>txt((g<0?'−':'')+Math.abs(g),cx0-8,PY(g)+4,AX,'right',13,c1));
  c.save();c.translate(cx0-34,PY(-2.5));c.rotate(-Math.PI/2);txt('gap, $M',0,0,GR,'center',13,c1);c.restore();
  pts.forEach(p=>txt(p[0]+'×',PX(p[0]),PY(-6.2)+20,AX,'center',13,c1));
  txt('isolated-stage price, × an AC converter',cx0+cw,PY(-6.2)+40,GR,'right',13,c1);
  const pr1=k(1,.8,3);let prev=null;
  pts.forEach((p,i)=>{const f=cl(pr1*3-i+.3);if(f<=0)return;const X=PX(p[0]),Y=PY(p[1]);
   if(prev)line([prev,[mix(prev[0],X,f),mix(prev[1],Y,f)]],INK,c1,1.5);
   if(f>=1)dot(X,Y,3.5,p[1]<0?G:GR,c1);prev=[X,Y]});
  const bx=PX(.6),ba=k(1,2.6,3.4)*c1;line([[bx,PY(0)-4],[bx,PY(0)+4]],INK,ba,1);
  if(b===1){const ka=k(1,3.6,4.4)*c1,m=WHM.m,g=whG20(m);
   GAP.knob('whM',{x:cx0,y:PY(-6.2)+(nw?66:76),w:Math.min(cw*.6,280),label:'isolated-stage price',min:.25,max:2,log:true,get:()=>WHM.m,set:v=>WHM.m=v,fmt:v=>v.toFixed(2)+'×',a:ka,col:G});
   if(ka>0){const mx=PX(m),my=PY(g);line([[mx,PY(0)],[mx,my]],g<0?G:GR,ka*.5,1);dot(mx,my,5,g<0?G:INK,ka);txt((g<0?'−':'+')+'$'+Math.abs(g).toFixed(2)+'M',mx+10,my-12,g<0?G:INK,'left',14,ka,"'JetBrains Mono',monospace");
    if(ka>.5){const el=document.querySelector('#fig b'),fs=(g<0?'−':'+')+'$'+Math.abs(g).toFixed(1)+'M';if(el&&el.textContent!==fs){el.textContent=fs;if(el.nextSibling)el.nextSibling.textContent='gap at '+m.toFixed(2)+'×, '+(g<0?'SMES cheaper':'supercap cheaper')}}}}}
 // beat 2: scale to 100 MW
 const c2=k(2,.4,1.4);
 if(c2>0){const lw=nw?120:180,z=x+lw+(w-lw)*.82,s=(w-lw)*.78/11.5,rs=nw?62:R0.h/4,bh=nw?18:30,rows=[['20 MW, AC bus',2.55],['20 MW, MVDC at 1×',-1.37],['100 MW, 0.1 Hz NbTi*',-11.1]];
  txt('cost gap, SMES − supercap',x,y0,INK,'left',13,c2);
  line([[z,y0+16],[z,y0+16+rows.length*rs]],GR,c2*.6,1);txt('0',z,y0+rows.length*rs+34,AX,'center',13,c2);
  txt('SMES cheaper ←',z-12,y0+rows.length*rs+34,GR,'right',13,c2);
  rows.forEach((r,i)=>{const p=k(2,.6+i*.5,1.8+i*.5),v=r[1]*p,yy=y0+30+i*rs,top=i===2;
   txt(r[0],x,yy+bh*.5+5,top?INK:GR,'left',13,c2);
   ST.bar(z,yy,v*s,bh,v<0?(top?G:'#3f6b55'):AX,c2);
   txt((v>0?'+$':'−$')+Math.abs(v).toFixed(i===1?2:1)+'M',v<0?z+v*s:z+v*s,yy-8,top?G:INK,v<0?'left':'right',top?(nw?15:17):13,p)})}}
// ---- beat 3: gap over isolated-stage price m and site size, with its zero contour ----
// gap20(m): the four MVDC optimiser runs at 20 MW, interpolated in log m, plus the live ledger's change (LIVE.rel().dgap).
// Scaling to P MW (our assumption, stated on screen): the SMES fixed lump F (the ledger's controls + cryo difference,
// from LIVE.eval) stays fixed, everything else scales with P: gap(m,P) = F + (P/20)·(gap20(m) − F).
const WHP=[[.25,1.23],[.5,.36],[1,-1.37],[2,-4.82]];
const whG20=m=>{const q=Math.log2(cl(m,.25,2));for(let i=1;i<WHP.length;i++){const a0=Math.log2(WHP[i-1][0]),a1=Math.log2(WHP[i][0]);if(q<=a1+1e-9)return mix(WHP[i-1][1],WHP[i][1],(q-a0)/(a1-a0))}return WHP[3][1]};
const WHM={m:.5};const WHS={pin:STATE.ls.get('swing.site',null)};
function whHeat(T){const R0=ST.box(),n=narrow(),a=k(3,0,.8),px=R0.x+(n?36:56),pw=R0.w-(n?96:150),ph=R0.h*(n?.72:.72),py=R0.y+14,NX=n?30:48,NY=n?22:32;
 const e=window.LIVE?LIVE.eval({}):null,F=e?e.raw.items.smes.controls-e.raw.items.sc.controls:0,dg=window.LIVE?LIVE.rel().dgap:0;
 const gap=(m,P)=>F+(P/20)*(whG20(m)+dg-F),MX=u=>.25*Math.pow(8,u),PX=v=>20+80*v;
 txt('cost gap on an MVDC bus, $M',px,py-14,INK,'left',13,a);
 // diverging scale centred on gap = 0: green where SMES is cheaper, orange where the supercap is; each side spans its own data extreme
 const cw=pw/NX,ch=ph/NY,vals=[];let vlo=-.1,vhi=.1;for(let j=0;j<=NY;j++){vals.push([]);for(let i=0;i<=NX;i++){const g0=gap(MX(i/NX),PX(1-j/NY));vals[j].push(g0);vlo=Math.min(vlo,g0);vhi=Math.max(vhi,g0)}}
 const tone=v=>Math.sqrt(cl(v<0?v/vlo:v/vhi));
 for(let j=0;j<NY;j++)for(let i=0;i<NX;i++){const v=(vals[j][i]+vals[j+1][i+1])/2;c.globalAlpha=a*(.06+.74*tone(v));c.fillStyle=v<0?G:O;const xa=Math.round(px+i*cw),ya=Math.round(py+j*ch);c.fillRect(xa,ya,Math.round(px+(i+1)*cw)-xa,Math.round(py+(j+1)*ch)-ya)}c.globalAlpha=1;
 // zero contour by marching squares (linear interpolation along cell edges)
 const segs=[];
 for(let j=0;j<NY;j++)for(let i=0;i<NX;i++){const q=[vals[j][i],vals[j][i+1],vals[j+1][i+1],vals[j+1][i]],P=[[i,j],[i+1,j],[i+1,j+1],[i,j+1]],pts=[];
  for(let e2=0;e2<4;e2++){const v0=q[e2],v1=q[(e2+1)%4];if((v0<0)!==(v1<0)){const f=v0/(v0-v1),A=P[e2],B2=P[(e2+1)%4];pts.push([px+(A[0]+(B2[0]-A[0])*f)*cw,py+(A[1]+(B2[1]-A[1])*f)*ch])}}
  if(pts.length>=2)segs.push([pts[0],pts[1]]);if(pts.length===4)segs.push([pts[2],pts[3]])}
 c.lineCap='round';[[5,.25,'#000'],[2,1,INK]].forEach(([lw,al,col])=>{c.strokeStyle=col;c.lineWidth=lw;c.globalAlpha=a*al;c.beginPath();segs.forEach(s2=>{c.moveTo(...s2[0]);c.lineTo(...s2[1])});c.stroke()});c.globalAlpha=1;
 if(segs.length){const s2=segs.reduce((m2,q2)=>q2[0][1]<m2[0][1]?q2:m2,segs[0]),lx=s2[0][0],ly=s2[0][1];c.font="13px 'JetBrains Mono',monospace";const tw=c.measureText('break-even').width,lr=lx+tw+14>px+pw;
  c.globalAlpha=a*.8;c.fillStyle='#000';c.fillRect(lr?lx-tw-12:lx+4,ly+4,tw+8,18);c.globalAlpha=1;txt('break-even',lr?lx-8:lx+8,ly+17,INK,lr?'right':'left',13,a,"'JetBrains Mono',monospace")}
 // legend: signed $M ticks across the diverging ramp
 {const lx=px+pw+(n?8:18),lw2=10,lh=ph,ly=py,LY=v=>v>=0?ly+lh/2*(1-v/vhi):ly+lh/2*(1+v/vlo),NS=60;
  for(let i=0;i<NS;i++){const f2=(i+.5)/NS,v=f2<.5?vhi*(1-2*f2):vlo*(2*f2-1);c.globalAlpha=a*(.06+.74*tone(v));c.fillStyle=v<0?G:O;c.fillRect(lx,ly+lh*i/NS,lw2,lh/NS+.5)}c.globalAlpha=1;
  line([[lx-2,LY(0)],[lx+lw2+2,LY(0)]],INK,a,1.6);
  const tk=[vhi,0,vlo];tk.forEach(v=>{line([[lx+lw2,LY(v)],[lx+lw2+4,LY(v)]],AX,a,1);txt(v===0?'$0':(v>0?'+$':'−$')+Math.abs(v).toFixed(1)+'M',lx+lw2+7,LY(v)+4,v===0?INK:AX,'left',12,a,"'JetBrains Mono',monospace")});
  txt('supercap cheaper',lx,ly-10,O,'left',12,a);txt('SMES cheaper',lx,ly+lh+18,G,'left',12,a)}
 line([[px,py],[px,py+ph],[px+pw,py+ph]],AX,a,1);
 [.25,.5,1,2].forEach(m=>txt(m+'×',px+pw*Math.log(m/.25)/Math.log(8),py+ph+18,AX,'center',13,a));txt('isolated-stage price, × an AC converter',px+pw,py+ph+36,GR,'right',13,a);
 [20,60,100].forEach(P=>txt(P+'',px-8,py+ph*(1-(P-20)/80)+4,AX,'right',13,a));c.save();c.translate(px-(n?28:40),py+ph/2);c.rotate(-Math.PI/2);txt('site MW',0,0,GR,'center',13,a);c.restore();
 // hover: crosshair and live readout; the corner follows the hover, else the pin
 const hv=!M.down&&M.x>=px&&M.x<=px+pw&&M.y>=py&&M.y<=py+ph?{u:(M.x-px)/pw,v:1-(M.y-py)/ph}:null;
 {const src=hv||WHS.pin,el=document.querySelector('#fig b');if(src&&el){const g=gap(MX(src.u),PX(src.v)),fs=(g<0?'−':'+')+'$'+Math.abs(g).toFixed(1)+'M',sub=PX(src.v).toFixed(0)+' MW at '+MX(src.u).toFixed(2)+'×'+(hv?'':', your site');if(el.textContent!==fs)el.textContent=fs;if(el.nextSibling&&el.nextSibling.textContent!==sub)el.nextSibling.textContent=sub}}
 if(hv){const xx=px+hv.u*pw,yy=py+(1-hv.v)*ph;c.setLineDash([2,4]);line([[xx,py],[xx,py+ph]],INK,a*.35,1);line([[px,yy],[px+pw,yy]],INK,a*.35,1);c.setLineDash([])}
 // the reader's site: click the map to drop a pin
 const q=M.click;if(q&&q.x>=px&&q.x<=px+pw&&q.y>=py&&q.y<=py+ph){M.click=null;WHS.pin={u:(q.x-px)/pw,v:1-(q.y-py)/ph};STATE.ls.set('swing.site',WHS.pin);AUD.click(.2,1300)}
 if(WHS.pin){const{u,v}=WHS.pin,xx=px+u*pw,yy=py+(1-v)*ph;line([[xx,yy],[xx,yy-18]],INK,a,1.4);dot(xx,yy,3.5,INK,a)}
}
function draw2(T){const nb=b;if(nb===3){whHeat(T);return}if(nb===4){b=3;try{draw(T)}finally{b=nb}return}draw(T)}
scene(4,{t:'Where the magnet wins',d:ST.wrap(draw2),beats:[
 {h:'match the bus',p:'**Plot twist #2: change the electrical highway, and the scoreboard flips.** Hyperscalers are rolling out **800 V DC** inside the server hall — bad news for SMES, which loses by **$3.1M** there ($6.9M with a step-up stage).\n\nThe newer upstream architecture is **10 kV MVDC** (for example, inside a solid-state transformer that saves 10–20 MW of conversion losses per GW campus). On MVDC, SMES drops its AC/DC inverter while low-voltage supercaps need a bulky isolated step-down converter — **flipping SMES ahead** (unless supercaps get series-stacked to 10 kV).',e:'supercap on MVDC: bus → isolated DC-DC → cells',f:['MVDC','conditional SMES bus'],n:'Rebased ws_dc central medians (with voltage adders and 1.7 kV devices on 800 V direct): ac +$2.55M (headline with 3×25 W N+1 cryo), dc800_direct +$3.05M total, dc800_iso +$6.87M total, mvdc (1×) −$1.37M (100% of 60 wear samples). Caveats: MVDC advantage assumes supercaps use an isolated DC-DC stage rather than a modular series-stacked MVDC bank; topology drawing is schematic.'},
 {h:'price the extra stage',p:'What does that isolated stage cost? On the rebased model, SMES breaks even near 0.6× of an AC converter and wins (−$1.37M, 100% of wear samples) at 1× — assuming 1× bottom-up materials cost and non-stacked supercaps. Drag the stage price and read the gap.',i:true,e:'gap(m): +1.23, +0.36, −1.37, −4.82 $M',f:['−$1.37M','MVDC at 1× stage cost'],n:'m is the isolated-stage price as a multiple of an AC converter; MVDC bus, 20 MW, rebased ws_dc with voltage adders. Medians: +1.23 (0.25×), +0.36 (0.5×), −1.37 (1×, 100% win), −4.82 (2×, 100% win). Caveats: single optimiser run at 1× bottom-up materials; does not model series-stacked MVDC supercap cells.'},
 {h:'scale makes it decisive',p:'**Why switch superconductors at 100 MW?** Startups love **REBCO** tape at 20 MW because it runs dry at 20 K (no liquid helium). But at **100 MW** — the modular building block of a GW campus — you need so much wire that 60-year-old commodity **NbTi** (MRI wire, 5–10× cheaper per amp-meter) wins on cost.\n\nIn a separate 100 MW grid-connected study under a hypothetical 0.1 Hz rule, 4 K NbTi leads by **−$11.1M** on materials cost, narrowing to **~$1.2–3.6M** (~2–4% of $86M TCO) at modeled tenth-unit build multiples of 2.1–2.9×.',e:'100 MW · 0.1 Hz · NbTi: −$11.1M (1× mat.) · −$1.2–3.6M (10th unit)',f:['−$11.1M*','100 MW NbTi (1× mat.)'],n:'Separate study (ws_time.json / nbti-100mw.md): 100 MW, hypothetical 0.1 Hz grid rule, grid-connected AC (NOT MVDC). −$11.1M is at 1× bottom-up materials; nbti-100mw.md estimates ~$1.2–3.6M net savings (2–4% of ~$86M TCO) at modeled 10th-unit multiples of 2.1–2.9× materials (extrapolated with an assumed scaling exponent). Caveats: single optimiser run; rerun multi-start before quoting.'},
 {i:true,h:'where is your site?',p:'Here is the gap for every isolated-stage price and site size, with the break-even line drawn in white. Click to drop a pin where your site sits.',e:'gap(m, P) = F + (P/20)·(gap₂₀(m) − F)',f:['your site','drop a pin'],n:'Computed live each frame on a grid: gap₂₀(m) interpolates the four MVDC optimiser runs at 20 MW in log m, plus the live ledger’s change from central (LIVE.rel().dgap, so moved inputs shift the map). The scaling to other sizes is our assumption, stated on canvas: the SMES fixed lump F (the ledger’s SMES minus supercap controls-and-cryo item, from LIVE.eval) stays fixed and everything else scales with MW. It ignores the switch to NbTi and the re-optimisation behind the separate −$11.1M 100 MW run. The zero line is marching squares on the grid. The fixed lump F is about $0.21M at central inputs (controls and cryo, live ledger). Your pin is stored only in this browser (localStorage swing.site).'},
 {h:'why bigger favours the magnet',p:'To the extent fixed overhead (controls, cryostat integration, and base cryoplant) grows slower than power from 20 to 100 MW, its per-MW burden falls steeply while modular supercap banks stay nearly flat.',e:'cost / MW ≈ F / P + c',f:['F / P','fixed overhead dilutes'],n:'Illustrative 1/P scaling mechanism showing why fixed balance-of-plant overhead favours larger sites (real 4 K cryoplants also scale with heat load, so exact savings require bottom-up 100 MW vendor quotes). Next we ask whether that lead survives as supercaps get cheaper every year. Schematic curve; no model numbers are plotted.'}]});
})();
