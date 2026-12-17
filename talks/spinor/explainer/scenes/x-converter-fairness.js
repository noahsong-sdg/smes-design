// Scene 5.5: converter fairness. Do both buffers get the same converter treatment?
(()=>{
const AX='#5b615e',GR='#8a908d',fs=13;
function cfS(){const n=narrow();if(n)return{n,x:20,y:H*.2,w:W-40,h:H*.4};const x=Math.max(40,W*.06);return{n,x,y:H*.18,w:Math.min(W-500-x-30,W*.6),h:H*.7}}
function cfVig(s,a){glow(s.x+s.w*.5,s.y+s.h*.4,Math.max(s.w,s.h)*.75,'rgba(150,175,165,.07)',a)}
const cfT=(t0,t1)=>ease(cl((tb-t0)/(t1-t0)));
function cfLab(str,x,y,tx,ty,col,a){line([[x,y],[tx,ty]],AX,a,1);txt(str,tx+(tx>=x?4:-4),ty+4,col,tx>=x?'left':'right',fs,a)}
// a converter cabinet: dark body, a side face for depth, rim-lit top edge, vents, and a soft floor glow
function cfCab(x,y,w,h,col,a,hi){if(a<=0)return;const d=Math.min(12,w*.12);
 glow(x+w/2,y+h+4,w*.7,'rgba(180,200,190,.08)',a);
 c.globalAlpha=a;c.fillStyle='#0b0e0d';c.fillRect(x,y,w,h);
 c.fillStyle='#151918';c.beginPath();c.moveTo(x+w,y);c.lineTo(x+w+d,y-d*.6);c.lineTo(x+w+d,y+h-d*.6);c.lineTo(x+w,y+h);c.closePath();c.fill();
 c.fillStyle='#1b201e';c.beginPath();c.moveTo(x,y);c.lineTo(x+d,y-d*.6);c.lineTo(x+w+d,y-d*.6);c.lineTo(x+w,y);c.closePath();c.fill();c.globalAlpha=1;
 line([[x,y+h],[x,y],[x+w,y],[x+w,y+h],[x,y+h]],col,a*(hi?1:.7),hi?1.6:1.1);
 line([[x,y],[x+d,y-d*.6],[x+w+d,y-d*.6],[x+w,y]],col,a*(hi?.9:.45),1);line([[x+w+d,y-d*.6],[x+w+d,y+h-d*.6],[x+w,y+h]],col,a*.35,1);
 for(let i=1;i<4;i++)line([[x+w*.2,y+h*(.55+i*.1)],[x+w*.8,y+h*(.55+i*.1)]],col,a*.25,1);
 if(hi)glow(x+w/2,y+h*.3,w*.6,'rgba(61,255,154,.12)',a)}
// power packets along a wire path
function cfFlow(pts,T,a,spd,col){let L_=0;const d=[0];for(let i=1;i<pts.length;i++){L_+=Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]);d.push(L_)}
 for(let q=0;q<5;q++){let s_=((T*spd+q/5)%1)*L_,i=1;while(i<d.length-1&&d[i]<s_)i++;const f=(s_-d[i-1])/((d[i]-d[i-1])||1);dot(mix(pts[i-1][0],pts[i][0],f),mix(pts[i-1][1],pts[i][1],f),1.8,col,a*.8)}}
