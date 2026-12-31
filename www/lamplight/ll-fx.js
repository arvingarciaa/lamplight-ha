// Lamplight whole-page seasonal effects.
// Flying things go over the whole page (phone + tablet); things that belong to the house stay in the house picture.
//   Dec 1 - Jan 7 with Christmas lights on : Santa's sleigh + reindeer with a sparkle trail
//   Dec 31 18:00 - Jan 1 06:00            : fireworks (finale around midnight)
//   February                               : waves of glossy hearts that float up and pop
//   October                                : little bat flocks flapping across
//   Chinese New Year (-2..+7 days): red lanterns rising; Mother's Day: petals; Father's Day + birthdays: confetti
// Preview on any Lamplight page: ?llfx=xmas | nye | feb | oct | cny | mom | dad | bday (comma list ok; faster cadence).
(() => {
  if (window.__llFx) return;
  window.__llFx = true;

  const XMAS = ['switch.outdoor_string_lights', 'switch.porch_lantern', 'switch.christmas_tree'];
  const rnd = (a, b) => a + Math.random() * (b - a);
  const pick = (a) => a[Math.floor(Math.random() * a.length)];
  const now = () => performance.now();

  // ------------------------------------------------------------------ layer
  const root = document.createElement('div');
  root.id = 'll-fx';
  root.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:5;overflow:hidden;contain:strict';
  const cv = document.createElement('canvas');
  cv.style.cssText = 'position:absolute;inset:0;width:100%;height:100%';
  const ctx = cv.getContext('2d');
  const css = document.createElement('style');
  css.textContent = `
#ll-fx .spr { position:absolute; left:0; top:0; will-change:transform; }
#ll-fx .leg { transform-box:fill-box; transform-origin:50% 0; animation:llfx-gal .42s ease-in-out infinite alternate; }
#ll-fx .leg.b { animation-delay:-.21s; }
@keyframes llfx-gal { from { transform:rotate(-34deg) } to { transform:rotate(30deg) } }
#ll-fx .bob { animation:llfx-bob .84s ease-in-out infinite alternate; }
#ll-fx .bob.b { animation-delay:-.42s; }
@keyframes llfx-bob { to { transform:translateY(5px) } }
#ll-fx .nose { animation:llfx-nose 1.1s ease-in-out infinite alternate; }
@keyframes llfx-nose { from { opacity:.55 } to { opacity:1 } }
#ll-fx .wl { transform-box:fill-box; transform-origin:100% 40%; animation:llfx-wl var(--fl,.26s) ease-in-out infinite alternate; }
#ll-fx .wr { transform-box:fill-box; transform-origin:0 40%; animation:llfx-wr var(--fl,.26s) ease-in-out infinite alternate; }
@keyframes llfx-wl { from { transform:rotate(28deg) scaleY(.75) } to { transform:rotate(-26deg) scaleY(1.05) } }
@keyframes llfx-wr { from { transform:rotate(-28deg) scaleY(.75) } to { transform:rotate(26deg) scaleY(1.05) } }
#ll-fx .blink { animation:llfx-blink 3.6s infinite; transform-box:fill-box; transform-origin:50% 50%; }
@keyframes llfx-blink { 0%, 92%, 100% { transform:scaleY(1) } 95% { transform:scaleY(.1) } }
@keyframes llfx-f4 { to { left:-400% } } @keyframes llfx-f6 { to { left:-600% } } @keyframes llfx-f8 { to { left:-800% } }
`;
  root.append(css, cv);
  const mount = () => { if (!root.isConnected && document.body) document.body.appendChild(root); };

  let W = 0, H = 0, DPR = 1, S = 1;
  const resize = () => {
    DPR = Math.min(window.devicePixelRatio || 1, 1.75);
    W = innerWidth; H = innerHeight;
    cv.width = Math.round(W * DPR); cv.height = Math.round(H * DPR);
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
    S = Math.max(.62, Math.min(1.25, Math.min(W, 1400) / 1000));   // sprite scale: phone ~.62, tablet ~1
  };
  addEventListener('resize', resize);

  // ------------------------------------------------------------------ theme
  const hass = () => { const ha = document.querySelector('home-assistant'); return ha && ha.hass; };
  const preview = () => new URLSearchParams(location.search).get('llfx') || '';
  const CNY = { 2027: '02-06', 2028: '01-26', 2029: '02-13', 2030: '02-03', 2031: '01-23', 2032: '02-11', 2033: '01-31', 2034: '02-19', 2035: '02-08' };
  const nthSunday = (y, mo, n) => { const w = new Date(y, mo - 1, 1).getDay(); return 1 + (7 - w) % 7 + 7 * (n - 1); };
  const camPage = () => /\/(recordings|doorbell)$/.test(location.pathname);
  // Shows, not all day: every 20 minutes a dice roll; half the time a 2-minute show starts at a random moment. Same roll on every screen,
  // and in ll.py (snow). Only New Year's midnight always has fireworks.
  const roll = (n, k) => { const r = Math.sin(n * 127.1 + k * 311.7) * 43758.5453; return r - Math.floor(r); };
  const showOn = () => { const t = Date.now() / 1000, ix = Math.floor(t / 1200), at = t - ix * 1200 - 30 - roll(ix, 4) * 1000;
    const n = new Date(), m = n.getHours() * 60 + n.getMinutes(), ny = (n.getMonth() === 11 && n.getDate() === 31 && m >= 1435) || (n.getMonth() === 0 && n.getDate() === 1 && m <= 15);
    return ny || (roll(ix, 3) < .5 && at >= 0 && at < 120); };
  const themes = () => {
    const q = preview();
    if (q) return q.split(',');
    if (!/^\/ll-/.test(location.pathname)) return [];
    if (camPage()) return [];   // no effects over camera recordings / the doorbell
    const n = new Date(), y = n.getFullYear(), m = n.getMonth() + 1, d = n.getDate(), h = n.getHours(), out = [];
    const key = String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0');
    const hs = hass(), st = (hs && hs.states) || {};
    if ((m === 12 && d === 31 && h >= 18) || (m === 1 && d === 1 && h < 6)) out.push('nye');
    if (m === 2) out.push('feb');
    if (CNY[y]) { const c = new Date(y, +CNY[y].slice(0, 2) - 1, +CNY[y].slice(3)); const dd = Math.round((new Date(y, m - 1, d) - c) / 864e5); if (dd >= -2 && dd <= 7) out.push('cny'); }
    if (m === 10) out.push('oct');
    if ((m === 12 || (m === 1 && d <= 7)) && XMAS.some((id) => st[id] && st[id].state === 'on')) out.push('xmas');
    if (m === 5 && d === nthSunday(y, 5, 2)) out.push('mom');
    if (m === 6 && d === nthSunday(y, 6, 3)) out.push('dad');
    if (Object.values(st).some((e) => /^input_datetime\.[a-z_]+_birthday$/.test(e.entity_id) && e.state && e.state.slice(5, 10) === key)) out.push('bday');
    return showOn() ? out : [];
  };

  // ------------------------------------------------------------------ particles (canvas)
  const parts = [];
  const star = (x, y, r) => {   // 4-point twinkle
    ctx.beginPath();
    ctx.moveTo(x, y - r); ctx.quadraticCurveTo(x, y, x + r, y); ctx.quadraticCurveTo(x, y, x, y + r);
    ctx.quadraticCurveTo(x, y, x - r, y); ctx.quadraticCurveTo(x, y, x, y - r); ctx.fill();
  };
  const heartPath = (x, y, s) => {
    ctx.beginPath();
    ctx.moveTo(x, y + s * .35);
    ctx.bezierCurveTo(x - s * 1.1, y - s * .35, x - s * .45, y - s * 1.05, x, y - s * .45);
    ctx.bezierCurveTo(x + s * .45, y - s * 1.05, x + s * 1.1, y - s * .35, x, y + s * .35);
    ctx.fill();
  };
  const drawParts = (dt) => {
    ctx.globalCompositeOperation = 'lighter';
    for (let i = parts.length - 1; i >= 0; i--) {
      const p = parts[i];
      p.t += dt;
      if (p.t >= p.life) { parts.splice(i, 1); continue; }
      const k = p.t / p.life;
      p.px = p.x; p.py = p.y;
      p.vx *= Math.pow(p.drag, dt * 60); p.vy = p.vy * Math.pow(p.drag, dt * 60) + p.g * dt;
      p.x += p.vx * dt; p.y += p.vy * dt;
      let a = p.a * (1 - k) * (p.flick ? (Math.random() < .25 ? .3 : 1) : 1);
      if (p.kind === 'heart') ctx.globalCompositeOperation = 'source-over';
      ctx.globalAlpha = Math.max(0, a);
      ctx.fillStyle = p.c; ctx.strokeStyle = p.c;
      if (p.kind === 'spark') {
        ctx.lineWidth = p.r; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(p.px - p.vx * dt * 2, p.py - p.vy * dt * 2); ctx.lineTo(p.x, p.y); ctx.stroke();
      } else if (p.kind === 'twinkle') {
        star(p.x, p.y, p.r * (0.6 + 0.4 * Math.sin(p.t * 18 + p.ph)));
      } else if (p.kind === 'heart') {
        heartPath(p.x, p.y, p.r * (1 - k * .3));
        ctx.globalCompositeOperation = 'lighter';
      } else if (p.kind === 'petal' || p.kind === 'conf') {
        p.rot += p.vr * dt; p.x += Math.sin(p.t * p.f + p.ph) * p.sw * dt;
        ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = Math.max(0, p.a * Math.min(1, (1 - k) * 4));
        ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.rot); ctx.scale(1, Math.abs(Math.cos(p.t * p.f * 1.7 + p.ph)) * .85 + .15);
        if (p.kind === 'petal') { ctx.beginPath(); ctx.ellipse(0, 0, p.r, p.r * .58, 0, 0, 6.283); ctx.fill(); ctx.fillStyle = 'rgba(255,255,255,.35)'; ctx.beginPath(); ctx.ellipse(-p.r * .3, -p.r * .12, p.r * .35, p.r * .18, 0, 0, 6.283); ctx.fill(); }
        else ctx.fillRect(-p.r, -p.r * .45, p.r * 2, p.r * .9);
        ctx.restore(); ctx.globalCompositeOperation = 'lighter';
      } else if (p.kind === 'flash') {
        const g = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.r);
        g.addColorStop(0, p.c); g.addColorStop(1, 'rgba(0,0,0,0)');
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.283); ctx.fill();
      } else {
        ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.283); ctx.fill();
      }
    }
    ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  };
  const P = (o) => parts.push(Object.assign({ rot: 0, vr: 0, f: 2, sw: 0, t: 0, life: 1, vx: 0, vy: 0, g: 0, drag: 1, a: 1, r: 2, c: '#fff', kind: 'dot', ph: Math.random() * 6 }, o));

  // ------------------------------------------------------------------ sprites (SVG DOM)
  const sprites = [];
  const addSprite = (html, w, h, step) => {
    const el = document.createElement('div');
    el.className = 'spr'; el.innerHTML = html;
    el.style.width = w + 'px'; el.style.height = h + 'px';
    root.appendChild(el);
    const s = { el, w, h, t: 0, step, dead: false };
    sprites.push(s); return s;
  };
  // Blender-rendered sprite sheets (same renders as the house picture): rows "time_anim_dir", F frames per row
  const LIFE = '/local/lamplight/house/life/';
  let LF = null; fetch(LIFE + 'life.json?v=34').then(r => r.json()).then(j => { LF = j; }).catch(() => {});
  const isNight = () => { const h = hass(); return !!(h && h.states['sun.sun'] && h.states['sun.sun'].state === 'below_horizon'); };
  const SPR = (nm, an, dir, cyc = .4, css = '') => { const S = LF && LF[nm]; if (!S) return '';
    const tm = isNight() && S.rows[`night_${an}_${dir}`] !== undefined ? 'night' : 'day', r = S.rows[`${tm}_${an}_${dir}`] || 0;
    return `<div style="position:absolute;inset:0;overflow:hidden;${css}"><div style="position:absolute;left:0;top:-${r * 100}%;width:${S.F * 100}%;height:${Object.keys(S.rows).length * 100}%;`
      + `background:url(${LIFE}${nm}.webp?v=34) 0 0/100% 100%;${S.F > 1 ? `animation:llfx-f${S.F} ${cyc}s steps(${S.F}) infinite` : ''}"></div></div>`; };
  const ASP = (nm, d) => { const S = LF && LF[nm]; return S ? S.h / S.w : d; };
  const tickSprites = (dt) => {
    for (let i = sprites.length - 1; i >= 0; i--) {
      const s = sprites[i];
      s.t += dt;
      s.step(s, dt);
      if (s.dead) { s.el.remove(); sprites.splice(i, 1); }
    }
  };

  // ------------------------------------------------------------------ Santa
  const santa = (fast) => {
    if (!LF) return; const w = Math.round(330 * .95 * S), h = Math.round(w * ASP('sleigh', .95));
    const ltr = Math.random() < .5, dur = fast ? 9 : rnd(11, 14);
    const y0 = rnd(.10, .34) * H, amp = rnd(.05, .12) * H, climb = rnd(-.10, .06) * H;
    addSprite(SPR('sleigh', 'fly', 'ny', .5), w, h, (s) => {
      const k = s.t / dur;
      if (k >= 1) { s.dead = true; return; }
      const x = ltr ? -w + (W + w * 2) * k : W + w - (W + w * 2) * k;
      const y = y0 + climb * k - Math.sin(k * Math.PI * 1.6) * amp;
      const dy = (climb - Math.cos(k * Math.PI * 1.6) * amp * Math.PI * 1.6) / ((W + w * 2) || 1);
      const ang = Math.atan(dy) * 57.3 * (ltr ? 1 : -1);
      s.el.style.transform = `translate3d(${x}px,${y}px,0) scaleX(${ltr ? 1 : -1}) rotate(${ang.toFixed(1)}deg)`;
      const tx = x + (ltr ? w * .2 : w * .8), ty = y + h * .62;     // sparkle trail from the runner
      for (let i = 0; i < 2; i++) P({ kind: Math.random() < .5 ? 'twinkle' : 'dot', x: tx + rnd(-6, 6), y: ty + rnd(-4, 4),
        vx: rnd(-14, 14), vy: rnd(4, 26), g: 10, life: rnd(.9, 1.8), r: rnd(1.2, 3.2) * S,
        c: pick(['#fff6c8', '#ffe28a', '#ffffff', '#ffd1f0', '#bde6ff']), a: rnd(.7, 1) });
    });
  };

  // ------------------------------------------------------------------ bats
  const bats = () => {
    if (!LF) return; const n = Math.floor(rnd(3, 7)), ltr = Math.random() < .5, dur = rnd(9, 13), y0 = rnd(.08, .5) * H;
    for (let i = 0; i < n; i++) {
      const depth = rnd(.65, 1.15), w = Math.round(70 * S * depth), h = Math.round(w * ASP('bat', 1));
      const delay = i * rnd(.25, .7), amp = rnd(18, 60) * S, f = rnd(1.4, 2.6), off = rnd(-70, 70) * S, ph = rnd(0, 6);
      const tint = pick(['#3d2c57', '#4a3668', '#33264a', '#5a3f7a']);
      const s = addSprite(SPR('bat', 'fly', 'ny', rnd(.22, .3).toFixed(2), depth < .8 ? 'filter:brightness(.8)' : ''), w, h, (s) => {
        const k = (s.t - delay) / (dur * (1.25 - depth * .25));
        if (k < 0) { s.el.style.opacity = 0; return; }
        if (k >= 1) { s.dead = true; return; }
        s.el.style.opacity = (depth < .8 ? .75 : 1);
        const x = ltr ? -w + (W + w * 2) * k : W + w - (W + w * 2) * k;
        const y = y0 + off + Math.sin(k * 6.283 * f + ph) * amp + Math.sin(k * 25 + ph) * 4;
        s.el.style.transform = `translate3d(${x}px,${y}px,0) scaleX(${ltr ? 1 : -1}) rotate(${(Math.cos(k * 6.283 * f + ph) * 12).toFixed(1)}deg)`;
      });
      s.el.style.opacity = 0;
    }
  };

  // ------------------------------------------------------------------ hearts
  const HEARTS = [['#ff7aa8', '#e8336d'], ['#ff9cc0', '#ff4f8b'], ['#ffb3c7', '#f0567d'], ['#ff6f7d', '#d81e3a'], ['#d9a6ff', '#a259f0']];
  const heart = (fast) => {
    if (!LF) return; const sz = Math.round(rnd(22, 48) * S), ci = Math.floor(Math.random() * HEARTS.length), col = HEARTS[ci];
    const x0 = rnd(.04, .96) * W, dur = rnd(7, 11), sway = rnd(16, 46) * S, f = rnd(.6, 1.2), ph = rnd(0, 6);
    const popAt = Math.random() < .45 ? rnd(.45, .8) : 2, rise = rnd(.55, .95) * H;
    addSprite(SPR('heart', 'still', 'px', 1, `filter:hue-rotate(${[0, 12, -12, 8, -70][ci]}deg) saturate(${[1, .7, .5, 1.1, 1][ci]}) brightness(${[1, 1.12, 1.25, .95, 1.05][ci]})`), sz, Math.round(sz * ASP('heart', .86)), (s) => {
      const k = s.t / dur;
      if (k >= popAt || k >= 1) {
        if (k >= popAt) {
          const r = s.el.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
          for (let i = 0; i < 9; i++) { const a = i / 9 * 6.283;
            P({ kind: i % 3 ? 'twinkle' : 'heart', x: cx, y: cy, vx: Math.cos(a) * rnd(40, 90) * S, vy: Math.sin(a) * rnd(40, 90) * S - 20,
              g: 40, drag: .95, life: rnd(.6, 1.1), r: (i % 3 ? rnd(2, 3.4) : rnd(4, 6)) * S, c: i % 3 ? '#fff3f8' : col[1], a: .95 }); }
        }
        s.dead = true; return;
      }
      const beat = 1 + (Math.sin(s.t * 7) > .93 ? .12 : 0);
      const y = H + sz - rise * k * 1.35;
      const x = x0 + Math.sin(s.t * f + ph) * sway;
      s.el.style.opacity = k < .08 ? k / .08 : k > .78 ? Math.max(0, (1 - k) / .22) : 1;
      s.el.style.transform = `translate3d(${x}px,${y}px,0) rotate(${(Math.sin(s.t * f * 1.3 + ph) * 14).toFixed(1)}deg) scale(${beat})`;
    });
  };
  const heartWave = (fast) => { const n = Math.floor(rnd(6, 11)); for (let i = 0; i < n; i++) setTimeout(() => heart(fast), i * rnd(250, 600)); };

  // ------------------------------------------------------------------ fireworks
  const FW = [['#ff5d73', '#ffd1da'], ['#ffd35b', '#fff3c4'], ['#6fe3ff', '#d9f8ff'], ['#9d7bff', '#e4dbff'], ['#5dff9f', '#d6ffe6'], ['#ff9a3c', '#ffe0c2']];
  const burst = (x, y) => {
    const [c1, c2] = pick(FW), type = pick(['peony', 'peony', 'ring', 'willow', 'heart', 'crossette']), n = type === 'willow' ? 70 : 90;
    const sp = rnd(120, 200) * S;
    P({ kind: 'flash', x, y, r: 110 * S, c: c1 + '55', life: .35, a: .9 });
    for (let i = 0; i < n; i++) {
      let a = Math.random() * 6.283, v = sp * Math.sqrt(Math.random());
      let vx = Math.cos(a) * v, vy = Math.sin(a) * v;
      if (type === 'ring') { a = i / n * 6.283; vx = Math.cos(a) * sp; vy = Math.sin(a) * sp * .85; }
      if (type === 'heart') { const t = i / n * 6.283;
        vx = 16 * Math.pow(Math.sin(t), 3) * sp / 17; vy = -(13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t)) * sp / 17; }
      const willow = type === 'willow';
      P({ kind: 'spark', x, y, vx, vy, g: willow ? 70 : 95, drag: willow ? .965 : .975, life: willow ? rnd(2.2, 3.2) : rnd(1.2, 2),
        r: rnd(1.6, 2.6) * S, c: willow ? '#ffd27a' : (Math.random() < .25 ? c2 : c1), a: 1, flick: willow || Math.random() < .3 });
      if (type === 'crossette' && i % 15 === 0) setTimeout(() => {
        for (let j = 0; j < 4; j++) { const b = j * 1.571 + .785;
          P({ kind: 'spark', x: x + vx * .6, y: y + vy * .6 + 30, vx: Math.cos(b) * 70 * S, vy: Math.sin(b) * 70 * S, g: 90, drag: .97, life: .9, r: 1.8 * S, c: c2, a: 1 }); }
      }, 600);
    }
  };
  const rocket = () => {
    const x = rnd(.1, .9) * W, apex = rnd(.12, .42) * H, vy = -Math.sqrt(2 * 260 * (H - apex)) * .98;
    const r = { x, y: H + 10, vx: rnd(-25, 25), vy };
    const fly = setInterval(() => {
      r.vy += 260 * .016; r.x += r.vx * .016; r.y += r.vy * .016;
      P({ kind: 'dot', x: r.x + rnd(-1, 1), y: r.y, vx: rnd(-10, 10), vy: rnd(10, 40), g: 30, life: rnd(.3, .6), r: 1.6 * S, c: '#ffe7b0', a: .9, flick: true });
      if (r.vy >= -20 || r.y <= apex) { clearInterval(fly); burst(r.x, r.y); }
    }, 16);
  };

  // ------------------------------------------------------------------ Chinese New Year lanterns
  const lanterns = () => { const n = Math.floor(rnd(3, 6));
    for (let i = 0; i < n; i++) {
      const sz = Math.round(rnd(30, 52) * S), x0 = rnd(.06, .94) * W, dur = rnd(14, 20), delay = i * rnd(.8, 1.8), sway = rnd(10, 26) * S, ph = rnd(0, 6);
      const s = addSprite(`<img src="/local/lamplight/house/props/lantern_${isNight() ? 'night' : 'day'}.png?v=34" style="width:100%;height:100%;object-fit:contain">`, sz, Math.round(sz * 1.6), (s) => {
        const k = (s.t - delay) / dur;
        if (k < 0) return; if (k >= 1) { s.dead = true; return; }
        const y = H + 40 - (H + 140) * k, x = x0 + Math.sin(s.t * .9 + ph) * sway;
        s.el.style.opacity = k < .06 ? k / .06 : k > .85 ? (1 - k) / .15 : 1;
        s.el.style.transform = `translate3d(${x}px,${y}px,0) rotate(${(Math.sin(s.t * 1.3 + ph) * 7).toFixed(1)}deg)`;
      });
      s.el.style.opacity = 0;
    } };

  // ------------------------------------------------------------------ petals (Mother's Day) and confetti (Father's Day, birthdays)
  const petals = () => { const cols = ['#ffb3c9', '#ff8fb1', '#ffd1dc', '#fff0f4', '#f7a1c4', '#ffc8a2'];
    for (let i = 0; i < 26; i++) setTimeout(() => P({ kind: 'petal', x: rnd(-.05, 1.05) * W, y: -20, vx: rnd(-12, 18) * S, vy: rnd(28, 58) * S, g: 0,
      life: rnd(9, 14), r: rnd(5, 9) * S, c: pick(cols), a: .92, vr: rnd(-2, 2), f: rnd(1.2, 2.4), sw: rnd(20, 50) * S }), i * rnd(120, 320)); };
  const confetti = (cols) => { const side = Math.random() < .5 ? 0 : 1;
    for (let i = 0; i < 70; i++) { const a = side ? rnd(-2.6, -2.0) : rnd(-1.15, -.55), v = rnd(420, 760) * S;
      P({ kind: 'conf', x: side ? W + 10 : -10, y: H * rnd(.75, .95), vx: Math.cos(a) * v, vy: Math.sin(a) * v, g: 520, drag: .955,
        life: rnd(3, 4.6), r: rnd(3, 6) * S, c: pick(cols), a: 1, vr: rnd(-9, 9), f: rnd(3, 6), sw: rnd(10, 40) * S }); } };
  const PARTY = ['#ff5d8f', '#ffd35b', '#5bd6ff', '#9d7bff', '#5dffa0', '#ff9a3c'], DAD = ['#3d7bff', '#1e3a8a', '#ffd35b', '#7fd0ff', '#ffffff'];

  // ------------------------------------------------------------------ scheduler + loop
  let cur = [], nexts = {}, raf = 0, last = 0;
  const plan = (t, th, fast) => {
    if (th === 'xmas') { santa(fast); return t + (fast ? 13000 : rnd(95000, 160000) * ([24, 25].includes(new Date().getDate()) ? .4 : 1)); }
    if (th === 'oct') { bats(); return t + (fast ? 10000 : rnd(40000, 75000)); }
    if (th === 'feb') { heartWave(fast); return t + (fast ? 7000 : rnd(25000, 45000)); }
    if (th === 'cny') { lanterns(); return t + (fast ? 9000 : rnd(35000, 60000)); }
    if (th === 'mom') { petals(); return t + (fast ? 9000 : rnd(30000, 50000)); }
    if (th === 'dad') { confetti(DAD); return t + (fast ? 7000 : rnd(40000, 70000)); }
    if (th === 'bday') { confetti(PARTY); return t + (fast ? 6000 : rnd(35000, 60000)); }
    if (th === 'nye') { const n = new Date(), m = n.getHours() * 60 + n.getMinutes();
      const finale = fast || m >= 23 * 60 + 58 || m <= 12;
      rocket(); if (finale && Math.random() < .6) setTimeout(rocket, rnd(150, 500));
      return t + (finale ? rnd(350, 900) : rnd(1400, 3400)); }
    return t + 60000;
  };
  const frame = (t) => {
    raf = 0;
    const dt = Math.min(.05, (t - (last || t)) / 1000); last = t;
    for (const th of cur) if (t >= nexts[th]) nexts[th] = plan(t, th, !!preview());
    ctx.clearRect(0, 0, W, H);
    tickSprites(dt); drawParts(dt);
    if (document.hidden) { last = 0; return; }
    if (cur.length || sprites.length || parts.length) raf = requestAnimationFrame(frame);
    else last = 0;
  };
  const check = () => {
    const ths = themes();
    for (const th of ths) if (!(th in nexts) || !cur.includes(th)) nexts[th] = now() + (preview() ? 1200 + Math.random() * 1500 : rnd(6000, 14000));
    cur = ths;
    root.style.display = (camPage() && !preview()) || !(cur.length || sprites.length || parts.length) ? 'none' : '';   // also hides what is still flying
    if (cur.length) { mount(); if (!W) resize(); }
    if ((cur.length || sprites.length || parts.length) && !raf && !document.hidden) raf = requestAnimationFrame(frame);
  };
  document.addEventListener('visibilitychange', check);
  addEventListener('location-changed', check);
  setInterval(check, 5000);
  setTimeout(check, 1500);
})();
