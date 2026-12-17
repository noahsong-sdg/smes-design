// GAP: a small footer meter with the live SMES minus supercap gap (LIVE.rel().gap), shown from act I scene 2 on.
// It flashes when the value changes. GAP.knob draws a canvas slider bound to any getter/setter (usually LIVE.set).
(function(){
const el=document.createElement('div');el.id='gapm';
el.innerHTML='<small>SMES − supercap</small><b></b>';
const st=document.createElement('style');st.textContent=`
#gapm{position:fixed;z-index:3;bottom:16px;left:50%;transform:translateX(-50%);display:none;align-items:baseline;gap:10px;pointer-events:none;font:400 12px 'JetBrains Mono',monospace;color:#8a908d;letter-spacing:.04em}
#gapm.on{display:flex}#gapm b{font:400 15px Michroma,sans-serif;letter-spacing:0;color:#c3c9c6;font-variant-numeric:tabular-nums;transition:color .6s,text-shadow .6s}
#gapm b.win{color:#3dff9a}#gapm.fl b{color:#fff;text-shadow:0 0 10px #3dff9a;transition:none}#gapm.q b{color:#8a908d}
#gapm i{font-style:normal;color:#ff8a3d}
#gapm{pointer-events:auto;cursor:pointer}#gapm:hover b{text-decoration:underline dotted #5b615e}
#gapl{position:fixed;z-index:8;bottom:44px;left:50%;transform:translateX(-50%);display:none;min-width:340px;max-width:min(560px,calc(100vw - 32px));background:#050606;border:1px solid #2a2e2c;padding:12px 16px;font:400 12px 'JetBrains Mono',monospace;color:#c3c9c6}
#gapl.on{display:block}#gapl small{display:block;color:#8a908d;letter-spacing:.1em;text-transform:uppercase;margin-bottom:6px}
#gapl div{display:flex;justify-content:space-between;gap:14px;padding:2px 0}#gapl div span:last-child{color:#f1f3f2}
#gapl button{background:none;border:0;color:#8a908d;font:inherit;cursor:pointer;padding:0 0 0 8px}#gapl button:hover{color:#ff4d5e}
#gapl a{color:#3dff9a;cursor:pointer;text-decoration:underline}#gapl .tot{border-top:1px solid #2a2e2c;margin-top:6px;padding-top:6px}
@media(max-width:700px){#gapm small{display:none}}
@media print{#gapm{display:none!important}}`;
document.head.append(st);document.body.append(el);
const B=el.querySelector('b');let lastV=null,flT=0;
const fmt=g=>(g<0?'−':'+')+'$'+Math.abs(g).toFixed(2)+'M';
// REVEAL: the meter shows "?" until this prediction is locked or skipped (STATE key swing.gapskip), so it lights up at the reveal.
const GAP={from:1,el,fmt,revealId:'cost_gap'};
const WX=el.appendChild(document.createElement('i'));
// click the meter: the ledger list (LEDGER entries plus WORLD rows), with per-row clear and a reset link.
const LP=document.createElement('div');LP.id='gapl';document.body.append(LP);
const esc=t=>String(t).replace(/[&<>"]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]));
function listHTML(){const LG=window.LEDGER;if(!LG)return'';const es=LG.list(),r=LG.rel(),h=r.head;
 return'<small>your ledger · 20-year gap, SMES − supercap</small><div><span>headline (central inputs)</span><span>'+fmt(h.gap)+'</span></div>'+
  (window.LIVE&&LIVE.moved().length?'<div><span>your input moves ('+LIVE.moved().length+')</span><span>'+fmt(LIVE.eval({...LIVE.x}).gap-h.gap)+'</span></div>':'')+
  es.map(e=>'<div title="'+esc(e.long||e.label)+'"><span>'+esc(e.label)+'</span><span>'+fmt(e.dGap)+'<button data-id="'+esc(e.id)+'" title="remove">×</button></span></div>').join('')+
  (es.length?'':'<div><span style="color:#8a908d">no entries yet: scenes add them when you commit a change</span><span></span></div>')+
  '<div class="tot"><span>your gap</span><span>'+fmt(r.gap)+'</span></div><div><span></span><span><a data-r="1">reset ledger and world</a></span></div>'}
LP.addEventListener('click',e=>{e.stopPropagation();const t=e.target;if(t.dataset.id){LEDGER.clear(t.dataset.id);LP.innerHTML=listHTML()}else if(t.dataset.r){LEDGER.reset();if(window.LIVE)LIVE.reset();LP.innerHTML=listHTML()}});
el.addEventListener('click',e=>{e.stopPropagation();if(!GAP.revealed())return;LP.classList.toggle('on');if(LP.classList.contains('on'))LP.innerHTML=listHTML()});
addEventListener('ledger',()=>{if(LP.classList.contains('on'))LP.innerHTML=listHTML()});
addEventListener('pointerdown',e=>{if(LP.classList.contains('on')&&!LP.contains(e.target)&&!el.contains(e.target))LP.classList.remove('on')});
const cur=()=>window.LEDGER?LEDGER.rel():LIVE.rel();
GAP.revealed=()=>!window.PRED||PRED.locked(GAP.revealId)||!!(window.STATE&&STATE.ls.get('swing.gapskip',0));
// frame(sceneKey,beat?): core calls this each frame; shows the meter for scene keys >= GAP.from. With the beat object
// it also hides the meter on any beat whose q: prediction is still unlocked (GAP.hidden still forces it off).
GAP.frame=(key,bt)=>{const qh=!!(bt&&bt.q&&window.PRED&&!PRED.locked(bt.q));const on=!!window.LIVE&&key>=GAP.from&&!GAP.hidden&&!qh;el.classList.toggle('on',on);if(!on){LP.classList.remove('on');return}
 const rv=GAP.revealed();el.classList.toggle('q',!rv);
 if(!rv){if(lastV!=='?'){B.textContent='?';B.classList.remove('win');lastV='?'}WX.textContent='';return}
 const r=cur(),g=r.gap,v=g.toFixed(2);if(v!==lastV){if(lastV!=null&&lastV!=='?'){el.classList.add('fl');flT=performance.now()}lastV=v;B.textContent=fmt(g);B.classList.toggle('win',g<0)}
 const n=window.LEDGER?LEDGER.n():0;WX.textContent=n?'your ledger · '+n+' entr'+(n>1?'ies':'y'):'';
 if(flT&&performance.now()-flT>120){el.classList.remove('fl');flT=0}};
// knob(id,{x,y,w,label,min,max,get,set,fmt,log,a,col}): horizontal slider on the canvas. Call every frame.
// get() returns the value, set(v) receives the dragged value. Shortcut: {k:'tape'} binds to LIVE.x.tape / LIVE.set.
// The value is applied inside pointerdown/pointermove, so a click on the track or a fast flick always registers.
// Arrow up/down nudge the last-touched knob (1 % of range; shift 10 %); left/right do too within 3 s of touching it.
const hit={},seen={},touched=new Set();let grab=null,ate=false,lastK=null,lastT=0;
const MONO="'JetBrains Mono',monospace";
function clip(str,maxw,px){c.font=px+'px '+"'Chakra Petch',sans-serif";if(c.measureText(str).width<=maxw)return str;let s2=str;while(s2.length>1&&c.measureText(s2+'…').width>maxw)s2=s2.slice(0,-1);return s2+'…'}
GAP.knob=(id,o={})=>{if(o.k&&window.LIVE){const r=LIVE.ranges[o.k];o={min:r.lo,max:r.hi,get:()=>LIVE.x[o.k],set:v=>LIVE.set(o.k,v),fmt:LIVE.fmt?v=>LIVE.fmt(o.k,v):null,label:LIVE.meta?LIVE.meta[o.k][0]:o.k,...o}}
 const a=o.a??1,x=o.x??L().x,y=o.y??H*.6,w=o.w??220,lo=o.min??0,hi=o.max??1,col=o.col||INK;seen[id]=performance.now();
 const toU=v=>o.log?Math.log(v/lo)/Math.log(hi/lo):(v-lo)/(hi-lo),frU=u=>{u=cl(u);return o.log?lo*Math.pow(hi/lo,u):lo+u*(hi-lo)};
 const v=o.get?o.get():lo,hx=x+cl(toU(v))*w;
 hit[id]={x,y,w,apply:px=>{if(o.set)o.set(frU((px-x)/w))},nudge:du=>{if(o.set)o.set(frU(toU(o.get?o.get():lo)+du))}};if(a<=.02)return v;
 const hov=grab===id||(M.x>=x-10&&M.x<=x+w+10&&Math.abs(M.y-y)<14),hh=Math.abs(M.x-hx)<12&&Math.abs(M.y-y)<12;
 line([[x,y],[x+w,y]],hov?'#8a908d':'#5b615e',a,hov?3:2);line([[x,y],[hx,y]],col,a*(hov?.95:.7),2);
 c.globalAlpha=a;c.fillStyle='#000';c.strokeStyle=col;c.lineWidth=hov?2:1.5;c.beginPath();c.arc(hx,y,grab===id?8.5:hh?8:6.5,0,6.2832);c.fill();c.stroke();c.globalAlpha=1;
 if(!touched.has(id)){const k2=a*.55;line([[hx-13,y-4],[hx-17,y],[hx-13,y+4]],'#8a908d',k2,1.2);line([[hx+13,y-4],[hx+17,y],[hx+13,y+4]],'#8a908d',k2,1.2)}
 const f=o.fmt||(q=>q.toPrecision(3));
 if(o.label)txt(clip(o.label,Math.max(20,w-60),Math.round(12*(W<700?1.1:1.3))),x,y-12,hov?MU:D,'left',12,a);txt(f(v),x+w+12,y-12,col,'right',12,a,MONO);return v};
const cvs=document.getElementById('cv');
const live=id=>performance.now()-(seen[id]||0)<150;
// find: the nearest live knob (by vertical distance) under the pointer. Knobs win over PRED rows (pred.js asks GAP.hitAt).
function find(px,py){let best=null,bd=99;for(const id in hit){if(!live(id))continue;const h=hit[id],dy=Math.abs(py-h.y);if(px>=h.x-10&&px<=h.x+h.w+10&&dy<14&&dy<bd){best=id;bd=dy}}return best}
GAP.hitAt=(x,y)=>find(x,y);
cvs.addEventListener('pointerdown',e=>{const f=find(e.clientX,e.clientY);ate=!!f;if(f){grab=f;M.x=e.clientX;touched.add(f);lastK=f;lastT=performance.now();hit[f].apply(e.clientX);try{cvs.setPointerCapture(e.pointerId)}catch(_){}}});
addEventListener('pointermove',e=>{if(grab&&hit[grab]){hit[grab].apply(e.clientX);lastT=performance.now()}});
addEventListener('pointerup',e=>{if(grab&&hit[grab]&&e.clientX!=null)hit[grab].apply(e.clientX);grab=null});
addEventListener('click',e=>{if(ate&&e.target===cvs){e.stopImmediatePropagation();ate=false}},true);
addEventListener('keydown',e=>{if(e.metaKey||e.ctrlKey||e.altKey||!lastK||!live(lastK)||!hit[lastK])return;
 const ud=e.key==='ArrowUp'||e.key==='ArrowDown',lr=(e.key==='ArrowLeft'||e.key==='ArrowRight')&&performance.now()-lastT<3000;if(!ud&&!lr)return;
 e.preventDefault();e.stopImmediatePropagation();lastT=performance.now();hit[lastK].nudge((e.key==='ArrowUp'||e.key==='ArrowRight'?1:-1)*(e.shiftKey?.1:.01))},true);
requestAnimationFrame(function cur(){if(typeof M==="undefined"){requestAnimationFrame(cur);return}if(grab||(M.x>=0&&find(M.x,M.y)))cvs.style.cursor=grab?'grabbing':'grab';requestAnimationFrame(cur)});
window.GAP=GAP;
})();
