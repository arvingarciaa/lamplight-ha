// Local Home Assistant dashboard card. All media stays behind HA authentication.
// HLS.js (Apache-2.0) loads only for playback. No media is written to disk by this card.
const api = "/api/frigate/frigate";
const clock = t => new Date(t * 1000).toLocaleTimeString([], {hour12:false});
const stamp = t => new Date(t * 1000).toLocaleDateString([], {month:'short',day:'numeric'})+' '+clock(t);
const now = () => Math.floor(Date.now()/1000);
const localDate = t => new Date((t-new Date(t*1000).getTimezoneOffset()*60)*1000).toISOString().slice(0,16);

const svg = (d, extra='') => `<svg viewBox="0 0 24 24" aria-hidden="true" ${extra}>${d}</svg>`;
const I = {
 play: svg('<path fill="currentColor" d="M8 5.2v13.6c0 .8.9 1.3 1.6.8l10.2-6.8c.6-.4.6-1.2 0-1.6L9.6 4.4C8.9 3.9 8 4.4 8 5.2z"/>'),
 back2: svg('<path fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" d="M15 5l-7 7 7 7"/>'),
 mic: svg('<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="9" y="3.5" width="6" height="11" rx="3" fill="currentColor"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v2.5"/></g>'),
 pause: svg('<rect fill="currentColor" x="6" y="5" width="4.2" height="14" rx="1.4"/><rect fill="currentColor" x="13.8" y="5" width="4.2" height="14" rx="1.4"/>'),
 home: svg('<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" d="M4 11.5 12 5l8 6.5M6.5 10v9h11v-9"/>'),
 grid: svg('<g fill="none" stroke="currentColor" stroke-width="2"><rect x="4" y="4" width="6.5" height="6.5" rx="2"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="2"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="2"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="2"/></g>'),
 cal: svg('<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="4" y="5.5" width="16" height="14.5" rx="3"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/></g>'),
 back: svg('<g fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M5.5 12a6.5 6.5 0 1 0 2-4.7"/><path d="M5 4v4h4"/></g>'),
 fwd: svg('<g fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M18.5 12a6.5 6.5 0 1 1-2-4.7"/><path d="M19 4v4h-4"/></g>'),
 mprev: svg('<g fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12.5 6.5 7 12l5.5 5.5"/><path d="M18.5 6.5 13 12l5.5 5.5" opacity=".55"/></g><circle cx="4.2" cy="12" r="1.8" fill="currentColor"/>'),
 mnext: svg('<g fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M11.5 6.5 17 12l-5.5 5.5"/><path d="M5.5 6.5 11 12l-5.5 5.5" opacity=".55"/></g><circle cx="19.8" cy="12" r="1.8" fill="currentColor"/>'),
};
const markup = `
<style>
:host{--ink:var(--ll-ink,#f5f7ff);--muted:var(--ll-muted,#b3bbdc);--raised:var(--ll-raised,rgba(255,255,255,.12));
 --line:var(--ll-line,rgba(255,255,255,.12));--surface:var(--ll-surface,rgba(255,255,255,.07));--solid:var(--ll-solid,#1c2552);
 --accent:#38bdf8;--accent2:#818cf8;--motion:#fbbf24;--live:#ff5a6e;
 display:block;color:var(--ink);font:600 14px/1.3 Manrope,'Segoe UI',system-ui,sans-serif;
 height:calc(100vh - 60px);height:calc(100dvh - 60px);min-height:420px;overflow:auto;-webkit-tap-highlight-color:transparent}
*{box-sizing:border-box}
main{container-type:inline-size;height:100%;display:grid;grid-template-rows:auto minmax(150px,1fr) auto;grid-template-columns:minmax(0,1fr);gap:10px;padding:10px;max-width:1400px;margin:auto}
button,input,select{font:inherit;color:inherit;cursor:pointer;touch-action:manipulation}
button{border:0;background:none;padding:0;display:inline-flex;align-items:center;justify-content:center;gap:6px;transition:transform .12s,background .2s,color .2s,box-shadow .2s}
button:active{transform:scale(.94)}
button:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
button:disabled,select:disabled{opacity:.45;cursor:default}
svg{width:22px;height:22px;flex:none;display:block}
[hidden]{display:none!important}
/* top bar */
nav{display:flex;align-items:center;gap:8px;min-width:0}
.icon{width:44px;height:44px;border-radius:15px;background:var(--surface);border:1px solid var(--line);color:var(--ink);flex:none;backdrop-filter:blur(16px)}
.seg{flex:1 1 auto;max-width:380px;display:flex;gap:3px;padding:4px;border-radius:16px;background:var(--surface);border:1px solid var(--line);min-width:0;overflow-x:auto;scrollbar-width:none;backdrop-filter:blur(16px)}
.seg::-webkit-scrollbar{display:none}
.seg button{flex:1 0 auto;height:36px;padding:0 10px;border-radius:12px;color:var(--muted);font-weight:700;white-space:nowrap}
.seg button[aria-pressed=true]{background:linear-gradient(135deg,var(--accent),var(--accent2));color:#fff;box-shadow:0 6px 18px rgba(56,189,248,.35)}
.grow{flex:1}
[data-do=live]{height:44px;padding:0 15px;border-radius:15px;background:var(--surface);border:1px solid var(--line);font-weight:800;letter-spacing:.04em;flex:none;backdrop-filter:blur(16px)}
[data-do=live] i{width:9px;height:9px;border-radius:50%;background:var(--live);box-shadow:0 0 0 0 rgba(255,90,110,.6)}
[data-do=live][aria-pressed=true]{background:var(--live);border-color:var(--live);color:#fff;box-shadow:0 6px 20px rgba(255,90,110,.4)}
[data-do=live][aria-pressed=true] i{background:#fff;animation:pulse 1.6s infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(255,255,255,.7)}70%{box-shadow:0 0 0 8px rgba(255,255,255,0)}100%{box-shadow:0 0 0 0 rgba(255,255,255,0)}}
/* video */
#stage{position:relative;min-height:0;background:#000;overflow:hidden;isolation:isolate;border-radius:22px;box-shadow:0 14px 40px rgba(0,0,0,.35)}
#player,#stage video,#poster,#stream{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#000}
#preview,#poster{pointer-events:none}
#preview{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#000}
#badge{position:absolute;top:12px;left:12px;padding:7px 12px;border-radius:999px;background:rgba(8,12,32,.62);backdrop-filter:blur(12px);
 color:#e6ecff;font-size:12.5px;font-weight:700;pointer-events:none;max-width:calc(100% - 24px);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;border:1px solid rgba(255,255,255,.12)}
#badge:empty{display:none}
/* all recordings */
main.arch #stage,main.arch footer{display:none!important}main.arch #archive{display:block!important}
.icon[aria-pressed=true]{background:linear-gradient(135deg,var(--accent),var(--accent2));color:#fff;border-color:transparent}
#archive{grid-row:2/4;min-height:0;overflow:auto;background:var(--surface);border:1px solid var(--line);border-radius:24px;padding:14px;backdrop-filter:blur(20px)}
.ahead{display:flex;align-items:baseline;justify-content:space-between;gap:8px;margin:2px 2px 12px}.ahead b{font-size:20px;font-weight:800}
#acount{color:var(--muted);font-size:12.5px;font-weight:700}
.days{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;padding-bottom:2px;margin-bottom:12px}.days::-webkit-scrollbar{display:none}
.days button{flex:none;height:36px;padding:0 14px;border-radius:12px;background:var(--raised);color:var(--muted);font-weight:800;white-space:nowrap}
.days button[aria-pressed=true]{background:linear-gradient(135deg,var(--accent),var(--accent2));color:#fff;box-shadow:0 6px 18px rgba(56,189,248,.35)}
.hours{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
.hr{position:relative;display:block;height:104px;border-radius:16px;overflow:hidden;background:#0b1220;border:1px solid var(--line);text-align:left}
.hr img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transition:opacity .3s}.hr img.ok{opacity:1}
.hr::after{content:"";position:absolute;inset:0;background:linear-gradient(0deg,rgba(5,10,25,.88),transparent 62%);pointer-events:none}
.hr b{position:absolute;left:11px;bottom:9px;z-index:1;color:#fff;font-size:15px;font-weight:800}
.hr i{position:absolute;right:9px;bottom:9px;z-index:1;font-style:normal;font-size:11.5px;font-weight:800;color:#16123a;background:var(--motion);padding:3px 9px;border-radius:99px}
.hr .ph{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;color:var(--muted);opacity:.35}
.empty{color:var(--muted);font-weight:700;margin:8px 2px}
#badge.warn{color:#ffd08a}
/* control panel */
footer{background:var(--surface);border:1px solid var(--line);border-radius:24px;padding:12px 14px 14px;backdrop-filter:blur(20px);box-shadow:0 10px 30px rgba(0,0,0,.18)}
.top{display:flex;align-items:center;gap:8px}
#time{font-size:21px;font-weight:800;font-variant-numeric:tabular-nums;letter-spacing:-.01em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
select{height:38px;border-radius:12px;border:1px solid var(--line);background:var(--raised);padding:0 10px;font-weight:700;color:var(--ink);color-scheme:dark}
select option{background:var(--solid);color:var(--ink)}
#span{flex:none}
.pick{width:38px;height:38px;border-radius:12px;background:var(--raised);border:1px solid var(--line);flex:none}
.pick.talk{color:#fff;background:linear-gradient(140deg,#34d399,#10b981);border-color:transparent;box-shadow:0 6px 18px rgba(16,185,129,.35)}
.pick[aria-pressed=true]{background:var(--accent);color:#fff;border-color:var(--accent)}
.pick svg{width:19px;height:19px}
#recorded{display:flex;gap:6px;margin-top:10px;flex-wrap:wrap}
#recorded select{flex:1 1 90px;min-width:0}
[data-do=jump]{height:38px;padding:0 16px;border-radius:12px;background:var(--accent);color:#fff;font-weight:800}
#track{position:relative;margin:10px 2px 0;height:44px;touch-action:none;cursor:ew-resize;user-select:none;-webkit-user-select:none}
#track>*{pointer-events:none}
#coverage{position:absolute;left:12px;right:12px;top:50%;width:calc(100% - 24px);height:10px;transform:translateY(-50%);border-radius:99px;background:var(--raised)}
#range{position:absolute;inset:0;width:100%;height:44px;margin:0;background:transparent;-webkit-appearance:none;appearance:none;touch-action:none}
#range::-webkit-slider-runnable-track{height:44px;background:transparent}
#range::-moz-range-track{height:44px;background:transparent}
#range::-webkit-slider-thumb{-webkit-appearance:none;width:24px;height:24px;margin-top:10px;border-radius:50%;background:#fff;border:4px solid var(--accent);box-shadow:0 0 0 6px rgba(56,189,248,.22),0 4px 12px rgba(0,0,0,.35)}
#range::-moz-range-thumb{width:16px;height:16px;border-radius:50%;background:#fff;border:4px solid var(--accent);box-shadow:0 0 0 6px rgba(56,189,248,.22)}
.ends{display:flex;justify-content:space-between;gap:8px;color:var(--muted);font-size:12px;font-weight:700;font-variant-numeric:tabular-nums;padding:0 4px}
#legend{text-align:center}
.actions{display:flex;align-items:center;justify-content:center;gap:4px;margin-top:10px}
.actions button.b{flex:1 1 0;max-width:84px;min-width:0;height:58px;border-radius:18px;flex-direction:column;gap:3px;color:var(--ink);font-size:11px;font-weight:800;letter-spacing:.02em}
.actions button.b:active{background:var(--raised)}
.actions button.b span{color:var(--muted);white-space:nowrap}
.actions [data-motion]{color:var(--motion)!important}
.actions [data-motion] span{color:var(--motion)!important;opacity:.85}
[data-do=play]{width:64px;height:64px;flex:none;border-radius:50%;margin:0 6px;color:#fff;background:linear-gradient(140deg,var(--accent),var(--accent2));box-shadow:0 10px 26px rgba(56,189,248,.45),inset 0 1px 0 rgba(255,255,255,.35)}
[data-do=play] svg{width:28px;height:28px}
#speed{width:auto;min-width:46px;padding:0 10px;font-size:15px;font-weight:800;font-variant-numeric:tabular-nums}
@container (max-width:430px){.top{gap:6px}#span{padding:0 4px}#speed{min-width:38px;padding:0 6px}}
@container (max-width:400px){.seg button{padding:0 6px;font-size:13px}[data-do=live]{padding:0 11px}#time{font-size:16.5px}}
@container (max-width:350px){[data-do=play]{width:58px;height:58px;margin:0 2px}#time{font-size:16px}.seg button{font-size:12px}}
@media(max-height:520px) and (orientation:landscape){:host{height:auto;min-height:0}main{height:auto;grid-template-rows:auto minmax(200px,62dvh) auto}}
</style>
<main>
<nav>
<button class="icon" data-do="home" aria-label="Back">${I.back2}</button>
<div class="seg"><button data-cam="doorbell">Front gate</button><button data-cam="front_door">Front door</button></div>
<div class="grow"></div>
<button class="icon" data-do="archive" aria-label="All recordings" title="All recordings" aria-pressed="false">${I.grid}</button>
<button data-do="live" aria-label="Live view"><i></i>LIVE</button>
</nav>
<section id="stage"><div id="player"></div><img id="poster" hidden alt="Camera snapshot">
<img id="preview" alt="Recording preview" hidden><div id="badge" role="status"></div></section>
<section id="archive" hidden><div class="ahead"><b>All recordings</b><span id="acount"></span></div><div id="days" class="days"></div><div id="hours" class="hours"></div></section>
<footer>
<div class="top"><span id="time"></span><div class="grow"></div>
<select id="span" aria-label="Timeline length"><option value="60">1 min</option><option selected value="300">5 min</option><option value="900">15 min</option><option value="1800">30 min</option><option value="3600">1 hour</option><option value="7200">2 hours</option></select>
<button class="pick" data-pick aria-label="Pick a date and time" aria-pressed="false">${I.cal}</button><button class="pick" id="speed" value="1" aria-label="Playback speed, tap to change" aria-pressed="false">1×</button><button class="pick talk" data-do="talk" aria-label="Talk at the gate" title="Talk at the gate" hidden>${I.mic}</button></div>
<div id="recorded" hidden><select id="date" aria-label="Recorded date"></select><select id="hour" aria-label="Recorded hour"></select><select id="minute" aria-label="Recorded minute"></select><button data-do="jump" disabled>Go</button></div>
<div id="track" title="Drag to seek, pinch to zoom, hold an edge to scroll"><canvas id="coverage" width="1000" height="7" aria-label="Recorded video and activity"></canvas><input type="range" id="range" aria-label="Recording time" step="1"></div>
<div class="ends"><span id="first"></span><span id="legend"></span><span id="last"></span></div>
<div class="actions">
<button class="b" data-motion="-1" aria-label="Previous activity">${I.mprev}<span>Activity</span></button>
<button class="b" data-skip="-10" aria-label="Back 10 seconds">${I.back}<span>10s</span></button>
<button data-do="play" aria-label="Play or pause">${I.pause}</button>
<button class="b" data-skip="10" aria-label="Forward 10 seconds">${I.fwd}<span>10s</span></button>
<button class="b" data-motion="1" aria-label="Next activity">${I.mnext}<span>Activity</span></button>
</div></footer></main>`;
class CameraReplay extends HTMLElement {
 constructor(){
  super();this.attachShadow({mode:'open'}).innerHTML=markup;
  this.el=s=>this.shadowRoot.querySelector(s);
  this.range=this.el('#range');this.video=this.el('#preview');this.cam='doorbell';this.rev=0;this.images=new Map();this.frames=[];this.imageId=0;this.navId=0;this.bindTimeline();this.pickId=0;this.hourCache=new Map();
  this.el('[data-pick]').onclick=e=>{e.stopPropagation();const r=this.el('#recorded'),o=r.hidden;r.hidden=!o;e.currentTarget.setAttribute('aria-pressed',String(o))};
  this.el('#date').onchange=()=>this.picker(this.target,'date');
  this.el('#hour').onchange=()=>this.picker(this.target,'hour');
  this.shadowRoot.addEventListener('click',e=>{const b=e.target.closest&&e.target.closest('button');if(b&&!b.disabled)this.action(b.dataset)});
  this.range.oninput=()=>this.drag(+this.range.value);
  this.range.onchange=()=>this.replay(+this.range.value);
  this.range.onpointercancel=()=>{if(this.dragging)this.replay(+this.range.value)};
  this.el('#speed').onclick=e=>{e.stopPropagation();const b=this.el('#speed'),v={1:2,2:4,4:1}[+b.value]||1;b.value=v;b.textContent=v+'×';b.setAttribute('aria-pressed',v>1);if(this.movie)this.movie.playbackRate=v};
  this.el('#span').onchange=()=>{this.bounds(this.target,true);this.windowKey='';this.schedulePreview(this.target,100)};
  this.visible=()=>{if(document.hidden)this.stop();else this.start()};
 }
 setConfig(c){
  this.config=c;
  // Camera switch comes from the dashboard's list, so a new Frigate camera only needs adding there.
  if(Array.isArray(c.cameras)&&c.cameras.length){
   this.el('.seg').replaceChildren(...c.cameras.map(x=>{const b=document.createElement('button');b.dataset.cam=x.id;b.textContent=x.name;return b}));
   if(!c.cameras.some(x=>x.id===this.cam))this.cam=c.cameras[0].id;
  }
 }
 set hass(h){
  this.h=h;
  if(this.closeMSE&&['unknown','unavailable'].includes(h.states['camera.'+this.cam]?.state)){
   this.clearPlayer();this.badge('Camera offline · Recordings are still available',true);
  }
  if(this.stream){
   const s=h.states['camera.'+this.cam];
   if(!s||['unknown','unavailable'].includes(s.state)){
    this.clearPlayer();this.badge('Camera offline · Recordings are still available',true);
   }else{this.stream.hass=h;this.stream.stateObj=s}
  }
  if(this.isConnected && !this.running && !document.hidden)this.start();
 }
 connectedCallback(){document.addEventListener('visibilitychange',this.visible);if(this.h&&!document.hidden)this.start()}
 disconnectedCallback(){document.removeEventListener('visibilitychange',this.visible);this.stop()}
 start(){
  if(this.running)return;
  this.running=true;this.coverCam=null;
  const q=new URLSearchParams(location.search),qc=q.get('cam'),qt=Number(q.get('t'));
  const known=qc&&this.shadowRoot.querySelector('[data-cam="'+CSS.escape(qc)+'"]');if(known)this.cam=qc;if(qc)history.replaceState(history.state,'',location.pathname);
  if(known&&qt>0)this.replay(qt-2,true);else this.live();
  this.timer=setInterval(()=>{if(this.isLive&&!this.dragging&&!this.livePaused){this.bounds(now());if(now()%45===10)this.schedulePreview(now()-35);if(now()%60===20&&!this.shadowRoot.activeElement?.closest('#recorded')&&Number(this.el('#minute').value)>now()-140)this.picker(now())}},1000);
 }
 stop(){
  if(this.archOpen)this.closeArchive(false);
  this.running=false;this.pickId++;this.cancelGestures();clearInterval(this.timer);clearTimeout(this.coverTimer);this.clearPlayer();this.dropPreview();
 }
 clearPlayer(){
  ++this.rev;++this.navId;++this.imageId;clearTimeout(this.fineTimer);clearTimeout(this.hoverTimer);this.dragging=false;clearTimeout(this.timeout);clearTimeout(this.skipTimer);
  this.closeMSE?.();this.closeMSE=null;clearTimeout(this.posterTimer);this.posterRequest?.abort();this.mode=null;clearInterval(this.refreshStill);
  this.hls?.destroy();this.hls=null;
  this.movie?.pause();this.stream=null;this.movie=null;this.el('#player').replaceChildren();
  this.el('#poster').hidden=true;this.el('#poster').removeAttribute('src');this.video.hidden=true;this.livePaused=false;
 }
 badge(text,warn=false){this.el('#badge').textContent=text;this.el('#badge').className=warn?'warn':''}
 controls(){
  for(const b of this.shadowRoot.querySelectorAll('[data-cam]'))b.setAttribute('aria-pressed',b.dataset.cam===this.cam);
  const on=this.el('.seg [aria-pressed=true]'),seg=this.el('.seg');if(on&&seg.scrollWidth>seg.clientWidth)seg.scrollLeft=on.offsetLeft-(seg.clientWidth-on.offsetWidth)/2;
  this.el('[data-do=live]').setAttribute('aria-pressed',String(this.isLive));
  this.el('#speed').hidden=this.isLive;
  this.el('[data-do=talk]').hidden=this.cam!==((this.config&&this.config.talk_cam)||'doorbell')||!(this.config&&this.config.talk);
 }
 bounds(t,reset=false){
  this.target=t;
  const span=+this.el('#span').value;
  const end=this.isLive?now():reset||t<+this.range.min||t>+this.range.max?Math.min(now(),t+span/2):+this.range.max;
  this.setWindow(Math.round(end));this.range.value=t;this.el('#time').textContent=stamp(t);
  if(reset)this.picker(t);
 }
 choices(id,options,current){
  const e=this.el('#'+id);
  e.replaceChildren(...options.map(([value,label])=>new Option(label,String(value))));
  if(options.some(([value])=>String(value)===String(current)))e.value=String(current);
  e.disabled=!options.length;
 }
 async hours(cam){
  if(this.index?.cam===cam && now()-this.index.at<20)return this.index.rows;
  let summary=await this.h.callWS({type:'frigate/recordings/summary',instance_id:'frigate',camera:cam,timezone:'UTC'});
  if(typeof summary==='string')summary=JSON.parse(summary);
  const rows=[];
  for(const day of summary)for(const x of day.hours){
   const start=Date.parse(day.day+'T'+String(x.hour).padStart(2,'0')+':00:00Z')/1000;
   if(x.duration>0&&start<now())rows.push({start,motion:+x.motion,seen:+x.events||+x.objects||0,day:localDate(start).slice(0,10)});
  }
  rows.sort((a,b)=>b.start-a.start);
  if(cam===this.cam)this.index={cam,at:now(),rows};
  return rows;
 }
 async hourData(cam,start){
  const key=cam+'_'+start;
  const cached=this.hourCache.get(key);
  if(cached&&now()-cached.at<(start+3600<now()?120:10))return cached.rows;
  const rows=await this.segments(cam,start,Math.min(start+3600,now()));
  if(this.hourCache.size>=4)this.hourCache.delete(this.hourCache.keys().next().value);
  this.hourCache.set(key,{at:now(),rows});
  return rows;
 }
 minutesFor(rows,start){
   const minutes=[];
   for(let n=0;n<60;n++){
    const lo=start+n*60, hi=lo+60;
    const r=rows.find(x=>x.start_time<hi&&x.end_time>lo&&Math.ceil(Math.max(lo,x.start_time))<Math.min(hi,x.end_time));
    if(r)minutes.push([Math.ceil(Math.max(lo,r.start_time)),':'+String(n).padStart(2,'0')]);
   }
   return minutes;
 }
 async picker(t,part='all'){
  const seq=++this.pickId,cam=this.cam;
  const valid=()=>seq===this.pickId&&this.running&&cam===this.cam;
  const go=this.el('[data-do=jump]');
  go.disabled=true;
  this.choices('minute',[],null);
  this.el('#minute').add(new Option('…',''));
  if(part==='all'){
   this.choices('date',[],null);this.el('#date').add(new Option('Loading…',''));
   this.choices('hour',[],null);
  }
  try{
   const hours=await this.hours(cam);
   if(!valid())return;
   if(!hours.length)throw Error('empty');
   const desired=hours.find(x=>t>=x.start&&t<x.start+3600)??hours[0];
   if(part==='all'){
    const days=[...new Map(hours.map(x=>[x.day,new Date(x.start*1000).toLocaleDateString([],{month:'short',day:'numeric',weekday:'short'})]))];
    this.choices('date',days,desired.day);
   }
   const date=this.el('#date').value;
   if(part!=='hour'){
    const slots=hours.filter(x=>x.day===date);
    this.choices('hour',slots.map(x=>[x.start,new Date(x.start*1000).toLocaleTimeString('en-US',{hour:'numeric',hour12:true})]),desired.start);
   }
   const start=Number(this.el('#hour').value);
   if(!start)throw Error('empty');
   const rows=await this.hourData(cam,start);
   if(!valid())return;
   const minutes=this.minutesFor(rows,start);
   const choice=minutes.find(([s])=>Math.floor(s/60)===Math.floor(t/60))??(part==='all'?minutes.at(-1):minutes[0]);
   this.choices('minute',minutes,choice?.[0]);
   go.disabled=!minutes.length;
   if(!minutes.length)this.el('#minute').add(new Option('None',''));
  }catch{
   if(!valid())return;
   this.choices('minute',[],null);this.el('#minute').add(new Option('—',''));
   if(!this.el('#date').value)this.el('#date').replaceChildren(new Option('No times',''));
   go.disabled=false;go.textContent='Retry';return;
  }
  go.textContent='Go';
 }
 async nextRecorded(cam,t,direction){
  const hours=await this.hours(cam);
  const candidates=hours.filter(x=>direction<0?x.start<=t:x.start+3600>t);
  if(direction>0)candidates.reverse();
  for(const {start} of candidates){
   const rows=await this.hourData(cam,start);
   if(cam!==this.cam||!this.running)return null;
   for(const x of direction<0?[...rows].reverse():rows){
    const first=Math.ceil(x.start_time),last=Math.ceil(x.end_time)-1;
    if(first>last)continue;
    if(direction<0&&first<=t)return Math.max(first,Math.min(t,last-2));
    if(direction>0&&last>=t)return Math.max(first,t);
   }
  }
  return null;
 }
 async segments(cam,after,before){
  const raw=await this.h.callWS({type:'frigate/recordings/get',instance_id:'frigate',camera:cam,after,before});
  return (typeof raw==='string'?JSON.parse(raw):raw).sort((a,b)=>a.start_time-b.start_time);
 }
 async coverage(cam,from,to){
  const ctx=this.el('#coverage').getContext('2d');
  try{
   const rows=await this.segments(cam,from,to);
   if(!this.running||cam!==this.cam||this.coverEnd!==to||this.coverSpan!==to-from)return;
   this.cover={cam,from,to,rows};
   const scale=1000/(to-from);
   ctx.clearRect(0,0,1000,7);
   for(const r of rows){
    ctx.fillStyle=r.objects>0?'#fbbf24':'#5b8def';
    ctx.fillRect((r.start_time-from)*scale,0,Math.max(1,(r.end_time-r.start_time)*scale),7);
   }
   this.el('#legend').innerHTML=rows.length?'<span style="color:#7ea6f5">Recorded</span> · <span style="color:#fbbf24">Activity</span>':'No recordings in this window';
  }catch{ctx.clearRect(0,0,1000,7);this.el('#legend').textContent=''}
 }
 action({cam,do:op,skip,motion,pan,day,hour}){
  if(day)return this.renderArchive(day);
  if(hour){this.closeArchive(false);return this.replay(+hour,true)}
  if(cam&&cam!==this.cam&&this.archOpen){this.cam=cam;this.coverCam=null;this.controls();return this.renderArchive()}
  if(op==="archive")return this.archOpen?this.closeArchive():this.openArchive();
  if(op==="home"&&this.archOpen)return this.closeArchive();
  if(op==="live"&&this.archOpen)this.closeArchive(false);
  if(motion)return this.motion(+motion);
  if(pan)return this.pan(+pan*Number(this.el('#span').value));
  if(cam&&cam!==this.cam){this.coverCam=null;this.clearPlayer();this.cam=cam;this.dropPreview();return this.isLive?this.live():this.replay(this.target,true)}
  if(op==='talk'&&this.config&&this.config.talk){history.pushState(null,'',this.config.talk);window.dispatchEvent(new CustomEvent('location-changed',{detail:{replace:false}}));return}
  if(op==='home'){
    history.pushState(null,'',(this.config&&this.config.home)||'/ll-tablet/home');
    window.dispatchEvent(new CustomEvent('location-changed',{detail:{replace:false}}));return;
  }
  if(op==='live')return this.live();
  if(op==='play'&&this.isLive)return this.livePaused?this.live():this.pauseLive();
  if(op==='play'&&this.movie){if(this.movie.paused)this.movie.play().catch(()=>{});else this.movie.pause()}
  if(op==='jump'){
   const t=Number(this.el('#minute').value);
   if(t>0&&t<=now())this.replay(t,true);else this.picker(this.target);
  }
  if(skip){
   const t=Math.min(now(),this.target+Number(skip));
   this.dragging=true;this.movie?.pause();this.bounds(t);this.badge('Seeking · '+stamp(t));
   clearTimeout(this.skipTimer);this.skipTimer=setTimeout(()=>this.replay(t,false,Math.sign(+skip)),140);
  }
 }
 pauseLive(){
  const deep=r=>{if(!r)return;for(const e of r.querySelectorAll('*')){if(e.tagName==='VIDEO'&&e.videoWidth)return e;if(e.shadowRoot){const v=deep(e.shadowRoot);if(v)return v}}};
  const v=deep(this.el('#player'));let still='';
  if(v)try{const c=document.createElement('canvas');c.width=v.videoWidth;c.height=v.videoHeight;c.getContext('2d').drawImage(v,0,0);still=c.toDataURL('image/jpeg',.9)}catch{}
  const keep=still?'':this.el('#poster').src;
  this.clearPlayer();this.livePaused=true;
  const img=this.el('#poster');if(still||keep){img.src=still||keep;img.hidden=false}
  this.el('[data-do=play]').innerHTML=I.play;this.badge('Paused · tap play for live');
 }
 async openArchive(){
  this.archWas={live:this.isLive,t:this.target};
  this.clearPlayer();this.dropPreview();this.isLive=false;this.archOpen=true;this.badge('');
  this.el('main').classList.add('arch');this.el('[data-do=archive]').setAttribute('aria-pressed','true');this.controls();
  this.el('[data-do=live]').setAttribute('aria-pressed','false');
  return this.renderArchive();
 }
 closeArchive(resume=true){
  if(!this.archOpen)return;
  this.archOpen=false;++this.archId;this.archIO?.disconnect();this.archUrls?.forEach(u=>URL.revokeObjectURL(u));this.archUrls=[];
  this.el('main').classList.remove('arch');this.el('[data-do=archive]').setAttribute('aria-pressed','false');
  if(resume){const w=this.archWas||{live:true};return w.live?this.live():this.replay(w.t,true)}
 }
 async renderArchive(day){
  const id=this.archId=(this.archId||0)+1,cam=this.cam,hours=this.el('#hours'),days=this.el('#days');
  this.archIO?.disconnect();this.archUrls?.forEach(u=>URL.revokeObjectURL(u));this.archUrls=[];
  if(!hours.children.length)hours.innerHTML='<p class="empty">Loading…</p>';
  let rows=null;try{rows=await this.hours(cam)}catch{}
  if(id!==this.archId)return;
  if(!rows||!rows.length){days.replaceChildren();this.el('#acount').textContent='';hours.innerHTML='<p class="empty">No recordings yet.</p>';return}
  const list=[...new Set(rows.map(r=>r.day))];
  day=list.includes(day)?day:list.includes(this.archDay)?this.archDay:list[0];this.archDay=day;
  const today=localDate(now()).slice(0,10),yest=localDate(now()-86400).slice(0,10);
  const name=d=>d===today?'Today':d===yest?'Yesterday':new Date(d+'T12:00').toLocaleDateString([],{weekday:'short',month:'short',day:'numeric'});
  days.replaceChildren(...list.map(d=>{const b=document.createElement('button');b.dataset.day=d;b.textContent=name(d);b.setAttribute('aria-pressed',String(d===day));return b}));
  this.el('#acount').textContent=list.length+(list.length===1?' day':' days');
  hours.replaceChildren(...rows.filter(r=>r.day===day).map(r=>{
   const b=document.createElement('button'),label=new Date(r.start*1000).toLocaleTimeString([],{hour:'numeric'});
   b.className='hr';b.dataset.hour=String(r.start);b.setAttribute('aria-label','Play '+name(day)+' '+label);
   b.innerHTML='<span class="ph">'+I.cal+'</span><img alt=""><b>'+label+'</b>'+(r.seen>0?'<i>'+r.seen+' seen</i>':'');return b}));
  this.el('#archive').scrollTop=0;
  const queue=[];let busy=0;
  const pump=()=>{while(busy<2&&queue.length){const b=queue.shift();busy++;this.archThumb(cam,b,id).finally(()=>{busy--;pump()})}};
  this.archIO=new IntersectionObserver(es=>{for(const e of es)if(e.isIntersecting){this.archIO.unobserve(e.target);queue.push(e.target)}pump()},{root:this.el('#archive'),rootMargin:'240px'});
  for(const b of hours.querySelectorAll('.hr'))this.archIO.observe(b);
 }
 async archThumb(cam,b,id){
  if(id!==this.archId)return;
  const t=Math.min(+b.dataset.hour+1800,now()-60);
  try{
   const res=await this.media(cam+'/recordings/'+t+'/snapshot.jpg?height=200',new AbortController().signal);
   if(!res.headers.get('Content-Type')?.startsWith('image/'))return;
   const blob=await res.blob();if(id!==this.archId||!blob.size)return;
   const u=URL.createObjectURL(blob);this.archUrls.push(u);
   const img=b.querySelector('img');img.onload=()=>img.classList.add('ok');img.src=u;
  }catch{}
 }
 async live(){
  this.clearPlayer();this.isLive=true;this.controls();this.bounds(now(),true);this.el('[data-do=play]').innerHTML=I.pause;
  const id=this.rev,entity='camera.'+this.cam,state=this.h.states[entity];
  if(!state||['unknown','unavailable'].includes(state.state)){
   this.badge('Camera offline · Recordings are still available',true);return;
  }
  this.badge('Connecting · still preview');
  const img=this.el('#poster');
  if(state.attributes.entity_picture){img.src=state.attributes.entity_picture;img.hidden=false}
  this.schedulePreview(now()-35,700);
  import('./vendor/hls-1.7.5.js').catch(()=>{});
  // Refresh while the decoder starts. Do not label these stills as live video.
  if(img.src)this.refreshStill=setInterval(()=>{
   if(id!==this.rev||img.hidden){clearInterval(this.refreshStill);return}
   if(!this.dragging&&img.complete){
    const still=new URL(state.attributes.entity_picture,location.origin);
    if(still.origin===location.origin){still.searchParams.set('_',String(Date.now()));img.src=still.href}
   }
  },480);
  if(this.cam==='doorbell'&&window.MediaSource?.isTypeSupported('video/mp4; codecs="avc1.640029,mp4a.40.2"')){
   this.startMSE(id,entity,state).catch(()=>{if(id===this.rev)this.nativeLive(id,entity,state)});
  }else this.nativeLive(id,entity,state);
 }
 // The Fire WebView sometimes stalls negotiating HA's doorbell WebRTC session.
 // Use the already recording H.264 feed via a short-lived, HA-signed go2rtc socket.
 async startMSE(id,entity,state){
  const source=new MediaSource(),v=document.createElement('video');
  const src=URL.createObjectURL(source);
  let socket,buffer,check,closed=false,last=performance.now(),position=-1,started=false;
  const queue=[];
  const close=()=>{
   if(closed)return;
   closed=true;clearInterval(check);queue.length=0;
   socket?.close();v.pause();v.removeAttribute('src');v.load();v.remove();URL.revokeObjectURL(src);
  };
  this.closeMSE=close;
  const fallback=()=>{
   if(closed||id!==this.rev)return;
   close();this.closeMSE=null;
   this.nativeLive(id,entity,state);
  };
  const flush=()=>{
   if(closed||!buffer||buffer.updating||!queue.length)return;
   try{
    if(buffer.buffered.length&&v.currentTime-buffer.buffered.start(0)>12){
     buffer.remove(buffer.buffered.start(0),v.currentTime-4);return;
    }
    buffer.appendBuffer(queue.shift());
   }catch{fallback()}
  };
  v.muted=true;v.autoplay=true;v.playsInline=true;v.controls=true;
  v.onplaying=()=>{
   if(closed||id!==this.rev)return;
   this.mode='MSE';started=true;
   this.el('#poster').hidden=true;
   if(!this.dragging)this.badge('● Live');
  };
  v.onerror=fallback;
  source.addEventListener('sourceopen',async()=>{
   if(closed)return;
   try{
    const signed=await this.h.callWS({type:'auth/sign_path',path:api+'/go2rtc/ws/api/ws?src='+this.cam+'_main',expires:30});
    if(closed)return;
    const url=new URL(signed.path,location.origin);
    if(url.origin!==location.origin||!url.pathname.startsWith(api+'/go2rtc/ws/'))throw Error();
    url.protocol=location.protocol==='https:'?'wss:':'ws:';
    socket=new WebSocket(url.href);socket.binaryType='arraybuffer';
    socket.onopen=()=>socket.send(JSON.stringify({type:'mse',value:'avc1.640029,avc1.42E01E,mp4a.40.2,opus'}));
    socket.onerror=socket.onclose=fallback;
    socket.onmessage=({data})=>{
     if(closed)return;
     try{
      if(typeof data==='string'){
       const m=JSON.parse(data);
       if(m.type!=='mse'||!MediaSource.isTypeSupported(m.value))return fallback();
       buffer=source.addSourceBuffer(m.value);
       buffer.addEventListener('updateend',flush);buffer.addEventListener('error',fallback);
      }else{
       if(queue.length>64)return fallback();
       queue.push(data);flush();
      }
     }catch{fallback()}
    };
   }catch{fallback()}
  },{once:true});
  this.el('#player').append(v);v.src=src;
  check=setInterval(()=>{
   if(closed||id!==this.rev)return;
   if(started&&v.paused){last=performance.now();return}
   if(v.currentTime!==position){position=v.currentTime;last=performance.now()}
   if(performance.now()-last>(started?4400:3100))return fallback();
   if(started&&!v.seeking&&v.buffered.length){
    const edge=v.buffered.end(v.buffered.length-1);
    if(edge-v.currentTime>2.2)v.currentTime=Math.max(0,edge-.45);
   }
  },300);
 }
 async nativeLive(id,entity,state){
  this.mode='HA';
  const img=this.el('#poster');if(img.src)img.hidden=false;
  const stream=this.stream=document.createElement('ha-camera-stream');
  Object.assign(stream,{hass:this.h,stateObj:state,controls:true,muted:true,fitMode:'contain',id:'stream'});
  this.el('#player').append(stream);
  if(!customElements.get('ha-camera-stream')){
   try{const helpers=await window.loadCardHelpers();await helpers.createCardElement({type:'picture-entity',entity,camera_view:'live'})}catch{}
  }
  const find=root=>{
   if(!root)return;
   for(const e of root.querySelectorAll('*')){
    if(e.tagName==='VIDEO'&&e.readyState>=2&&!e.paused&&e.videoWidth)return e;
    if(e.shadowRoot){const v=find(e.shadowRoot);if(v)return v}
   }
  };
  let tries=0;
  const monitor=()=>{
   if(id!==this.rev)return;
   const v=find(stream.shadowRoot);
   if(v){
    img.hidden=true;if(!this.dragging)this.badge('● Live');return;
   }
   if(++tries===130&&!this.dragging){img.hidden=true;this.badge('Waiting for video · tap Live to retry',true)}
   this.timeout=setTimeout(monitor,tries>130?750:55);
  };monitor();

 }
 bindTimeline(){
  const track=this.el('#track'),points=new Map();
  const span=()=>+this.el('#span').value;
  const fraction=x=>Math.min(1,Math.max(0,(x-track.getBoundingClientRect().left-8)/Math.max(1,track.clientWidth-16)));
  let zoom=null,anchor=0,distance=0,edge=0,last=0,raf=0;
  const update=x=>{
   const ratio=fraction(x),width=span();
   this.drag(Math.round(+this.range.min+ratio*width));
  };
  const tick=ms=>{
   if(!edge||!points.size||zoom||!this.running)return;
   if(ms-last>65){
    last=ms;
    const end=Math.min(now(),+this.range.max+edge*Math.max(1,Math.round(span()/100)));
    if(end!==+this.range.max){
     this.setWindow(end);update([...points.values()][0]);
    }
   }
   raf=requestAnimationFrame(tick);
  };
  const stopEdge=()=>{edge=0;cancelAnimationFrame(raf);clearTimeout(this.edgeTimer)};
  const pinch=()=>{
   const [a,b]=points.values(),d=Math.max(16,Math.abs(a-b));
   const want=Math.max(60,Math.min(7200,zoom*distance/d));
   const widths=[60,300,900,1800,3600,7200];
   const size=widths.reduce((a,b)=>Math.abs(Math.log(a/want))<Math.abs(Math.log(b/want))?a:b);
   this.el('#span').value=String(size);
   this.setWindow(Math.min(now(),Math.round(anchor+(1-fraction((a+b)/2))*size)));
   this.drag(Math.min(+this.range.max,Math.max(+this.range.min,Math.round(anchor))));
  };
  track.onpointerdown=e=>{
   if(e.button!==0||points.size>1)return;
   e.preventDefault();if(e.isTrusted)track.setPointerCapture(e.pointerId);
   points.set(e.pointerId,e.clientX);
   if(points.size===2){
    stopEdge();const [a,b]=points.values();distance=Math.max(16,Math.abs(a-b));zoom=span();
    anchor=+this.range.min+fraction((a+b)/2)*zoom;pinch();
   }else{zoom=null;update(e.clientX)}
  };
  track.onpointermove=e=>{
   if(!points.has(e.pointerId))return;
   points.set(e.pointerId,e.clientX);
   if(zoom){if(points.size===2)pinch();return}
   const r=fraction(e.clientX),dir=r<.025?-1:r>.975?1:0;
   if(dir!==edge){
    stopEdge();edge=dir;
    if(edge)this.edgeTimer=setTimeout(()=>{raf=requestAnimationFrame(tick)},360);
   }
   if(!this.drawFrame)this.drawFrame=requestAnimationFrame(()=>{
    this.drawFrame=null;if(points.size===1&&!zoom)update([...points.values()][0]);
   });
  };
  track.onpointerup=track.onpointercancel=track.onlostpointercapture=e=>{
   if(!points.has(e.pointerId))return;
   stopEdge();cancelAnimationFrame(this.drawFrame);this.drawFrame=null;
   if(!zoom&&e.type==='pointerup')update(e.clientX);
   points.delete(e.pointerId);if(points.size)return;
   zoom=null;if(this.running&&this.dragging)this.replay(this.target);
  };
  track.onwheel=e=>{
   if(e.ctrlKey||e.metaKey)return;
   e.preventDefault();
   const diff=Math.sign(Math.abs(e.deltaX)>Math.abs(e.deltaY)?e.deltaX:e.deltaY);
   if(diff)this.pan(-diff*Math.round(span()/8),240);
  };
  this.cancelGestures=()=>{points.clear();stopEdge();cancelAnimationFrame(this.drawFrame);this.drawFrame=null;zoom=null};
 }
 setWindow(end){
  const span=+this.el('#span').value;
  this.range.max=end;this.range.min=end-span;
  if(this.lastEnd!==end||this.lastSpan!==span){
   this.el('#first').textContent=stamp(end-span);this.el('#last').textContent=stamp(end);
   this.lastEnd=end;this.lastSpan=span;
  }
  if(this.coverCam!==this.cam||this.coverSpan!==span||Math.abs(end-this.coverEnd)>Math.min(12,span/10)){
   this.coverCam=this.cam;this.coverEnd=end;this.coverSpan=span;
   this.el('#coverage').getContext('2d').clearRect(0,0,1000,7);
   this.el('#legend').textContent='';this.cover=null;
   clearTimeout(this.coverTimer);this.coverTimer=setTimeout(()=>this.coverage(this.cam,end-span,end),130);
  }
 }
 pan(delta,delay=120){
  const target=Math.min(now(),this.target+delta);
  this.setWindow(Math.min(now(),Math.round(target+Number(this.el('#span').value)/2)));
  this.drag(target);
  this.skipTimer=setTimeout(()=>this.replay(target,false,Math.sign(delta)),delay);
 }
 async motion(direction){
  const cam=this.cam,t=this.target,job=++this.navId;
  this.badge('Looking for activity…');
  try{
   const hours=(await this.hours(cam)).filter(h=>h.seen>0&&(direction<0?h.start<t:h.start+3600>t));
   if(direction>0)hours.reverse();
   for(const h of hours){
    if(job!==this.navId||!this.running)return;
    const rows=await this.hourData(cam,h.start);
    if(job!==this.navId||!this.running)return;
    const candidates=rows.filter(r=>r.objects>0&&r.end_time>r.start_time);
    // Activity = a person, car or animal Frigate recognised (not leaves or light changes). Keep each stop distinct.
    const item=direction>0?candidates.find(r=>r.start_time>t+1):candidates.reverse().find(r=>r.start_time<t-2);
    if(item)return this.replay(Math.ceil(item.start_time),true,direction);
   }
   if(job===this.navId)this.badge(direction>0?'No later activity':'No earlier activity');
  }catch{if(job===this.navId)this.badge('Activity list unavailable · try again',true)}
 }

