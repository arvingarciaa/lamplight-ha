// Lamplight live room: a small bedroom that follows the real lights, AC and sky. Tap a lamp = that light, hold a smart lamp = its controls, tap the cat = purr.
// config: lights {big, cabinet, spot1, spot2, spot3, lamp, small}, ac, weather, bulbs {entity: [bulb for llBulb.open]}, title
(() => {
  if (customElements.get('ll-room-card')) return;
  const HOLD = 500, WAIT = 6000;
  const CSS = `
  :host { display: block; }
  .f { position: relative; border-radius: 26px; overflow: hidden; box-shadow: 0 10px 30px rgba(5,8,30,.35); -webkit-user-select: none; user-select: none; -webkit-touch-callout: none; }
  svg { display: block; width: 100%; height: auto; }
  .o { transition: opacity .9s ease; } .c { transition: fill .9s ease; }
  .g { mix-blend-mode: screen; pointer-events: none; }
  .hit { cursor: pointer; outline: none; -webkit-tap-highlight-color: transparent; touch-action: manipulation; } .hit:focus-visible .hb { stroke: #60a5fa; stroke-width: 2; }
  .hb { fill: transparent; }
  .ring { fill: none; stroke: #ffe7a8; stroke-width: 2.5; stroke-linecap: round; stroke-dasharray: 26 200; opacity: 0; transform-box: fill-box; transform-origin: center; filter: drop-shadow(0 0 3px #ffd27a); pointer-events: none; }
  .busy .ring { opacity: 1; animation: spin .9s linear infinite; }
  @keyframes spin { to { transform: rotate(360deg); } }
  .air path { fill: none; stroke: #bfeaff; stroke-width: 2; stroke-linecap: round; stroke-dasharray: 10 40; animation: air 1.8s linear infinite; }
  .air path:nth-child(2) { animation-delay: -.6s; } .air path:nth-child(3) { animation-delay: -1.2s; }
  @keyframes air { from { stroke-dashoffset: 50; opacity: 0; } 30% { opacity: .85; } to { stroke-dashoffset: 0; opacity: 0; } }
  .tw { animation: tw 3s ease-in-out infinite; } @keyframes tw { 50% { opacity: .25; } }
  .rain path { stroke: #a8c8ff; stroke-width: 1.2; animation: rain .8s linear infinite; } @keyframes rain { from { transform: translateY(-14px); } to { transform: translateY(14px); } }
  .breath { transform-box: fill-box; transform-origin: 50% 100%; animation: br 3.4s ease-in-out infinite; } @keyframes br { 50% { transform: scale(1.02, 1.07); } }
  .tail { transform-box: fill-box; transform-origin: 0% 100%; } .awake .tail { animation: tail 1.6s ease-in-out infinite; } @keyframes tail { 50% { transform: rotate(16deg); } }
  .z { opacity: 0; font: 800 9px Manrope, sans-serif; fill: #cdd3ff; } .asleep .z { animation: z 3.6s ease-out infinite; } .asleep .z2 { animation-delay: 1.2s; font-size: 12px; }
  @keyframes z { 0% { transform: translate(0,4px); opacity: 0; } 30% { opacity: .95; } 100% { transform: translate(7px,-14px); opacity: 0; } }
  .open { opacity: 0; transition: opacity .4s; } .shut { transition: opacity .4s; } .awake .open { opacity: 1; } .awake .shut { opacity: 0; }
  .love { opacity: 0; pointer-events: none; } .purr .love { animation: love 1.3s ease-out; } .purr .l2 { animation-delay: .15s; } .purr .l3 { animation-delay: .3s; }
  @keyframes love { 0% { transform: translateY(6px) scale(.5); opacity: 0; } 25% { opacity: 1; } 100% { transform: translateY(-26px) scale(1.1); opacity: 0; } }
  .love { transform-box: fill-box; transform-origin: center; }
  @media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }`;
  const glow = (id, x, y, r) => `<radialGradient id="${id}" gradientUnits="userSpaceOnUse" cx="${x}" cy="${y}" r="${r}"><stop offset="0" stop-color="#ffe6b0" stop-opacity=".95"/><stop offset=".35" stop-color="#ffb84d" stop-opacity=".42"/><stop offset="1" stop-color="#ffb84d" stop-opacity="0"/></radialGradient>`;
  const hit = (k, name, x, y, w, h, cx, cy, r) => `<g class="hit" data-k="${k}" role="button" tabindex="0" aria-label="${name}"><rect class="hb" x="${x}" y="${y}" width="${w}" height="${h}" rx="8"/><circle class="ring" cx="${cx}" cy="${cy}" r="${r}"/></g>`;
  const SPOTS = [36, 104, 224], heart = (x, y, n) => `<path class="love l${n}" d="M${x} ${y}c-3-4-8-1-6 3 1 2 4 4 6 6 2-2 5-4 6-6 2-4-3-7-6-3z" fill="#ff7eb0"/>`;
  const SVG = `<svg viewBox="0 0 320 218" role="group"><defs>
    <linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6a5fc9"/><stop offset="1" stop-color="#5148a6"/></linearGradient>
    <linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#544a9c"/><stop offset="1" stop-color="#3d3579"/></linearGradient>
    <linearGradient id="cone" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff0c8" stop-opacity=".26"/><stop offset=".85" stop-color="#ffc45c" stop-opacity="0"/></linearGradient>
    <linearGradient id="moonb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#b9c8ff" stop-opacity=".34"/><stop offset="1" stop-color="#b9c8ff" stop-opacity="0"/></linearGradient>
    ${glow('gB', 160, 6, 230)}${glow('gL', 46, 116, 98)}${glow('gS', 262, 142, 62)}${glow('gC', 303, 92, 62)}
    <clipPath id="win"><rect x="121" y="37" width="78" height="50" rx="3"/></clipPath></defs>
    <rect width="320" height="162" fill="url(#wall)"/><rect y="160" width="320" height="160" fill="url(#floor)"/><ellipse cx="160" cy="186" rx="116" ry="16" fill="#6f62bd"/>
    <g clip-path="url(#win)"><rect class="c sky" x="121" y="37" width="78" height="50" fill="#101643"/>
      <g class="o stars" fill="#fff"><circle class="tw" cx="134" cy="48" r="1.1"/><circle class="tw" style="animation-delay:-1.5s" cx="150" cy="66" r="1.1"/><circle cx="166" cy="50" r="1"/></g>
      <g class="o moon"><circle cx="182" cy="54" r="7" fill="#fdf3c8"/><circle class="c moonc" cx="179" cy="52" r="6" fill="#101643"/></g><circle class="o sun" cx="182" cy="54" r="8" fill="#ffd75e"/>
      <g class="o clouds" fill="#e8edff"><ellipse cx="146" cy="56" rx="14" ry="5"/><ellipse cx="180" cy="66" rx="12" ry="4.5"/></g>
      <g class="o rain"><path d="M130 36v8M146 50v8M160 38v8M174 54v8M190 42v8M138 70v8M168 74v8"/></g></g>
    <rect x="119" y="35" width="82" height="54" rx="8" fill="none" stroke="#a79be8" stroke-width="4"/>
    <g class="acu"><rect x="222" y="30" width="64" height="24" rx="9" fill="#eceaff"/><circle class="c led" cx="277" cy="42" r="2.4" fill="#9aa0c4"/><text class="deg" x="231" y="47" font-size="13" font-weight="800" font-family="Manrope,sans-serif" fill="#2b7fc4"></text>
      <g class="o air"><path d="M238 59c-3 9 3 13-2 24"/><path d="M254 59c-3 9 3 13-2 26"/><path d="M270 59c-3 9 3 13-2 24"/></g></g>
    <rect x="292" y="72" width="40" height="96" rx="8" fill="#7568c4"/><path d="M300 104h20M300 136h20" stroke="#5f53ab" stroke-width="3" stroke-linecap="round"/><rect class="o" data-o="cabinet" x="292" y="68" width="40" height="4" rx="2" fill="#fff0c0"/>
    <rect x="88" y="106" width="144" height="60" rx="16" fill="#8276d2"/><rect x="82" y="136" width="156" height="44" rx="14" fill="#e6e4ff"/><rect x="98" y="124" width="54" height="24" rx="12" fill="#fff"/><rect x="168" y="124" width="54" height="24" rx="12" fill="#fff"/>
    <path d="M82 154q78-8 156 0v14a14 14 0 0 1-14 14H96a14 14 0 0 1-14-14z" fill="#7fa4f5"/>
    <g class="cat"><path class="tail" d="M207 160c12 2 13-9 8-12" fill="none" stroke="#f39a45" stroke-width="5" stroke-linecap="round"/><g class="breath"><ellipse cx="192" cy="157" rx="18" ry="9.5" fill="#f9a855"/></g>
      <path d="M168 148l1-9 6 5zM184 148l-1-9-6 5z" fill="#f9a855"/><circle cx="176" cy="151" r="9" fill="#fbb468"/>
      <g class="shut" fill="none" stroke="#5a3512" stroke-width="1.4" stroke-linecap="round"><path d="M170.500 150.500q1.800 1.600 3.600 0M178 150.500q1.800 1.600 3.600 0"/></g><g class="open" fill="#3b2410"><circle cx="172.300" cy="150" r="1.500"/><circle cx="179.700" cy="150" r="1.500"/></g>
      <text class="z" x="184" y="138">z</text><text class="z z2" x="190" y="132">z</text></g>
    <rect x="24" y="152" width="46" height="28" rx="8" fill="#8276d2"/><path d="M46 152v-20" stroke="#cfc8f5" stroke-width="4"/><path d="M34 98h24l10 34H24z" fill="#b3a9e6" stroke="#b3a9e6" stroke-width="3" stroke-linejoin="round"/>
    <rect x="243" y="158" width="38" height="22" rx="8" fill="#8276d2"/><path d="M262 158v-10" stroke="#cfc8f5" stroke-width="3"/><path d="M254 130h16l6 18h-28z" fill="#b3a9e6" stroke="#b3a9e6" stroke-width="3" stroke-linejoin="round"/>
    <path class="o moonbeam" d="M124 88h72l40 92H110z" fill="url(#moonb)"/>
    <rect class="o dark" width="320" height="320" fill="#070822" pointer-events="none"/>
    <g clip-path="url(#win)" class="o winlit" opacity=".5"><rect class="c sky" x="121" y="37" width="78" height="50" fill="#101643" opacity=".35"/></g>
    <rect x="136" y="0" width="48" height="7" rx="3.500" fill="#d8d3f5" opacity=".6"/><rect class="o" data-o="big" x="136" y="0" width="48" height="8" rx="4" fill="#fff6dc"/>
    ${SPOTS.map((x, i) => `<rect x="${x - 7}" y="0" width="14" height="4" rx="2" fill="#d8d3f5" opacity=".55"/><rect class="o" data-o="spot${i + 1}" x="${x - 7}" y="0" width="14" height="4.500" rx="2" fill="#fff6dc"/><path class="o g" data-o="spot${i + 1}" d="M${x - 6} 3h12l30 172h-72z" fill="url(#cone)" style="filter:blur(4px)"/>`).join('')}
    <path class="o" data-o="lamp" d="M34 98h24l10 34H24z" fill="#ffe0a0" stroke="#ffe0a0" stroke-width="3" stroke-linejoin="round"/><path class="o" data-o="small" d="M254 130h16l6 18h-28z" fill="#ffe0a0" stroke="#ffe0a0" stroke-width="3" stroke-linejoin="round"/>
    <rect class="o g" data-o="big" width="320" height="320" fill="url(#gB)"/><rect class="o g" data-o="lamp" width="320" height="320" fill="url(#gL)"/><rect class="o g" data-o="small" width="320" height="320" fill="url(#gS)"/><rect class="o g" data-o="cabinet" width="320" height="320" fill="url(#gC)"/>
    ${heart(176, 134, 1)}${heart(188, 138, 2)}${heart(166, 139, 3)}
    ${hit('big', 'Big light', 130, 0, 60, 28, 160, 6, 14)}${SPOTS.map((x, i) => hit('spot' + (i + 1), 'Small light ' + (i + 1), x - 24, 0, 48, 34, x, 5, 11)).join('')}
    ${hit('ac', 'Air conditioner', 216, 22, 70, 58, 254, 42, 21)}
    ${hit('cabinet', 'Cabinet light', 286, 56, 34, 104, 304, 92, 19)}${hit('lamp', 'Big lamp', 14, 90, 66, 88, 46, 116, 25)}${hit('small', 'Small lamp', 240, 122, 46, 56, 262, 140, 18)}
    <g class="hit" data-k="cat" role="button" tabindex="0" aria-label="Cat"><rect class="hb" x="162" y="134" width="60" height="36" rx="8"/></g></svg>`;

  class Card extends HTMLElement {
    setConfig(c) { this.c = c; this.wait = {}; if (this.shadowRoot) return this.paint(); }
    getCardSize() { return 4; }
    set hass(h) {
      const L = Object.values(this.c.lights).concat(this.c.ac, this.c.weather, 'sun.sun').filter(Boolean);
      const same = this.h && L.every(i => this.h.states[i] === h.states[i]);
      this.h = h;
      if (!this.shadowRoot) this.build();
      if (!same) this.paint();
    }
    build() {
      const r = this.attachShadow({ mode: 'open' });
      r.innerHTML = `<style>${CSS}</style><div class="f">${this.c.tall ? SVG.replace('0 0 320 218', '0 0 320 264') : SVG}</div>`;
      if (!this.c.ac_tap) r.querySelector('.hit[data-k="ac"]').remove();   // needs a flat ll-ac-card on the same page
      r.querySelectorAll('.hit').forEach(g => {
        const k = g.dataset.k; let t, held, sx, sy;
        g.addEventListener('pointerdown', e => { held = false; sx = e.clientX; sy = e.clientY; clearTimeout(t); t = setTimeout(() => { held = this.hold(k); }, HOLD); });
        g.addEventListener('pointermove', e => { if (Math.hypot(e.clientX - sx, e.clientY - sy) > 10) clearTimeout(t); });
        ['pointerup', 'pointercancel', 'pointerleave'].forEach(n => g.addEventListener(n, () => clearTimeout(t)));
        g.addEventListener('contextmenu', e => e.preventDefault());
        g.addEventListener('click', () => { if (held) { held = false; return; } this.tap(k); });
        g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); this.tap(k); } });
      });
    }
    on(k) { const s = this.h.states[this.c.lights[k]]; return !!s && s.state === 'on'; }
    level(k) { const s = this.h.states[this.c.lights[k]]; return this.on(k) ? .4 + .6 * (s.attributes.brightness || 255) / 255 : 0; }
    buzz(ms) { this.dispatchEvent(new CustomEvent('haptic', { bubbles: true, composed: true, detail: ms })); }
    hold(k) {
      if (k === 'ac') { dispatchEvent(new CustomEvent('ll-ac', { detail: { entity: this.c.ac, act: 'open' } })); return true; }
      const e = this.c.lights[k], b = (this.c.bulbs || {})[e];
      if (!b || !window.llBulb) return false;
      this.buzz('medium'); window.llBulb.open(this, b, this.c.title || ''); return true;
    }
    tap(k) {
      if (k === 'cat') { const f = this.shadowRoot.querySelector('.f'); f.classList.remove('purr'); void f.offsetWidth; f.classList.add('purr'); this.buzz('light'); return; }
      if (k === 'ac') {
        const a = this.h.states[this.c.ac]; if (!a || ['unavailable', 'unknown'].includes(a.state) || this.wait.ac) return;
        this.wait.ac = { from: a.state, t: setTimeout(() => { delete this.wait.ac; this.paint(); }, WAIT) }; this.paint();
        dispatchEvent(new CustomEvent('ll-ac', { detail: { entity: this.c.ac, act: 'power' } })); return;
      }
      const e = this.c.lights[k], s = this.h.states[e];
      if (!s || ['unavailable', 'unknown'].includes(s.state) || this.wait[k]) return;
      const want = s.state === 'on' ? 'off' : 'on';
      this.buzz('light');
      this.wait[k] = { want, t: setTimeout(() => { delete this.wait[k]; this.paint(); }, WAIT) };
      this.paint();
      Promise.resolve(this.h.callService('homeassistant', 'turn_' + want, { entity_id: e })).catch(() => { if (this.wait[k]) clearTimeout(this.wait[k].t); delete this.wait[k]; this.paint(); });
    }
    paint() {
      const r = this.shadowRoot; if (!r || !this.h) return;
      const $ = q => r.querySelector(q), S = this.h.states, V = {};
      for (const k of Object.keys(this.c.lights)) {
        V[k] = this.level(k);
        if (this.wait[k] && this.on(k) === (this.wait[k].want === 'on')) { clearTimeout(this.wait[k].t); delete this.wait[k]; }
        r.querySelectorAll(`[data-o="${k}"]`).forEach(n => { n.style.opacity = V[k]; });
        const g = $(`.hit[data-k="${k}"]`); if (g) { g.classList.toggle('busy', !!this.wait[k]); g.setAttribute('aria-pressed', V[k] > 0); }
      }
      const el = ((S['sun.sun'] || {}).attributes || {}).elevation, day = el === undefined ? 0 : Math.max(0, Math.min(1, (el + 5) / 12)), dusk = el > -6 && el < 6;
      const w = (S[this.c.weather] || {}).state || '', rain = /rain|pour|lightning/.test(w), cloud = rain || /cloud|fog/.test(w);
      const sky = dusk ? '#e98a6d' : day > .5 ? (cloud ? '#8ea6cf' : '#6cc3ff') : (cloud ? '#1d2450' : '#101643');
      r.querySelectorAll('.sky').forEach(n => { n.style.fill = sky; }); $('.moonc').style.fill = sky;
      $('.stars').style.opacity = day > .3 || cloud ? 0 : 1; $('.moon').style.opacity = day > .3 || rain ? 0 : 1; $('.sun').style.opacity = day > .3 && !rain ? 1 : 0;
      $('.clouds').style.opacity = cloud ? (day > .5 ? .9 : .3) : 0; $('.rain').style.opacity = rain ? 1 : 0;
      const lit = Math.min(1, (V.big || 0) * .6 + ((V.spot1 || 0) + (V.spot2 || 0) + (V.spot3 || 0)) * .13 + (V.lamp || 0) * .3 + (V.small || 0) * .12 + (V.cabinet || 0) * .1 + day * .75);
      $('.dark').style.opacity = (1 - lit) * .72; $('.moonbeam').style.opacity = day < .3 && !cloud ? Math.max(0, 1 - lit * 2) : 0;
      const a = S[this.c.ac], run = !!a && !['off', 'unavailable', 'unknown'].includes(a.state);
      if (this.wait.ac && a && a.state !== this.wait.ac.from) { clearTimeout(this.wait.ac.t); delete this.wait.ac; }
      const ah = $('.hit[data-k="ac"]'); if (ah) { ah.classList.toggle('busy', !!this.wait.ac); ah.setAttribute('aria-pressed', run); }
      $('.acu').style.display = this.c.ac ? '' : 'none'; $('.air').style.opacity = run ? 1 : 0; $('.led').style.fill = run ? '#39d98a' : '#9aa0c4';
      $('.deg').textContent = run && a.attributes.temperature ? Math.round(a.attributes.temperature) + '°' : '';
      const awake = lit > .45; $('.cat').classList.toggle('awake', awake); $('.cat').classList.toggle('asleep', !awake);
    }
  }
  customElements.define('ll-room-card', Card);
})();
