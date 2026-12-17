// Scene 5.6: the coil voltage lever, and which bus voltage the stores must reach.
(()=>{
const AX='#5b615e',GR='#8a908d',fs=13;
// Copy of live/voltage_sweep.json (live/export_voltage.py): the re-optimised central coil with its voltage pinned.
// [V kV, s, I_max kA, E MJ, SMES 20-yr cost $M (ledger), same plus voltage adders $M, cryo wall-plug kW]
// The adders here are added after each optimisation. HEAD is the headline coil, whose optimiser saw the adders
// (live/headline_design.py): [V kV, SMES 20-yr cost incl. adders $M]. The 10 kV row is the earlier pick, before voltage costs were counted.
const HEAD=[7.17,12.63];
const VV=[[.8,.754,31.48,68.5,13.81,13.82,50.6],[1,.720,26.32,61.5,13.69,13.70,42.2],[2,.729,12.99,63.2,12.74,12.75,27.4],
 [4.91,.706,5.46,59.0,12.48,12.50,16.4],[9.95,.676,2.82,54.5,12.53,12.84,9.0],[19.8,.665,1.44,53.0,12.51,13.22,7.6],[39.6,.674,.71,54.2,12.48,13.64,7.3]];
// gap by bus layout, $M central (dc.md, earlier 63 MJ basis)
const BUS=[['AC',1.63],['800 V DC',3.16],['10 kV DC',-2.35],['10 kV DC, cheap isolated stage',0.25]];
function voS(){const n=narrow();if(n)return{n,x:20,y:H*.2,w:W-40,h:H*.4};const x=Math.max(40,W*.06);return{n,x,y:H*.18,w:Math.min(W-500-x-30,W*.6),h:H*.66}}
function voLab(str,x,y,tx,ty,col,a,al='left'){line([[x,y],[tx,ty]],AX,a,1);txt(str,tx+(al==='left'?4:-4),ty+4,col,al,fs,a)}
// beat 0: the converter rating drawn as a rectangle, V tall and I wide, so its area is the rating
function voRect(s,T,a){const n=s.n,ox=s.x+(n?30:60),top=s.y+(n?34:46),oy=s.y+s.h-(n?30:46),ph=oy-top,pw=s.w-(n?40:80),sv=ph/11,si=pw/15;
 const u=.5+.5*Math.sin(T*.5),Vk=mix(2.2,9.99,u),R=28.6,Ik=R/Vk,rw=Ik*si,rh=Vk*sv,g=ease(cl(tb/1.6));
 txt('converter rating, V × I',s.x,s.y,INK,'left',fs,a);
 line([[ox,top],[ox,oy],[ox+pw,oy]],AX,a,1);
 txt('V (kV)',ox+6,top+6,AX,'left',fs,a);txt('I (kA)',ox+pw,oy+(n?32:40),AX,'right',fs,a);
 [2,7.2,10].forEach(v=>{line([[ox-4,oy-v*sv],[ox,oy-v*sv]],AX,a,1);txt(v,ox-8,oy-v*sv+4,AX,'right',fs,a)});
 // the headline coil's corner: 7.17 kV × 4.07 kA
 dot(ox+4.07*si,oy-7.17*sv,4,G,a);txt('headline 7.2 kV',ox+4.07*si+8,oy-7.17*sv-8,G,'left',fs,a*k(b,.4,1.2));
 [4.07,13].forEach(i=>{line([[ox+i*si,oy],[ox+i*si,oy+4]],AX,a,1);txt(i,ox+i*si,oy+20,AX,'center',fs,a)});
 // the 10 kV dump limit: the coil may not ride above it (it no longer binds once voltage costs count)
 line([[ox,oy-10*sv],[ox+pw,oy-10*sv]],Rd,a*.6,1);txt('10 kV dump limit',ox+pw,oy-10*sv-8,Rd,'right',fs,a);
 const W_=rw*g,H_=rh*g;
 c.globalAlpha=a*.14;c.fillStyle=G;c.fillRect(ox,oy-H_,W_,H_);c.globalAlpha=1;
 const hp=[];for(let j=0;j<=50;j++){const V=mix(2,10.5,j/50);hp.push([ox+R/V*si,oy-V*sv])}line(hp,GR,a*.5*g,1);
 line([[ox,oy-H_],[ox+W_,oy-H_],[ox+W_,oy]],G,a,1.8);dot(ox+W_,oy-H_,4,INK,a*g);
 const lv=k(b,.9,1.8);
 txt('I = '+Ik.toFixed(1)+' kA',ox+W_/2,oy-H_*.4+5,INK,'center',fs,a*lv);
 const vOut=ox+W_+12+(n?84:120)<s.x+s.w;
 txt('V = '+Vk.toFixed(1)+' kV',vOut?ox+W_+12:ox+W_-10,oy-H_*(vOut?.5:.8)+5,INK,vOut?'left':'right',fs,a*lv)}
// beats 1 and 2: the computed sweep, SMES 20-yr cost against coil voltage
function voSweep(s,T,a){const n=s.n,px=s.x+(n?30:56),py=s.y+s.h-(n?30:46),pw=s.w-(n?40:80),ph=py-s.y-(n?36:50),lo=12.2,hi=14;
 const X=v=>px+pw*Math.log(v/.8)/Math.log(50),Y=v=>py-ph*(v-lo)/(hi-lo);
 txt('20-year SMES cost vs coil voltage (computed)',s.x,s.y,INK,'left',fs,a);
 line([[px,py-ph],[px,py],[px+pw,py]],AX,a,1);txt('20-yr cost, $M',px-8,py-ph-14,AX,'left',fs,a);txt('coil voltage (kV, log)',px+pw,py+(n?32:40),AX,'right',fs,a);
 [.8,2,5,10,20,40].forEach(v=>{line([[X(v),py],[X(v),py+4]],AX,a,1);txt(v,X(v),py+20,AX,'center',fs,a)});
 [12.5,13,13.5].forEach(v=>{line([[px-4,Y(v)],[px,Y(v)]],AX,a,1);txt(v.toFixed(1),px-8,Y(v)+4,AX,'right',fs,a)});
 // beyond the dump limit the cap had to be lifted: grey it
 c.globalAlpha=a*.07;c.fillStyle=INK;c.fillRect(X(10),py-ph,X(40)-X(10),ph);c.globalAlpha=1;
 txt('dump limit lifted',X(20),py-ph+4,AX,'center',fs,a);
 const t=b===1?cl(tb/2.2):1,cut=X(.8)+t*pw,path=(j)=>VV.filter(r=>X(r[0])<=cut+1).map(r=>[X(r[0]),Y(r[j])]);
 const p1=path(4);if(p1.length>1)line(p1,INK,a,1.6);p1.forEach(q=>dot(q[0],q[1],3.5,INK,a));
 const a2=b===2?k(2,.3,1.4):0;
 if(a2>0){const p2=path(5);line(p2,G,a*a2,1.6);p2.forEach(q=>dot(q[0],q[1],3.5,G,a*a2))}
 const r8=VV[0],r10=VV[4],r5=VV[3];
 if(b===1){const aa=k(1,1.6,2.4);voLab('800 V: 31 kA, +$1.3M',X(.8)+4,Y(r8[4])+2,X(.8)+(n?30:120),Y(13.55),INK,a*aa);
}
 if(b===2){const ah=k(2,1.4,2.2),hx=X(HEAD[0]),hy=Y(HEAD[1]);if(ah>0){c.globalAlpha=a*ah;c.strokeStyle=O;c.lineWidth=2;c.beginPath();c.arc(hx,hy,6,0,6.283);c.stroke();c.globalAlpha=1;
   voLab('headline 7.2 kV, $12.63M',hx-4,hy-6,hx-(n?10:30),Y(13.4),O,a*ah,'right')}}}
function draw(T){const s=voS(),n=s.n,a=k(b,0,1.2);
 if(b===0){voRect(s,T,a);return}
 if(b===1||b===2){voSweep(s,T,a);return}
 // beat 3: bus layouts, gap bars around zero
 const a3=k(3,0,1),px=s.x+(n?4:20),pw=s.w-(n?8:30),top=s.y+(n?30:46),hh=s.h-(n?70:100),rh=hh/BUS.length,lo=-3,hi=4,X=v=>px+pw*(v-lo)/(hi-lo);
 txt(n?'20-year gap by bus ($M)':'20-year cost gap by bus, SMES minus supercap ($M)',s.x,s.y,INK,'left',fs,a3);
 line([[X(0),top-6],[X(0),top+hh]],AX,a3,1);
 [-2,0,2,4].forEach(v=>txt((v>0?'+':'')+v,X(v),top+hh+20,AX,'center',fs,a3));
 BUS.forEach(([nm,v],i)=>{const t=k(3,.3+i*.35,1.1+i*.35),yy=top+rh*(i+.5),bh=n?10:16,xa=X(0),xb=X(v*t),col=v<0?G:GR;
  txt(n&&i===3?'10 kV, cheap stage':nm,X(0)+(v<0?10:-10),yy-bh/2-10,MU,v<0?'left':'right',fs,a3);
  c.globalAlpha=t*.85;c.fillStyle=col;c.fillRect(Math.min(xa,xb),yy-bh/2,Math.abs(xb-xa),bh);c.globalAlpha=1;
  txt((v>0?'+':'−')+Math.abs(v).toFixed(2),xb+(v<0?-8:8),yy+6,v<0?G:INK,v<0?'right':'left',fs,t)});
 txt('SMES cheaper',X(0)-10,top+hh+(n?42:50),AX,'right',fs,a3);txt('supercap cheaper',X(0)+10,top+hh+(n?42:50),AX,'left',fs,a3)}
scene(2.6,{t:'Choosing the voltage',d:draw,beats:[
 {h:'does a higher voltage help the coil?',p:'The cost scene priced a coil at 7.2 kV. Why that voltage? The converter has to deliver the buffer\'s 18.95 MW even when the coil is down at 0.661 of full current, so its rating is P/s, about 29 MVA. Once the costs of high voltage are counted, the optimiser settles at 7.2 kV and 4.07 kA, below the 10 kV dump limit.',e:'V·s·I = 7.17 kV × 0.661 × 4.07 kA = 19.3 MW ≥ P = 18.95 MW',f:['7.2 kV','limit 10 kV, not binding'],
  n:'facts: the headline coil is ws_costs.reoptimised_smes(1, central, 80) with the ws_voltage extras inside the objective and V free up to the 10 kV dump limit (live/headline_design.py). It sits at V = 7.17 kV (dump-limit slack 0.28), s = 0.661, I_max = 4.07 kA, E = 52.6 MJ. P is the 18.95 MW the buffer must deliver, which is less than the 20 MW site. Rating P/s = 28.6 MVA, close to V·I_max = 29.2 MVA. The earlier pick, before voltage costs were counted, rode the limit at 9.99 kV and 2.83 kA (28 MVA). The rectangle breathes along the constant 28.6 MVA curve; the low-voltage corner is drawn for the idea only, since the real low-voltage designs pick a different s.'},
 {h:'too low, and the leads cook',p:'We pinned the coil voltage and let the optimiser redo the rest at each point. Below 5 kV the current climbs, the leads pour heat into the cold space, and an 800 V coil carrying 31 kA costs us $1.3M more!',e:'cryo wall-plug: 9 kW (earlier 10 kV coil) → 51 kW (800 V coil); headline 7.2 kV coil 11 kW',f:['+$1.3M','at 800 V'],
  n:'Computed by live/export_voltage.py: seven separate re-optimisations of the central coil on the ws_costs case-1 basis with the voltage pinned to [0.97 V, V], each priced on the SMES side of the headline ledger. The 10 kV point ($12.53M) lands within optimiser noise of $12.56M, the earlier pick before voltage costs were counted. 800 V: s 0.754, I 31.5 kA, E 68.5 MJ, $13.81M. Caveats: run-to-run optimiser noise is about ±$0.05M here; lead heat is a model input; the 20 and 40 kV points need the dump limit lifted, so they are not buildable under today\'s rules.'},
 {h:'too high, and the converter balks',p:'The model leaves out three costs that grow with voltage: thicker ground insulation, series-stacked converter devices above about 6 kV, and high-voltage feedthroughs. Adding them makes the earlier 10 kV pick $0.3M dearer, $12.86M. Let the optimiser see them and it settles at 7.2 kV: the headline, $12.63M.',e:'with voltage costs: $12.50M at 5 kV · $12.63M at 7.2 kV · $12.86M at 10 kV',f:['7.2 kV','headline voltage'],
  n:'Green line: with the voltage extras added after, 5 kV is cheapest. The earlier 10 kV pick costs $12.86M with voltage costs. Green line: the same designs plus ws_voltage.adders (insulation, converter premium of 15 % per doubling above 6 kV, feedthroughs), added after the optimisation. At 10 kV the extras are $0.30M, mostly the converter premium. The sweep prices that point at $12.84M; the headline ledger prices the same coil at $12.86M (facts), and the deck quotes $12.86M; the earlier optimiser did not see them, which is why it rode the dump limit. Orange ring: the headline coil, re-optimised with the extras inside the objective and V free (live/headline_design.py): 7.17 kV, extras $0.13M, $12.63M on the ledger. It sits a little above the 5 kV green point because the optimiser minimises the model\'s own cost, not this ledger; five seeds all land at 6.6 to 7.2 kV and $12.63M to $12.67M on the ledger. The bottom is flat: 5 to 7 kV differ by about $0.1M, inside optimiser noise. Caveats: the converter premium and feedthrough prices are judgement or guesses; a pinned 6 kV run reached $12.36M once but not on four other seeds, so it is treated as noise.'},
 {h:'the bus matters more than the coil',p:'So the bus, more than the coil voltage, decides it. DC by itself favours neither store. What decides it is which store needs an extra conversion stage to reach the bus, and on the 800 V DC buses that industry builds, that is the coil, which loses by $3.2M.',e:'extra stage ≈ $4M',f:['+3.16','$M at 800 V DC'],
  n:'These bars are dc.md central medians on the earlier 63 MJ design, so the AC bar reads +1.63; that it matches today\'s headline +1.63 is a coincidence of two different bases. On the 800 V DC buses the industry is building, supercaps match and the coil does not: straight on 800 V the coil carries tens of kA (31 kA in our pinned sweep) or pays for a step-up stage, +$3.2M direct and up to +$5.6M with the step-up (RESULTS.md "Questioning the framing"). Only a 10 kV DC bus, which nobody plans, flips the result. The last row prices the isolated stage at 0.25× the inverter (EV-module price), where SMES is cheaper in 32 % of draws. Caveats: isolated-stage price is swept from 0.25× to 2×; the medium-voltage DC bus has no planned source; the bars predate the re-optimised coil.'},]});
})();
