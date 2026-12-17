// Scene -2: the cold open. Full-screen modelled S1 site trace (SIM.trace, 50 Hz window), audible once sound is on.
// The caption holds back for 4 s (beat flag hold:4, handled by core), then the deck moves on to the drag-the-swing opener.
// A click starts the sound (core has no click-to-begin, so the beat is interactive and this scene takes the click).
// The trace clock is aligned so the first drop lands 1.5 s in, and again 1.5 s after the sound starts.
(()=>{
let tr=null,lastI=-1,cliffT=-9,cliffAt=0,adv=false,off=null,t0=0,wasOn=false;
const WIN=8; // seconds of trace on screen
scene(-2,{t:'',d(T){
 if(!tr)tr=SIM.trace('S1');
 // first cliff of the high-rate window, so the opening drop is guaranteed to land on screen and on the speaker
 if(tr&&off===null){off=0;for(let i=4;i<tr.hi.length;i++)if(tr.hi[i]-tr.hi[i-4]<-2.5){off=i/tr.hi_hz-1.5;break}}
 if(tb<.05){t0=0;adv=false}
 if(M.click){M.click=null;if(!AUD.on)AUD.toggle(true);else go(1)}
 if(AUD.on&&!wasOn){t0=tb;cliffT=-9}wasOn=AUD.on;
 const tl=tb-t0;const nw=narrow(),x0=nw?16:W*.06,x1=W-(nw?16:W*.06),y0=H*(nw?.16:.14),y1=H*(nw?.56:.66);
 const lo=0,hi=22,Y=p=>y1-(p-lo)/(hi-lo)*(y1-y0);
 // pull back: after 8.5 s the trace shrinks toward the centre and fades; at 10 s we move on to the opener
 const pull=ease(cl((tl-8.5)/1.5)),sc=1-.85*pull,cx=W/2,cy=H*.5;
 c.save();c.translate(cx,cy);c.scale(sc,sc);c.translate(-cx,-cy);c.globalAlpha=1;
 if(!tr){txt('trace data missing (live/traces.js)',x0,H/2,Rd,'left',14);c.restore();return}
 const span=tr.hi.length/tr.hi_hz,now=(((tl+off)%span)+span)%span,a=1-pull;
 // grid and axis
 for(const p of[0,10,20]){line([[x0,Y(p)],[x1,Y(p)]],'#1c201e',a,1);txt(p+' MW',x0,Y(p)-5,D,'left',11,a*.8,"'JetBrains Mono',monospace")}
 // the trace: last WIN seconds, newest at the right edge
 const pts=[],n=Math.ceil(WIN*tr.hi_hz);for(let i=0;i<=n;i++){const t=now-WIN+i/tr.hi_hz,tt=((t%span)+span)%span;pts.push([x0+(i/n)*(x1-x0),Y(tr.atHi(tt))])}
 c.globalAlpha=a*.12;c.fillStyle=G;c.beginPath();c.moveTo(x0,y1);pts.forEach(p=>c.lineTo(p[0],p[1]));c.lineTo(x1,y1);c.fill();c.globalAlpha=1;
 line(pts,G,a,nw?1.6:2);const P=tr.atHi(now);dot(x1,Y(P),4,INK,a);glow(x1,Y(P),26,'rgba(61,255,154,.5)',a*.7);
 // detect each iteration's cliff (a fast drop) for the thud and the −10 MW mark
 const i=Math.floor(now*tr.hi_hz);if(i!==lastI){const dp=tr.hi[i]-tr.hi[(i-4+tr.hi.length)%tr.hi.length];if(dp<-2.5&&T-cliffT>1){cliffT=T;cliffAt=now;AUD.thud(.35);if(AUD.on)AUD.buzz(30)}lastI=i}
 const ago=now-cliffAt;if(ago>=0&&ago<WIN&&T-cliffT<2.2){const cxp=x1-(ago/WIN)*(x1-x0);txt('−10 MW',cxp+8,Y(8),Rd,'left',13,a*(1-(T-cliffT)/2.2),"'JetBrains Mono',monospace")}
 AUD.tone('open',{f:45+4*P,g:.05,type:'sawtooth'});AUD.noise('openhiss',{g:.012*P/20,f:300+40*P,q:.8});
 txt(nw?'modelled site trace S1':tr.label,x0,y1+(nw?22:28),D,'left',11,a,"'JetBrains Mono',monospace");
 c.restore();
 if(!AUD.on)txt('click or press s to hear it',W-(nw?16:56),nw?52:44,G,'right',12,(.55+.35*Math.sin(T*2.4))*(1-pull),"'JetBrains Mono',monospace");
 if(tl>10&&!adv&&SC[s].key===-2&&STATE.mode!=='pitch'){adv=true;go(1)}
},beats:[
 {hold:4,i:true,h:'',p:'This is one AI training site. Something has to absorb that.',e:'',f:['',''],n:'Cold open. Modelled site trace S1 (one big synchronised job) from the deck’s scenario generator, 50 Hz window. Each training iteration drops about 10 MW in a fraction of a second. Sound starts on the first click or the s key; the trace clock restarts then so the first drop is heard. Caveats: this is a modelled scenario; no measured trace is shown.'}]});
})();
