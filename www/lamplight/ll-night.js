// Lamplight tablet night clock: on /ll-tablet, from 21:00 to 06:00, after 3 min without a touch,
// fade to a big dim clock with the temperature. Any tap brings the page back (the tap is not passed on).
(() => {
  const IDLE_MS = 3 * 60 * 1000, FROM = 21, TO = 6;
  let last = Date.now(), el = null;
  const night = () => { const h = new Date().getHours(); return h >= FROM || h < TO; };
  const wake = e => {
    last = Date.now();
    if (el && el.style.opacity === '1') { e.preventDefault(); e.stopPropagation(); hide(); }
  };
  ['pointerdown', 'keydown', 'wheel', 'touchstart'].forEach(t => window.addEventListener(t, wake, {capture: true, passive: false}));
  function make() {
    el = document.createElement('div');
    el.style.cssText = 'position:fixed;inset:0;z-index:99999;background:#03040b;display:flex;flex-direction:column;align-items:center;justify-content:center;' +
      'color:#8d93b8;font-family:Manrope,system-ui,sans-serif;opacity:0;transition:opacity 1.2s;pointer-events:none';
    el.innerHTML = '<div class="t" style="font-size:22vh;font-weight:800;letter-spacing:-.02em;line-height:1"></div>' +
      '<div class="s" style="margin-top:3vh;font-size:4vh;font-weight:700;opacity:.8"></div>';
    document.body.append(el);
  }
  function show() {
    if (!el) make();
    const h = document.querySelector('home-assistant')?.hass, w = h?.states['weather.forecast_home'];
    const d = new Date();
    el.querySelector('.t').textContent = d.toLocaleTimeString([], {hour: 'numeric', minute: '2-digit'}).replace(/\s?[AP]M/i, '');
    el.querySelector('.s').textContent = d.toLocaleDateString([], {weekday: 'long'}) + (w ? ` · ${Math.round(w.attributes.temperature)}°` : '');
    el.style.pointerEvents = 'auto'; el.style.opacity = '1';
  }
  function hide() { if (el) { el.style.opacity = '0'; el.style.pointerEvents = 'none'; } }
  setInterval(() => {
    const on = location.pathname.startsWith('/ll-tablet') && night() && Date.now() - last > IDLE_MS;
    on ? show() : hide();
  }, 5000);
})();
