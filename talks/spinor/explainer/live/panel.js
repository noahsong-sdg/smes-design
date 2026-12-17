// Live model panel: `m` (or the "model" button by the hud) toggles a slim control strip in <div id="live">.
// Also LIVE.knob(): a drag handle that scenes draw on the canvas to move an input directly.
(function(){
if(!window.LIVE)return;
const LV=window.LIVE,R=LV.ranges,host=document.getElementById('live');
const META={
 mf:['magnet build','×',v=>v.toFixed(2)+'×',.05],
 tape:['REBCO tape','$/m',v=>'$'+v.toFixed(1),.5],
 sc_kwh:['supercap cells','$/kWh',v=>'$'+(v/1000).toFixed(1)+'k',250],
 chop:['SMES chopper','$/kVA',v=>'$'+v.toFixed(0),1],
 dcdc:['supercap DC-DC','$/kVA',v=>'$'+v.toFixed(0),1],
 disc:['discount rate','real',v=>(v*100).toFixed(1)+' %',.0025],
 years:['horizon','years',v=>v.toFixed(0)+' yr',1]};
LV.meta=META;LV.fmt=(k,v)=>META[k][2](v===undefined?LV.x[k]:v);
const st=document.createElement('style');st.textContent=`
#live{position:fixed;z-index:6;right:clamp(20px,5vw,72px);top:clamp(80px,12vh,120px);width:min(520px,calc(100vw - 40px));display:none;
 padding:14px 18px 12px;background:#050606;border:1px solid #2a2e2c;
 backdrop-filter:blur(6px);font:400 12px 'Chakra Petch',sans-serif;color:#c3c9c6}
#live.on{display:grid;grid-template-columns:170px 1fr;gap:6px 20px;align-items:start}
#live .gap{grid-row:span 2}
#live .gap small{display:block;font:400 12px 'JetBrains Mono',monospace;letter-spacing:.12em;color:#8a908d;text-transform:uppercase}
#live .gap b{display:block;font:400 24px/1.2 Michroma,sans-serif;white-space:nowrap;font-variant-numeric:tabular-nums;color:#f1f3f2;margin:4px 0 2px;transition:color .4s}
#live .gap b.win{color:#3dff9a}
#live .gap span{font:400 11px 'JetBrains Mono',monospace;color:#8a908d;font-variant-numeric:tabular-nums}
#live #lvW{font:400 11px/1.4 'JetBrains Mono',monospace;color:#ff8a3d;margin-top:4px}#live #lvW div{margin-top:3px}
#live .gap button{margin-top:8px;background:none;border:0;border-bottom:1px solid #2a2e2c;color:#8a908d;font:400 11px 'JetBrains Mono';cursor:pointer;padding:0}
#live .gap button:hover{color:#f1f3f2}
#live .rows{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px 18px}
#live .r{position:relative}
#live .r .l{display:flex;justify-content:space-between;gap:6px;white-space:nowrap}
#live .r .l i{font-style:normal;color:#8a908d}
#live .r .l em{font:normal 400 12px 'JetBrains Mono',monospace;color:#f1f3f2;font-variant-numeric:tabular-nums}
#live .r.mv .l em{color:#3dff9a}
#live .r .rg{display:flex;justify-content:space-between;font:400 12px 'JetBrains Mono';color:#8a908d;margin-top:-2px}
#live input[type=range]{-webkit-appearance:none;appearance:none;width:100%;height:18px;margin:2px 0 0;background:transparent;cursor:ew-resize}
#live input[type=range]::-webkit-slider-runnable-track{height:2px;background:var(--trk)}
#live input[type=range]::-moz-range-track{height:2px;background:var(--trk)}
#live input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:11px;height:11px;margin-top:-4.5px;border-radius:50%;background:#000;border:1.5px solid #f1f3f2}
#live input[type=range]::-moz-range-thumb{width:9px;height:9px;border-radius:50%;background:#000;border:1.5px solid #f1f3f2}
#live input[type=range]:focus{outline:none}#live input[type=range]:focus::-webkit-slider-thumb{border-color:#3dff9a}
.livebtn{position:fixed;z-index:4;left:calc(clamp(20px,6vw,96px) + 150px);bottom:18px;background:none;border:1px solid #2a2e2c;color:#8a908d;
 font:400 12px 'JetBrains Mono',monospace;letter-spacing:.12em;padding:2px 8px;cursor:pointer}
.livebtn:hover,.livebtn.on{color:#3dff9a;border-color:#3dff9a55}
@media(max-width:900px){#live{width:calc(100vw - 40px);left:20px}}
@media(max-width:700px){#live{top:auto;bottom:0;left:0;width:100vw;z-index:4;max-height:42vh;overflow:auto;padding:10px 14px 14px;border-radius:0}
 body:has(#live.on) .cap{display:none}
 #live.on{grid-template-columns:1fr}#live .gap{grid-row:auto;display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
 #live .gap b{font-size:22px}#live .rows{grid-template-columns:1fr 1fr;gap:4px 12px}.livebtn{left:auto;right:20px;bottom:18px}}`;
document.head.append(st);

const gap=document.createElement('div');gap.className='gap';
gap.innerHTML='<small>SMES − supercap</small><b id="lvG"></b><span id="lvT"></span><div id="lvW"></div><button id="lvR">reset to central</button>';
const rows=document.createElement('div');rows.className='rows';host.append(gap,rows);
const els={};
Object.keys(META).forEach(kx=>{const r=R[kx],m=META[kx],d=document.createElement('div');d.className='r';
 const pc=v=>(100*(v-r.lo)/(r.hi-r.lo)).toFixed(1)+'%';
 // track: dim full range, brighter over the documented low..high band, a tick at central
 const trk=`linear-gradient(90deg,#2a2e2c ${pc(r.doc[0])},#5b615e ${pc(r.doc[0])},#5b615e ${pc(r.doc[2])},#2a2e2c ${pc(r.doc[2])})`;
 d.innerHTML=`<div class="l"><i>${m[0]}</i><em></em></div><input type="range" min="${r.lo}" max="${r.hi}" step="${m[3]}" aria-label="${m[0]} (${m[1]})"><div class="rg"><span>${m[2](r.lo)}</span><span>${m[2](r.hi)}</span></div>`;
 const inp=d.querySelector('input');inp.style.setProperty('--trk',trk);inp.title=`documented ${m[2](r.doc[0])} to ${m[2](r.doc[2])}, central ${m[2](LV.x0[kx])}. ${r.src}`;
 inp.addEventListener('input',()=>LV.set(kx,+inp.value));rows.append(d);els[kx]={d,inp,em:d.querySelector('em')}});
host.addEventListener('keydown',e=>e.stopPropagation());
host.addEventListener('click',e=>e.stopPropagation());
document.getElementById('lvR').addEventListener('click',()=>LV.reset());
function paint(){const g=LV.rel(),G=document.getElementById('lvG');
 G.textContent=(g.gap<0?'−':'+')+'$'+Math.abs(g.gap).toFixed(2)+'M';G.classList.toggle('win',g.gap<0);
 document.getElementById('lvT').textContent=`SMES $${g.smes.toFixed(2)}M · supercap $${g.sc.toFixed(2)}M`;
 Object.keys(els).forEach(kx=>{const e=els[kx];if(document.activeElement!==e.inp)e.inp.value=LV.x[kx];e.em.textContent=LV.fmt(kx);
  e.d.classList.toggle('mv',Math.abs(LV.x[kx]-LV.x0[kx])>1e-9)});
 const W=document.getElementById('lvW');W.innerHTML='';(g.world?g.world.rows:[]).forEach(r=>{const d=document.createElement('div');d.textContent=r.label;W.append(d)})}
LV.on(paint);paint();
// WORLD changes (quench, scar, bank health) do not fire LIVE.on, so repaint when they change.
let wsig='';setInterval(()=>{const wd=window.WORLD;if(!wd)return;const sg=[wd.scar>0,wd.quenched,(+wd.bankSOH).toFixed(3)].join();if(sg!==wsig){wsig=sg;paint()}},250);

const btn=document.createElement('button');btn.className='livebtn';btn.textContent='model';btn.title='live cost model (m)';document.body.append(btn);
LV.toggle=on=>{const o=on===undefined?!host.classList.contains('on'):on;host.classList.toggle('on',o);btn.classList.toggle('on',o)};
btn.addEventListener('click',e=>{e.stopPropagation();LV.toggle()});
addEventListener('keydown',e=>{if(e.key==='m'&&!e.metaKey&&!e.ctrlKey)LV.toggle()});

// ---- direct manipulation on canvas --------------------------------------------------------------------------------
// LIVE.knob(k,x0,y0,x1,y1,{lo,hi,col,label,a}) draws a handle on the segment (x0,y0)->(x1,y1) at the input's value
// (lo..hi map to the segment ends; default the input's range) and lets the viewer drag it. Call it every frame.
const cvs=document.getElementById('cv');let press=null,grab=null,dragged=false,hover=false;
cvs.addEventListener('pointerdown',e=>{press={x:e.clientX,y:e.clientY};grab=null});
addEventListener('pointerup',()=>{if(grab)dragged=true;grab=null;press=null});
addEventListener('click',e=>{if(dragged){e.stopImmediatePropagation();dragged=false}},true);
let hoverF=0;
LV.knob=(kx,x0,y0,x1,y1,o={})=>{const r=R[kx],lo=o.lo??r.lo,hi=o.hi??r.hi,a=o.a??1;if(a<=.05)return;
 const t=cl((LV.x[kx]-lo)/(hi-lo)),hx=mix(x0,x1,t),hy=mix(y0,y1,t),col=o.col||INK;
 if(press&&!grab&&M.down&&Math.hypot(press.x-hx,press.y-hy)<18)grab=kx;
 const mine=grab===kx;
 if(mine&&M.down){const vx=x1-x0,vy=y1-y0,u=cl(((M.x-x0)*vx+(M.y-y0)*vy)/(vx*vx+vy*vy));LV.set(kx,mix(lo,hi,u))}
 const near=Math.hypot(M.x-hx,M.y-hy)<18;if(near||mine){hover=true;hoverF=performance.now()}
 c.globalAlpha=a;c.strokeStyle=col;c.lineWidth=1.5;c.fillStyle='#000';c.beginPath();c.arc(hx,hy,near||mine?8:6.5,0,6.2832);c.fill();c.stroke();
 c.globalAlpha=a*(.35+.25*Math.sin(T*2.4));c.beginPath();c.arc(hx,hy,11+2*Math.sin(T*2.4),0,6.2832);c.stroke();c.globalAlpha=1;
 if(o.label!==false)txt(o.label||LV.fmt(kx),hx+(o.dx??12),hy+(o.dy??-12),col,o.al||'left',13,a,"'JetBrains Mono',monospace");
 return[hx,hy]};
(function cur(){const h=performance.now()-hoverF<80;cvs.style.cursor=grab?'grabbing':h?'grab':'';requestAnimationFrame(cur)})();
})();
