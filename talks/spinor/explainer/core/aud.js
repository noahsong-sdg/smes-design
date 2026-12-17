// AUD: Web Audio, muted until the reader presses `s` (or clicks the speaker). Voices are keyed by id; a scene
// calls AUD.tone/noise every frame it wants sound, and core calls AUD.quiet() each frame to fade the rest.
(function(){
const V=new Map();let ctx=null,master=null,frameN=0;
const A={ctx:null,master:null,on:false};
function boot(){if(ctx)return;const AC=window.AudioContext||window.webkitAudioContext;if(!AC)return;
 ctx=new AC();master=ctx.createGain();master.gain.value=0;
 const comp=ctx.createDynamicsCompressor();comp.threshold.value=-18;comp.knee.value=12;comp.ratio.value=4;comp.attack.value=.005;comp.release.value=.2;
 master.connect(comp);comp.connect(ctx.destination);A.ctx=ctx;A.master=master;A.comp=comp}
const now=()=>ctx.currentTime,cl01=x=>Math.max(0,Math.min(1,x));
function noiseBuf(){if(A._nb)return A._nb;const n=ctx.sampleRate*2,b=ctx.createBuffer(1,n,ctx.sampleRate),d=b.getChannelData(0);
 for(let i=0;i<n;i++)d[i]=Math.random()*2-1;return A._nb=b}
function panner(p){const pn=ctx.createStereoPanner?ctx.createStereoPanner():ctx.createGain();if(pn.pan)pn.pan.value=p||0;pn.connect(master);return pn}
A.toggle=on=>{boot();if(!ctx)return;A.on=on===undefined?!A.on:!!on;if(ctx.state==='suspended')ctx.resume();
 master.gain.setTargetAtTime(A.on?.5:0,now(),.05);paint()};
// tone(id,{f,g,type,pan}): persistent oscillator voice. f Hz, g 0..1 gain. Smoothly follows f and g.
// Below 110 Hz a 2f partial is mixed in so laptop speakers still carry the pitch.
const LOWF=110;
A.tone=(id,o={})=>{if(!A.on)return;let v=V.get(id);
 if(!v){const osc=ctx.createOscillator(),o2=ctx.createOscillator(),g2=ctx.createGain(),g=ctx.createGain(),pn=panner(o.pan);osc.type=o.type||'sine';osc.frequency.value=o.f||220;
  o2.type='sine';o2.frequency.value=2*(o.f||220);g2.gain.value=0;g.gain.value=0;
  osc.connect(g);o2.connect(g2);g2.connect(g);g.connect(pn);osc.start();o2.start();v={osc,o2,g2,g,pn,src:osc,src2:o2};V.set(id,v)}
 v.seen=frameN;const t=now();if(o.f!=null){const f=Math.max(1,o.f);v.osc.frequency.setTargetAtTime(f,t,.03);v.o2.frequency.setTargetAtTime(2*f,t,.03);
  v.g2.gain.setTargetAtTime(f<LOWF?cl01((LOWF-f)/30)*.9:0,t,.05)}v.g.gain.setTargetAtTime(Math.max(0,o.g??.1),t,.04);
 if(o.pan!=null&&v.pn.pan)v.pn.pan.setTargetAtTime(o.pan,t,.05);if(o.type&&v.osc.type!==o.type)v.osc.type=o.type};
// noise(id,{g,f,q}): persistent band-passed noise voice (f centre Hz, q resonance).
A.noise=(id,o={})=>{if(!A.on)return;let v=V.get(id);
 if(!v){const s=ctx.createBufferSource(),bq=ctx.createBiquadFilter(),g=ctx.createGain(),pn=panner(o.pan);s.buffer=noiseBuf();s.loop=true;bq.type='bandpass';
  bq.frequency.value=o.f||800;bq.Q.value=o.q||1;g.gain.value=0;s.connect(bq);bq.connect(g);g.connect(pn);s.start();v={bq,g,pn,src:s};V.set(id,v)}
 v.seen=frameN;const t=now();v.g.gain.setTargetAtTime(Math.max(0,o.g??.1),t,.04);if(o.f!=null)v.bq.frequency.setTargetAtTime(o.f,t,.03);if(o.q!=null)v.bq.Q.setTargetAtTime(o.q,t,.05)};
// quiet(): fade and stop every voice not touched since the previous quiet(). Core calls it once per frame.
// The fade time constant (0.15 s) matches the 500 ms visual crossfade.
A.quiet=()=>{if(ctx){const t=now();for(const[id,v]of V)if(v.seen!==frameN){v.g.gain.cancelScheduledValues(t);v.g.gain.setTargetAtTime(0,t,.15);try{v.src.stop(t+.9);v.src2&&v.src2.stop(t+.9)}catch(e){}V.delete(id)}}frameN++};
function blip(f0,f1,dur,g,type){if(!A.on)return;const t=now(),o=ctx.createOscillator(),e=ctx.createGain();o.type=type||'sine';
 o.frequency.setValueAtTime(f0,t);o.frequency.exponentialRampToValueAtTime(Math.max(1,f1),t+dur);e.gain.setValueAtTime(g,t);e.gain.exponentialRampToValueAtTime(1e-4,t+dur);
 o.connect(e);e.connect(master);o.start(t);o.stop(t+dur+.02)}
function burst(dur,g,f,type){if(!A.on)return;const t=now(),s=ctx.createBufferSource(),bq=ctx.createBiquadFilter(),e=ctx.createGain();s.buffer=noiseBuf();
 bq.type=type||'highpass';bq.frequency.value=f;e.gain.setValueAtTime(g,t);e.gain.exponentialRampToValueAtTime(1e-4,t+dur);s.connect(bq);bq.connect(e);e.connect(master);s.start(t,Math.random());s.stop(t+dur+.02)}
A.click=(g=.15,f=1800)=>blip(f,f*.5,.03,g);
A.thud=(g=.5)=>{blip(110,38,.35,g);burst(.08,g*.3,300,'lowpass')};
A.crack=(g=.4)=>{burst(.18,g,2500);blip(900,120,.12,g*.3,'square')};
// whoosh(speed=1): one-shot filtered-noise sweep for act transits. speed>1 is shorter and brighter.
A.whoosh=(speed=1)=>{if(!A.on)return;const sp=Math.max(.3,Math.min(3,speed||1)),dur=1.6/sp,t=now(),s=ctx.createBufferSource(),bq=ctx.createBiquadFilter(),e=ctx.createGain();
 s.buffer=noiseBuf();bq.type='bandpass';bq.Q.value=1.4;bq.frequency.setValueAtTime(250,t);bq.frequency.exponentialRampToValueAtTime(2400*sp,t+dur*.55);bq.frequency.exponentialRampToValueAtTime(400,t+dur);
 e.gain.setValueAtTime(1e-4,t);e.gain.exponentialRampToValueAtTime(.35,t+dur*.5);e.gain.exponentialRampToValueAtTime(1e-4,t+dur);s.connect(bq);bq.connect(e);e.connect(master);s.start(t,Math.random());s.stop(t+dur+.05)};
A.buzz=ms=>{try{navigator.vibrate&&navigator.vibrate(ms)}catch(e){}};
// speaker icon, top right
const btn=document.createElement('button');btn.id='audbtn';btn.title='sound (s)';btn.setAttribute('aria-label','toggle sound');
btn.style.cssText='position:fixed;z-index:6;top:8px;right:12px;width:26px;height:22px;background:none;border:0;padding:0;cursor:pointer;color:#8a908d';
function paint(){btn.innerHTML=`<svg viewBox="0 0 24 20" width="22" height="18" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M3 7h4l5-4v14l-5-4H3z"/>${A.on?'<path d="M15 6.5c1.6 2 1.6 5 0 7M18 4c3 3.2 3 8.8 0 12"/>':'<path d="M16 7l6 6M22 7l-6 6"/>'}</svg>`;btn.style.color=A.on?'#3dff9a':'#8a908d'}
btn.addEventListener('click',e=>{e.stopPropagation();A.toggle()});
(document.body?Promise.resolve():new Promise(r=>addEventListener('DOMContentLoaded',r))).then(()=>{document.body.append(btn);paint()});
window.AUD=A;
})();