 // Use HA's authenticated Frigate app session, just like the HA sidebar.
 // Never persist an ingress URL or expose the Frigate backend on the LAN.
 async mediaRoot(){
  if(this.ingress&&this.ingress.until>now())return this.ingress.root;
  if(this.connecting)return this.connecting;
  if(this.retryAfter>now())throw Error('Preview temporarily unavailable');
  this.connecting=(async()=>{
   const slug='ccab4aaf_frigate';
   const info=await this.h.callWS({type:'supervisor/ingress/info',slug});
   const u=new URL(info.ingress_url,location.origin);
   if(u.origin!==location.origin||!u.pathname.startsWith('/api/hassio_ingress/'))throw Error('Preview unavailable');
   const {session}=await this.h.callWS({type:'supervisor/ingress/session',slug});
   document.cookie='ingress_session='+session+';path=/api/hassio_ingress/;SameSite=Strict'+(location.protocol==='https:'?';Secure':'');
   const root=u.pathname.replace(/\/$/,'')+'/api/';
   this.ingress={root,until:now()+300};
   return root;
  })();
  try{return await this.connecting}catch(e){this.retryAfter=now()+60;throw e}
  finally{this.connecting=null}
 }
 async media(path,signal){
  const root=await this.mediaRoot();
  if(signal.aborted)throw Error('cancelled');
  const res=await fetch(root+path,{signal,redirect:'error',credentials:'same-origin',cache:'no-store',referrerPolicy:'no-referrer'});
  if(res.status===401||res.status===403){this.ingress=null;this.retryAfter=now()+10}
  if(!res.ok)throw Error('Missing preview');
  return res;
 }
 dropPreview(){
  clearTimeout(this.pending);clearTimeout(this.fineTimer);clearTimeout(this.hoverTimer);
  this.warmAbort?.abort();this.fineAbort?.abort();this.hoverAbort?.abort();
  this.frames=[];this.imageId++;this.previewAt=null;
  this.video.hidden=true;this.video.removeAttribute('src');
  for(const v of this.images.values())URL.revokeObjectURL(v);
  this.images.clear();this.windowKey='';
 }
 remember(t,blob){
  if(this.images.has(t))return;
  this.images.set(t,URL.createObjectURL(blob));
  while(this.images.size>88){
   const victim=[...this.images.keys()].find(k=>k!==this.previewAt);
   URL.revokeObjectURL(this.images.get(victim));this.images.delete(victim);
  }
 }
 async getFrame(t,file,signal){
  if(this.images.has(t))return;
  const path=file?'preview/'+encodeURIComponent(file)+'/thumbnail.webp':
      this.cam+'/recordings/'+t+'/snapshot.jpg?height=288';
  const res=await this.media(path,signal);
  if(!res.headers.get('Content-Type')?.startsWith('image/'))return;
  const blob=await res.blob();
  if(!signal.aborted&&this.running&&blob.size)this.remember(t,blob);
 }
 schedulePreview(t,delay=220){
  clearTimeout(this.pending);
  if(!this.running)return;
  this.pending=setTimeout(()=>this.warmPreview(t),delay);
 }
 async warmPreview(t){
  const cam=this.cam,span=Number(this.el('#span').value);
  const cap=now()-2,center=Math.min(t,cap),key=cam+'/'+span+'/'+Math.floor(center/45);
  if(key===this.windowKey&&this.images.size)return;
  this.windowKey=key;this.warmAbort?.abort();
  const controller=this.warmAbort=new AbortController(),signal=controller.signal;
  const lo=Math.max(0,Math.min(center-Math.floor(span*.6),cap-span)-100),hi=Math.min(cap,center+Math.floor(span*.6)+100);
  try{
   const data=await (await this.media('preview/'+cam+'/start/'+lo+'/end/'+hi+'/frames',signal)).json();
   if(signal.aborted)return;
   const indexed=new Map();
   for(const file of data){
    if(typeof file!=='string'||!file.startsWith('preview_'+cam+'-'))continue;
    const m=file.match(/-(\d+(?:\.\d+)?)\.webp$/);
    if(m&&+m[1]>=lo&&+m[1]<=hi)indexed.set(+m[1],file);
   }
   this.frames=[...indexed].map(([at,file])=>({at,file})).sort((a,b)=>a.at-b.at);
   // Warm evenly spaced frames and denser neighbors. Two small image transfers at most.
   const targets=new Set();
   for(const s of [center,center-6,center+6,center-18,center+18,...Array.from({length:44},(_,i)=>lo+(hi-lo)*i/43)]){
    const f=this.nearest(this.frames,s,Math.max(30,span/30));
    if(f)targets.add(f);
   }
   const work=[...targets].filter(f=>!this.images.has(f.at));
   const runner=async()=>{
    while(work.length&&!signal.aborted){
     const f=work.shift();
     try{await this.getFrame(f.at,f.file,signal)}catch{}
    }
   };
   await Promise.all([runner(),runner()]);
   // Archived hours can lack source webps. Only a few on-demand decodes, never a bulk export.
   if(!signal.aborted&&(!this.frames.length||!this.nearest(this.frames,center,35))){
    for(const offset of new Set([0,-15,15,-Math.round(span/4),Math.round(span/4),-Math.round(span/2),Math.round(span/2)])){
     if(signal.aborted||this.dragging||this.isLive)break;
     const s=Math.round(center+offset);
     if(s>=now()-5||this.hasRecording(s)===false||this.images.has(s))continue;
     try{await this.getFrame(s,null,signal)}catch{}
     await new Promise(r=>setTimeout(r,180));
    }
   }
  }catch{if(!signal.aborted)this.windowKey=''}
 }
 nearest(list,t,max){
  let found=null;
  for(const f of list){const d=Math.abs(f.at-t);if(d<=max){max=d;found=f}}
  return found;
 }
 hasRecording(t){
  const data=this.cover;
  if(!data||data.cam!==this.cam||t<data.from||t>data.to-2||t>now()-18)return null;
  return data.rows.some(r=>r.start_time<=t&&r.end_time>t);
 }
 showFrame(at){
  const src=this.images.get(at);
  if(!src)return;
  const token=++this.imageId;
  const present=()=>{
   if(token!==this.imageId||!this.dragging||!this.running)return;
   this.video.src=src;this.video.hidden=false;this.previewAt=at;
   this.badge('Frame '+stamp(at)+'  ·  Release to play');
  };
  if(at===this.previewAt){present();return}
  const img=new Image();img.onload=present;img.src=src;
 }
 paintPreview(t){
  const nearest=this.nearest([...this.images.keys()].map(at=>({at})),t,Math.min(30,Number(this.el('#span').value)/10));
  if(!nearest||this.hasRecording(t)===false)return false;
  this.showFrame(nearest.at);return true;
 }
 drag(t){
  clearTimeout(this.skipTimer);clearTimeout(this.hoverTimer);clearTimeout(this.fineTimer);
  ++this.navId;this.dragging=true;this.movie?.pause();this.target=t;
  this.el('#time').textContent=stamp(t);this.range.value=t;
  const gap=this.hasRecording(t)===false;
  if(!this.paintPreview(t)){
   this.imageId++;this.video.hidden=true;
   this.badge(gap?'Recording gap · release to skip':'Seeking · '+stamp(t));
  }
  if(gap)return;
  const current=()=>this.dragging&&this.target===t&&this.running;
  const near=this.nearest(this.frames,t,12);
  if(near&&!this.images.has(near.at)){
   this.hoverTimer=setTimeout(async()=>{
    this.hoverAbort?.abort();const c=this.hoverAbort=new AbortController();
    try{await this.getFrame(near.at,near.file,c.signal);if(current())this.paintPreview(t)}catch{}
   },40);
  }
  // Refine on a short dwell. Never issue a server-side decode on every pointer event.
  this.fineTimer=setTimeout(async()=>{
   if(!current()||t>now()-3)return;
   const cached=this.images.has(t);
   if(cached){this.showFrame(t);return}
   this.fineAbort?.abort();const c=this.fineAbort=new AbortController();
   try{
    await this.getFrame(t,null,c.signal);
    if(current()&&this.images.has(t))this.showFrame(t);
   }catch{
    if(current()&&this.video.hidden)this.badge('No preview · release for recorded video');
   }
  },190);
 }

