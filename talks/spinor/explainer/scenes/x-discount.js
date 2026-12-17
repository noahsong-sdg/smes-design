// Scene 6.5: discount rate and horizon. Accent: blue.
(()=>{
const dcG='#8a908d';
function dcBox(){const n=narrow(),x0=n?20:Math.max(24,W*.07),w=n?W-40:Math.min(W*.52,660),y0=H*(n?.2:.25),h=n?Math.min(H*.36,280):Math.min(H*.42,330);return{n,x0,w,y0,h}}
const lead=(x,y,tx,ty,s,a,al='left',col=MU)=>{if(a<=0)return;line([[x,y],[tx,ty]],D,a,1);txt(s,tx+(al==='left'?4:-4),ty+4,col,al,13,a)};
// break-even magnet factor (RESULTS.md "Discount rate and horizon"); null = none
const DCR=[['3 %',.01,2.77],['5 %',null,2.35],['7 %',null,2.05],['10 %',null,1.65]];
const DCH=[['20 yr',null,2.35],['30 yr',null,2.45],['40 yr',.04,2.64]];

const RATES=[[.03,'3 %'],[.05,'5 %'],[.07,'7 %'],[.10,'10 %']],MONO="'JetBrains Mono',monospace";
function beatPV(T,Lb,a){if(a<=0)return;const{n,x0,w,y0,h}=Lb,gx=x0+(n?24:36),gw=w-(n?96:150),gy=y0,gh=h*.8,X=t=>gx+t/40*gw,Y=v=>gy+gh*(1-v);
 const s1=k(1,0,.6),s2=k(2,0,.6),tr=19.5;
 txt('what $1 paid in year t is worth today',gx,gy-12,MU,'left',13,a);
 line([[gx,gy],[gx,gy+gh],[gx+gw,gy+gh]],D,a,1);
 [0,10,20,30,40].forEach(t=>{line([[X(t),gy+gh],[X(t),gy+gh+4]],D,a,1);txt(String(t),X(t),gy+gh+18,D,'center',13,a)});txt('year',gx+gw,gy+gh+36,D,'right',13,a);
 [[1,'$1'],[.5,'50¢']].forEach(([v,s])=>txt(s,gx-6,Y(v)+4,D,'right',13,a));
 const curve=(r,p,col,al,lw)=>{const pts=[];for(let i=0;i<=Math.round(80*p);i++){const t=i/80*40;pts.push([X(t),Y((1+r)**-t)])}line(pts,col,al,lw)};
 // beat 2: the sweep. other rates draw in one after another, then each is read off at year 19.5
 if(s2>0){RATES.forEach(([r,lab],i)=>{if(r===.05)return;curve(r,k(2,.3+i*.45,1.4+i*.45),'#8a908d',a*.8,1)})}
 const rL=window.LIVE?LIVE.x.disc:.05,rMv=Math.abs(rL-.05)>1e-6;curve(.05,k(0,.3,2.4),INK,a*(rMv?.45:1),1.4);
 if(rMv)curve(rL,1,B,a,1.6);
 // live: drag the rate on a short scale at the top right of the plot
 if(window.LIVE){const ka=a*k(b,1.2,2.2),sx=gx,sw2=gw*(n?.6:.45),ry=gy+gh+(n?62:70);line([[sx,ry],[sx+sw2,ry]],D,ka*.7,1);
  txt('0 %',sx,ry+20,D,'center',13,ka);txt('10 %',sx+sw2,ry+20,D,'center',13,ka);LIVE.knob('disc',sx,ry,sx+sw2,ry,{a:ka,label:'drag the rate: '+LIVE.fmt('disc'),dy:4,dx:sw2+14-sw2*LIVE.x.disc/.1,col:B})}
 // year-19.5 slice
 const f=(1+(window.LIVE?LIVE.x.disc:.05))**-tr,bw=Math.max(8,gw*.03),ba=a*k(0,1.6,2.6)*(1-s2);
 if(ba>0){line([[X(tr)-bw/2,Y(0)],[X(tr)-bw/2,Y(1)],[X(tr)+bw/2,Y(1)],[X(tr)+bw/2,Y(0)]],dcG,ba,1);c.globalAlpha=ba*.85;c.fillStyle=B;c.fillRect(X(tr)-bw/2,Y(f),bw,Y(0)-Y(f));c.globalAlpha=1;
  lead(X(tr)+bw/2,Y(f),X(tr)+(n?14:40),Y(f)-30,'second bank: '+Math.round(f*100)+'¢ per $',ba*(1-s1),'left',B)}
 // beat 1: run the clock forwards. 39 cents invested at 5 % grows a step each year into $1 at year 19.5
 if(s1>0&&s2<1){const g=k(1,.3,2.6),ya=a*(1-s2),steps=Math.floor(g*19.5),pts=[[X(0),Y(f)]];
  const g1=1/f**(1/tr);for(let t=0;t<steps;t++){const v=f*g1**t;pts.push([X(t+1),Y(v)],[X(t+1),Y(v*g1)])}
  if(g>=1)pts.push([X(tr),Y(1)]);line(pts,B,ya,1.4);
  dot(X(0),Y(f),3.5,B,ya);lead(X(0)+4,Y(f)+4,X(0)+(n?10:24),Y(f)+(n?34:40),Math.round(f*100)+'¢ today',ya*k(1,0,.8),'left',B);
  if(g>=1){dot(X(tr),Y(1),3.5,B,ya);txt('$1 in year 19.5',X(tr)+8,Y(1)+18,B,'left',13,ya*k(1,2.6,3.2))}
  txt('0.39 × 1.05¹⁹·⁵ = 1.00',gx+gw,gy+gh*.45,INK,'right',n?13:15,ya*k(1,2.4,3.2),MONO)}
 // the slice read-out column, right of the plot
 if(s2>0){const cx=gx+gw+(n?8:14);line([[X(tr),gy],[X(tr),gy+gh]],D,a*s2*.8,1);txt('at year 19.5',cx,gy+4,MU,'left',13,a*s2);
  RATES.forEach(([r,lab],i)=>{const v=(1+r)**-tr,t=a*k(2,1.4+i*.45,2+i*.45),yy=gy+28+i*(n?22:30),hi=r===.05;
   dot(X(tr),Y(v),3,hi?INK:'#8a908d',t);
   txt(lab+'  '+Math.round(v*100)+'¢',cx,yy,hi?INK:MU,'left',13,t,MONO)})}
 }

function beatBars(T,Lb,a,hz){if(a<=0)return;const{n,x0,w,y0,h}=Lb,gx=x0+(n?24:36),gw=w-(n?30:60),gy=y0,gh=h*.72,Y=v=>gy+gh*(1-v/3);
 txt('break-even magnet cost, × bottom-up',gx,gy-30,MU,'left',13,a);
 line([[gx,gy],[gx,gy+gh],[gx+gw,gy+gh]],D,a,1);[0,1,2,3].forEach(v=>txt(v+'×',gx-6,Y(v)+4,D,'right',13,a));
 const groups=[[DCR,'discount rate, 20 yr',0]];if(hz>0)groups.push([DCH,'horizon, 5 %',hz]);
 const slots=4+(hz>0?4:0),sw=gw/(hz>0?8:5);
 groups.forEach(([rows,title,ga],g)=>{const ox=gx+sw*(g?4.6:.4);txt(title,ox,gy+gh+38,MU,'left',13,a*(g?ga:1));
  rows.forEach(([lab,cen,best],i)=>{const x=ox+i*sw,p=g?k(4,.3+i*.3,1.4+i*.3):k(3,.3+i*.3,1.4+i*.3),A=a*(g?ga:1),bw=sw*.32;
   c.globalAlpha=A*.85;c.fillStyle=B;c.fillRect(x,Y(best*p),bw,Y(0)-Y(best*p));c.globalAlpha=A*.6;c.fillStyle=dcG;c.fillRect(x+bw+3,Y((cen||0)*p),bw,Y(0)-Y((cen||0)*p));c.globalAlpha=1;
   txt(best.toFixed(2),x+bw/2,Y(best*p)-6,INK,'center',13,A*p);
   txt(lab,x+bw,gy+gh+18,D,'center',13,A)})});
 const la=a*k(3,1.8,2.8),r0=gx+sw*.4;
 txt('blue: best case   green: central (≈ 0)',gx+gw,gy-30,D,'right',13,la)}

// live readout under the bars: the ledger at the chosen rate and horizon (fixed designs, applied to the headline)
function dcLive(T,Lb,a){if(a<=0||!window.LIVE)return;const{n,x0,w,y0,h}=Lb,yy=y0+h*.72+(n?80:100),g=LIVE.rel(),hw=n?w*.42:w*.36;
 LIVE.knob('disc',x0+36,yy,x0+36+hw,yy,{a,label:'rate '+LIVE.fmt('disc'),dy:-12,dx:-20,col:B});
 LIVE.knob('years',x0+60+hw,yy,x0+60+2*hw,yy,{a,label:'horizon '+LIVE.fmt('years'),dy:-12,dx:-20,col:B});
 line([[x0+36,yy],[x0+36+hw,yy]],D,a*.6,1);line([[x0+60+hw,yy],[x0+60+2*hw,yy]],D,a*.6,1);
 txt('live gap at these terms: '+(g.gap<0?'−':'+')+'$'+Math.abs(g.gap).toFixed(2)+'M',x0+36,yy+34,g.gap<0?G:INK,'left',15,a,"'JetBrains Mono',monospace")}
function draw(T){const Lb=dcBox();
 if(b<=2){beatPV(T,Lb,b===0?k(0,0,.8):1);return}
 beatBars(T,Lb,k(3,0,.8),b>=4?k(4,0,.8):0);dcLive(T,Lb,k(b,1.6,2.6))}

// ---- new beats 0-1: a prediction, then coins on a timeline that shrink under the live rate ----
// Back-of-envelope: each coin is $1 of cost paid in its year, drawn with area ∝ (1+r)^−t. The big coin is the second
// supercap bank, priced as the ledger's replacement PV at 5 % carried back to its undiscounted size, then re-discounted
// at the live rate and the year you drag it to.
const DCX={yr:19.5,grab:0};
function dcCoins(T,Lb){const{n,x0,w,y0,h}=Lb,r=window.LIVE?LIVE.x.disc:.05,gx=x0+(n?10:20),gw=w-(n?20:40),X=t=>gx+t/20*gw,ay=y0+h*.62,a=k(1,0,.8);
 PRED.reveal('disc_pv',gx,y0-6,{w:n?gw:300,a});
 line([[gx,ay],[gx+gw,ay]],AX2,a,1);[0,5,10,15,20].forEach(t=>txt(String(t),X(t),ay+18,AX2,'center',13,a));txt('year paid',gx+gw,ay+36,AX2,'right',13,a);
 const R0=n?9:13;for(let t=1;t<=20;t++){const f=Math.pow(1+r,-t),rr=R0*Math.sqrt(f),p=k(1,.2+t*.05,.6+t*.05);
  c.globalAlpha=a*p;c.strokeStyle=INK;c.lineWidth=1;c.beginPath();c.arc(X(t),ay-R0-4,rr,0,6.2832);c.stroke();c.globalAlpha=1;
  if(t===1||t===20)txt(Math.round(f*100)+'¢',X(t),ay-2*R0-14,MU,'center',13,a*p)}
 // the second bank: drag it along the timeline
 let nom=1;if(window.LIVE){const kx=JSON.stringify(LIVE.x);if(DCX.k!==kx){DCX.k=kx;DCX.rep=LIVE.eval({}).raw.items.sc.replace}nom=DCX.rep/Math.pow(1.05,-19.5)}
 const pvB=nom*Math.pow(1+r,-DCX.yr),RB=(n?26:40)*Math.sqrt(pvB/Math.max(.01,nom)),bx=X(DCX.yr),by=ay-(n?80:120);
 if(M.down&&Math.abs(M.x0-bx)<RB+20&&Math.abs(M.y0-by)<RB+40)DCX.grab=1;if(!M.down)DCX.grab=0;
 if(DCX.grab)DCX.yr=cl((M.x-gx)/gw*20,1,20);
 c.setLineDash([3,4]);line([[bx,by+RB],[bx,ay]],AX2,a,1);c.setLineDash([]);
 c.globalAlpha=a*.25;c.fillStyle=B;c.beginPath();c.arc(bx,by,RB,0,6.2832);c.fill();c.globalAlpha=a;c.strokeStyle=B;c.lineWidth=1.4;c.beginPath();c.arc(bx,by,(n?26:40),0,6.2832);c.setLineDash([2,3]);c.stroke();c.setLineDash([]);c.globalAlpha=1;
 txt('second bank, year '+DCX.yr.toFixed(1),bx,by-(n?34:50),B,'center',13,a);
 {const R=(n?26:40)+12,rt=bx+R+150<gx+gw,lx=rt?bx+R:bx-R,al=rt?'left':'right',MO="'JetBrains Mono',monospace";
  txt('$'+nom.toFixed(2)+'M then',lx,by-4,MU,al,13,a,MO);txt('$'+pvB.toFixed(2)+'M today',lx,by+14,INK,al,13,a,MO)}
 if(window.LIVE){const ky=ay+(n?60:66);LIVE.knob('disc',gx,ky,gx+gw*.45,ky,{a:a*k(1,1,1.8),label:'rate '+LIVE.fmt('disc'),dy:-12,dx:-20,col:B});line([[gx,ky],[gx+gw*.45,ky]],AX2,a*.6,1)}}
const AX2='#5b615e';
function draw2(T){const nb=b,Lb=dcBox();
 if(nb===0){PRED.ask('disc_pv',{q:'At 5 % real, what is $1 paid in year 19.5 worth today?',unit:'¢',min:0,max:100,truth:()=>100*Math.pow(1.05,-19.5),fmt:v=>v.toFixed(0),x:Lb.x0,y:Lb.y0+Lb.h*.5,w:narrow()?Lb.w-90:320});return}
 if(nb===1){dcCoins(T,Lb);return}
 // beat 4 asks for the 10 % value on the plain 5 % curve; beat 5 answers it. Drawing beats keep their old numbers.
 const ob=nb===4?0:nb===5?2:nb>=6?nb-3:nb-2;b=ob;try{draw(T)}finally{b=nb}}
scene(10.3,{t:'Money later',d:draw2,beats:[
 {q:'disc_pv',i:true,h:'a guess before the maths',p:'All our costs are 20-year totals at 5 % real. Before we work it out, guess what a dollar paid in year 19.5 is worth to us today.',e:'PV = C / (1 + r)ᵗ',f:['?','your guess first'],n:'Prediction beat: drag and lock with Enter. The answer is 1.05^−19.5 ≈ 0.39, exact arithmetic. Why 5 % real: it stands for a data-centre real cost of capital (WACC) of about 4 to 6 %, the model default (src/smes/integrated/model.py, DISC). Rates of 3, 7 and 10 % run as sensitivities later in this scene.'},
 {i:true,h:'every coin shrinks with time',p:'Each coin is a dollar paid in its year, shrunk to what it is worth today. Drag the big coin, the second supercap bank, later and watch it shrink. Drag the rate and every coin follows.',e:'PV(t) = C · (1 + r)⁻ᵗ',f:['39¢','per $ in year 19.5'],n:'Computed live from the rate knob (LIVE.disc). Coin area is proportional to the discount factor. The second bank’s undiscounted size is the ledger’s supercap replacement PV at 5 % (LIVE.eval items.sc.replace) carried back from year 19.5; this is back-of-envelope, since the ledger may hold more than one replacement event. Moving the year here is a what-if on screen only and does not change the ledger. Caveats: salvage at the horizon is ignored here.'},
 {h:'why a later bill weighs less',p:'A dollar paid in year 19.5 is worth about 39 cents today, and the supercap buys its second bank late.',e:'PV = C / (1 + r)ᵗ',f:['39¢','today, per dollar in year 19.5'],n:'Full narration: A dollar we pay in year 19.5 is worth about 39 cents today, because we could invest the money until then. That matters here, since the supercap side has a second bank to buy late in life. This scene runs on older prices from the third audit, from before we rebuilt converter prices and markups from the bottom up, so its totals sit about $6M above the $12.6M and $11.0M headline on both sides. Back-of-envelope: 1.05^−19.5 ≈ 0.39. The 19.5-year life is the k = 1.5 bank from the wear scene. Caveats: the curve is the plain discount factor; the model also credits the value left in the equipment at the horizon.'},
 {h:'run the clock forwards',p:'Where do the 39 cents come from? Invest them at 5 % real and they compound, year by year, into exactly the dollar we owe in year 19.5.',e:'C = PV · (1 + r)ᵗ  ⇔  PV = C / (1 + r)ᵗ',f:['1.05¹⁹·⁵','≈ 2.6, so $1 later ≈ 39¢ now'],n:'Full narration: Where does the 39 cents come from? Put 39 cents in the bank at 5 % real and let it compound. Each year it grows by a twentieth, and after 19.5 years it has become exactly the dollar we owe. So a promise of $1 then and 39 cents now are the same thing to us. Back-of-envelope: 1.05^19.5 ≈ 2.59, and 1/2.59 ≈ 0.39. The staircase compounds once a year. Caveats: real rate, so inflation is already taken out.'},
 {h:'what if money cost twice as much?',p:'A prediction first. Double the rate to 10 %. The exponent multiplies the rate, so how many cents is the year-19.5 dollar worth now?',e:'PV = 1 / 1.10¹⁹·⁵ = ?',f:['?','year-19.5 dollar at 10 %'],n:'Prediction step: hold your guess; the next beat sweeps the rates.'},
 {h:'it shrinks to 16 cents',p:'It falls from 39 cents to 16, and at 3 % it holds 56 cents. Drag the rate yourself.',e:'(1.03, 1.05, 1.07, 1.10)^−19.5 ≈ 56¢, 39¢, 27¢, 16¢',f:['16¢','year-19.5 dollar at 10 %'],n:'Full narration: Before we look at the model, a prediction. If the rate doubles from 5 % to 10 %, the late bank should shrink a lot, since the exponent multiplies the rate. It does: the same dollar in year 19.5 falls from 39 cents to 16 cents, and at 3 % it holds 56 cents. A low rate therefore makes the supercap’s second bank weigh more, which is good news for SMES. Back-of-envelope: plain discount factors, rounded to the cent. Caveats: the model also credits salvage value at the horizon, which these curves leave out.'},
 {h:'cheaper money helps smes a little',p:'Cheaper money makes that second bank weigh more, so the magnet may cost more before it loses. In our best case the break-even moves from 1.65× to 2.77×.',e:'break-even magnet factor: 2.77 at 3 %, 1.65 at 10 %',f:['2.77×','best-case break-even at 3 %'],n:'Best case means $18k/kWh converter and k = 1; the central case breaks even near 0 or not at all. Full narration: So what if money were cheaper? Lower rates make that second bank count for more, and the magnet can cost more before it loses. In our best case for SMES the break-even moves from 1.65× to 2.77× the bottom-up magnet cost. On central prices it hardly moves off zero. Model results from RESULTS.md "Discount rate and horizon". Central is $12k/kWh, k 1.5; best case is $18k/kWh, k 1. Caveats: "none" means SMES does not break even even at bottom-up cost.'},
 {h:'a longer horizon barely matters',p:'And a longer life? Out to 40 years the best case only climbs to 2.64×. Time alone cannot rescue SMES. Drag the rate and horizon below.',e:'break-even at 5 %: 2.35 (20 yr), 2.45 (30 yr), 2.64 (40 yr)',f:['0.04×','central break-even, 40 yr'],n:'Full narration: And a longer life? Out to 40 years the best case only climbs from 2.35× to 2.64×, and the central case reaches 0.04×. Real magnets are built at several times their bottom-up cost, so time cannot rescue SMES on its own. Then maybe our price guesses are simply too narrow? Model results, same table. Caveats: the built-magnet fit puts a first unit at mf 13 (median) and 2.2 (5th percentile), from RESULTS.md "How far real magnets are from break-even".'}]});
})();
