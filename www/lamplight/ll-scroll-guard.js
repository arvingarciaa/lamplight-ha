// Lamplight: release the page scroll lock if a pop-up was dismissed but its lock stayed behind.
// HA's pop-ups (Web Awesome) add .wa-scroll-lock to <html> while open; on the wall tablet a tap-outside
// dismissal sometimes leaves it, and the page can't scroll until reloaded.
(() => {
  if (window.__llScrollGuard) return;
  window.__llScrollGuard = true;
  const showing = (root) => {
    for (const e of root.querySelectorAll('*')) {
      if ((e.tagName === 'WA-DIALOG' || e.tagName === 'WA-DRAWER') && (e.open || e.hasAttribute('open'))) {
        const d = e.shadowRoot && e.shadowRoot.querySelector('dialog');
        const r = d ? d.getBoundingClientRect() : e.getBoundingClientRect();
        if (r.width > 0 && r.height > 0 && (!d || (d.open && getComputedStyle(d).opacity > 0.05))) return true;
      }
      if (e.shadowRoot && showing(e.shadowRoot)) return true;
    }
    return false;
  };
  const check = () => {
    const h = document.documentElement;
    if (!h.classList.contains('wa-scroll-lock')) return;        // cheap: nothing to do most of the time
    if (!showing(document)) h.classList.remove('wa-scroll-lock');
  };
  setInterval(check, 1500);
  addEventListener('touchend', () => setTimeout(check, 400), { passive: true });
  addEventListener('click', () => setTimeout(check, 400), { passive: true });
})();

// Phone header long-press (button-card fire-dom-event {ll_settings:1}): open the Companion app's own
// settings (location, sensors) - works for non-admin family users. In a browser: HA Settings / Profile.
addEventListener('ll-custom', (e) => {
  if (!e.detail || !e.detail.ll_settings) return;
  const hass = document.querySelector('home-assistant')?.hass;
  if (hass?.auth?.external) { hass.auth.external.fireMessage({ type: 'config_screen/show' }); return; }
  history.pushState(null, '', hass?.user?.is_admin ? '/config/dashboard' : '/profile/general');
  dispatchEvent(new CustomEvent('location-changed'));
});

// Lamplight loading look (Orbit light): register the angle the gold light travels, so it can move along any button shape.
// Must be registered on the page itself: @property inside button-card shadow roots is ignored.
try { CSS.registerProperty({ name: "--ll-orbit", syntax: "<angle>", inherits: false, initialValue: "0deg" }); } catch (e) { /* already registered */ }

// Charts on Lamplight pages don't zoom.
// Only the zoom parts are blocked. Don't make _hasZoomableXAxis return false: HA also uses it for dragging a finger along the chart.
// Other Home Assistant pages and the detail pop-ups keep their zoom. If HA renames these methods, the zoom simply comes back.
customElements.whenDefined('ha-chart-base').then(() => {
  const P = customElements.get('ha-chart-base').prototype;
  const onPage = (e) => { for (let h = e; h; h = h.getRootNode().host) if (h.localName === 'ha-more-info-dialog') return false; return location.pathname.startsWith('/ll-'); };
  const names = ['_getDataZoomConfig', '_updateDragToZoom', '_handleDataZoomEvent'];   // pinch and double tap, mouse drag, zoom slider
  if (!names.every((n) => typeof P[n] === 'function')) return;
  for (const n of names) { const own = P[n]; P[n] = function (...a) { return onPage(this) ? undefined : own.apply(this, a); }; }

  // A tap on a chart label shows or hides its line, like the tick next to it (was: Home Assistant's own pop-up).
  const label = P._labelClick;
  if (typeof label !== 'function' || typeof P._toggleDataset !== 'function') return;
  P._labelClick = function (ev) {
    if (!onPage(this)) return label.call(this, ev);
    if (ev.currentTarget.closest('ul')?.querySelectorAll('.legend-toggle').length === 1) return ev.stopPropagation();   // the only line: keep it
    return this._toggleDataset(ev);
  };
});
