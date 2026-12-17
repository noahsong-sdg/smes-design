// Scene 7.4: ride-through reserve and site size. Numbers from RESULTS.md "Ride-through and site size".
(()=>{
// Iteration 5 stage: one big free-area box, act texture (far layer), vignette, ledger bars, rim-lit lines, floor shadow.
const ST=(()=>{const ACT=2;
 const box=()=>{if(narrow())return{x:20,y:H*.2,w:W-40,h:H*.31};const x=L().x,y=Math.max(190,H*.24);return{x,y,w:Math.max(320,Math.min(W-560-x,720)),h:Math.max(260,Math.min(H*.86-y-34,520))}};
 function bg(T){const R=box(),n=narrow(),px=Math.sin(T*.07)*5,x0=R.x-24,x1=R.x+R.w+24,y0=R.y-36,y1=R.y+R.h+40;
  // dark-field lift behind the graphic
  const cx=R.x+R.w*.5,cy=R.y+R.h*.5,g=c.createRadialGradient(cx,cy,0,cx,cy,Math.max(R.w,R.h)*.75);g.addColorStop(0,ACT===2?'rgba(214,206,186,.035)':'rgba(120,170,150,.035)');g.addColorStop(1,'rgba(0,0,0,0)');c.fillStyle=g;c.fillRect(0,0,W,H);
  c.save();c.beginPath();c.rect(x0,y0,x1-x0,y1-y0);c.clip();
  if(ACT===2){// ledger paper: thin ruled lines and a double margin rule, drifting a little (far layer)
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


function rtDeep(T){const n=narrow(),R=box(),M="'JetBrains Mono',monospace",a=k(3,0,.8);
 // one storage column: the 55 MJ swing block below, the 43 MJ reserve stacked on top; the derivation sits on the blocks
 const tw=n?R.w*.34:Math.min(R.w*.3,190),tx=R.x+(n?R.w*.08:R.w*.22),base=R.y+R.h*.95,sc=R.h*.86/100,f1=ease(cl((tb-.4)/1.4)),f2=ease(cl((tb-1.6)/1.6)),br=1+.012*Math.sin(T*1.4);
 ST.floor(tx+tw/2,base+6,tw*.9,12,a);
 const h1=55*sc*f1,h2=43.4*sc*f2*br;
 ST.bar(tx,base-h1,tw,h1,'#8a908d',a*.9);ST.bar(tx,base-h1-h2,tw,h2,O,a);
 c.globalAlpha=a;c.strokeStyle='#5b615e';c.lineWidth=1;c.strokeRect(tx+.5,base-100*sc+.5,tw,100*sc);c.globalAlpha=1;
 if(f1>.6)txt((55*f1).toFixed(0)+' MJ',tx+tw/2,base-h1/2+6,'#0b0c0b','center',n?14:18,a,"'Michroma',sans-serif");
 if(f2>.6)txt((43.4*f2).toFixed(0)+' MJ',tx+tw/2,base-h1-h2/2+6,'#0b0c0b','center',n?14:18,a,"'Michroma',sans-serif");
 const lx=tx+tw+(n?10:34),al=k(3,.6,1.4),a2=k(3,2,2.8),a3=k(3,3,3.8);
 ST.tag('swing the coil already holds',tx+tw,base-h1/2,lx,base-h1/2+5,'#c3c9c6',a*al,'left',13);
 ST.tag(n?'21.7 MW × 2 s':'P × T = 21.7 MW × 2 s',tx+tw,base-h1-h2*.7,lx,base-h1-h2*.7+5,O,a*a2,'left',n?13:15,M);
 ST.tag('≈ 43 MJ extra, paid per joule',tx+tw,base-h1-h2*.25,lx,base-h1-h2*.25+30,INK,a*a3,'left',13);
 // the site load arrow feeding the reserve
 const ax=tx+tw/2,ay=base-100*sc-30,pu=(T*.6)%1;arrow(ax,ay-30,ax,ay+8,O,a*a2,1.4);dot(ax,mix(ay-30,ay+8,pu),2,O,a*a2*.8);txt('whole site, 21.7 MW',ax,ay-38,'#c3c9c6','center',13,a*a2)}
const AX='#5b615e',GR='#8a908d',AC=O;
const box=()=>ST.box();
const RTK={t:2},rtAt=t=>{let i=0;while(i<RT.length-2&&RT[i+1][0]<t)i++;const p=RT[i],q=RT[i+1],u=(t-p[0])/(q[0]-p[0]);return[p[1]+(q[1]-p[1])*u,p[2]+(q[2]-p[2])*u]};
const RT=[[0,18.84,17.03],[.2,21.01,18.71],[.5,21.26,18.79],[1,21.93,18.93],[2,23.03,19.17]];
function rtAxes(R,title,xl,a){txt(title,R.x,R.y-8,INK,'left',14,a);const px=R.x+44,py=R.y+10,pw=R.w-54,ph=R.h-44;line([[px,py],[px,py+ph],[px+pw,py+ph]],AX,a,1);txt(xl,px+pw,py+ph+32,AX,'right',13,a);return{px,py,pw,ph}}
function draw(T){if(b>=3){rtDeep(T);return}const n=narrow(),R=box();
 if(b===0){const a=k(0,0,1.5),d=k(0,1.2,3.5),A=rtAxes(R,'energy in the store','time, s',a),X=t=>A.px+A.pw*t/10,Y=e=>A.py+A.ph*(1-e),sw=t=>.62+.12*Math.sin(t*2.1+T*.3)+.05*Math.sin(t*5.3),bot=.45;
  const pts=[];for(let i=0;i<=120;i++){const t=i/12;pts.push([X(t),Y(t<6||d===0?sw(t):Math.max(bot-(bot-.12)*cl((t-6)/2)*d,sw(t)*(1-d)))])}line(pts,INK,a,1.3);
  c.globalAlpha=.18*a;c.fillStyle=AC;c.fillRect(A.px,Y(bot),A.pw,Y(.12)-Y(bot));c.globalAlpha=1;line([[A.px,Y(bot)],[A.px+A.pw,Y(bot)]],AC,a,1);
  txt('reserve below the swing',A.px+8,Y(.12)-8,AC,'left',13,a);
  if(d>.3){const x=X(6);line([[x,A.py],[x,A.py+A.ph]],GR,d,1);txt('grid sag',x+6,A.py+12,MU,'left',13,d)}}
 if(b===1){const a=k(1,0,1.5),d=k(1,.8,3),A=rtAxes(R,'20-year cost, $M','ride-through time T, s',a),X=t=>A.px+A.pw*t/2,Y=v=>A.py+A.ph*(1-(v-16)/8);
  [0,1,2].forEach(t=>txt(String(t),X(t),A.py+A.ph+16,AX,'center',13,a));[16,20,24].forEach(v=>txt(String(v),A.px-6,Y(v)+4,AX,'right',13,a));
  const m=RT.filter(r=>r[0]<=2*d+.001);
  if(m.length>1){line(m.map(r=>[X(r[0]),Y(r[1])]),AC,a,1.8);line(m.map(r=>[X(r[0]),Y(r[2])]),INK,a,1.4)}
  m.forEach(r=>{dot(X(r[0]),Y(r[1]),2.5,AC,a);dot(X(r[0]),Y(r[2]),2.5,INK,a)});
  if(d>=1){const l=RT[4];txt('SMES',X(2)-6,Y(l[1])-10,AC,'right',13,a);txt('supercaps',X(2)-6,Y(l[2])+18,MU,'right',13,a)}
  const q=rtAt(RTK.t);line([[X(RTK.t),A.py],[X(RTK.t),A.py+A.ph]],GR,a*.6,1);dot(X(RTK.t),Y(q[0]),4,AC,a);dot(X(RTK.t),Y(q[1]),4,INK,a);
  GAP.knob('rtT',{x:A.px+20,y:A.py+30,w:Math.min(260,A.pw*.6),label:'ride-through time',min:0,max:2,get:()=>RTK.t,set:v=>RTK.t=Math.round(v*20)/20,fmt:v=>v.toFixed(2)+' s',a,col:INK});
  txt('reserve '+(21.7*RTK.t).toFixed(0)+' MJ,  gap +$'+(q[0]-q[1]).toFixed(2)+'M',A.px+20,A.py+64,INK,'left',13,a,"'JetBrains Mono',monospace")}
 if(b===2){const a=k(2,0,2.5),cs=[['20 MW',18.84,17.03],['100 MW, ramp grows',82.79,83.22],['100 MW, fixed 10 MW/s',137.54,122.48]],gw=(R.w-20)/3,bw=Math.min(56,gw*.22),Y=v=>R.y+10+(R.h-50)*(1-v/140);
  txt('20-year cost, $M',R.x,R.y-8,INK,'left',14,a);line([[R.x,Y(0)],[R.x+R.w,Y(0)]],AX,a,1);
  cs.forEach(([l,s,sc],i)=>{const t=cl(a*1.6-i*.2),x=R.x+10+gw*(i+.5);ST.bar(x-bw-2,Y(s*t),bw,Y(0)-Y(s*t),AC,t);ST.bar(x+2,Y(sc*t),bw,Y(0)-Y(sc*t),GR,t);
   txt(s.toFixed(1),x-bw/2-2,Y(s*t)-6,AC,'center',13,t);txt(sc.toFixed(1),x+bw/2+2,Y(sc*t)-6,INK,'center',13,t);
   const ws=l.split(', ');ws.forEach((w,j)=>txt(w,x,Y(0)+18+j*16,MU,'center',13,t))});
  const t=cl(a),lx=R.x+4,la='left',ly=n?R.y+R.h*.25:R.y+14;txt('SMES',lx,ly,AC,la,13,t);txt('supercaps',lx,ly+18,MU,la,13,t)}}
scene(10.85,{t:'Ride-through and site size',d:ST.wrap(draw),beats:[
 {h:'what if the grid sags?',p:'Both stores can carry the site through, so that benefit cancels. The cost does not, because each must keep a reserve for 21.7 MW. Two seconds of the whole site is about 43 MJ, most of a second coil.',e:'E_reserve = 21.7 MW × T  (2 s ≈ 43 MJ)',f:['21.7 MW','whole-site load'],n:'The reserve sits below the swing and must carry the whole 21.7 MW site for T seconds. This scene runs on older prices from the third audit, from before we rebuilt converter prices and markups from the bottom up, so its totals sit about $6M above the $12.6M and $11.0M headline on both sides. Prompted by Chen et al., who value SMES mostly by avoided sag losses. Caveats: the energy trace is a cartoon.'},
 {i:true,h:'the reserve is cheap only for capacitors',p:'SMES pays for every joule it stores. The supercap bank is already oversized, so its reserve is almost free. On older prices from the third audit, where the gap starts at +$1.8M, a 2 s reserve grows it to +$3.86M.',e:'',f:['+$3.86M','SMES gap at 2 s'],n:'The bank is oversized for heat and wear. The gap runs from $1.8M with no reserve to $3.86M at 2 seconds. Model results from ridethrough.py. Points at 0, 0.2, 0.5, 1 and 2 s.'},
 {h:'does a bigger site help?',p:'If a 100 MW site could ramp five times faster, SMES would win by $0.4M. Grid rules cap ramps in absolute MW, so SMES loses even with a free magnet.',e:'',f:['−$0.4M','SMES, if ramp limit grows'],n:'SMES would win because magnet cost grows more slowly than energy. Under an absolute cap a bigger site needs far more storage. Design energy 30, 148 and 949 MJ. Caveats: the headline re-optimisation varies about ±$0.25M between seeds, and the headline is representative; these 100 MW rows are single coarser runs, so read differences under about $1M as ties; the 0.2 Hz controller still leaves 42 MW peak-to-peak on the grid, so a compliant 100 MW design needs more storage still.'},]});
})();
