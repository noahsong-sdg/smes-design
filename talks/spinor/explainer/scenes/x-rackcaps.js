// Scene 5.8: storage in the racks instead of (or alongside) a central buffer.
(()=>{
const AX='#5b615e',GR='#8a908d',fs=13;
// 6-shelf adoption curve: facility energy swing, MJ (rackcaps.md §1)
function rcS(){const n=narrow();if(n)return{n,x:20,y:H*.2,w:W-40,h:H*.4};const x=Math.max(40,W*.06);return{n,x,y:H*.18,w:Math.min(W-500-x-30,W*.6),h:H*.7}}
function rcVig(s,a){glow(s.x+s.w*.5,s.y+s.h*.45,Math.max(s.w,s.h)*.75,'rgba(150,175,165,.07)',a)}
const ADO=[[0,19.7],[.25,12.3],[.5,7.9],[.75,4.9],[1,3.8]];
// live: rack cost = 6 shelves × 168 racks × price × 1.56 (contingency and BOP), the rackcaps.md formula; it reproduces
// $12.5M / $23.5M / $47M at $8k / 15k / 30k. Replacement sets = ceil(20 yr / life), life = rated cycles / 3×10⁵ a year.
const RC={p:15,cyc:3e5,fit:.5};const rcCost=p=>6*168*p*1e3*1.56/1e6,rcLife=()=>RC.cyc/3e5,rcSets=()=>Math.ceil(20/rcLife()-1e-9);
const ALLf=()=>[['facility supercap',17.8],['racks, $'+RC.p.toFixed(1)+'k shelf',rcCost(RC.p)],['same, with '+(rcSets()-1)+' replacement sets',rcCost(RC.p)*rcSets()]];
function rcHall(x0,w,y0,hh,fit,T,a,n){
 // 168 racks as a 14 × 12 isometric hall; fitted racks drawn in the accent
 const cols=14,rows=12,gw=n?w*.92:w*.86,dx=gw/(cols+rows),dy=dx*.5,rh=dx*1.3,cx=x0+rows*dx+(n?0:10),top=y0+rh+6;
 const P=(i,j,h)=>[cx+(i-j)*dx,top+(i+j)*dy-h];
 {const [fx,fy]=P((cols-1)/2,(rows-1)/2,0);c.globalAlpha=a*.6;c.fillStyle='rgba(170,190,180,.08)';c.beginPath();c.ellipse(fx,fy+dy*2,gw*.55,gw*.22,0,0,6.283);c.fill();c.globalAlpha=1}
 for(let s=0;s<cols+rows-1;s++)for(let i=0;i<cols;i++){const j=s-i;if(j<0||j>=rows)continue;
  const f=hs(i*rows+j)<fit,col=f?G:INK,al=a*(f?.95:.55)*(.8+.2*Math.sin(T*.9-(i+j)*.35)),u=.42;
  const A=P(i-u,j-u,0),B_=P(i+u,j-u,0),C=P(i+u,j+u,0),D_=P(i-u,j+u,0),A2=P(i-u,j-u,rh),B2=P(i+u,j-u,rh),C2=P(i+u,j+u,rh),D2=P(i-u,j+u,rh);
  c.globalAlpha=Math.min(1,a);c.fillStyle='#000';c.beginPath();[D_,C,B_,B2,A2,D2].forEach((p,k_)=>k_?c.lineTo(p[0],p[1]):c.moveTo(p[0],p[1]));c.closePath();c.fill();c.globalAlpha=1;
  line([D2,C2,B2,A2,D2],col,Math.min(1,al*1.25),1.2);line([D2,D_,C,B_,B2],col,al,1);line([C2,C],col,al,1)}
 return n?P(cols-1,rows-1,0):P(cols-1,0,rh)}
// beat 2: where 0.37 MJ comes from, and which wiggles it can eat
function rcSum(T,n,x0,w,y0,y1,hh,px,pw){
 const terms=[['65 J','per GPU'],['× 11,389','GPUs'],['× 50 %','usable'],['= 0.37 MJ','in the hall']],gap=n?(w-10)/2:pw/4,gy0=y0+(n?14:24),sz=n?13:17,gs=n?14:22;
 terms.forEach(([v,u],i)=>{const a=k(1,.2+i*.6,.9+i*.6),x=px-(n?20:0)+(n?i%2:i)*gap,yy=gy0+(n?Math.floor(i/2)*(gs+44):0),gx=x+gs*.6;
  // glyph: a capacitor, a block of GPUs, a half-full gauge, the summed energy
  if(i===0){line([[gx-gs*.5,yy-gs*.35],[gx+gs*.5,yy-gs*.35]],INK,a,2);line([[gx-gs*.5,yy-gs*.05],[gx+gs*.5,yy-gs*.05]],INK,a,2);line([[gx,yy-gs*.35],[gx,yy-gs*.75]],GR,a,1);line([[gx,yy-gs*.05],[gx,yy+gs*.3]],GR,a,1)}
  if(i===1)for(let q=0;q<16;q++)dot(gx-gs*.5+(q%4)*gs/3,yy-gs*.7+Math.floor(q/4)*gs/3,1.6,INK,a*(.5+.5*hs(q)));
  if(i===2){c.globalAlpha=a;c.strokeStyle=INK;c.lineWidth=1;c.strokeRect(gx-gs*.25,yy-gs*.8,gs*.5,gs*1.1);c.fillStyle=G;c.globalAlpha=a*.6;c.fillRect(gx-gs*.25+1,yy-gs*.25,gs*.5-2,gs*.55-1);c.globalAlpha=1}
  if(i===3){glow(gx,yy-gs*.2,gs*1.4,'rgba(61,255,154,.4)',a*(.8+.2*Math.sin(T*1.3)));dot(gx,yy-gs*.2,3,G,a)}
  const ty=yy+gs*.95+(n?12:18);txt(v,x,ty,i===3?G:INK,'left',sz,a,"'Michroma',sans-serif");if(u)txt(u,x,ty+(n?16:20),GR,'left',13,a)});
 // load with fast edges, then the same load after the rack filter; the filter eats only the fast part
 const fa=k(1,2.6,3.8),wy=y0+hh*(n?.64:.46),wy2=y0+hh*(n?.92:.74),amp=hh*.06;
 const sig=(x,fast)=>Math.sin(x*1.3+T*.8)*.7+fast*(.35*Math.sin(x*23+T*9)+.2*Math.sin(x*41-T*13));
 const P=(yy,f)=>{const q=[];for(let i=0;i<=200;i++){const u=i/200;q.push([px+u*pw,yy-sig(u*12,f)*amp])}return q};
 line(P(wy,1),INK,fa*.8,1);txt('rack load',px,wy-amp*2.1,GR,'left',13,fa);
 const fb=k(1,3.6,4.8);line(P(wy2,1-fb),G,fa,1.4);txt('after the shelf capacitors',px,wy2-amp*2.1,G,'left',13,fa);
 arrow(px+pw*.5,wy+amp*1.4,px+pw*.5,wy2-amp*1.9,AX,fb,1);
 // frequency strip: shaded band above the 8.5 Hz corner
 if(n)return;const sy=y1-6,X=f=>px+pw*(Math.log10(f)+1)/3,ca=k(1,4.4,5.4);line([[px,sy],[px+pw,sy]],AX,ca,1);
 [[.1,'0.1'],[1,'1'],[10,'10'],[100,'100 Hz']].forEach(([f,s])=>{line([[X(f),sy],[X(f),sy+4]],AX,ca,1);txt(s,X(f),sy+18,AX,'center',13,ca)});
 c.globalAlpha=ca*.25;c.fillStyle=G;c.fillRect(X(8.5),sy-14,px+pw-X(8.5),14);c.globalAlpha=1;
 txt('absorbed above 8.5 Hz',X(8.5),sy-20,G,'left',13,ca)}
// beat 3: how many shelves a rack needs. shelves stack one by one, a power bar fills toward the 110 kW rack swing
function rcShelf(T,n,x0,w,y0,y1,hh){const rx=x0+(n?10:40),rw=n?90:170,sh=Math.min(n?34:60,(hh-20)/7),by=y0+8+sh*6;
 line([[rx-6,y0],[rx-6,by+sh],[rx+rw+6,by+sh],[rx+rw+6,y0]],'#5b615e',1,1);
 for(let i=0;i<6;i++){const a=k(2,.3+i*.35,.7+i*.35),y=by-i*sh;
  c.globalAlpha=a;c.fillStyle='#0b0e0d';c.fillRect(rx,y+3,rw,sh-6);c.globalAlpha=a*.9;c.strokeStyle=i<5?INK:G;c.lineWidth=1;c.strokeRect(rx,y+3,rw,sh-6);c.globalAlpha=1;line([[rx,y+3],[rx+rw,y+3]],i<5?INK:G,a,1.8);
  for(let q=0;q<6;q++)dot(rx+10+q*(rw-20)/5,y+sh/2,2,G,a*(.5+.5*Math.sin(T*2+q+i)))}
 txt('one rack, 6 shelves',rx,y0-12,GR,'left',13,k(2,0,.6));
 const px=rx+rw+(n?30:70),pw=n?w-(px-x0)-10:w-(px-x0)-20,pp=Math.min(6,Math.floor(cl((tb-.3)/2.1)*6+.001)),py=y0+hh*.35,P=v=>px+pw*v/130;
 line([[px,py+30],[px+pw,py+30]],'#5b615e',1,1);[0,60,120].forEach(v=>txt(v,P(v),py+48,'#5b615e','center',13,1));txt('kW',px+pw,py+66,'#5b615e','right',13,1);
 c.globalAlpha=.85;c.fillStyle=G;c.fillRect(px,py,P(20*pp)-px,22);c.globalAlpha=1;
 line([[P(110),py-14],[P(110),py+30]],INK,1,1.2);txt('rack swing 110 kW',P(110),n?py-8:py-20,INK,n?'right':'center',13,k(2,.2,1));
 txt(pp+' × 20 kW = '+20*pp+' kW',px,n?py-34:py-58,G,'left',n?13:17,1,"'Michroma',sans-serif");if(pp>=6)glow(P(120),py+11,n?20:32,'rgba(61,255,154,.35)',.7+.3*Math.sin(T*1.4))}
// beat 6: why a shelf wears out fast. a cycle counter races, two rated-life marks sit on a log scale
function rcWear(T,n,x0,w,y0,y1,hh,px,pw){const X=lg=>px+pw*(lg-4)/3,ay=y0+hh*.55,a=k(5,0,1);
 txt('cycles on one shelf (log)',px,y0-14,INK,'left',13,a);
 line([[px,ay],[px+pw,ay]],'#5b615e',a,1);[[4,'10⁴'],[5,'10⁵'],[6,'10⁶'],[7,'10⁷']].forEach(([v,s_])=>{line([[X(v),ay],[X(v),ay+4]],'#5b615e',a,1);txt(s_,X(v),ay+18,'#5b615e','center',13,a)});
 c.globalAlpha=a*.2;c.fillStyle=GR;c.fillRect(X(5),ay-26,X(6)-X(5),26);c.globalAlpha=1;txt('rated life',X(5.5),ay-34,GR,'center',13,a);
 // the counter: one year of service runs past 3 × 10⁵
 const yr=k(5,.6,3.6),lg=4+yr*(Math.log10(3e5)-4);dot(X(lg),ay,4,G,a);line([[px,ay],[X(lg),ay]],G,a,2);
 txt('one year: 3 × 10⁵',X(lg),ay+50,G,'center',n?13:15,k(5,3,4),"'Michroma',sans-serif")}
function draw(T){
 const S_=rcS(),n=S_.n,x0=S_.x,w=S_.w,y0=S_.y+(n?30:46),y1=S_.y+S_.h-(n?30:46),hh=y1-y0,px=x0+(n?30:56),pw=w-(n?40:70);rcVig(S_,1);
 const lab=(s,x,y,tx,ty,al,col=G,aa=1)=>{line([[x,y],[tx,ty]],AX,aa,1);txt(s,tx+(al==='left'?4:-4),ty+4,col,al,fs,aa)};
 if(b===0){const a=k(0,0,1.4);const [hx,hy]=rcHall(x0,w,y0,hh,0,T,a,n);
  lab('168 racks, 4.7 kJ of capacitors each',hx,hy,n?x0:hx+30,n?y0-14:hy-30,'left',INK,k(0,1,2));return}
 if(b===1){rcSum(T,n,x0,w,y0,y1,hh,px,pw);return}
 if(b===2){rcShelf(T,n,x0,w,y0,y1,hh);return}
 if(b===5){rcWear(T,n,x0,w,y0,y1,hh,px,pw);return}
 if(b===3){
  const a=k(3,0,1),Y=v=>y1-hh*.85*v/22,X=f=>px+pw*f,t=cl(tb/2.4);
  txt(n?'facility swing left, 6 shelves per rack':'facility energy swing left over as racks get 6 shelves each',px,y0-14,INK,'left',fs,a);
  line([[px,y0],[px,y1],[px+pw,y1]],AX,a,1);txt('MJ',px+4,y0+2,AX,'left',fs,a);txt('share of racks fitted (%)',px+pw,y1+34,AX,'right',fs,a);
  [0,10,20].forEach(v=>txt(v,px-8,Y(v)+4,AX,'right',fs,a));[0,25,50,75,100].forEach(v=>txt(v,X(v/100),y1+18,AX,'center',fs,a));
  const pts=[];for(let i=0;i<=60;i++){const f=i/60;if(f>t)break;let j=0;while(j<ADO.length-2&&ADO[j+1][0]<f)j++;const u=(f-ADO[j][0])/(ADO[j+1][0]-ADO[j][0]);pts.push([X(f),Y(mix(ADO[j][1],ADO[j+1][1],u))])}
  if(pts.length>1)line(pts,G,1,1.8);ADO.forEach(([f,e])=>{if(f<=t+1e-6)dot(X(f),Y(e),3,G,1)});
  dot(X(0),Y(20.2),3,GR,a);lab('no rack storage: 20.2 MJ',X(0),Y(20.2),X(0)+30,Y(21.5),'left',GR,a);
  return}
 if(b===4){
  const ALL=ALLf(),a=k(4,0,1),lo=0,hi=Math.max(50,Math.ceil(ALL[2][1]/50)*50),Xv=v=>px+pw*v/hi,top=y0+4,rh=(hh-30)/ALL.length,py=top+rh*ALL.length+6;
  txt('20-year cost of smoothing all 20 MW ($M, older prices from the third audit)',px,y0-14,INK,'left',fs,a);
  ALL.forEach(([nm,v],i)=>{const t=k(4,.3+i*.3,1.1+i*.3),yy=top+rh*(i+.5);txt(nm,px,yy-10,GR,'left',fs,a);
   c.globalAlpha=t;c.fillStyle=i===0?G:'#8a908d';c.fillRect(px,yy-3,Xv(v*t)-px,7);c.globalAlpha=1;txt(v.toFixed(1),Xv(v*t)+6,yy+5,i===0?G:INK,'left',fs,t)});
  line([[px,py],[px+pw,py]],AX,a,1);[0,.25,.5,.75,1].forEach(f=>txt(Math.round(hi*f),Xv(hi*f),py+18,AX,'center',fs,a));
  const be=17.8/rcCost(1);GAP.knob('rc_p',{x:px,y:py+58,w:n?pw:pw*.46,label:'shelf price',min:4,max:30,get:()=>RC.p,set:v=>RC.p=v,fmt:v=>'$'+v.toFixed(1)+'k',a,col:G});
  GAP.knob('rc_c',{x:n?px:px+pw*.54,y:n?py+100:py+58,w:n?pw:pw*.46,label:'rated cycles',min:1e5,max:3e6,log:true,get:()=>RC.cyc,set:v=>RC.cyc=v,fmt:v=>(v/1e5).toFixed(1)+'×10⁵',a,col:G});
  txt('break-even before wear: $'+be.toFixed(1)+'k per shelf · life '+rcLife().toFixed(1)+' yr',px,n?py+136:py+96,GR,'left',fs,a,"'JetBrains Mono',monospace");
  return}
 // beat 4: complement. Hall with ~1 shelf on some racks plus a central store
 const a=k(6,0,1.4),[hx,hy]=rcHall(x0,w*.85,y0,hh,RC.fit,T,a,n),sx=x0+w*(n?.9:.88),sy=y0+hh*.5,sh=1-.15*RC.fit;
 c.globalAlpha=a;c.strokeStyle=INK;c.lineWidth=1.4;c.beginPath();c.ellipse(sx,sy,(n?14:20)*Math.sqrt(sh),(n?22:30)*Math.sqrt(sh),0,0,6.283);c.stroke();c.globalAlpha=1;
 txt('central store '+Math.round(10*RC.fit)+' to '+Math.round(20*RC.fit)+' % smaller',sx+(n?14:20),sy+(n?42:54),G,'right',13,k(6,1,2));
 GAP.knob('rc_fit',{x:px,y:y1+20,w:n?pw:pw*.5,label:'racks with one shelf',min:0,max:1,get:()=>RC.fit,set:v=>RC.fit=v,fmt:v=>Math.round(v*100)+' %',a,col:G});}
function draw2(T){const nb=b;if(nb===2){const S_=rcS();PRED.ask('rack_shelves',{q:'A 20 kW shelf, a rack that swings 110 kW. How many shelves per rack?',unit:'',min:1,max:12,truth:6,fmt:v=>String(Math.round(v)),x:S_.x+(S_.n?0:40),y:S_.y+S_.h*.45,w:S_.n?S_.w-90:320});return}
 b=nb>2?nb-1:nb;try{draw(T);if(nb===3&&PRED.get('rack_shelves')){const S_=rcS();PRED.reveal('rack_shelves',S_.x+(S_.n?10:40),S_.y+S_.h-(S_.n?10:20),{w:S_.n?S_.w-20:300,a:k(2,2.6,3.2)})}}finally{b=nb}}
scene(10.75,{t:'Capacitors in the racks',d:draw2,beats:[
 {h:'could the racks smooth themselves?',p:'Every GPU power shelf already carries capacitors, about 65 J per GPU. Across our 168 racks that is only 0.37 MJ usable, which trims the facility supercap by 4 %.',e:'18 J per kW of IT load',f:['0.37 MJ','usable'],n:'That is enough to soak up edges faster than about 8 Hz, and the facility supercap drops from $17.80M to $17.02M (older prices from the third audit). This scene runs on older prices from the third audit, from before we rebuilt converter prices and markups from the bottom up, so its totals sit about $6M above the $12.6M and $11.0M headline on both sides. rackcaps.md: 65 J/GPU (sourced, NVIDIA GB300 blog); 50 % usable is judgement; filter modelled as a low-pass with an 8.5 Hz corner. The hall drawing is schematic (14 × 12 = 168 racks).'},
 {h:'where the 0.37 MJ comes from',p:'Each GPU shelf holds 65 J, we have 11,389 GPUs, and we can use half: 0.37 MJ, a one-tonne car at 100 km/h. It only eats wiggles faster than 8.5 Hz.',e:'E = 65 J × 11,389 × 0.5 ≈ 0.37 MJ   ⇒   f꜀ ≈ 8.5 Hz',f:['8.5 Hz','filter corner'],n:'That energy is spread over a whole hall. Pushed through as a low-pass filter, it only has room for fast wiggles, and the slow swing that SMES was sized for passes straight through. rackcaps.md: 65 J/GPU sourced; 50 % usable is judgement; the corner is the lowest one whose energy swing fits in 0.37 MJ on the central trace. The car comparison is back-of-envelope (½ × 1000 kg × (27.8 m/s)² ≈ 0.39 MJ). Caveats: the waveforms are drawn for illustration.'},
 {q:'rack_shelves',i:true,h:'how many shelves?',p:'What if we put real storage in each rack? A lithium-ion capacitor shelf pushes 20 kW and a rack swings by about 110 kW. Guess how many shelves one rack needs.',e:'n = ⌈P_swing / P_shelf⌉',f:['?','your guess first'],n:'Prediction beat. Lock with Enter. Shelf rating and rack swing from rackcaps.md §1.'},
 {h:'six shelves per rack',p:'110 kW divided by 20 kW is 5.5, and shelves come whole, so each rack needs six.',e:'n = ⌈110 kW / 20 kW⌉ = ⌈5.5⌉ = 6',f:['6','shelves per rack'],n:'Five shelves fall just short at 100 kW, so we need a sixth. That is six shelves in each of 168 racks, about a thousand shelves for the hall. rackcaps.md §1: Delta shelf ratings 20 kW, 300 kJ are sourced; the 110 kW rack swing is from the central trace. 6 × 168 = 1,008 is arithmetic. Caveats: the rack drawing is schematic.'},
 {h:'add real shelves and the swing melts',p:'Fit six shelves to every rack and the facility swing falls from 20 MJ to under 4 MJ. At that point we barely need a central store at all.',e:'6 × 20 kW ≥ 110 kW',f:['3.8 MJ','left over'],n:'rackcaps.md §1, central trace. Delta shelf ratings are sourced (300 kJ, 20 kW). Caveats: racks are assumed in phase, so adoption blends linearly; the rack store is an ideal low-pass.'},
 {h:'so why not put it all in the racks?',p:'It wins on paper only if a shelf costs under about $11k, and nobody publishes a price. Drag the price and the rated cycles; the replacement sets are what finish it off.',e:'cost = 6 × 168 × price × 1.56',f:['~$11k','break-even shelf price'],n:'The next beat shows why a shelf needs replacing every few months to three years. rackcaps.md §2: 6 shelves × 168 racks with ×1.56 contingency and BOP, before any replacements, so the rack bars are a lower bound. Live: the bars use that formula (6 × 168 × price × 1.56), and the third bar multiplies by ceil(20 yr / life), undiscounted, with life = rated cycles / cycles per year (next beat). rackcaps.md quotes break-even about $10.5k; the plain ratio $17.8M (facility supercap, older prices) / $1.57M per $1k gives about $11.3k, and the workstream does not say where the difference comes from. Caveats: shelf prices ($8–30k) are guesses; LIC cycle life is judgement.'},
 {h:'a shelf that wears out in months',p:'A shelf carrying the full rack swing sees about 3 × 10⁵ cycles a year against a rated 10⁵ to 10⁶, so it lasts four months to three years.',e:'life = N_rated / N_per year ≈ 0.3–3 yr',f:['0.3–3 yr','shelf life'],n:'Your own rated-cycles setting from the previous beat sets the life: life = rated cycles / 3 × 10⁵ per year. Over twenty years we would replace every shelf many times, and that alone sinks the all-in-the-racks plan. rackcaps.md §2: the cycle count and rated range are from the workstream; LIC cycle life is judgement there. Caveats: real cycles are shallow and would wear less per cycle, which the next steps of that study would need to test.'},
 {h:'racks help the central store',p:'The likely build is zero or one shelf per rack. Drag the share of racks with one shelf: at full fit the central store is 10 to 20 % smaller, and the SMES verdict stays where it was.',e:'facility store × 0.8 to 0.9',f:['$0.8–1.2M','SMES edge at 1 s'],n:'SMES still loses on the typical trace and still wins on deep 1 s lockstep swings, by about $1M. rackcaps.md findings 2 and 4: at mf 1× bottom-up with $18/m tape, SMES wins the 1 s lockstep trace by $1.2M, $1.1M and $0.8M with none, PSU and 1-shelf racks. The fitted share of racks drawn is schematic.'}]});
})();
