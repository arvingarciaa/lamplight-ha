// Lamplight bulb controls: window.llBulb.open(card, [{light, name, power?}], title). Opened by holding a bulb tile or a Dim button.
// A slider sends ONE command when it is let go (no steps). power = the wall switch that feeds the bulb:
// then on / off only ever goes to that switch, never to the bulb.
(() => {
  if (window.llBulb) return;
  const GIVE_UP = 8000, START = 40000;
  const CSS = `
  :host { font-family: Manrope, 'Segoe UI', system-ui, sans-serif; color: var(--ll-ink, #f5f7ff); --lamp: #ffc65c; }
  * { box-sizing: border-box; }
  button { font: inherit; color: inherit; border: 0; margin: 0; cursor: pointer; -webkit-tap-highlight-color: transparent; touch-action: manipulation; user-select: none; -webkit-user-select: none; transition: transform .12s, background .2s, color .2s; }
  button:active { transform: scale(.95); } button:focus-visible, input:focus-visible { outline: 2px solid #60a5fa; outline-offset: 2px; } button:disabled { opacity: .4; pointer-events: none; }
  dialog { border: 0; padding: 0; margin: auto; width: min(420px, calc(100vw - 32px)); max-width: none; max-height: calc(100dvh - 24px); overflow: auto; overscroll-behavior: contain;
    border-radius: 32px; color: inherit; background: radial-gradient(420px 260px at 50% 0, rgba(255,198,92,.28), transparent 75%), var(--ll-solid, #1c2552); box-shadow: 0 24px 70px rgba(5,8,30,.55); }
  dialog::backdrop { background: rgba(8,12,34,.55); backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px); }
  dialog[open] { animation: pop .22s cubic-bezier(.2,.9,.3,1.1); } @keyframes pop { from { transform: scale(.94); opacity: 0; } }
  .sheet { display: grid; gap: 18px; padding: 18px 18px calc(18px + env(safe-area-inset-bottom, 0px)); }
  .head { display: flex; align-items: center; justify-content: space-between; min-height: 44px; font-size: 20px; font-weight: 800; }
  .x { display: grid; place-items: center; width: 44px; height: 44px; border-radius: 50%; background: var(--ll-raised, rgba(255,255,255,.12)); --mdc-icon-size: 22px; }
  .bulb { display: grid; gap: 10px; } .bulb + .bulb { padding-top: 18px; border-top: 1px solid var(--ll-line, rgba(255,255,255,.14)); }
  .top { display: grid; grid-template-columns: 52px minmax(0, 1fr); gap: 14px; align-items: center; }
  .pw { position: relative; display: grid; place-items: center; width: 52px; height: 52px; border-radius: 18px; --mdc-icon-size: 28px; background: var(--ll-raised, rgba(255,255,255,.12)); color: var(--ll-muted, #b3bbdc); }
  .on .pw { background: linear-gradient(135deg, #ffd27a, #ffb347); color: #16123a; }
  .pw::before { content: ''; position: absolute; inset: -5px; border-radius: 22px; padding: 3px; pointer-events: none;
    background: conic-gradient(from var(--ll-orbit), transparent 0 55%, #ffe7a800 55%, #ffe7a8 88%, #fff 100%);
    -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor; mask-composite: exclude;
    filter: drop-shadow(0 0 6px #ffd27a); opacity: 0; transition: opacity .25s; animation: llorbit .9s linear infinite paused; }
  .fx { display: grid; grid-template-columns: repeat(auto-fit, minmax(92px, 1fr)); gap: 8px; }
  .fx button { min-height: 48px; border-radius: 16px; font-size: 14px; font-weight: 700; display: flex; align-items: center; justify-content: center; gap: 7px; background: var(--ll-raised, rgba(255,255,255,.12)); --mdc-icon-size: 20px; }
  .fx [aria-pressed=true] { background: linear-gradient(135deg, #ffd27a, #ffb347); color: #16123a; }
  .fx .ic { display: grid; }
  .busy .pw::before { opacity: 1; animation-play-state: running; }
  @keyframes llorbit { to { --ll-orbit: 360deg; } }
  .n { font-size: 17px; font-weight: 800; line-height: 22px; } .st { font-size: 14px; font-weight: 700; color: var(--ll-muted, #b3bbdc); }
  label { display: grid; gap: 6px; font-size: 13px; font-weight: 700; color: var(--ll-muted, #b3bbdc); } label > span { display: flex; justify-content: space-between; padding: 0 4px; font-variant-numeric: tabular-nums; }
  input { -webkit-appearance: none; appearance: none; width: 100%; height: 48px; margin: 0; padding: 0 5px; border-radius: 18px; cursor: pointer; touch-action: pan-y; background: var(--track); transition: opacity .2s; }
  input::-webkit-slider-thumb { -webkit-appearance: none; width: 38px; height: 38px; border-radius: 14px; background: #fff; border: 0; box-shadow: 0 2px 8px rgba(5,8,30,.45); }
  input::-moz-range-thumb { width: 38px; height: 38px; border-radius: 14px; background: #fff; border: 0; box-shadow: 0 2px 8px rgba(5,8,30,.45); }
  input:disabled { opacity: .3; pointer-events: none; } input.idle::-webkit-slider-thumb { opacity: .45; } input.idle::-moz-range-thumb { opacity: .45; }
  @media (max-width: 600px) { dialog { margin: auto 0 0; width: 100vw; border-radius: 32px 32px 0 0; } dialog[open] { animation-name: up; } @keyframes up { from { transform: translateY(100%); } } }
  @media (max-height: 700px) { .sheet { gap: 12px; } .bulb + .bulb { padding-top: 12px; } input { height: 42px; } }
  @media (prefers-reduced-motion: reduce) { button, dialog[open] { transition: none; animation: none; } }`;
  const HA = () => document.querySelector('home-assistant').hass;
  const icon = (i) => `<ha-icon icon="${i}"></ha-icon>`;
  const buzz = (d) => window.dispatchEvent(new CustomEvent('haptic', { detail: d }));
  const HUES = 'linear-gradient(90deg,#f00,#ff0 17%,#0f0 33%,#0ff 50%,#00f 67%,#f0f 83%,#f00)';
  const WHITES = 'linear-gradient(90deg,#ff9d3c,#ffd9a0 35%,#fff 65%,#bcd8ff)';

  // name, icon, needs color. They run in Home Assistant (script.bulb_fx), so they go on after the sheet closes; max 30 minutes.
  const FX = [['rainbow', 'Rainbow', 'mdi:looks', 1], ['wave', 'Wave', 'mdi:waves', 1], ['sunset', 'Sunset', 'mdi:weather-sunset', 1], ['party', 'Party', 'mdi:party-popper', 1], ['pulse', 'Pulse', 'mdi:heart-pulse', 0], ['candle', 'Candle', 'mdi:candle', 0]];

  class Bulb {   // one light in the sheet
    constructor(c, root) {
      this.c = c; this.want = {}; this.hold = {}; this.el = document.createElement('div'); this.el.className = 'bulb';
      const a = this.attrs(), modes = this.modes(a), id = (k) => modes.includes(k);
      const row = (k, t, min, max, track) => `<label><span>${t}<b data-v="${k}"></b></span><input type="range" data-k="${k}" min="${min}" max="${max}" step="${k === 'temp' ? 50 : 1}" style="--track:${track}"></label>`;
      this.el.innerHTML = `<div class="top"><button class="pw">${icon('mdi:lightbulb')}</button><div><div class="n"></div><div class="st" aria-live="polite"></div></div></div>`
        + (id('onoff') ? '' : row('bright', 'Brightness', 1, 100, ''))
        + (id('color_temp') ? row('temp', 'Warm to cool', a.min_color_temp_kelvin || 2500, a.max_color_temp_kelvin || 6500, WHITES) : '')
        + (id('hs') || id('xy') || id('rgb') ? row('hue', 'Color', 0, 359, HUES) : '')
        + (id('onoff') ? '' : `<div class="fx" role="group" aria-label="Effects">${FX.filter((f) => !f[3] || id('hs') || id('xy') || id('rgb')).map((f) => `<button data-fx="${f[0]}"><span class="ic">${icon(f[2])}</span>${f[1]}</button>`).join('')}</div>`);
      this.el.querySelector('.n').textContent = c.name;
      this.el.querySelector('.pw').onclick = () => this.toggle();
      for (const i of this.el.querySelectorAll('input')) {
        i.oninput = () => { this.hold[i.dataset.k] = true; this.paint(i, Number(i.value)); };
        i.onchange = () => { this.hold[i.dataset.k] = false; this.send(i.dataset.k, Number(i.value)); };
      }
      for (const b of this.el.querySelectorAll('[data-fx]')) b.onclick = () => this.effect(b.dataset.fx);
      root.append(this.el);
    }
    st(e) { const s = HA().states[e]; return s ? s.state : 'unavailable'; }
    attrs() { return (HA().states[this.c.light] || {}).attributes || {}; }
    modes(a) {   // a bulb without power reports nothing: remember what it could do last time
      const k = 'llBulb:' + this.c.light; let m = a.supported_color_modes;
      try { if (m) localStorage.setItem(k, JSON.stringify(m)); else m = JSON.parse(localStorage.getItem(k)); } catch (e) { /* private mode */ }
      return m || this.c.modes || ['brightness'];
    }
    isOn() { return this.c.power ? this.st(this.c.power) === 'on' : this.st(this.c.light) === 'on'; }
    is(k) {
      const a = this.attrs();
      return k === 'on' ? this.isOn() : k === 'bright' ? Math.max(1, Math.round((a.brightness || 0) / 2.55)) : k === 'temp' ? a.color_temp_kelvin : Math.round((a.hs_color || [30])[0]);
    }
    fx() { const f = (((HA().states['sensor.lamplight_fx'] || {}).attributes || {}).bulbs || {})[this.c.light] || {}; return f.fx && Date.now() / 1000 - f.run < 1830 ? f.fx : ''; }
    stopFx(back) { HA().callService('script', 'turn_on', { entity_id: 'script.bulb_fx_stop', variables: { light: this.c.light, back } }); }
    effect(k) {   // tap = start, tap again = stop and go back to the earlier light
      if (this.want.fx) return;
      const stop = this.fx() === k; this.want = {};
      const w = this.want.fx = { v: stop ? '' : k };
      setTimeout(() => { if (this.want.fx === w) delete this.want.fx; this.draw(); }, GIVE_UP); buzz('light');
      if (stop) this.stopFx(true); else HA().callService('script', 'turn_on', { entity_id: 'script.bulb_fx', variables: { light: this.c.light, fx: k, stops: this.c.stops || [] } });
      this.draw();
    }
    ask(k, v, domain, service, data, near) {
      const w = this.want[k] = { v, near };
      const drop = () => { if (this.want[k] === w) delete this.want[k]; this.draw(); };
      setTimeout(drop, GIVE_UP); buzz('light');
      HA().callService(domain, service, data).catch(drop); this.draw();
    }
    toggle() {
      if (this.want.on) return;
      if (this.fx()) this.stopFx(false);
      const v = !this.isOn(), id = this.c.power || this.c.light;
      if (v) this.t0 = Date.now();
      this.ask('on', v, id.split('.')[0], v ? 'turn_on' : 'turn_off', { entity_id: id }, 0);
    }
    send(k, v) {
      if (this.fx()) this.stopFx(false);   // moving a slider ends the effect
      if (k === 'temp') delete this.want.hue; if (k === 'hue') delete this.want.temp;
      const data = k === 'bright' ? { brightness_pct: v } : k === 'temp' ? { color_temp_kelvin: v } : { hs_color: [v, 100] };
      this.ask(k, v, 'light', 'turn_on', { entity_id: this.c.light, ...data }, k === 'temp' ? 60 : k === 'hue' ? 4 : 1);
    }
    paint(i, v) {
      const k = i.dataset.k; i.value = v;
      if (k === 'bright') { const p = 5 + v * .9; i.style.setProperty('--track', `linear-gradient(90deg,#ffb347,#ffd27a ${p}%,var(--ll-raised, rgba(255,255,255,.12)) ${p}%)`); }
      this.el.querySelector(`[data-v=${k}]`).textContent = k === 'bright' ? v + '%' : k === 'temp' ? v + 'K' : '';
    }
    draw() {
      const colored = !['color_temp', 'brightness', undefined, null].includes(this.attrs().color_mode);
      for (const k in this.want) {
        if (k === 'fx') { if (this.fx() === this.want.fx.v) delete this.want.fx; continue; }
        const w = this.want[k], v = this.is(k), modeOk = k === 'hue' ? colored : k === 'temp' ? !colored : true;
        if (k === 'on' ? v === w.v : modeOk && Math.abs(v - w.v) <= w.near) delete this.want[k];
      }
      const on = this.want.on ? this.want.on.v : this.isOn(), s = this.st(this.c.light), live = s === 'on' || s === 'off';
      const starting = on && !live && this.t0 && Date.now() - this.t0 < START;   // the bulb needs some seconds after its switch goes on
      const dead = !live && !(this.c.power && this.st(this.c.power) !== 'unavailable');
      this.el.className = `bulb ${on ? 'on' : 'off'}${Object.keys(this.want).length || starting ? ' busy' : ''}`;
      this.el.querySelector('.st').textContent = dead ? 'Offline' : !on ? 'Off' : starting ? 'Starting…' : live ? (FX.find((f) => f[0] === this.fx()) || [])[1] || 'On' : 'Offline';
      const fx = !on ? '' : this.want.fx ? this.want.fx.v : this.fx();
      for (const b of this.el.querySelectorAll('[data-fx]')) { b.disabled = !on || !live || s === 'off'; b.setAttribute('aria-pressed', String(b.dataset.fx === fx)); b.classList.toggle('busy', !!this.want.fx && b.dataset.fx === fx); }
      const p = this.el.querySelector('.pw'); p.disabled = dead; p.setAttribute('aria-label', on ? 'Turn off' : 'Turn on');
      const white = this.want.hue ? false : this.want.temp ? true : !colored;
      for (const i of this.el.querySelectorAll('input')) {
        const k = i.dataset.k; i.disabled = !on || !live || s === 'off';
        i.classList.toggle('idle', k === 'temp' ? !white : k === 'hue' ? white : false);
        if (!this.hold[k]) { const v = this.want[k] ? this.want[k].v : this.is(k); if (v !== undefined && v !== null) this.paint(i, v); }
        if ((k === 'temp' && !white && !this.hold[k])) this.el.querySelector('[data-v=temp]').textContent = '';
      }
    }
  }

  window.llBulb = {
    open(from, bulbs, title) {
      if (document.getElementById('ll-bulb')) return;
      const host = document.createElement('div'); host.id = 'll-bulb';
      const cs = getComputedStyle(from);
      for (const k of ['ink', 'muted', 'solid', 'line', 'raised']) { const v = cs.getPropertyValue('--ll-' + k); if (v) host.style.setProperty('--ll-' + k, v); }   // day / night colours of the page
      const r = host.attachShadow({ mode: 'open' });
      r.innerHTML = `<style>${CSS}</style><dialog><div class="sheet"><div class="head"><span></span><button class="x" aria-label="Close">${icon('mdi:close')}</button></div></div></dialog>`;
      r.querySelector('.head span').textContent = title;
      const dlg = r.querySelector('dialog'), list = bulbs.map((b) => new Bulb(b, r.querySelector('.sheet')));
      document.body.append(host);
      const draw = () => list.forEach((b) => b.draw()); draw();
      const timer = setInterval(draw, 300), born = Date.now();
      const pop = () => dlg.close();
      dlg.addEventListener('click', (e) => { if (Date.now() - born > 400 && (e.target === dlg || e.target.closest('.x'))) dlg.close(); });   // the finger that opened it must not close it
      dlg.addEventListener('close', () => { clearInterval(timer); removeEventListener('popstate', pop); host.remove(); if (history.state && history.state.llBulb) history.back(); });
      buzz('medium'); dlg.showModal(); r.querySelector('.x').blur();
      history.pushState({ ...(history.state || {}), llBulb: true }, ''); addEventListener('popstate', pop, { once: true });   // phone back button closes the sheet
    },
  };
})();
