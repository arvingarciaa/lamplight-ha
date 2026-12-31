// Lamplight: popups (more-info etc.) open outside the view, so they use the user's default theme.
// While a Lamplight dashboard (/ll-*) is open, give them solid Lamplight colours so they are easy to read.
const LL_DIALOG_VARS = {
  '--card-background-color': '#1c2552', '--ha-dialog-surface-background': '#1c2552', '--mdc-theme-surface': '#1c2552',
  '--dialog-backdrop-filter': 'none', '--primary-text-color': '#f4f6ff', '--secondary-text-color': '#b8c0e6',
  '--ha-card-background': 'rgba(255,255,255,0.06)', '--divider-color': 'rgba(255,255,255,0.12)',
};
function llDialogsApply() {
  const ha = document.querySelector('home-assistant');
  if (!ha) return;
  const on = location.pathname.startsWith('/ll-');
  if (on === ha.__llDialogs) return;
  ha.__llDialogs = on;
  for (const [k, v] of Object.entries(LL_DIALOG_VARS)) on ? ha.style.setProperty(k, v) : ha.style.removeProperty(k);
}
window.addEventListener('location-changed', llDialogsApply);
window.addEventListener('popstate', llDialogsApply);
setInterval(llDialogsApply, 1000);
llDialogsApply();
