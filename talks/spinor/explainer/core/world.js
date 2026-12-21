// WORLD: a persistent shared object that later scenes read (coil current, quench, scar, bank health, cursor).
// Saved to localStorage (swing.world). Also: the scene crossfade (XF) and the `p` print brief (BRIEF).
(function(){
const DEF={coilI:5567,quenched:false,scar:0,bankSOH:1,cursor:0};
const Wd=Object.assign({},DEF,STATE.ls.get('swing.world',{}));
Object.defineProperty(Wd,'save',{value:()=>STATE.ls.set('swing.world',{...Wd})});
Object.defineProperty(Wd,'reset',{value:()=>{Object.assign(Wd,DEF);Wd.save();fire()}});
setInterval(()=>Wd.save(),2000);addEventListener('pagehide',()=>Wd.save());
window.WORLD=Wd;

// LEDGER: one live ledger across acts. Scenes commit entries (input overrides and/or $M deltas); the footer meter
// shows LEDGER.rel().gap. WORLD consequences (coil scar/quench, bank health) appear as auto entries. localStorage swing.ledger.
const LK='swing.ledger';let ent=STATE.ls.get(LK,[]);if(!Array.isArray(ent))ent=[];
const lfmt=g=>(g<0?'−':'+')+'$'+Math.abs(g).toFixed(2)+'M';
let fireT=0;function fire(){if(fireT)return;fireT=setTimeout(()=>{fireT=0;try{dispatchEvent(new CustomEvent('ledger',{detail:LEDGER.list()}))}catch(e){}},0)}
const clean=o=>{const x={};if(o.x)for(const k in o.x){const v=+o.x[k];if(isFinite(v))x[k]=v}return x};
function priced(xs,dS,dC){const LV=window.LIVE;if(!LV)return{smes:13.560+dS,sc:11.005+dC,gap:2.555+dS-dC};
 const base={...LV.x,...xs},g=LV.eval(base);return{smes:g.smes+dS,sc:g.sc+dC,gap:g.gap+dS-dC,raw:g.raw}}
function auto(){const LV=window.LIVE;if(!LV||!LV.worldRows)return[];const g=LV.eval({...LV.x}).raw;
 return LV.worldRows(g).rows.map(r=>({id:r.side==='smes'?'world.coil':'world.bank',x:{},dSmes:r.side==='smes'?r.v:0,dCap:r.side==='sc'?r.v:0,label:r.side==='smes'?(r.short==='scar'?'coil scar ':'coil quench ')+lfmt(r.v):r.short+' supercap '+lfmt(r.v),scene:null,auto:true,long:r.label}))}
const LEDGER={
 set(id,o={}){if(!id)return null;const e={id:String(id),x:clean(o),dSmes:+o.dSmes||0,dCap:+o.dCap||0,label:String(o.label||id),scene:o.scene??null,t:Date.now()};
  const i=ent.findIndex(q=>q.id===e.id);if(i>=0)ent[i]=e;else ent.push(e);STATE.ls.set(LK,ent);fire();return e},
 clear(id){const n=ent.length;ent=ent.filter(q=>q.id!==id);if(id==='world.coil'){Wd.quenched=false;Wd.scar=0;Wd.save()}if(id==='world.bank'){Wd.bankSOH=1;Wd.save()}
  if(ent.length!==n)STATE.ls.set(LK,ent);fire()},
 reset(){ent=[];STATE.ls.set(LK,ent);Object.assign(Wd,DEF);Wd.save();fire()},
 has(id){return ent.some(q=>q.id===id)},get(id){return ent.find(q=>q.id===id)||null},
 list(){const base=priced({},0,0).gap;
  return ent.map(e=>({...e,dGap:priced(e.x,e.dSmes,e.dCap).gap-base})).concat(auto().map(e=>({...e,dGap:e.dSmes-e.dCap})))},
 n(){return ent.length+auto().length},
 rel(){const xs={};let dS=0,dC=0;const all=ent.concat(auto());all.forEach(e=>{Object.assign(xs,e.x);dS+=e.dSmes;dC+=e.dCap});
  const r=priced(xs,dS,dC),h=window.LIVE?LIVE.head:{smes:13.560,sc:11.005,gap:2.555};return{smes:r.smes,sc:r.sc,gap:r.gap,dgap:r.gap-h.gap,head:h,entries:all.length}},
 fmt:lfmt};
window.LEDGER=LEDGER;
// WORLD changes (scenes write fields directly) fire the ledger event when they move the auto rows.
{let sig='';setInterval(()=>{const s2=Wd.quenched+'|'+Wd.scar+'|'+Wd.bankSOH;if(s2!==sig){if(sig)fire();sig=s2}},400)}
if(window.LIVE)LIVE.on(()=>fire());

// XF: 500 ms crossfade with a slight zoom when the scene changes. snap() before the change, draw() each frame after.
const off=document.createElement('canvas'),oc=off.getContext('2d');let t0=-1;
const XF={dur:.5,snap(){const cv=document.getElementById('cv');off.width=cv.width;off.height=cv.height;oc.clearRect(0,0,off.width,off.height);oc.drawImage(cv,0,0);t0=performance.now()},
 // draw(): paint the old frame over the new one, fading and growing. Returns true while running.
 draw(){if(t0<0)return false;const p=(performance.now()-t0)/1000/XF.dur;if(p>=1||RM){t0=-1;return false}
  const e=ease(p),s=1+.06*e;c.save();c.setTransform(1,0,0,1,0,0);c.globalAlpha=1-e;
  const w=off.width,h=off.height;c.drawImage(off,w*(1-s)/2,h*(1-s)/2,w*s,h*s);c.restore();
  const d=devicePixelRatio||1;c.setTransform(d,0,0,d,0,0);c.globalAlpha=1;return true},
 // fadeIn(): 0..1 alpha for the new scene's first 500 ms (scenes may use it; core does not force it).
 fadeIn(){return t0<0?1:ease((performance.now()-t0)/1000/XF.dur)}};
window.XF=XF;

// BRIEF: one printable page. The reader's inputs, the gap, the SIM.mc sensitivity ranking, and their predictions.
const st=document.createElement('style');st.textContent=`
#brief{display:none}
@media print{@page{margin:14mm}html,body{overflow:visible!important;height:auto!important;background:#fff!important;color:#111!important}
 body>*:not(#brief){display:none!important}#brief{display:block!important;font:11pt/1.45 Newsreader,Georgia,serif;color:#111}
 #brief h1{position:static;font:400 15pt Michroma,sans-serif;text-transform:uppercase;margin:0 0 4pt;max-width:none;color:#111}
 #brief h2{font:400 9pt 'JetBrains Mono',monospace;letter-spacing:.15em;text-transform:uppercase;color:#555;margin:14pt 0 4pt;border-bottom:.5pt solid #bbb}
 #brief table{border-collapse:collapse;width:100%;font:9.5pt 'JetBrains Mono',monospace}#brief td,#brief th{text-align:left;padding:2pt 6pt 2pt 0;border-bottom:.3pt solid #ddd}
 #brief .big{font:400 20pt Michroma,sans-serif;margin:4pt 0}#brief .n{color:#555;font-size:9pt}}`;
document.head.append(st);
const el=document.createElement('div');el.id='brief';document.body.append(el);
const esc=s=>String(s).replace(/[&<>]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[m]));
function build(){const LV=window.LIVE;let h='<h1>Who absorbs the swing: your brief</h1><div class="n">'+new Date().toISOString().slice(0,10)+' · link: '+esc(location.href)+'</div>';
 if(LV){const g=window.LEDGER?{...LV.rel(),...LEDGER.rel(),world:{rows:LEDGER.list().map(e=>({label:e.label}))}}:LV.rel();
  h+=`<h2>Your gap</h2><div class="big">${(g.gap<0?'−':'+')}$${Math.abs(g.gap).toFixed(2)}M</div><div>SMES $${g.smes.toFixed(2)}M against supercap $${g.sc.toFixed(2)}M, 20-year present cost at your inputs. Positive means the supercap bank is cheaper. Central (headline, every input at its central value): +$${LV.head.gap.toFixed(2)}M.</div>`+
   (g.world&&g.world.rows.length?'<div>Your ledger entries: '+g.world.rows.map(r=>esc(r.label)).join('; ')+'</div>':'');
  // band ends without false decimals: the build factor reads "0×–15×", not "0.00× to 15.00×"
  const bandF=(k,v,f)=>k==='mf'?(+v.toPrecision(3))+'×':f(v);
  h+='<h2>Your inputs</h2><table><tr><th>input</th><th>unit</th><th>yours</th><th>central</th><th>documented band</th></tr>'+Object.keys(LV.x).map(k=>{const m=LV.meta&&LV.meta[k],f=v=>LV.fmt?LV.fmt(k,v):v,d=LV.ranges[k].doc;
   return`<tr><td>${esc(m?m[0]:k)}</td><td>${esc(m?(k==='mf'?'× bottom-up':m[1]):'')}</td><td>${esc(f(LV.x[k]))}${Math.abs(LV.x[k]-LV.x0[k])>1e-9?' *':''}</td><td>${esc(f(LV.x0[k]))}</td><td>${esc(bandF(k,d[0],f))}–${esc(bandF(k,d[2],f))}</td></tr>`}).join('')+'</table>';
  if(window.SIM&&LV.bands){const r=SIM.mc(2000,LV.bands,{base:{disc:LV.x.disc,years:LV.x.years}});
   h+=`<h2>What moves it (Monte Carlo, ${r.n} draws, computed now)</h2><div>Median gap ${r.p50>=0?'+':''}$${r.p50.toFixed(2)}M, 90 % of draws between ${r.p5.toFixed(2)} and ${r.p95.toFixed(2)}. SMES cheaper in ${(r.pWin*100).toFixed(0)} % of draws. Rank-regression R² ${r.r2.toFixed(2)}.</div><div class="n">Why the median differs from the central: each band is log-uniform, and its geometric middle is not exactly its central value, so the median of the summed draws is not the all-central case.</div><table><tr><th>input</th><th>band</th><th>SRRC</th><th>share of spread</th></tr>`+
    r.rank.map(q=>{const b=LV.bands.find(z=>z.k===q.k);return`<tr><td>${esc(q.label)}</td><td>${+b.lo.toPrecision(3)} to ${+b.hi.toPrecision(3)}${b.log?' log':''}</td><td>${q.srrc>=0?'+':''}${q.srrc.toFixed(2)}</td><td>${(q.share*100).toFixed(0)} %</td></tr>`}).join('')+
    '</table><div class="n">Four inputs only (the ones that carry most of the full joint study). The full study (3,000 draws, all inputs, workstreams/joint.md) gives median +$1.9M and 21 %.</div>'}}
 const pr=window.PRED?PRED.all():{},ks=Object.keys(pr).filter(k=>pr[k].locked);
 h+='<h2>Your predictions</h2>'+(ks.length?'<table><tr><th>question</th><th>you</th><th>model</th><th>error</th></tr>'+ks.map(k=>{const s=PRED.spec(k)||{},g=PRED.get(k),e=g.truth?g.guess/g.truth:NaN,sg=s.signed&&g.truth!=null?Math.abs(g.guess-g.truth).toPrecision(2)+' '+(s.unit||'')+' off, sign '+(Math.sign(g.guess)===Math.sign(g.truth)?'right':'wrong'):null;
  return`<tr><td>${esc(s.q||k)}</td><td>${g.guess.toPrecision(3)} ${esc(s.unit||'')}</td><td>${g.truth!=null?(+g.truth).toPrecision(3):'?'} ${esc(s.unit||'')}</td><td>${sg?esc(sg):isFinite(e)&&e>0?(e>=1?e.toFixed(2)+'× high':(1/e).toFixed(2)+'× low'):''}</td></tr>`}).join('')+'</table>':'<div>None locked yet.</div>');
 el.innerHTML=h}
window.BRIEF={build,open(){build();setTimeout(()=>print(),50)}};
})();
