// STATE: the URL hash carries the beat and every moved LIVE input (#b12&tape=12&mf=0.8), so a shared link restores
// both. The scene order changed (results before physics), so links and stored state carry an order tag ORD:
// an untagged #bN or resume point from the old order is ignored and the reader starts at the start.
// localStorage keeps the last beat (resume prompt) and when each scene was first and last seen.
(function(){
const ls={get(k,d){try{const v=localStorage.getItem(k);return v==null?d:JSON.parse(v)}catch(e){return d}},
 set(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
const qs=new URLSearchParams(location.search),ORD='4';
const S={mode:qs.get('mode')||'talk',ls,beat:null,hadHash:/^#b\d+/.test(location.hash),oldLink:false};
// parse(): read #bN&k=v. Applies k=v to LIVE (clamped by LIVE.set). Returns the 1-based beat or null.
S.parse=(h=location.hash)=>{const m=h.replace(/^#/,'').split('&');let beat=null;
 let ord=null;for(const p of m){if(/^b\d+$/.test(p)){beat=+p.slice(1);continue}const[k,v]=p.split('=');if(k==='o'){ord=v;continue}
  if(window.LIVE&&k in LIVE.x&&v!==undefined&&isFinite(+v))LIVE.set(k,+v)}
 if(beat!=null&&ord!==ORD){S.oldLink=true;S.hadHash=false;beat=null}
 return S.beat=beat};
// hash(beat): the shareable hash for a 1-based beat with the current model.
const short=v=>+(+v).toPrecision(5);
S.hash=beat=>'#b'+beat+'&o='+ORD+(window.LIVE?LIVE.moved().map(k=>'&'+k+'='+short(LIVE.x[k])).join(''):'');
let pend=0,lastBeat=1;
// write(beat): replace the URL hash (throttled) and remember the beat for resume.
S.write=beat=>{if(beat!=null)lastBeat=beat;ls.set('swing.last',{beat:lastBeat,t:Date.now(),o:ORD});
 if(pend)return;pend=setTimeout(()=>{pend=0;try{history.replaceState(null,'',location.pathname+location.search+S.hash(lastBeat))}catch(e){}},120)};
// seen(key): stamp scene `key` as viewed. Returns {first, last, n} (ms timestamps) from before this view.
S.seen=key=>{const k='swing.seen.o'+ORD+'.'+key,o=ls.get(k,null),now=Date.now(),n={first:o?o.first:now,last:now,n:(o?o.n:0)+1};ls.set(k,n);return o};
S.wasSeen=key=>ls.get('swing.seen.o'+ORD+'.'+key,null);
S.last=()=>ls.get('swing.last',null);S.prev=(l=>l&&l.o===ORD?l:null)(S.last());
if(window.LIVE)LIVE.on(()=>S.write());
window.STATE=S;
})();
