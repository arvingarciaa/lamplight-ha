// Lamplight house map: shows the t90-map-card's 3D floor only (no card controls),
// locked to Night, and turns map taps into our own room ticks (input_booleans).
const ROOM_TICKS = {
  '1st Floor': {1: 'input_boolean.vacuum_room_kitchen', 2: 'input_boolean.vacuum_room_living_room', 3: 'input_boolean.vacuum_room_room'},
  '2nd Floor': {1: 'input_boolean.vacuum_room_2f_master', 2: 'input_boolean.vacuum_room_2f_emma', 3: 'input_boolean.vacuum_room_2f_living_room'},
};
const CARD_CSS = `.appearance,.robot-panel,.panel,dialog{display:none!important}
.cockpit,.map-row{display:block!important;padding:0!important;margin:0!important;border:0!important;background:none!important;box-shadow:none!important}
ha-card{background:none!important;border:0!important;box-shadow:none!important;overflow:hidden}
iframe{height:var(--ll-map-h,320px)!important;width:100%!important;border-radius:22px;opacity:0;transition:opacity .35s}
iframe.ll-ready{opacity:1}`;
const FRAME_CSS = `header,aside.device,footer,.dock-pin,.product{display:none!important}
html,body,main{margin:0!important;padding:0!important;height:100%!important;background:transparent!important}
main,.stage{display:block!important;height:100%!important;gap:0!important;width:100%!important;max-width:none!important;box-sizing:border-box}
.viewer{height:100%!important;border-radius:0!important;box-shadow:none!important}
.viewer canvas{touch-action:pan-y!important;cursor:pointer!important}`;

// Keep the 3D map alive between pages.
// A browser reloads an iframe whenever it leaves the page, and HA takes the Vacuum page out on every page switch,
// so the whole 764 KB 3D app was rebuilt on each visit. Now, just before HA switches pages, each map is moved
// (moveBefore keeps an iframe running) into a hidden garage, and moved back when its page returns.
const canMove = typeof Element.prototype.moveBefore === 'function';
const garage = () => {
  let g = document.getElementById('ll-map-garage');
  if (!g) { g = document.createElement('div'); g.id = 'll-map-garage'; g.style.display = 'none'; document.body.append(g); }
  return g;
};
const LIVE = new Set();  // ll-house-map elements on the page
const park = () => {
  if (!canMove) return;
  const g = garage();
  // The address has already changed here; park only the maps whose page is being left.
  for (const m of LIVE) if (m.page !== location.pathname && m.card && m.card.isConnected && m.card.parentNode !== g) g.moveBefore(m.card, null);
};
if (canMove && !window.__llMapPark) {
  window.__llMapPark = true;
  window.addEventListener('location-changed', park, true);  // HA's own navigation, before it swaps the page
  window.addEventListener('popstate', park, true);          // phone back / browser back
}

const hv = h => typeof h === 'number' ? h + 'px' : (h || '320px');  // px number or any CSS length

