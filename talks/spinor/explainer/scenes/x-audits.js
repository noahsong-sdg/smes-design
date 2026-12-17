// Scene 8.8: what each audit fix changed. Toggle the four fixes in any order; the waterfall rebuilds from the per-fix
// deltas measured in studies/economics/evidence/ablate.log (RESULTS.md "What each audit fix did").
(()=>{
const GR='#8a908d',AX='#5b615e',JM="'JetBrains Mono',monospace";
// ablate.log rows, $M: [SMES mf0, SMES mf1, supercap]
const auBase=[16.43,21.68,18.98];
const auFix=[['quench detection 0.5 s',[16.40,21.88,18.98]],['10 kV voltage cap',[16.14,21.59,18.98]],['salvage value',[14.17,18.84,17.03]],['tape out of mf',[17.19,18.84,17.03]]];
// per-fix deltas along the one measured path
const auD=auFix.map((f,i)=>{const p=i?auFix[i-1][1]:auBase;return f[1].map((v,j)=>v-p[j])});
const au={on:[],mf:0};
const gapOf=v=>v[au.mf]-v[2];
function b0(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.5);
 PRED.ask('auBig',{q:'Of the four audit fixes, the biggest one moves the SMES minus supercap gap at mf 1 by how much?',unit:'$M',min:0,max:3,truth:Math.max(...auD.map(d=>Math.abs(d[1]-d[2]))),fmt:v=>'$'+v.toFixed(2)+'M',...(nw?{x,y:H*.36,w:Math.min(w,400)}:PRED.slot()),a})}
function b1(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.52),y0=H*(nw?.19:.21),ck=M.click;
 // toggles
 const tw=w/2;auFix.forEach((f,i)=>{const bx=x+(i%2)*tw,by=y0+Math.floor(i/2)*28,on=au.on.includes(i);
  if(ck&&ck.x>bx-4&&ck.x<bx+tw-6&&Math.abs(ck.y-by+4)<13){M.click=null;if(on)au.on=au.on.filter(j=>j!==i);else au.on.push(i);AUD.click(.12,on?900:1600)}
  dot(bx+5,by-4,4,on?O:AX,a);txt(f[0],bx+14,by,on?O:GR,'left',12,a)});
 const my=y0+62;[0,1].forEach(m=>{const bx=x+m*90;if(ck&&ck.x>bx-4&&ck.x<bx+80&&Math.abs(ck.y-my+4)<12){M.click=null;au.mf=m;AUD.click(.1,1200)}txt('at mf '+m,bx,my,au.mf===m?INK:AX,'left',12,a)});
 // waterfall in toggle order
 const steps=[['older prices, before the fixes',gapOf(auBase),true]];let g=gapOf(auBase);au.on.forEach(i=>{const d=auD[i][au.mf]-auD[i][2];g+=d;steps.push([auFix[i][0],d,false])});steps.push(['after',g,true]);
 const py=my+26,rh=nw?30:Math.min(40,(H*.5)/steps.length),lw=nw?120:180,sc=(w-lw-70)/6,X0=x+lw+3*sc,X=v=>X0+v*sc;
 line([[X(0),py-6],[X(0),py+steps.length*rh]],AX,a,1);txt('SMES − supercap, $M',X(0),py-12,AX,'center',12,a);
 let run=0;steps.forEach((s,i)=>{const yy=py+i*rh,p=k(1,.2+i*.15,.8+i*.15);txt(s[0],x+lw-10,yy+rh*.55,s[2]?INK:GR,'right',12,a);
  const lo=s[2]?0:run,hi=s[2]?s[1]:run+s[1];c.globalAlpha=a*.85*p;c.fillStyle=s[2]?(s[1]<0?G:INK):(s[1]>0?Rd:G);c.fillRect(Math.min(X(lo),X(hi)),yy+rh*.2,Math.max(1,Math.abs(X(hi)-X(lo))),rh*.5);c.globalAlpha=1;
  txt((s[1]>=0?'+':'−')+Math.abs(s[1]).toFixed(2),Math.max(X(lo),X(hi))+6,yy+rh*.6,s[2]?INK:GR,'left',12,a*p,JM);run=s[2]?s[1]:run+s[1]});
 const yb=py+steps.length*rh+(nw?24:28);
 if(au.on.length===4&&au.on.some((v,i)=>v!==i))txt('order differs from the measured path; each fix keeps its measured size',x,yb,AX,'left',12,a);
 const sl=PRED.slot();if(PRED.get('auBig'))PRED.reveal('auBig',nw?x:sl.x,nw?yb+26:sl.y,{w:nw?Math.min(w,320):sl.w,a})}
function draw(T){const a0=k(0,.2,.8)*(1-k(1,0,.5)),a1=k(1,.2,.8);if(a0>0)b0(T,a0);if(a1>0)b1(T,a1)}
scene(10.2,{t:'Appendix: what each fix changed',d:draw,beats:[
 {h:'which fix mattered?',p:'An appendix for the curious. The third audit made four fixes to the model, and before them the magnet lost by $2.70M on the older prices. How far did the biggest single fix move that?',e:'gap(before) = 21.68 − 18.98 = $2.70M',f:['$2.70M','gap before the fixes'],q:'auBig',i:true,
  n:'All totals from studies/economics/evidence/ablate.log (RESULTS.md "What each audit fix did"), on older prices from the third audit, so they sit well above the $12.63M and $11.00M headline.'},
 {h:'apply them in any order',p:'Click the fixes on and off. We start at mf 0, where every fix moves a bar; at mf 1 salvage does most of the work and the tape redefinition moves nothing.',e:'gap = 2.70 + Σ Δ(fixes on)',f:['−$0.80M','salvage, the biggest'],i:true,
  n:'Deltas are differences between successive rows of ablate.log, which ran the fixes in one order only (quench, voltage cap, salvage, tape). Caveats: the fixes were never run in other orders or alone, so the interactions are unmeasured; toggling assumes each keeps its measured size, which is exact only for the measured order. Salvage cuts SMES $2.75M and the supercap $1.95M. Later bottom-up converter prices and the wear model bring the gap to the +$1.63M headline (ws_headline.py method, SMES re-optimised with voltage costs; +$1.56M before those were counted).'}]});
})();
