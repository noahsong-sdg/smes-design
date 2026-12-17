// Scene 1.6: loads built to favor SMES. A square-wave period slider (with sound), and the break-even magnet factor
// against the wall of real built magnets. Points from studies/economics/evidence/favorable_20.log.
(()=>{
const GR='#8a908d',AX='#5b615e',JM="'JetBrains Mono',monospace";
// favorable_20.log: period s, E MJ, P MW, full cycles/yr, break-even mf ($18/m tape, supercap $12k/kWh k 1.5; 30 s: none -> 0)
const lfP=[[1,6.1,16.8,1.89e7,2.735],[3,12.1,16.8,9.22e6,1.634],[10,25.9,20.6,3.02e6,.063],[30,28.5,17.4,1.03e6,0]];
const lfMed=13.37,lfP5=2.23;// evidence/series.json first_unit_mf median and p05
const lf={per:1,lastHi:false};
const lerpLog=(j,p)=>{const l=Math.log10(p);for(let i=0;i<3;i++){const a=Math.log10(lfP[i][0]),z=Math.log10(lfP[i+1][0]);if(l<=z||i===2){const f=cl((l-a)/(z-a));return lfP[i][j]+(lfP[i+1][j]-lfP[i][j])*f}}};
function knob(a,x,w,y){return GAP.knob('lfPer',{label:'square-wave period',min:1,max:30,log:true,get:()=>lf.per,set:v=>lf.per=v,fmt:v=>v.toFixed(1)+' s',x,y,w:Math.min(w,320),a,col:O})}
function wave(T,a,x,y,w,h){const span=60,Y=v=>y+h-v*h;line([[x,y],[x,y+h],[x+w,y+h]],AX,a,1);txt('site load over 60 s',x,y-8,AX,'left',12,a);
 const pts=[];for(let i=0;i<=600;i++){const t=i/600*span,hi=((t+T)%lf.per)<lf.per/2;pts.push([x+i/600*w,Y(hi?.85:.2)])}line(pts,O,a,1.3);
 const hi=(T%lf.per)<lf.per/2;if(hi!==lf.lastHi){AUD.click(.14,hi?1400:700);lf.lastHi=hi}AUD.tone('lfW',{f:hi?220:147,g:.04,type:'square'})}
function b0(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.52),y0=H*(nw?.2:.22);knob(a,x,w,y0+8);
 wave(T,a,x,y0+60,w,H*(nw?.13:.16));const ty=y0+60+H*(nw?.13:.16)+(nw?36:40);
}
function b1(T,a){const{x,w:w0}=L(),nw=narrow(),w=nw?w0:Math.min(w0,W*.52),y0=H*(nw?.2:.22);knob(a,x,w,y0+8);
 const py=y0+58,ph=H*(nw?.3:.4),X=p=>x+Math.log10(p)/Math.log10(30)*w,Y=m=>py+ph-Math.log10(Math.max(.05,m)/.05)/Math.log10(30/.05)*ph;
 line([[x,py],[x,py+ph],[x+w,py+ph]],AX,a,1);txt('break-even mf, × bottom-up (log)',x,py-8,AX,'left',12,a);txt('square-wave period, 1 to 30 s (log)',x+w,py+ph+22,AX,'right',12,a);
 [.1,1,10].forEach(m=>txt(String(m),x-6,Y(m)+4,AX,'right',12,a,JM));
 // the wall: built magnets
 c.globalAlpha=a*.12;c.fillStyle=INK;c.fillRect(x,py,w,Y(lfP5)-py);c.globalAlpha=1;
 line([[x,Y(lfMed)],[x+w,Y(lfMed)]],INK,a*.8,1);txt('median built magnet 13.4× bottom-up',x+w,Y(lfMed)-6,INK,'right',12,a);
 line([[x,Y(lfP5)],[x+w,Y(lfP5)]],GR,a*.8,1);txt('best 5 % of builders 2.2×',x+w,Y(lfP5)+16,GR,'right',12,a);
 const cur=[];for(let i=0;i<=60;i++){const p=Math.pow(30,i/60);cur.push([X(p),Y(lerpLog(4,p))])}line(cur,G,a,1.6);
 lfP.forEach(p=>dot(X(p[0]),Y(p[4]),3.5,G,a));
 const m=lerpLog(4,lf.per),px=X(lf.per);line([[px,py],[px,py+ph]],O,a*.4,1);dot(px,Y(m),5,O,a);
 txt('needs mf < '+(m<.05?'0 (never wins)':m.toFixed(2)),x,py+ph+50,O,'left',14,a,JM)}
function draw(T){const a0=k(0,.2,.8)*(1-k(1,0,.5)),a1=k(1,.2,.8);if(a0>0)b0(T,a0);if(a1>0)b1(T,a1)}
scene(2.8,{t:'Loads built to favor SMES',d:draw,beats:[
 {h:'can we rig the game for the magnet?',p:'Supercaps won on our modelled load. Would a different load flip it? SMES likes deep, fast, endless cycling, so we hand it exactly that: lockstep training without rack capacitors, as a pure square wave. Drag the period and press s to hear it. A 1 s wave is nineteen million swings a year. These runs use older prices from the third audit.',e:'cycles per year = 3.16×10⁷ s / period',f:['1.9×10⁷','cycles / yr at 1 s'],i:true,
  n:'The cycle count is the corner figure; the swing energy at 1 s is about 6 MJ at 17 MW, at 30 s about 29 MJ at 17 MW. Computed: cycles per year from the period. Swing energy and power are interpolated in log period between the four runs in studies/economics/evidence/favorable_20.log (1, 3, 10, 30 s). Caveats: square waves are deliberately extreme, no real site runs a pure one; these runs use older prices from the third audit.'},
 {h:'and how cheap are real magnets?',p:'The green line is how expensive the magnet may get before SMES stops winning. Only the fastest waves leave any room, and even the 1 s wave needs a magnet under 2.74 times its bottom-up cost. The median magnet ever built cost about thirteen times its bottom-up estimate. These runs use older prices from the third audit, from before the cost rebuild.',e:'needed ≲ 2.7×   vs   median built ≈ 13× bottom-up',f:['2.74','best break-even mf'],i:true,
  n:'Points: break-even mf at $18/m tape, supercap $12k/kWh, k 1.5, 20 yr, from favorable_20.log (1 s 2.74, 3 s 1.63, 10 s 0.06, 30 s none, drawn at the floor); the line between them is a log-period interpolation. The wall: evidence/series.json first-unit mf, median 13.4 and p5 2.2 (fit over 34 built magnets). With $18k/kWh supercaps, k 1, the 1 s and 3 s waves exceed 5. Caveats: the built-magnet fit is mostly low-temperature magnets.'}]});
})();
