/* YAMAN client: SSE price stream + Chart.js + language switcher + live cells */
(function () {
  'use strict';

  const LTV_CAP = 0.50;

  const $  = (id) => document.getElementById(id);
  const fmtTRY0 = (n) => "₺" + Number(n).toLocaleString("tr-TR", { maximumFractionDigits: 0 });
  const fmtTRY2 = (n) => "₺" + Number(n).toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const fmtUSD  = (n) => "$" + Number(n).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const fmtEUR  = (n) => "€" + Number(n).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

  let priceChart = null;
  let lastPrice  = null;

  function applyTick(tick) {
    // Header live price
    const liveEl = $("live-price");
    if (liveEl) liveEl.textContent = Number(tick.price_try).toLocaleString("tr-TR", { maximumFractionDigits: 0 });

    // Hero (index)
    const hero = $("hero-price");
    if (hero) hero.textContent = Number(tick.price_try).toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

    const tmoEl  = $("tmo-val");   if (tmoEl)  tmoEl.textContent  = Number(tick.component_tmo_ref).toLocaleString("tr-TR", { maximumFractionDigits: 0 });
    const cbotEl = $("cbot-val");  if (cbotEl) cbotEl.textContent = Number(tick.component_cbot_try).toLocaleString("tr-TR", { maximumFractionDigits: 0 });

    // FX
    const fxU = $("fx-usd-try"); if (fxU) fxU.textContent = Number(tick.usd_try).toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    const fxE = $("fx-eur-try"); if (fxE) fxE.textContent = Number(tick.eur_try).toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

    // Global commodities
    const wU = $("wheat-cbot-usd");   if (wU)  wU.textContent  = fmtUSD(tick.wheat_cbot_usd);
    const cU = $("cattle-live-usd");  if (cU)  cU.textContent  = fmtUSD(tick.cattle_live_usd);
    const pE = $("parmigiano-eur");   if (pE)  pE.textContent  = fmtEUR(tick.parmigiano_eur_kg);
    const pcE = $("pecorino-eur");    if (pcE) pcE.textContent = fmtEUR(tick.pecorino_eur_kg);

    // Delta in header
    if (lastPrice !== null) {
      const delta = tick.price_try - lastPrice;
      const pct   = (delta / lastPrice) * 100;
      const d = $("price-delta");
      if (d) {
        const sign = delta >= 0 ? "+" : "";
        d.textContent = `${sign}${delta.toFixed(2)} (${sign}${pct.toFixed(3)}%)`;
        d.style.color = delta >= 0 ? "rgb(21,128,61)" : "rgb(220,38,38)";
      }
    }
    lastPrice = tick.price_try;

    // Live cells driven by data-qty-tons
    document.querySelectorAll(".mv-cell").forEach((el) => {
      const q = parseFloat(el.dataset.qtyTons || "0");
      if (q > 0) el.textContent = fmtTRY0(q * tick.price_try);
    });
    document.querySelectorAll(".ltv-cell").forEach((el) => {
      const q = parseFloat(el.dataset.qtyTons || "0");
      if (q > 0) el.textContent = fmtTRY0(q * tick.price_try * LTV_CAP);
    });
    document.querySelectorAll(".usd-mv-cell").forEach((el) => {
      const q = parseFloat(el.dataset.qtyTons || "0");
      if (q > 0) el.textContent = fmtUSD(q * tick.wheat_cbot_usd);
    });

    // Chart update
    if (priceChart) {
      priceChart.data.labels.push("");
      priceChart.data.datasets[0].data.push(tick.price_try);
      if (priceChart.data.labels.length > 240) {
        priceChart.data.labels.shift();
        priceChart.data.datasets[0].data.shift();
      }
      priceChart.update("none");
    }

    if (typeof window._onPriceTick === "function") {
      try { window._onPriceTick(tick); } catch (_) {}
    }
  }

  window.initPriceChart = async function (canvasId) {
    const el = $(canvasId);
    if (!el) return;
    const ctx = el.getContext("2d");
    const grad = ctx.createLinearGradient(0, 0, 0, el.height || 200);
    grad.addColorStop(0, "rgba(220,38,38,0.30)");
    grad.addColorStop(1, "rgba(220,38,38,0.02)");

    let history = [];
    try {
      const res = await fetch("/api/price/history?n=120");
      history = await res.json();
    } catch (_) {}

    priceChart = new Chart(ctx, {
      type: "line",
      data: {
        labels: history.map(() => ""),
        datasets: [{
          label: "TRY/ton",
          data: history.map((t) => t.price_try),
          borderColor: "#dc2626",
          backgroundColor: grad,
          borderWidth: 2, pointRadius: 0, tension: 0.25, fill: true,
        }],
      },
      options: {
        animation: false, responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { display: false },
          y: {
            ticks: { color: "#857a73", callback: (v) => "₺" + Number(v).toLocaleString() },
            grid:  { color: "rgba(140,134,124,0.08)" },
          },
        },
      },
    });
  };

  function startStream() {
    if (typeof EventSource === "undefined") return;
    const es = new EventSource("/api/price/stream");
    es.onmessage = (ev) => {
      try { applyTick(JSON.parse(ev.data)); } catch (_) {}
    };
  }

  function bootstrap() {
    startStream();
    const sel = $("lang-select");
    if (sel) {
      sel.addEventListener("change", async (e) => {
        const code = e.target.value;
        try { await fetch(`/lang/${code}`, { method: "POST" }); } catch (_) {}
        window.location.reload();
      });
    }
  }

  document.addEventListener("DOMContentLoaded", bootstrap);
})();
