// Lamplight: Back on phones.
// 1. llBack(path): the X on a page goes to the page you came from; path = where to go when there is none.
// 2. Android app: a swipe back never closes the app by surprise. On the first page it says "Swipe back again to exit".
// Why it closed: a long press opens a page while the finger is still down. Chrome does not count that as a touch yet, so
// the app is told "no page to go back to" and Android closes it. Lifting the finger makes it count, but nobody tells the app.
(() => {
  if (window.llBack) return;
  const nav = window.navigation;
  const first = () => nav && nav.currentEntry ? nav.currentEntry.index === 0 : history.length === 1;
  const guard = () => { const s = history.state || {}; return !!s.llGuard && !s.llBulb && !s.llAc && !s.dialog; };   // sheets copy the state of the page under them

  window.llBack = (path) => {
    if (!first() && !guard()) return history.back();
    history.pushState(null, '', path); dispatchEvent(new CustomEvent('location-changed'));
  };

  const app = (/Android/.test(navigator.userAgent) && (/Home Assistant\//.test(navigator.userAgent) || window.externalApp || window.externalAppV2)) || sessionStorage.getItem('llBackTest');
  if (!app || !nav) return;
  const mine = () => location.pathname.startsWith('/ll-') && !location.pathname.startsWith('/ll-tablet');

  let toast, timer;
  const hide = () => { clearTimeout(timer); if (toast) toast.remove(); toast = null; };
  const say = () => {
    hide();
    toast = document.createElement('div'); toast.id = 'll-exit'; toast.textContent = 'Swipe back again to exit'; toast.setAttribute('role', 'status');
    toast.style.cssText = 'position:fixed;left:50%;bottom:calc(112px + env(safe-area-inset-bottom));transform:translateX(-50%);z-index:99999;pointer-events:none;white-space:nowrap;'
      + 'padding:14px 22px;border-radius:999px;background:#ffffff;color:#16123a;font:800 15px Manrope,sans-serif;box-shadow:0 12px 34px rgba(0,0,0,.45)';
    document.body.append(toast); timer = setTimeout(hide, 2500);
  };

  let onGuard = guard(), stale = true;
  // A spare entry above the first page: the first swipe lands on the first page and shows the message, the second one exits.
  const arm = () => { if (!toast && first() && mine()) { history.pushState({ ...(history.state || {}), llGuard: true }, ''); onGuard = true; } };
  // Only after a real touch: an entry added without one makes Chrome hide every page from Back.
  const touched = () => {
    if (!navigator.userActivation || !navigator.userActivation.isActive) return;
    if (first()) arm();
    else if (stale) { stale = false; history.replaceState(history.state, ''); }   // same page, but the app reads again whether it can go back
  };
  for (const e of ['pointerup', 'touchend', 'click']) addEventListener(e, () => { touched(); setTimeout(touched); }, { capture: true, passive: true });
  addEventListener('pointerdown', hide, { capture: true, passive: true });
  nav.addEventListener('currententrychange', (e) => {
    if (e.navigationType === 'traverse' && first() && onGuard && mine()) say();
    onGuard = guard(); if (e.navigationType !== 'replace') stale = true;
  });
})();