function cfTower(x,y,h,a){line([[x-h*.22,y],[x,y-h],[x+h*.22,y]],GR,a,1.2);line([[x-h*.3,y-h*.72],[x+h*.3,y-h*.72]],GR,a,1.2);line([[x-h*.2,y-h*.45],[x+h*.2,y-h*.45]],GR,a,1);line([[x-h*.12,y-h*.45],[x+h*.15,y]],GR,a*.5,1);line([[x+h*.12,y-h*.45],[x-h*.15,y]],GR,a*.5,1)}
function draw(T){const s=cfS(),n=s.n,a0=k(0,0,1.2);cfVig(s,a0);
 const deep=b===4,dh=deep?s.h*(n?.8:.72):s.h*(n?.48:.5),y0=s.y+(n?10:20),gy=y0+dh*(deep?.42:.5);
 const u=n?s.w/7.2:s.w/7.4,bh=n?34:56,ch=bh*(deep?1.5:1);
 // grid, shared inverter, then two branches
 const gx=s.x+u*.4,ix=s.x+u*1.1,iw=u*1.05,bx=ix+iw+u*.7,swC=u*1.25,swS=swC*Math.sqrt(28/20),sx=bx+swS+u*.45;
 const yS=gy-dh*(deep?.25:.27),yC=gy+dh*(deep?.25:.27),hS=ch*Math.sqrt(28/20),hC=ch;
 const hiInv=b===0,hiCh=b===1&&tb<2.4||b>=3,hiDC=b===1&&tb>=2.4||b>=3;
 cfTower(gx,gy+bh*.5,bh*1.2,a0);
 const w1=[[gx+bh*.3,gy],[ix,gy]];line(w1,GR,a0,1);cfFlow(w1,T,a0,.35,G);
 cfCab(ix,gy-bh/2,iw,bh,hiInv?G:INK,a0,hiInv);
 [[yS,hS,swS,hiCh,0],[yC,hC,swC,hiDC,1]].forEach(([yy,h,sw,hi,i])=>{
  const wp=[[ix+iw,gy],[bx-u*.3,gy],[bx-u*.3,yy],[bx,yy]];line(wp,GR,a0,1);cfFlow(wp,T+i*.5,a0,.3,G);
  cfCab(bx,yy-h/2,sw,h,hi?G:INK,a0,hi);
  line([[bx+sw,yy],[sx,yy]],GR,a0,1);
  if(i===0){const R_=n?10:16;for(let j=0;j<7;j++){c.globalAlpha=a0*(j%2?.6:1);c.strokeStyle=INK;c.lineWidth=1.2;c.beginPath();c.ellipse(sx+8+j*(n?6:9),yy,R_*.3,R_,0,0,6.283);c.stroke()}c.globalAlpha=1;glow(sx+8+3*(n?6:9),yy,R_*2,'rgba(200,220,210,.08)',a0)}
  else{for(let j=0;j<5;j++){const xx=sx+6+j*(n?8:12);line([[xx,yy-(n?11:16)],[xx,yy+(n?11:16)]],INK,a0*(j%2?.6:1),1.8)}}
 });
 const ex0=sx+(n?50:76);
 if(deep){// the arithmetic lives on the cabinets: rating on the front, price per kVA under it, the product counting up
  const f1=ease(cl((tb-.6)/1.6)),f2=ease(cl((tb-1.4)/1.6)),am=k(4,.2,1.2),zs=n?13:15;
  [[yS,hS,swS,28.6,52,1.48,f1,k(4,.2,1.2)],[yC,hC,swC,20,60,1.20,f2,k(4,1,2)]].forEach(([yy,h,sw,mva,ppk,tot,f,aa],i)=>{
   txt(mva+' MVA',bx+sw/2,yy-h*.12,INK,'center',zs,aa,"'Michroma',sans-serif");
   txt('× $'+ppk+'/kVA',bx+sw/2,yy+h*.16,GR,'center',fs,aa);
   if(n)txt('= $'+(tot*f).toFixed(2)+'M',bx,yy+h/2+20,i?INK:G,'left',14,aa*cl(f*3),"'Michroma',sans-serif");
   else{txt('$'+(tot*f).toFixed(2)+'M',ex0,yy+6,i?INK:G,'left',18,aa*cl(f*3),"'Michroma',sans-serif");txt(i?'supercap DC-DC':'SMES chopper',ex0,yy-28,MU,'left',fs,aa)}});
  const ra=k(4,2.6,3.4),rx=ex0+(n?100:170);if(!n&&rx+150<s.x+s.w+60){line([[rx-8,yS],[rx,yS],[rx,yC],[rx-8,yC]],G,ra,1.2);eqn('ratio ≈ 1.2',rx+10,gy+6,G,n?15:20,ra)}
  else eqn('ratio ≈ 1.2',bx,yC+hC/2+(n?50:56),G,n?15:20,ra);
  return}
 if(b===0)cfLab('one shared inverter',ix+iw/2,gy-bh/2,ix+iw/2+(n?6:14),y0-(n?4:6),G,k(0,.8,1.8));
 else{cfLab(n?'chopper':'SMES chopper, 29 MVA',ex0-8,yS,ex0+10,yS,hiCh?G:MU,a0);cfLab(n?'DC-DC':'supercap DC-DC, 20 MVA',ex0-8,yC,ex0+10,yC,hiDC?G:MU,a0)}
 // the gap on a number line under the hardware
 const py=s.y+s.h-(n?62:60),px=s.x+(n?8:24),pw=s.w-(n?16:40),lo=-3,hi=3,X=v=>px+pw*(v-lo)/(hi-lo),ap=k(0,.6,1.6);
 txt(n?'20-year gap, SMES minus supercap ($M)':'20-year cost gap, SMES minus supercap ($M)',px,py-(n?40:56),INK,'left',fs,ap);
 line([[px,py],[px+pw,py]],AX,ap,1);
 for(let v=lo;v<=hi;v++){line([[X(v),py],[X(v),py+5]],AX,ap,1);txt((v>0?'+':'')+v,X(v),py+22,AX,'center',fs,ap)}
 line([[X(0),py-16],[X(0),py+28]],GR,ap,1);
 txt('SMES cheaper',X(0)-8,py+(n?42:48),AX,'right',fs,ap);txt('supercap cheaper',X(0)+8,py+(n?42:48),AX,'left',fs,ap);
 const mk=(v,col,lbl,a)=>{glow(X(v),py,n?14:22,col===G?'rgba(61,255,154,.35)':'rgba(240,240,240,.2)',a*(.8+.2*Math.sin(T*1.4)));dot(X(v),py,n?5:6,col,a);if(lbl)txt(lbl,X(v),py-14,col,'center',fs,a)};
 if(b===0)mk(1.80,G,'+1.80',ap);
 if(b===1){const t1=cfT(.6,2),t2=cfT(2.6,4);dot(X(1.80),py,4,GR,1);
  const v=t2>0?mix(1.80,2.51,t2):mix(1.80,0.41,t1);if(t2>0)dot(X(0.41),py,4,GR,.6);
  mk(v,G,(v>=0?'+':'')+v.toFixed(2),1)}
 if(b===2){const t=cfT(.6,2.2),g=mix(1.80,1.19,t),p=mix(-1.60,-2.22,t);
  dot(X(1.80),py,3,GR,.6);dot(X(-1.60),py,3,GR,.6);line([[X(1.80),py],[X(g),py]],G,.5,2);line([[X(-1.60),py],[X(p),py]],INK,.5,2);
  mk(g,G,(g>=0?'+':'')+g.toFixed(2),1);mk(p,INK,p.toFixed(2),1)}
 if(b===3){mk(1.19,G,'+1.19',1);mk(-2.22,INK,'−2.22',1);
  const a=k(3,.4,1.4),bx2=bx-u*.12;line([[bx2+6,yS],[bx2,yS],[bx2,yC],[bx2+6,yC]],G,a,1.4);
  cfLab('one vendor quotes both',bx2,yC,bx2+(n?6:-14),yC+hC/2+(n?26:40),G,a)}
}
scene(2.5,{t:'Converter fairness',d:draw,beats:[
 {h:'are we pricing the converters fairly?',p:'Most of the $1.63M gap sat in the converters. Did we price them fairly? Both stores reach the grid through the same inverter. Change its price and both totals move together, so the gap stays put. In this study, run on older prices from the third audit, it sits at +$1.80M against today\'s +$1.63M headline.',e:'Δ gap = 0',f:['$0.00','gap shift'],n:'This scene runs on older prices from the third audit, from before we rebuilt converter prices and markups from the bottom up, so its totals sit about $6M above the $12.6M and $11.0M headline on both sides. Model result (costs.md): grid inverter $175 → $110/kW shifts both 20-yr totals by about $2.8M and leaves the gap at +$1.80M. Caveats: converter prices are judgement and none is a vendor quote.'},
 {h:'the converters that differ',p:'Each store has its own converter, and the chopper is bigger: 29 MVA against 20. In the converter study, done on the earlier 63 MJ design, repricing the chopper from parts cut that design\'s gap to +$0.41M, and repricing the DC-DC lifted it to +$2.51M.',e:'chopper −1.40,  DC-DC +0.71',f:['29 vs 20','MVA'],n:'Cabinet sizes scale with rating. Each change is applied alone at fixed designs ($52/kVA chopper, $60/kVA DC-DC, costs.md, on the earlier 63 MJ design with its 26 MVA chopper; not rerun on the 29 MVA coil). The dot shows one change, then the other; the two were never run together. Caveats: device prices come from distributor listings and are unverified.'},
 {h:'cheaper converters help SMES a little',p:'If converters get cheaper for both, SMES gains, because its converter is larger. On the same older prices, with central supercap prices it still loses by $1.19M; with pricey, fast-wearing supercaps it wins by $2.22M.',e:'+1.80 → +1.19   and   −1.60 → −2.22',f:['+1.19','$M gap'],n:'From RESULTS.md "Converter fairness". Green: central supercap ($12k/kWh, k 1.5). White: supercap-pessimistic ($18k/kWh, k 1), where break-even mf (× bottom-up, non-tape part) moves from 2.35 to 3.06. Audit-3 inputs, earlier 63 MJ design.'},
 {h:'one vendor, two quotes',p:'What matters is the ratio of the two converter prices, much more than their level. So we ask one vendor to quote both, and the vendor\'s margin cancels.',e:'what matters:  C_chopper / C_DC-DC',f:['1 vendor','2 quotes'],n:'costs.md suggests quoting a two-quadrant chopper (26 MVA, 7 kV, 3.6 kA for the old design; today\'s coil needs 29 MVA, 7.2 kV, 4.07 kA) and a 20 MVA, about 1 kV bidirectional DC-DC. By hand: each converter costs its rating times a price per kVA, 28.6 MVA × $52 ≈ $1.48M for the chopper and 20 MVA × $60 ≈ $1.20M for the DC-DC, a ratio near 1.2; converter hardware only, before markups and the 20-yr PV. A vendor margin multiplies both, so it cancels in the ratio. Caveats: prices are unverified distributor listings.'},]});
})();
