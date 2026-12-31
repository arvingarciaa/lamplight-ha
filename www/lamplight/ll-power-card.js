// Lamplight power chart: what powered the house, one bar per hour. Solar + Battery + Grid = what the house used (kWh); the labels show each one's share.
// Uses Home Assistant's own chart (touch, labels, colours) and its 5-minute averages, so no extra sensors.
(() => {
  if (customElements.get('ll-power-card')) return;
  const HOUR = 36e5, LAYERS = [['solar', 'Solar', 'rgb(251,191,36)'], ['battery', 'Battery', 'rgb(52,211,153)'], ['grid', 'Grid', 'rgb(167,139,250)']];   // bottom to top: grid is what you pay for
  const kwh = (n) => (n < 0.05 ? '0' : n.toFixed(1)) + ' kWh';
  class LlPowerCard extends HTMLElement {
    setConfig(c) { if (!c.entities) throw new Error('entities is required'); this._c = { hours: 24, ...c }; this._at = 0; }
    getCardSize() { return 5; }
    set hass(h) { this._h = h; if (this._chart) this._chart.hass = h; if (Date.now() - this._at > 3e5) { this._at = Date.now(); this._load(); } }   // again every 5 min
    async _load() {
      const e = this._c.entities, ids = [e.solar, e.house, e.grid, e.battery];
      const last = Math.floor(Date.now() / HOUR) * HOUR, start = last - (this._c.hours - 1) * HOUR;   // the last bar is the hour we are in
      try {
        const r = await this._h.callWS({ type: 'recorder/statistics_during_period', start_time: new Date(start).toISOString(), statistic_ids: ids, period: '5minute', types: ['mean'], units: { power: 'W' } });
        const at = new Map();
        ids.forEach((id, i) => (r[id] || []).forEach((x) => { if (x.mean != null) { if (!at.has(x.start)) at.set(x.start, []); at.get(x.start)[i] = x.mean; } }));
        const rows = Array.from({ length: this._c.hours }, (_, i) => ({ t: start + i * HOUR, solar: 0, battery: 0, grid: 0 }));
        for (const [t, [pv, load, net, bat]] of at) {
          const row = rows[Math.floor((t - start) / HOUR)];
          if (!row || [pv, load, net, bat].some((x) => x === undefined)) continue;
          const house = Math.max(load, 0), grid = net > 30 ? Math.min(net, house) : 0;             // grid + = buying
          const solar = pv < 30 ? 0 : Math.min(pv, Math.max(house - grid - Math.max(bat, 0), 0));  // battery + = in use
          row.solar += solar / 12000; row.grid += grid / 12000; row.battery += (house - grid - solar) / 12000;   // 5 min of W -> kWh
        }
        await customElements.whenDefined('ha-chart-base');
        this._draw(rows, start, last + HOUR);
      } catch (err) { this._at = Date.now() - 24e4; }   // try again in a minute, keep what is shown
    }
    _draw(rows, start, end) {
      const sum = (k) => rows.reduce((s, r) => s + r[k], 0), total = LAYERS.reduce((s, [k]) => s + sum(k), 0);
      const share = (k) => { const p = total ? (sum(k) / total) * 100 : 0; return p > 0 && p < 1 ? '<1%' : Math.round(p) + '%'; };
      const time = (x) => new Date(x).toLocaleTimeString('en-US', { hour: 'numeric' });
      const options = {
        xAxis: { type: 'time', min: start, max: end }, yAxis: { type: 'value', name: 'kWh', nameGap: 6, splitNumber: 4 },
        grid: { top: 26, left: 4, right: 18, bottom: 0, containLabel: true },
        legend: { type: 'custom', show: true, data: LAYERS.map(([id, name, color]) => ({ id, name, value: share(id), itemStyle: { color } })) },
        tooltip: { trigger: 'axis', formatter: (p) => {
          const r = rows.find((x) => x.t + HOUR / 2 === [].concat(p)[0]?.value[0]); if (!r) return null;
          const box = document.createElement('div');   // HA shows plain strings as text, so hand it an element
          box.innerHTML = `<b>${time(r.t)} – ${time(r.t + HOUR)}</b><br>House used ${kwh(r.solar + r.battery + r.grid)}` + LAYERS.filter(([k]) => r[k] >= 0.05).map(([k, n, c]) =>
            `<br><span style="display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;background:${c}"></span>${n} ${kwh(r[k])}`).join('');
          return box;
        } },
      };
      if (!this._chart) {
        const root = this.attachShadow({ mode: 'open' });
        root.innerHTML = '<style>ha-card { padding: 8px 16px; border-radius: 22px; }</style><ha-card></ha-card>';
        this._chart = document.createElement('ha-chart-base'); this._chart.hass = this._h; // no height: same default as the charts next to it
        root.querySelector('ha-card').append(this._chart);
      }
      this._chart.options = options;
      this._chart.data = LAYERS.map(([id, name, color]) => ({ id, name, type: 'bar', stack: 'a', color, itemStyle: { color }, barMaxWidth: 22, data: rows.map((r) => [r.t + HOUR / 2, r[id]]) }));
    }
  }
  customElements.define('ll-power-card', LlPowerCard);
})();