 async replay(t,reset=false,direction=-1,snapped=false,recovered=false){
  ++this.navId;this.imageId++;this.fineAbort?.abort();this.hoverAbort?.abort();
  if(t>=now()-2)return this.live();
  if(!reset)this.picker(t);
  const keep=!this.isLive&&this.movie&&this.movie.readyState>=2&&t>=this.begin&&t<this.end-1;
  if(keep){
   clearTimeout(this.skipTimer);this.dragging=false;this.video.hidden=true;
   this.movie.currentTime=t-this.begin;this.bounds(t,reset);this.badge('Replay');this.movie.play().catch(()=>{});this.schedulePreview(t,700);return;
  }
  const hasPreview=this.dragging&&!this.video.hidden&&Math.abs(this.previewAt-t)<=10;
  this.clearPlayer();this.isLive=false;this.controls();this.bounds(t,reset);
  if(hasPreview)this.video.hidden=false;
  this.badge(hasPreview?'Frame '+stamp(this.previewAt)+' · opening '+clock(t):'Opening · '+stamp(t));
  const id=this.rev;
  const fail=msg=>{if(id===this.rev){this.clearPlayer();this.badge(msg,true);this.el('[data-do=play]').hidden=true}};
  try{
   const cam=this.cam;
   const [list,{default:Hls}]=await Promise.all([
    this.segments(cam,t-20,Math.min(t+360,now())),
    import('./vendor/hls-1.7.5.js')
   ]);
   if(id!==this.rev)return;
   let i=list.findIndex(x=>x.start_time<=t&&x.end_time>t);
   if(i<0)i=list.findIndex(x=>x.start_time>t&&x.start_time-t<0.6);
   if(i<0){
    if(snapped)return fail('Recording no longer available · choose another minute');
    let near=await this.nextRecorded(cam,t,direction);
    if(id!==this.rev)return;
    if(near===null&&direction>0)return this.live();
    if(near===null)near=await this.nextRecorded(cam,t,1);
    if(id!==this.rev)return;
    if(near===null||near===t)return fail('No recording available · choose another minute');
    return this.replay(near,true,direction,true);
   }
   let j=i;
   while(j+1<list.length && list[j+1].start_time-list[j].end_time<0.6)j++;
   const begin=this.begin=recovered?Math.max(t,list[i].start_time):list[i].start_time,end=this.end=list[j].end_time;
   if(end<=t)return fail('Recording is not ready yet');
   const manifest=until=>api+'/vod/'+cam+'/start/'+begin+'/end/'+until+'/master.m3u8';
   const movie=this.movie=document.createElement('video');
   // Give jumps a timestamped image while slow tablets buffer the first segment.
   if(!hasPreview||this.previewAt!==t){
    this.posterTimer=setTimeout(async()=>{
     if(id!==this.rev||this.dragging||movie.readyState>=2)return;
     const ac=this.posterRequest=new AbortController();
     try{
      await this.getFrame(t,null,ac.signal);
      if(id===this.rev&&!ac.signal.aborted&&!this.dragging&&movie.readyState<2&&this.images.has(t)){
       this.video.src=this.images.get(t);this.video.hidden=false;this.previewAt=t;
       this.badge('Frame '+stamp(t)+' · loading video');
      }
     }catch{}
    },300);
   }
   movie.playsInline=true;movie.muted=true;movie.controls=true;movie.autoplay=true;
   movie.playbackRate=+this.el('#speed').value;
   this.el('#player').append(movie);
   this.timeout=setTimeout(()=>fail('Playback timed out · choose another time or All recordings'),15000);
   const button=this.el('[data-do=play]');
   button.innerHTML=I.pause;
   movie.onplaying=()=>{if(id===this.rev){clearTimeout(this.timeout);clearTimeout(this.posterTimer);this.posterRequest?.abort();if(this.dragging){movie.pause();return}this.video.hidden=true;button.innerHTML=I.pause;this.badge(snapped?'Replay · skipped gap':'Replay')}};
   movie.onpause=()=>{if(id===this.rev)button.innerHTML=I.play};
   movie.ontimeupdate=()=>{if(id===this.rev&&!this.dragging&&movie.readyState>=2)this.bounds(Math.floor(begin+movie.currentTime))};
   movie.onended=()=>{if(id!==this.rev)return;if(this.end>=now()-15)this.live();else this.replay(Math.ceil(this.end),false,1)};
   if(!Hls.isSupported())return fail('Open All recordings for this browser');
   const hls=this.hls=new Hls({startPosition:Math.max(0,t-begin),maxBufferLength:12,maxMaxBufferLength:24,backBufferLength:6,
    xhrSetup:(xhr,path)=>{
     const u=new URL(path,location.origin);
     if(u.origin!==location.origin||!u.pathname.startsWith(api+'/vod/'))throw Error('Unexpected media source');
     xhr.setRequestHeader('Authorization','Bearer '+this.h.auth.data.access_token);
    }
   });
   let shortRetry=false;
   hls.on(Hls.Events.ERROR,(_,err)=>{
    if(id!==this.rev)return;
    if(err.response?.code===503&&!recovered&&!movie.readyState&&err.frag?.sn===1&&i+1<list.length){
     const after=Math.ceil(Math.max(list[i].end_time,list[i+1].start_time));
     if(after>t&&after-t<14){this.replay(after,true,1,true,true);return}
    }
    if(!err.fatal)return;
    if(!shortRetry&&end>t+45&&err.type===Hls.ErrorTypes.NETWORK_ERROR){
     shortRetry=true;this.end=Math.min(t+45,end);
     hls.loadSource(manifest(this.end));return;
    }
    fail('Playback unavailable · try All recordings');
   });
   hls.attachMedia(movie);hls.loadSource(manifest(end));
   this.schedulePreview(t,700);
  }catch{fail('Unable to open this recording · try All recordings')}
 }
}
if(!customElements.get('camera-replay'))customElements.define('camera-replay',CameraReplay);
