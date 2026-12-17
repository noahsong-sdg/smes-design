// Scene 8.7: checking the model. A "break it" console on the 64 real-trace cases (32 distinct node traces × rack caps off/on), the eight modelled sites, a live quench
// (SIM.heat1d) with dump resistor and detection delay, and a multi-start descent on a real optimiser objective slice.
(()=>{
const GR='#8a908d',AX='#5b615e',JM="'JetBrains Mono',monospace";
const vaLoad=(id,src)=>{if(!window[id]&&!document.querySelector('script[data-x="'+src+'"]')){const s=document.createElement('script');s.src='live/'+src+'.js';s.dataset.x=src;document.head.append(s)}};
vaLoad('REALTRACES','realtraces');vaLoad('LANDSCAPE','landscape');
const take=()=>{const q=M.click;M.click=null;return q};
const inBox=(p,x,y,w,h)=>p&&p.x>=x&&p.x<=x+w&&p.y>=y&&p.y<=y+h;
const lin3=(xs,ys,v)=>{v=cl(v,xs[0],xs[2]);const j=v<=xs[1]?0:1;return ys[j]+(ys[j+1]-ys[j])*(v-xs[j])/(xs[j+1]-xs[j])};
// ---------------- beat 0: break it
const bk={set:'sync20',row:0,rack:1,mf:1,k:1.5};
const bkSets={sync20:'lockstep 20 yr',sync40:'lockstep 40 yr',jitter20:'jitter',indep20:'independent'};
function chip(s,x,y,on,a,ck){const w=c.measureText?Math.max(44,s.length*7.6+14):60;line([[x,y+6],[x+w,y+6]],on?O:AX,a,on?1.5:1);txt(s,x+w/2,y,on?O:GR,'center',12,a);return inBox(ck,x-2,y-14,w+4,24)}
function b0(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.55),y0=H*(nw?.19:.21),RT=window.REALTRACES;
 if(!RT){txt('loading live/realtraces.js',x,y0,GR,'left',13,a);return}
 const ck=take(),keys=Object.keys(bkSets),cw=nw?w/2:w/4;
 const yr=y0-46;
 const rows=RT.sets[bk.set].rows.filter(r=>r[1]===bk.rack),N=rows.length;bk.row=((bk.row%N)+N)%N;
 const kw=Math.min(nw?w:w*.46,260),ky=yr+46;
 GAP.knob('vaMf',{label:'magnet build factor mf',min:0,max:3,get:()=>bk.mf,set:v=>bk.mf=v,fmt:v=>v.toFixed(2)+'×',x,y:ky,w:kw,a,col:INK});
 GAP.knob('vaK',{label:'supercap cycle-life law k',min:1,max:2,get:()=>bk.k,set:v=>bk.k=v,fmt:v=>v.toFixed(2),x:nw?x:x+kw+40,y:nw?ky+44:ky,w:kw,a,col:INK});
 const cost=r=>[lin3([0,1,3],r[4],bk.mf),lin3([1,1.5,2],r[5],bk.k)];
 let wins=0;const gaps=rows.map(r=>{const[s1,s2]=cost(r);if(s1<s2)wins++;return s1-s2});
 // strip of every row's gap, click a dot to pick it
 const sy=(nw?ky+100:ky+64),sw=w,gmax=Math.max(4.5,...gaps.map(Math.abs)),X=g=>x+sw/2+g/gmax*sw/2;
 line([[x,sy],[x+sw,sy]],AX,a,1);line([[X(0),sy-26],[X(0),sy+10]],INK,a*.5,1);txt('SMES cheaper',X(0)-6,sy+24,G,'right',12,a);txt('supercap cheaper',X(0)+6,sy+24,GR,'left',12,a);
 gaps.forEach((g,i)=>{const px=X(g),py=sy-6-(i%4)*4;dot(px,py,3,g<0?G:GR,a)});
 // selected row: two bars
 const cy=sy+(nw?70:84);txt('SMES wins '+wins+' / '+N,x,cy,wins?G:INK,'left',nw?15:18,a,JM)}
// ---------------- beat 1: eight modelled sites, from evidence/ws_validate.json (SMES, supercap median of 40 wear draws)
const vaS=[['S1 one big job',9.48,6.294,4.403],['S2 fail, restart',13.78,9.345,6.477],['S3 fast iteration',8.55,6.547,4.439],['S4 four jobs',6.99,4.471,2.610],['S5 checkpoints',9.22,6.814,4.459],['S6 32 small jobs',4.72,3.800,1.991],['S7 train + infer',5.81,4.527,2.782],['S8 inference',.29,1.644,.565]];
function b1(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.52),y0=H*(nw?.21:.23),ph=H*(nw?.3:.42),px=x+30,pw=w-40,py=y0+20,PX=e=>px+e/15*pw,PY=v=>py+ph*(1-v/10);
 txt('20-year cost against energy swing, $M',x,y0-14,INK,'left',13,a);line([[px,py],[px,py+ph],[px+pw,py+ph]],AX,a,1);
 [0,5,10].forEach(v=>txt(String(v),px-6,PY(v)+4,AX,'right',12,a,JM));
 [0,5,10,15].forEach(v=>txt(String(v),PX(v),py+ph+16,AX,'center',12,a,JM));txt('energy swing, MJ',px+pw,py+ph+34,AX,'right',12,a);
 let best=-1,bd=16;vaS.forEach((s,i)=>{const p=k(1,.3+i*.12,1.1+i*.12),X=PX(s[1]);dot(X,PY(s[3]),3,GR,a*p);dot(X,PY(s[2]),3.5,INK,a*p);
  if(p>.9)line([[X,PY(s[3])],[X,PY(s[2])]],G,a*.6,1);const d=Math.hypot(M.x-X,M.y-PY(s[2]));if(d<bd){bd=d;best=i}});
 const s=vaS[best>=0?best:7],X=PX(s[1]),la=k(1,2.4,3.2)*a;c.globalAlpha=la;c.strokeStyle=INK;c.lineWidth=1;c.beginPath();c.arc(X,PY(s[2]),7,0,6.283);c.stroke();c.globalAlpha=1;
 txt(s[0]+': $'+s[2].toFixed(2)+'M for '+s[1].toFixed(1)+' MJ',px,py+ph+56,INK,'left',13,la);
 txt('white SMES, grey supercap',px+pw,py+8,GR,'right',12,a)}
