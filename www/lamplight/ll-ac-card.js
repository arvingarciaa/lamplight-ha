// Lamplight AC control. Card: [-] temperature [+]; tap the middle = on/off, hold = all controls in a sheet.
// + and - are grouped: the number moves at once, ONE command goes out 0.9 s after the last tap (one IR signal, not five).
(() => {
  if (customElements.get('ll-ac-card')) return;
  const WAIT = 900, GIVE_UP = 6000, HOLD = 500;
  const MODES = [['cool', 'Cool', 'mdi:snowflake'], ['dry', 'Dry', 'mdi:water-percent'], ['fan_only', 'Fan', 'mdi:fan']];
  const FANS = [['auto', 'Auto'], ['low', 'Low'], ['medium', 'Med'], ['high', 'High']];
  const LABEL = { off: 'Off', cool: 'Cooling', dry: 'Dry', fan_only: 'Fan' };
  const CSS = `
  :host { display: block; --sky: var(--ll-sky, #38bdf8); --on: #16123a; font-family: Manrope, 'Segoe UI', system-ui, sans-serif; color: var(--ll-ink, #f5f7ff); }
  * { box-sizing: border-box; }
  button { font: inherit; color: inherit; border: 0; margin: 0; cursor: pointer; background: none; -webkit-tap-highlight-color: transparent;
    touch-action: manipulation; user-select: none; -webkit-user-select: none; -webkit-touch-callout: none; transition: transform .12s, background .2s, color .2s, opacity .2s; }
  button:active { transform: scale(.95); } button:focus-visible { outline: 2px solid #60a5fa; outline-offset: 2px; } button:disabled { opacity: .4; pointer-events: none; }
  .row { display: grid; grid-template-columns: 64px minmax(0, 1fr) 64px; gap: 8px; padding: 8px; align-items: center; border-radius: 24px;
    background: linear-gradient(150deg, rgba(56,189,248,.22), var(--ll-surface, rgba(255,255,255,.07))); border: 1px solid rgba(56,189,248,.35); }
  .pm { display: grid; place-items: center; width: 64px; height: 64px; border-radius: 20px; background: var(--ll-raised, rgba(255,255,255,.12)); --mdc-icon-size: 26px; }
  .mid { display: flex; align-items: center; justify-content: center; gap: 10px; height: 64px; min-width: 0; padding: 0 4px; text-align: left; }
  .ic { position: relative; flex: none; display: grid; place-items: center; width: 52px; height: 52px; border-radius: 18px; --mdc-icon-size: 28px;
    background: var(--ll-raised, rgba(255,255,255,.12)); color: var(--ll-muted, #b3bbdc); }
  .on .ic { background: linear-gradient(135deg, var(--sky), color-mix(in srgb, var(--sky) 67%, transparent)); color: var(--on); }
  .ic::before { content: ''; position: absolute; inset: -5px; border-radius: 22px; padding: 3px; pointer-events: none;
    background: conic-gradient(from var(--ll-orbit), transparent 0 55%, #ffe7a800 55%, #ffe7a8 88%, #fff 100%);
    -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor; mask-composite: exclude;
    filter: drop-shadow(0 0 6px #ffd27a); opacity: 0; transition: opacity .25s; animation: llorbit .9s linear infinite paused; }
  .busy .ic::before { opacity: 1; animation-play-state: running; }
  @keyframes llorbit { to { --ll-orbit: 360deg; } }
  .ex { display: inline-flex; gap: 3px; margin-left: 6px; vertical-align: -2px; --mdc-icon-size: 16px; } .big .ex { --mdc-icon-size: 19px; } .flat .row .ex { --mdc-icon-size: 14px; margin-left: 4px; }
  .t { display: block; font-size: 34px; font-weight: 800; line-height: 38px; font-variant-numeric: tabular-nums; }
  .l { display: block; font-size: 15px; font-weight: 700; line-height: 22px; white-space: nowrap; color: var(--ll-muted, #b3bbdc); } .on .l { color: var(--sky); }
  dialog { border: 0; padding: 0; margin: auto; width: min(420px, calc(100vw - 32px)); max-width: none; max-height: calc(100dvh - 24px); overflow: auto; overscroll-behavior: contain;
    border-radius: 32px; color: inherit; background: radial-gradient(420px 260px at 50% 0, rgba(56,189,248,.30), transparent 75%), var(--ll-solid, #1c2552); box-shadow: 0 24px 70px rgba(5,8,30,.55); }
  dialog::backdrop { background: rgba(8,12,34,.55); backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px); }
  dialog[open] { animation: pop .22s cubic-bezier(.2,.9,.3,1.1); } @keyframes pop { from { transform: scale(.94); opacity: 0; } }
  .flat .row { grid-template-columns: 56px minmax(0, 1fr) 56px; padding: 0; background: none; border: 0; border-radius: 22px; color: #fff; }
  .flat .row .pm { width: 56px; height: 48px; border-radius: 22px; background: rgba(255,255,255,.13); } .flat .row .mid { height: 48px; }
  .flat .row .ic { width: 36px; height: 36px; border-radius: 50%; --mdc-icon-size: 21px; } .flat .row .ic::before { border-radius: 50%; inset: -4px; } .flat.off .row .ic { color: #fff; }
  .flat .row .mid > span:last-child { display: flex; align-items: baseline; gap: 8px; } .flat .row .t { font-size: 26px; line-height: 32px; } .flat .row .l { font-size: 13px; color: rgba(255,255,255,.75); } .flat.on .row .l { color: var(--sky); }
  .sheet { display: grid; gap: 14px; padding: 18px 18px calc(18px + env(safe-area-inset-bottom, 0px)); }
  .head { display: flex; align-items: center; justify-content: space-between; min-height: 44px; font-size: 20px; font-weight: 800; }
  .x { display: grid; place-items: center; width: 44px; height: 44px; border-radius: 50%; background: var(--ll-raised, rgba(255,255,255,.12)); --mdc-icon-size: 22px; }
  .big { display: grid; grid-template-columns: 76px 1fr 76px; align-items: center; text-align: center; padding: 4px 0 8px; }
  .big .pm { width: 76px; height: 76px; border-radius: 50%; --mdc-icon-size: 32px; }
  .big .t { font-size: clamp(66px, 20vw, 84px); line-height: 88px; letter-spacing: -3px; } .big .l { font-size: 17px; }
  .big .t::after { content: '°'; position: absolute; } .off .big .t { color: var(--ll-muted, #b3bbdc); }
  .seg { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 4px; padding: 4px; border-radius: 20px; background: var(--ll-raised, rgba(255,255,255,.12)); }
  .seg button { min-height: 48px; border-radius: 16px; font-size: 15px; font-weight: 700; display: flex; align-items: center; justify-content: center; gap: 7px; --mdc-icon-size: 20px; }
  .two { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  .tog { min-height: 56px; border-radius: 20px; font-size: 16px; font-weight: 700; display: flex; align-items: center; justify-content: center; gap: 9px; background: var(--ll-raised, rgba(255,255,255,.12)); --mdc-icon-size: 22px; }
  [aria-pressed=true] { background: linear-gradient(135deg, var(--sky), color-mix(in srgb, var(--sky) 78%, #fff)); color: var(--on); }
  .pw { min-height: 56px; border-radius: 20px; font-size: 17px; font-weight: 800; display: flex; align-items: center; justify-content: center; gap: 9px; background: var(--ll-raised, rgba(255,255,255,.12)); --mdc-icon-size: 22px; }
  .off .pw { background: linear-gradient(135deg, var(--sky), color-mix(in srgb, var(--sky) 78%, #fff)); color: var(--on); }
  @media (max-width: 600px) { dialog { margin: auto 0 0; width: 100vw; border-radius: 32px 32px 0 0; } dialog[open] { animation-name: up; } @keyframes up { from { transform: translateY(100%); } } }
  @media (max-height: 560px) { .sheet { gap: 8px; padding: 10px 18px; } .big .t { font-size: 60px; line-height: 62px; } .big .pm { width: 60px; height: 60px; } .big { padding: 0; } .tog, .pw { min-height: 48px; } }
  @media (prefers-reduced-motion: reduce) { button, dialog[open] { transition: none; animation: none; } }`;
  const icon = (i) => `<ha-icon icon="${i}"></ha-icon>`;
  const seg = (key, list) => `<div class="seg" role="group">${list.map(([v, n, i]) => `<button data-k="${key}" data-v="${v}">${i ? icon(i) : ''}${n}</button>`).join('')}</div>`;

  class LlAcCard extends HTMLElement {
    setConfig(c) { if (!c.entity) throw new Error('entity is required'); this._c = c; this._want = {}; if (this._root) this._title.textContent = c.name || 'AC'; }
    getCardSize() { return 2; }
    set hass(h) { this._h = h; if (!this._root) this._build(); const s = h.states[this._c.entity]; if (s !== this._s) { this._s = s; this._draw(); } }

    // what the AC reports, and what we asked for but it hasn't confirmed yet
    _is(k) { const s = this._s, a = (s && s.attributes) || {}; return { mode: s && s.state, temp: Number(a.temperature) || 25, fan: a.fan_mode, swing: a.swing_mode, preset: a.preset_mode }[k]; }
    _show(k) { return this._want[k] ? this._want[k].v : this._is(k); }
    _ok() { return !!this._s && this._s.state !== 'unavailable' && this._s.state !== 'unknown'; }

    _ask(service, data, wants) {
      const mine = {};
      for (const k in wants) if (wants[k] !== undefined) this._want[k] = mine[k] = { v: wants[k], sent: true };
      const drop = () => { for (const k in mine) if (this._want[k] === mine[k]) delete this._want[k]; this._draw(); };
      setTimeout(drop, GIVE_UP);
      this._h.callService('climate', service, { entity_id: this._c.entity, ...data }).catch(drop);
      this._draw();
    }
    _step(d) {
      if (!this._ok()) return;
      const a = this._s.attributes, v = Math.max(a.min_temp || 16, Math.min(a.max_temp || 30, this._show('temp') + d));
      this._want.temp = { v, sent: false }; this._buzz('light');
      clearTimeout(this._timer); this._timer = setTimeout(() => this._flush(), WAIT); this._draw();
    }
    _takeTemp() { clearTimeout(this._timer); const w = this._want.temp; if (!w || w.sent) return undefined; delete this._want.temp; return w.v; }
    _flush() { const t = this._takeTemp(); if (t === undefined) return; if (t === this._is('temp')) return this._draw(); this._ask('set_temperature', { temperature: t }, { temp: t }); }
    _set(k, v) {
      if (!this._ok() || this._show(k) === v) return;
      this._buzz('light');
      if (k === 'mode') {
        const t = this._takeTemp();   // a waiting temperature travels with the mode: still one signal
        if (t !== undefined && v !== 'off') return this._ask('set_temperature', { temperature: t, hvac_mode: v }, { temp: t, mode: v });
        return this._ask('set_hvac_mode', { hvac_mode: v }, { mode: v });
      }
      if (k === 'fan') return this._ask('set_fan_mode', { fan_mode: v }, { fan: v });
      if (k === 'swing') return this._ask('set_swing_mode', { swing_mode: v }, { swing: v });
      this._ask('set_preset_mode', { preset_mode: v }, { preset: v });
    }
    _power() { if (this._want.mode) return; this._set('mode', this._show('mode') === 'off' ? 'cool' : 'off'); }   // a second tap while waiting is ignored: power is a toggle on this AC
    _buzz(d) { window.dispatchEvent(new CustomEvent('haptic', { detail: d })); }

    _open() {
      if (this._dlg.open) return;
      this._buzz('medium'); this._dlg.showModal();
      history.pushState({ ...(history.state || {}), llAc: true }, '');   // phone back button closes the sheet
      this._pop = () => this._dlg.close(); addEventListener('popstate', this._pop, { once: true });
    }
    _closed() { this._flush(); if (this._pop) { removeEventListener('popstate', this._pop); this._pop = null; } if (history.state && history.state.llAc) history.back(); }
    connectedCallback() {   // flat = lies on the live room: the AC unit in the picture works it through this card
      if (!this._c || !this._c.flat) return;
      this._ext = (e) => { if (e.detail.entity === this._c.entity) { if (e.detail.act === 'open') this._open(); else this._power(); } };
      addEventListener('ll-ac', this._ext);
    }
    disconnectedCallback() { if (this._ext) { removeEventListener('ll-ac', this._ext); this._ext = null; } this._flush(); if (this._dlg && this._dlg.open) this._dlg.close(); }

    _build() {
      const r = this._root = this.attachShadow({ mode: 'open' });
      const pm = (d) => `<button class="pm" data-step="${d}" aria-label="${d < 0 ? 'Cooler' : 'Warmer'}">${icon(d < 0 ? 'mdi:minus' : 'mdi:plus')}</button>`;
      r.innerHTML = `<style>${CSS}</style>
        <div class="box"><div class="row">${pm(-1)}<button class="mid"><span class="ic">${icon('mdi:snowflake')}</span><span><span class="t"></span><span class="l"></span></span></button>${pm(1)}</div>
        <dialog><div class="sheet"><div class="head"><span class="title"></span><button class="x" aria-label="Close">${icon('mdi:close')}</button></div>
          <div class="big">${pm(-1)}<div><span class="t"></span><span class="l"></span></div>${pm(1)}</div>
          ${seg('mode', MODES)}${seg('fan', FANS)}
          <div class="two"><button class="tog" data-flip="swing">${icon('mdi:arrow-up-down')}Swing</button><button class="tog" data-flip="preset">${icon('mdi:weather-night')}Sleep</button></div>
          <button class="pw">${icon('mdi:power')}<span></span></button></div></dialog></div>`;
      const $ = (q) => r.querySelector(q);
      this._box = $('.box'); this._dlg = $('dialog'); this._title = $('.title'); this._title.textContent = this._c.name || 'AC';
      r.addEventListener('click', (e) => {
        const b = e.target.closest('button');
        if (e.target === this._dlg) return this._dlg.close();
        if (!b) return;
        if (b.dataset.step) return this._step(Number(b.dataset.step));
        if (b.dataset.k) return this._set(b.dataset.k, b.dataset.v);
        if (b.dataset.flip === 'swing') return this._set('swing', this._show('swing') === 'off' ? 'vertical' : 'off');
        if (b.dataset.flip === 'preset') return this._set('preset', this._show('preset') === 'sleep' ? 'none' : 'sleep');
        if (b.classList.contains('x')) return this._dlg.close();
        if (b.classList.contains('pw')) return this._power();
        if (b.classList.contains('mid')) { if (this._held) { this._held = false; return; } this._power(); }
      });
      this._dlg.addEventListener('close', () => this._closed());
      const mid = $('.mid'); let at;
      const stop = () => clearTimeout(this._ht);
      mid.addEventListener('pointerdown', (e) => { this._held = false; at = [e.clientX, e.clientY]; stop(); this._ht = setTimeout(() => { this._held = true; this._open(); }, HOLD); });
      mid.addEventListener('pointermove', (e) => { if (at && Math.hypot(e.clientX - at[0], e.clientY - at[1]) > 10) stop(); });
      for (const n of ['pointerup', 'pointercancel', 'pointerleave']) mid.addEventListener(n, stop);
      mid.addEventListener('contextmenu', (e) => e.preventDefault());
    }
    _draw() {
      if (!this._root) return;
      for (const k in this._want) if (this._want[k].sent && this._want[k].v === this._is(k)) delete this._want[k];
      const ok = this._ok(), m = this._show('mode'), on = ok && m !== 'off', t = Math.round(this._show('temp'));
      this._box.className = `box ${this._c.flat ? 'flat ' : ''}${on ? 'on' : 'off'}${Object.values(this._want).some((w) => w.sent) ? ' busy' : ''}`;
      const q = (s) => this._root.querySelectorAll(s);
      q('.t').forEach((e, i) => { e.textContent = ok ? t + (i ? '' : '°') : '–'; });
      // fan speed, swing and sleep as small icons after the mode (swing/sleep only when on)
      const FAN_IC = { auto: 'mdi:fan-auto', low: 'mdi:fan-speed-1', medium: 'mdi:fan-speed-2', high: 'mdi:fan-speed-3' };
      const ex = on ? [FAN_IC[this._show('fan')], this._show('swing') === 'vertical' && 'mdi:arrow-up-down', this._show('preset') === 'sleep' && 'mdi:weather-night'].filter(Boolean) : [];
      const lab = ok ? LABEL[m] || m : 'Remote offline', key = lab + '|' + ex.join();
      q('.l').forEach((e) => { if (e._llx === key) return; e._llx = key; e.textContent = lab;
        if (ex.length) { const s = document.createElement('span'); s.className = 'ex'; s.innerHTML = ex.map(icon).join(''); e.append(s); } });
      const mi = (MODES.find(([v]) => v === m) || [0, 0, 'mdi:snowflake'])[2];   // the icon follows the mode (off keeps the snowflake)
      q('.ic ha-icon').forEach((e) => { if (e.icon !== mi) e.icon = mi; });
      q('.row .pm, .big .pm, .mid, .seg [data-k=mode], .pw').forEach((e) => { e.disabled = !ok && !e.classList.contains('mid'); });
      q('.seg [data-k=fan], .tog').forEach((e) => { e.disabled = !on; });
      q('[data-k]').forEach((e) => e.setAttribute('aria-pressed', String(on && this._show(e.dataset.k) === e.dataset.v)));
      q('[data-flip]').forEach((e) => e.setAttribute('aria-pressed', String(on && this._show(e.dataset.flip) === (e.dataset.flip === 'swing' ? 'vertical' : 'sleep'))));
      this._root.querySelector('.pw span').textContent = on ? 'Turn off' : 'Turn on';
    }
  }
  customElements.define('ll-ac-card', LlAcCard);
})();
