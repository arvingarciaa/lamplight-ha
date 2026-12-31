// Lamplight: summary of the last N full days (today is left out, it isn't finished): average or total, peak, lowest.
// Reads the same daily statistics as the "Last 14 days" chart.
(() => {
  if (customElements.get('ll-energy-days')) return;
  const CSS = `
  :host { display: block; font-family: Manrope, 'Segoe UI', system-ui, sans-serif; color: var(--ll-ink, #f5f7ff); }
  .g { display: grid; gap: 8px; grid-template-columns: repeat(auto-fit, minmax(min(100%, 290px), 1fr)); }
  .r { display: grid; grid-template-columns: 40px minmax(0, 1fr) auto; column-gap: 10px; align-items: center; min-height: 78px; box-sizing: border-box; padding: 12px;
    border-radius: 24px; background: var(--ll-surface, rgba(255,255,255,.07)); border: 1px solid var(--ll-line, rgba(255,255,255,.12)); }
  .i { display: grid; place-items: center; width: 40px; height: 40px; border-radius: 14px; --mdc-icon-size: 22px; color: var(--h); background: color-mix(in srgb, var(--h) 22%, transparent); }
  .c { font-size: 12px; font-weight: 700; line-height: 17px; color: var(--ll-muted, #b3bbdc); white-space: nowrap; }
  .v { font-size: 19px; font-weight: 800; line-height: 24px; white-space: nowrap; color: color-mix(in srgb, var(--h) 65%, var(--ll-ink, #f5f7ff)); }
  .v small { font-size: 12px; font-weight: 700; color: var(--ll-muted, #b3bbdc); }
  .s { display: flex; gap: clamp(8px, 3vw, 18px); text-align: right; white-space: nowrap; font-size: 11px; font-weight: 700; line-height: 15px; color: var(--ll-muted, #b3bbdc); }
  .s b { display: block; font-size: 14px; font-weight: 800; line-height: 19px; color: var(--ll-ink, #f5f7ff); }`;
  const num = (n) => (n >= 10 || Number.isInteger(n) ? Math.round(n) : n.toFixed(1));
  const day = (t) => new Date(t).toLocaleDateString('en-US', { month: 'short', day: 'numeric' });

  class LlEnergyDays extends HTMLElement {
    setConfig(c) { if (!Array.isArray(c.entities)) throw new Error('entities is required'); this._c = c; this._at = 0; }
    getCardSize() { return 2; }
    set hass(h) { this._h = h; if (Date.now() - (this._at || 0) > 9e5) { this._at = Date.now(); this._load(); } }   // again every 15 min
    async _load() {
      const n = this._c.days || 14, end = new Date(); end.setHours(0, 0, 0, 0);
      const start = new Date(end); start.setDate(start.getDate() - n);
      try {
        const r = await this._h.callWS({ type: 'recorder/statistics_during_period', start_time: start.toISOString(), end_time: end.toISOString(),
          statistic_ids: this._c.entities.map((e) => e.entity), period: 'day', types: ['change'], units: { energy: 'kWh' } });
        this._draw(this._c.entities.map((e) => (r[e.entity] || []).filter((x) => x.start >= start && x.start < end && x.change != null)));
      } catch (e) { this._at = Date.now() - 84e4; }   // try again in a minute, keep what is shown
    }
    _draw(all) {
      const root = this.shadowRoot || this.attachShadow({ mode: 'open' });
      root.innerHTML = `<style>${CSS}</style><div class="g">${this._c.entities.map((e, i) => {
        const d = all[i], sum = d.reduce((a, x) => a + x.change, 0);
        const top = d.reduce((a, x) => (!a || x.change > a.change ? x : a), null), low = d.reduce((a, x) => (!a || x.change < a.change ? x : a), null);
        const none = d.filter((x) => x.change < 0.05).length;
        const col = (t, v, sub) => `<div>${t}<b>${v}</b>${sub}</div>`, one = (t, x) => col(t, num(x.change) + ' kWh', day(x.start));
        const side = !d.length || top.change < 0.05 ? '' : one('Highest', top) + (none > 1 ? col('Not used', none + ' days', 'of ' + d.length) : one('Lowest', low));
        return `<div class="r" style="--h:${e.color}"><div class="i"><ha-icon icon="${e.icon}"></ha-icon></div>
          <div><div class="c">${e.name}</div><div class="v">${d.length ? num(e.total ? sum : sum / d.length) : '–'} kWh <small>${e.total ? 'total' : '/ day'}</small></div></div><div class="s">${side}</div></div>`;
      }).join('')}</div>`;
    }
  }
  customElements.define('ll-energy-days', LlEnergyDays);
})();