// ---------------- beat 2: multi-start descent on the real objective slice (live/landscape.js)
const ld={cv:null,starts:[],key:''};
function ldZ(LS,u,v){// bilinear in grid index space, log10 of the objective
 const nx=LS.I.length,ny=LS.V.length,gx=cl(u*(nx-1),0,nx-1.001),gy=cl(v*(ny-1),0,ny-1.001),i=Math.floor(gx),j=Math.floor(gy),fx=gx-i,fy=gy-j,Z=LS.Z,
  q=(a,b)=>Math.log10(Z[b][a]??1e3);return q(i,j)*(1-fx)*(1-fy)+q(i+1,j)*fx*(1-fy)+q(i,j+1)*(1-fx)*fy+q(i+1,j+1)*fx*fy}
function ldImg(LS,w,h){const o=document.createElement('canvas');o.width=LS.I.length;o.height=LS.V.length;const g=o.getContext('2d'),im=g.createImageData(o.width,o.height);
 let mn=1e9,mx=-1e9;LS.Z.forEach(r=>r.forEach(z=>{const l=Math.log10(z??1e3);mn=Math.min(mn,l);mx=Math.max(mx,l)}));
 LS.Z.forEach((r,j)=>r.forEach((z,i)=>{const u=(Math.log10(z??1e3)-mn)/(mx-mn),p=((o.height-1-j)*o.width+i)*4,lv=Math.round(10+70*Math.pow(u,1.4));
  im.data[p]=lv*.85;im.data[p+1]=lv;im.data[p+2]=lv*.92;im.data[p+3]=255}));g.putImageData(im,0,0);return{o,mn,mx}}
function ldStart(u,v){ld.starts.push({u,v,path:[[u,v]],done:false})}
function b3(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.5),y0=H*(nw?.2:.22),LS=window.LANDSCAPE;
 if(!LS){txt('loading live/landscape.js',x,y0,GR,'left',13,a);return}
 if(!ld.cv)ld.cv=ldImg(LS);const h=Math.min(H*(nw?.34:.46),w*.8),py=y0+18;
 c.globalAlpha=a;c.imageSmoothingEnabled=true;c.drawImage(ld.cv.o,x,py,w,h);c.globalAlpha=1;
 txt('SMES optimiser objective, 20-yr $M, darker is cheaper',x,y0-8,INK,'left',13,a);
 txt('coil current →  2 to 60 kA, log',x+w,py+h+18,AX,'right',12,a);txt('↑ bus voltage, 0.5 to 10 kV, log',x,py+h+18,AX,'left',12,a);
 if(!ld.starts.length){const r=SIM.rng(24);for(let i=0;i<24;i++)ldStart(r(),r())}
 const ck=take();if(inBox(ck,x,py,w,h)){ldStart((ck.x-x)/w,1-(ck.y-py)/h);AUD.click(.12,1600)}
 const toXY=(u,v)=>[x+u*w,py+(1-v)*h],eps=.004;let landed=0;
 ld.starts.forEach((s,i)=>{if(!s.done&&k(2,.6,1)>=1){for(let n=0;n<2;n++){const gu=(ldZ(LS,s.u+eps,s.v)-ldZ(LS,s.u-eps,s.v))/(2*eps),gv=(ldZ(LS,s.u,s.v+eps)-ldZ(LS,s.u,s.v-eps))/(2*eps),gn=Math.hypot(gu,gv)||1e-9;
   const z0=ldZ(LS,s.u,s.v),nu=cl(s.u-.006*gu/gn,0,1),nv=cl(s.v-.006*gv/gn,0,1);if(ldZ(LS,nu,nv)>=z0-1e-6){s.done=true;AUD.click(.05,2400);break}s.u=nu;s.v=nv;s.path.push([nu,nv]);if(s.path.length>600){s.done=true;break}}}
  line(s.path.map(p=>toXY(p[0],p[1])),INK,a*.35,1);const[px,py2]=toXY(s.u,s.v);dot(px,py2,2.6,s.done?G:INK,a);if(s.done)landed++});
 // the optimiser's own answer (differential evolution, all nine variables)
 const ou=Math.log(LS.opt.I/LS.I[0])/Math.log(LS.I.at(-1)/LS.I[0]),ov=Math.log(LS.opt.V/LS.V[0])/Math.log(LS.V.at(-1)/LS.V[0]),[ox,oy]=toXY(ou,ov);
 c.globalAlpha=a;c.strokeStyle=G;c.lineWidth=1.2;c.beginPath();c.arc(ox,oy,7,0,6.283);c.stroke();c.globalAlpha=1;
 line([[ox+6,oy+5],[ox+40,oy+28]],AX,a,1);txt('optimiser answer: '+LS.opt.I.toFixed(1)+' kA, '+LS.opt.V.toFixed(1)+' kV, $'+LS.opt.f.toFixed(2)+'M',ox+44,oy+34,G,'left',12,a);
 const best=ld.starts.reduce((m,s)=>Math.min(m,Math.pow(10,ldZ(LS,s.u,s.v))),1e9);
 txt('best found $'+best.toFixed(2)+'M',x,py+h+(nw?40:44),INK,'left',13,a,JM)}
