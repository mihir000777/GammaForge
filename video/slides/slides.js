/* Reveal `.cue[data-cue=k]` when narration line k starts.
   The recorder passes cue times (seconds) as ?cues=0,3.1,6.4 */
(function () {
  const q = new URLSearchParams(location.search);
  const cues = (q.get("cues") || "0").split(",").map(Number);
  const lead = Number(q.get("lead") || 0.4);
  document.querySelectorAll(".cue").forEach((el) => {
    const k = Number(el.dataset.cue || 0), extra = Number(el.dataset.delay || 0);
    const t = (cues[Math.min(k, cues.length - 1)] || 0) + lead + extra;
    setTimeout(() => {
      el.classList.add("on");
      el.querySelectorAll("[data-to]").forEach(countUp);
    }, t * 1000);
  });
  function countUp(el) {
    const to = Number(el.dataset.to), dec = Number(el.dataset.dec || 0), suf = el.dataset.suf || "", t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / 1300), v = to * (1 - Math.pow(1 - k, 4));
      el.innerHTML = (dec ? v.toFixed(dec) : Math.round(v).toLocaleString("en-US")) + "<em>" + suf + "</em>";
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  // optional 3D grammar background
  const c = document.querySelector(".bg-canvas");
  if (c && window.Graph3D && window.GF_DATA) {
    const lang = window.GF_DATA.languages[Number(c.dataset.lang || 0)];
    const g = new window.Graph3D(c, { reduce: false, centerX: Number(c.dataset.cx || 0.5) });
    g.spin = Number(c.dataset.spin || 0.003);
    g.setGraph(lang.graph);
    window.GF_GRAPH = g;
  }
  // fill live numbers from the real data
  if (window.GF_DATA) {
    const L = window.GF_DATA.languages;
    const set = (k, v) => document.querySelectorAll('[data-fill="' + k + '"]').forEach((e) => { e.dataset.to = v; });
    set("pairs", L.reduce((a, l) => a + l.metrics.pairs, 0));
    set("programs", L.reduce((a, l) => a + l.metrics.programs, 0));
    set("precision", Math.min(...L.map((l) => l.metrics.precision)));
    set("langs", L.length);
  }
})();