class LlHouseMap extends HTMLElement {
  setConfig(config) {
    if (!config.floor || !ROOM_TICKS[config.floor]) throw Error('floor must be "1st Floor" or "2nd Floor"');
    this.cfg = config;
    if (config.show_entity && !this.h) this.style.display = 'none';  // until we know the floor
    this.style.setProperty('--ll-map-h', hv(config.height));
    if (!this.shadowRoot) {
      this.attachShadow({mode: 'open'});
      this.shadowRoot.innerHTML = `<style>:host{display:block;position:relative}
        .ll-wait{position:absolute;inset:0;border-radius:22px;background:radial-gradient(circle at 50% 40%,#25304d,#121a30);
          display:flex;align-items:center;justify-content:center;color:rgba(255,255,255,.55);font:600 14px/1 system-ui,sans-serif;
          transition:opacity .35s;pointer-events:none;z-index:1}
        .ll-wait span{animation:llp 1.4s ease-in-out infinite}@keyframes llp{50%{opacity:.35}}
        :host(.ready) .ll-wait{opacity:0}
        .ll-label{position:absolute;left:16px;top:14px;z-index:2;font:800 15px/1 system-ui,sans-serif;color:#fff;
          padding:7px 12px;border-radius:999px;background:rgba(10,14,35,.55);pointer-events:none}</style><div class="ll-wait"><span>Loading map…</span></div>`;
      if (config.label) { const l = document.createElement('div'); l.className = 'll-label'; l.textContent = config.label; this.shadowRoot.append(l); }
      this.snapKey = 'llmap:' + config.map_entity + (config.slot || '');
      const snap = localStorage.getItem(this.snapKey);
      if (snap) { const w = this.shadowRoot.querySelector('.ll-wait'); w.style.background = `center/cover url(${snap})`; w.firstChild.remove(); }
      this.style.minHeight = hv(config.height);
    }
    setTimeout(() => {   // the 3D map card is optional: say so instead of loading forever
      const w = this.shadowRoot.querySelector('.ll-wait span');
      if (w && !customElements.get('t90-map-card')) { w.style.animation = 'none'; w.textContent = 'Install t90-map-card to see your floor in 3D'; }
    }, 6000);
    customElements.whenDefined('t90-map-card').then(() => this.init());
  }
  // show_entity: this map is only shown while that entity's state is this floor. Hidden = display:none,
  // which keeps the 3D map alive, so switching floors is instant (a conditional card reloaded it every time).
  shown() { const e = this.cfg.show_entity; return !e || (!!this.h && this.h.states[e]?.state === this.cfg.floor); }
  init() {
    if (!this.shown()) return;  // first built when its floor is picked
    const key = this.cfg.map_entity + (this.cfg.slot || ''), pool = (window.__llMapPool ||= {});
    if (!this.card) {
      this.card = pool[key] || document.createElement('t90-map-card');
      pool[key] = this.card;
      this.dock();
    }
    const c = this.cfg;
    this.card.setConfig({type: 'custom:t90-map-card', map_source: 'roborock_qrevo', entity: c.entity,
      map_entity: c.map_entity, maps: c.maps || {}, work_style: c.work_style});
    this.card.toggleRoom = id => this.tick(id);
    if (this.h) this.hass = this.h;
  }
  set hass(h) {
    this.h = h;
    const show = this.shown();
    if (this.style.display !== (show ? '' : 'none')) this.style.display = show ? '' : 'none';
    if (!show) return;
    if (!this.card) { if (customElements.get('t90-map-card')) this.init(); return; }
    const work = this.working(h), changed = work.on !== this.card.working;
    this.card.working = work.on; this.card.workingSince = work.since;
    this.card.hass = h;
    if (changed) try { this.card.syncMapRooms?.(); } catch (e) { /* map not ready yet */ }
    this.fix();
    this.syncTicks();
  }
  // Working = this floor's job is running: top view, path and green. Also while the robot
  // is at the dock washing its mop mid-job (the robot's own "cleaning" flag stays on).
  working(h) {
    const id = this.cfg.entity.split('.')[1], vac = h.states[this.cfg.entity], job = h.states[`binary_sensor.${id}_cleaning`];
    const map = h.states[`select.${id}_selected_map`];
    const on = !!vac && (job?.state === 'on' || ['cleaning', 'paused'].includes(vac.state)) && (!map || map.state === this.cfg.floor);
    const since = [vac, job, map].filter(Boolean).map(s => s.last_changed).sort().pop();
    return {on, since};
  }
  tick(id) {
    const ent = ROOM_TICKS[this.cfg.floor][id];
    if (ent && this.h) this.h.callService('input_boolean', 'toggle', {entity_id: ent});
  }
  syncTicks() {
    const ids = Object.entries(ROOM_TICKS[this.cfg.floor]).filter(([, e]) => this.h.states[e]?.state === 'on').map(([i]) => Number(i));
    const show = ids.length ? ids : Object.keys(ROOM_TICKS[this.cfg.floor]).map(Number);  // none ticked = whole floor
    const key = show.join(',');
    if (key === this.lastKey && this.card.selectedRooms?.size === show.length) return;
    this.lastKey = key;
    this.card.selectedRooms = new Set(show);
    this.card.rrSelectionFloor = this.card.rrFloor;
    try { this.card.syncMapRooms?.(); } catch (e) { /* map not ready yet */ }
  }
  fix() {
    const sr = this.card.shadowRoot;
    if (!sr) return;
    if (!sr.getElementById('ll-fix')) {
      const s = document.createElement('style'); s.id = 'll-fix'; s.textContent = CARD_CSS; sr.append(s);
    }
    if (this.card.dataset.appearance !== 'night') this.card.setAppearance?.('night');
    const frame = sr.querySelector('iframe');
    const doc = frame?.contentDocument;
    if (doc?.head && !doc.getElementById('ll-fix')) {
      const s = doc.createElement('style'); s.id = 'll-fix'; s.textContent = FRAME_CSS; doc.head.append(s);
      // Taps pick rooms; dragging must not spin or zoom the camera (keeps page scrolling on phones).
      const stop = e => { if (e.type === 'wheel' || e.buttons || e.pointerType === 'touch') e.stopImmediatePropagation(); };
      for (const t of ['pointermove', 'wheel']) frame.contentWindow.addEventListener(t, stop, {capture: true, passive: true});
      frame.contentWindow.t90SetAppearance?.('night');
    }
    if (frame && !frame.llLoad) { frame.llLoad = true; frame.addEventListener('load', () => this.fix()); }
    const ready = !!(doc && doc.getElementById('ll-fix') && this.card.mapReady && this.card.rrDisplayed);
    if (ready !== this.classList.contains('ready')) { this.classList.toggle('ready', ready); frame?.classList.toggle('ll-ready', ready); }
    if (ready && Date.now() - (this.snapAt || 0) > 30000) { this.snapAt = Date.now(); this.snap(doc); }
    const every = ready ? 1500 : 120;
    if (this.every !== every) {
      clearInterval(this.watch); this.every = every;
      this.watch = setInterval(() => { this.fix(); if (this.h) this.syncTicks(); }, every);
    }
  }
  snap(doc) {
    // Save a small picture of the map right after a frame is drawn, for an instant start next time.
    const cv = doc.querySelector('.viewer canvas'), win = doc.defaultView;
    if (!cv || !cv.width) return;
    win.requestAnimationFrame(() => win.requestAnimationFrame(() => { try {
      const k = Math.min(1, 640 / cv.width), c = document.createElement('canvas');
      c.width = cv.width * k; c.height = cv.height * k;
      c.getContext('2d').drawImage(cv, 0, 0, c.width, c.height);
      const url = c.toDataURL('image/jpeg', 0.8);
      if (url.length > 5000) localStorage.setItem(this.snapKey, url);
    } catch (e) { /* storage full or blank canvas */ } }));
  }
  dock() {  // bring the (maybe parked) map into this card without reloading it
    if (!this.card || this.card.parentNode === this.shadowRoot) return;
    if (!this.isConnected && this.card.isConnected) return;  // wait for connectedCallback, don't pull it out of the page
    if (canMove && this.card.isConnected && this.isConnected) this.shadowRoot.moveBefore(this.card, null);
    else this.shadowRoot.append(this.card);
  }
  disconnectedCallback() { LIVE.delete(this); clearInterval(this.watch); this.watch = null; this.every = 0; }
  connectedCallback() {
    LIVE.add(this);
    this.page = location.pathname;
    this.dock();
    if (this.card && this.h) this.fix();
  }
  getCardSize() { return typeof this.cfg?.height === 'number' ? Math.ceil(this.cfg.height / 50) : 8; }
}
customElements.define('ll-house-map', LlHouseMap);