function draw(T){const a0=k(0,0,.7)*(1-k(1,0,.5)),a1=k(1,.2,.8)*(1-k(2,0,.5)),a2=k(2,.2,.8);
 if(a0>0)b0(T,a0);if(a1>0)b1(T,a1);if(a2>0)b3(T,a2)}
scene(10,{t:'Checking the model',d:draw,beats:[
 {h:'try to break it',p:'That is the answer and the physics behind it. Now we try to break it. Every dot is one measured GPU trace, scaled to a site and priced both ways. Cheapen the magnet build and make supercaps age faster. Can you get SMES to win?',e:'SMES wins = #{ C_SMES(mf) < C_SC(k) }',f:['0 / 32','SMES wins at mf 1, k 1.5 (start)'],i:true,
  n:'Computed from real rows: live/realtraces.js (live/export_realtraces.py) copies studies/economics/evidence/traces_20.log (lockstep 20 yr), traces_40.json, traces_20_jitter.json and traces_20_indep.json; RESULTS.md "Real traces". Each row was priced at mf 0, 1 and 3 and at k 1, 1.5 and 2; between those points the console interpolates linearly. The console shows the lockstep 20-yr set with rack capacitors on (32 rows); the 40-yr, jitter and independent sets and the rack-caps-off rows are in the same file and also give SMES no wins at mf 1, k 1.5. Green dots are traces where SMES is cheaper; the axis is SMES minus supercap, $M. Caveats: the supercap $/kWh is fixed at $12k in every row, so it is not a knob here (the rows were never priced at other prices); costs sit on older prices from the third audit, about $6M above the headline totals on both sides.'},
 {h:'why small loads hurt the magnet',p:'Plot the eight modelled sites against their energy swing. Supercap cost falls toward zero, but the magnet keeps a floor: even the 0.3 MJ inference load costs $1.64M. Hover a point to read it.',e:'C_SMES ≈ C_fixed + c·E',f:['$1.64M','SMES at 0.3 MJ'],i:true,
  n:'Values from studies/economics/evidence/ws_validate.json (revised central prices, re-optimised SMES, supercap median of 40 wear draws); workstreams/validate.md. SMES loses all eight, p(SMES cheaper) = 0 in each. Caveats: each SMES is one optimiser run.'},
 {h:'did the optimiser get lucky?',p:'This is the real cost surface the optimiser sees, sliced through coil current and bus voltage with the other seven design choices held at its answer. Starts roll downhill; the bright regions are designs that break a constraint and pay a penalty. Click to drop your own start. Between optimiser seeds the cost moves by about ±$0.25M, so the headline is representative.',e:'x_{n+1} = x_n − η ∇ log C(x_n)',f:['best of 24','starts in the study'],i:true,
  n:'Computed: live/landscape.js from live/export_landscape.py evaluates global_sensitivity.one\'s own objective (penalised 20-yr cost) at ws_costs.revised(1) prices on a 48 × 40 log grid, after re-running the same differential evolution (seed 1, maxiter 80, popsize 8; answer I 2.8 kA, V 10.0 kV, $12.15M model TCO: the earlier pick, before voltage costs were counted; the headline coil is 4.07 kA and 7.17 kV). Optimiser noise: seeds 2 to 5 of the headline run give $12.64M to $12.67M against $12.63M, about ±$0.25M at most between seeds of the wider studies. The descent here is steepest descent on the bilinear log-cost. Evidence: workstreams/robust.md found two valleys about $0.25M apart and a best-of-24 gap of +$1.36M on its own price basis. Caveats: a 2-D slice through a nine-variable space cannot show the second valley, which differs in other variables; values above ~$20M include constraint penalties.'}]});
})();
