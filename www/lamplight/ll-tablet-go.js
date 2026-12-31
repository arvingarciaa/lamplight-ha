// Lamplight: the door tablet changes page without reloading.
// Home Assistant asks for a page through sensor.tablet_go (state = path, attribute t = request id, from script.tablet_go).
// This file switches to that page inside the open app (no reload, no logo) and answers with input_text.tablet_seen = t.
// No answer within 3 s (app not open, screen asleep) -> the script falls back to a full load_url.
// Only the tablet acts: it is marked once by a load with ?lltablet=1 (saved in localStorage), so phones and PCs never jump.
(() => {
  if (window.llTabletGo) return;
  window.llTabletGo = true;
  if (/[?&]lltablet=1/.test(location.search)) localStorage.setItem('llTablet', '1');
  if (localStorage.getItem('llTablet') !== '1') return;

  let last = null;   // the request id seen first is old news (page load, reconnect): never act on it
  const tick = () => {
    const hass = document.querySelector('home-assistant')?.hass;
    const s = hass?.states?.['sensor.tablet_go'];
    if (!s || !hass.connected) return;
    const t = String(s.attributes.t ?? '');
    if (last === null) { last = t; return; }
    if (t === last || !t) return;
    last = t;
    const path = s.state;
    if (path && path.startsWith('/') && location.pathname !== path) {
      history.replaceState(null, '', path);
      dispatchEvent(new CustomEvent('location-changed', { detail: { replace: true } }));
    }
    hass.callService('input_text', 'set_value', { entity_id: 'input_text.tablet_seen', value: t }).catch(() => {});
  };
  setInterval(tick, 150);
})();
