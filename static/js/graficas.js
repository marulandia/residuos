/* Gráficas interactivas estilo Flourish con Plotly.js
   Cada contenedor <div class="plotly-chart" data-grafica="<clave>" data-tipo="<tipo>">
   se rellena con los datos reales de /dashboard/api/datos/<clave>/ y la paleta Flourish.
   Tipos: bar, barh, donut, pie, line, area, treemap. */
(function () {
  const FLOURISH = [
    "#006d6f", "#2B4DB3", "#4FC3F7", "#1A7A5E", "#F5A623",
    "#9C27B0", "#E91E8C", "#F4511E", "#00BCD4", "#8BC34A",
    "#795548", "#90A4AE", "#26A69A", "#D32F2F", "#CE93D8",
    "#FFCC02", "#00695C", "#F06292", "#E64A19", "#9E9E9E",
  ];
  const FONT = { family: "system-ui, -apple-system, Segoe UI, Roboto, sans-serif", size: 12, color: "#2b2b2b" };
  const baseLayout = (extra) => Object.assign({
    margin: { t: 10, r: 10, b: 40, l: 48 }, font: FONT,
    paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
    showlegend: false, autosize: true,
  }, extra || {});
  const CFG = { responsive: true, displayModeBar: false, locale: "es" };

  function build(tipo, rows) {
    const labels = rows.map(r => r.label);
    const values = rows.map(r => r.value);
    const colors = rows.map((_, i) => FLOURISH[i % FLOURISH.length]);
    switch (tipo) {
      case "donut":
      case "pie":
        return [[{ type: "pie", labels, values, hole: tipo === "donut" ? 0.5 : 0,
          marker: { colors }, textinfo: "label+percent", textposition: "inside",
          hovertemplate: "%{label}: %{value:,} (%{percent})<extra></extra>" }],
          baseLayout({ showlegend: true, legend: { orientation: "h", y: -0.1 }, margin: { t: 10, r: 10, b: 10, l: 10 } })];
      case "line":
      case "area":
        return [[{ type: "scatter", mode: "lines+markers", x: labels, y: values,
          line: { color: FLOURISH[0], width: 3 }, marker: { color: FLOURISH[0], size: 6 },
          fill: tipo === "area" ? "tozeroy" : "none", fillcolor: "rgba(0,109,111,.15)",
          hovertemplate: "%{x}: %{y:,}<extra></extra>" }], baseLayout({})];
      case "treemap":
        return [[{ type: "treemap", labels, parents: labels.map(() => ""), values,
          marker: { colors }, textinfo: "label+value",
          hovertemplate: "%{label}: %{value:,}<extra></extra>" }],
          baseLayout({ margin: { t: 10, r: 10, b: 10, l: 10 } })];
      case "barh":
        return [[{ type: "bar", orientation: "h", y: labels, x: values, marker: { color: colors },
          hovertemplate: "%{y}: %{x:,}<extra></extra>" }],
          baseLayout({ margin: { t: 10, r: 10, b: 30, l: 150 }, yaxis: { autorange: "reversed" } })];
      default: // bar vertical
        return [[{ type: "bar", x: labels, y: values, marker: { color: colors },
          hovertemplate: "%{x}: %{y:,}<extra></extra>" }],
          baseLayout({ xaxis: { tickangle: labels.length > 5 ? -30 : 0 } })];
    }
  }

  async function render(el) {
    const clave = el.dataset.grafica, tipo = el.dataset.tipo || "bar";
    try {
      const resp = await fetch(`/dashboard/api/datos/${clave}/`);
      if (!resp.ok) throw new Error("HTTP " + resp.status);
      const json = await resp.json();
      const rows = (json.data || []).filter(r => r && r.label != null && r.value != null);
      if (!rows.length) { el.innerHTML = '<p class="muted" style="font-size:.8rem">Sin datos.</p>'; return; }
      const [data, layout] = build(tipo, rows);
      window.Plotly.newPlot(el, data, layout, CFG);
    } catch (e) {
      el.innerHTML = '<p class="muted" style="font-size:.8rem">No se pudo cargar la gráfica (' + e.message + ').</p>';
    }
  }

  function init() {
    if (!window.Plotly) return;
    document.querySelectorAll(".plotly-chart[data-grafica]").forEach(render);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
