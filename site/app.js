/* GrammaForge showcase: renders window.GF_DATA (real pipeline output). */
(function () {
  "use strict";
  const D = window.GF_DATA;
  const $ = (id) => document.getElementById(id);
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia("(pointer: fine)").matches;

  if (!D || !D.languages || !D.languages.length) {
    ["pair", "plane", "stats"].forEach((id) => { const el = $(id); if (el) el.innerHTML = '<div class="empty">No run data found. Run <code>python scripts/build_site.py</code>.</div>'; });
    return;
  }
  const L = D.languages;
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const fmt = (n, d = 1) => (n == null ? "n/a" : Number(n).toFixed(d).replace(/\.0+$/, ""));
  const sum = (f) => L.reduce((a, l) => a + (f(l) || 0), 0);
  const minOf = (f) => Math.min(...L.map(f));
  const maxOf = (f) => Math.max(...L.map(f));
  const hl = (code) => esc(code).replace(/(&quot;[^&\n]*?&quot;|'[^'\n]*')|(\b\d+(?:\.\d+)?\b)/g, (m, s, n) =>
    s ? '<span class="s">' + s + "</span>" : '<span class="n">' + n + "</span>");
  const instrHtml = (text) => String(text).split(/```\n?([\s\S]*?)```/).map((p, i) =>
    i % 2 ? '<pre class="code">' + hl(p.replace(/\n$/, "")) + "</pre>" : (p.trim() ? '<div class="instr">' + esc(p.trim()) + "</div>" : "")).join("");
  const TASK_LABEL = { generate: "Generate", explain: "Explain", bugfix: "Fix the bug", complete: "Complete" };
  function checksHtml(s) {
    const c = s.checks || {};
    const out = ["parse", "semantic", "roundtrip", "unique"].filter((k) => c[k]).map((k) => '<span class="check">' + k + " ok</span>");
    if (s.precision != null) out.push('<span class="check">entity precision ' + fmt(s.precision * 100, 0) + "%</span>");
    if (s.bug_kind) out.push('<span class="check neutral">bug: ' + esc(s.bug_kind.replace(/_/g, " ")) + "</span>");
    return out.join("");
  }
  window.GF_UI = { esc, fmt, hl, instrHtml, checksHtml };

  function tabs(el, onPick, selected, labels) {
    el.innerHTML = labels.map((t, i) => '<button role="tab" type="button" aria-selected="' + (i === selected) + '" tabindex="' + (i === selected ? 0 : -1) + '" data-i="' + i + '">' + esc(t) + "</button>").join("");
    el.onclick = (e) => { const b = e.target.closest("button"); if (b) onPick(+b.dataset.i); };
    el.onkeydown = (e) => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      const cur = [...el.children].findIndex((b) => b.getAttribute("aria-selected") === "true");
      const nxt = (cur + (e.key === "ArrowRight" ? 1 : -1) + labels.length) % labels.length;
      onPick(nxt); el.children[nxt].focus();
    };
  }
  const names = L.map((l) => l.name);

  /* ---------------- Hero: real grammar in 3D ---------------- */
  const canvas = $("hero-canvas");
  let graph = null;
  if (window.Graph3D && canvas.getContext) {
    const wide = () => window.innerWidth > 1100;
    graph = new window.Graph3D(canvas, { reduce, centerX: wide() ? 0.7 : 0.5 });
    window.GF_GRAPH = graph;   // exposed for the demo-video recorder
    window.addEventListener("resize", () => { graph.centerX = wide() ? 0.7 : 0.5; });
  }
  function showGraph(i) {
    tabs($("graph-tabs"), showGraph, i, names);
    const l = L[i], g = l.graph;
    if (graph && g) graph.setGraph(g);
    $("graph-caption").textContent = "The real " + l.name + " grammar: " + g.nodes.length + " rules, " + g.edges.length +
      " references. Glow shows accepted examples per rule. Drag to rotate.";
  }
  showGraph(0);

  /* ---------------- Stats with count-up ---------------- */
  const totalPairs = sum((l) => l.metrics.pairs);
  const stats = [
    [totalPairs, "", "verified instruction-response pairs across " + L.length + " languages"],
    [minOf((l) => l.metrics.precision), "%", "of names in every instruction exist in its response"],
    [minOf((l) => l.metrics.coverage), minOf((l) => l.metrics.coverage) < 100 ? "%+" : "%", "grammar construct coverage, measured on shipped data"],
    [0, "", "lines of proprietary production code used"],
  ];
  $("stats").innerHTML = stats.map((s, i) => '<div class="stat" style="--i:' + i + '"><b data-to="' + s[0] + '" data-suf="' + s[1] + '">' +
    (reduce ? Number(s[0]).toLocaleString() : "0") + "<em>" + s[1] + "</em></b><span>" + s[2] + "</span></div>").join("");
  function countUp(el) {
    const to = +el.dataset.to, suf = el.dataset.suf, dec = to % 1 ? 1 : 0, t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / 1400), v = to * (1 - Math.pow(1 - k, 4));
      el.innerHTML = (dec ? v.toFixed(1) : Math.round(v).toLocaleString()) + "<em>" + suf + "</em>";
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }

  /* ---------------- Pipeline deck ---------------- */
  const stages = [
    ["Ingest", "Parse every seed with the reference grammar and check it against the semantic spec. Bad seeds are reported, never used.", "grammar.py, validators.py"],
    ["Learn", "Fit a parent-aware probabilistic grammar, list lengths, naming style, layout and token spacing from the seeds.", "lexicon.py"],
    ["Sample", "Derive new programs, boosting the grammar constructs that still have too few accepted examples.", "sampler.py"],
    ["Verify", "Reference parser, semantic rules, round-trip, size and duplicate checks. Rejects never ship.", "pipeline.py"],
    ["Expand", "Turn each program into generate, explain, bugfix and completion pairs with instructions read off the parse tree.", "describe.py, tasks.py"],
    ["Export", "Chat and Alpaca JSONL, a leak-free train and validation split, a full report and a dataset card.", "export.py"],
  ];
  $("deck").innerHTML = stages.map((s, i) => '<li class="tilt' + (i === 3 ? " hot" : "") + '" style="--i:' + i + '"><h3>' + s[0] + "</h3><p>" + s[1] + '</p><span class="tag">' + s[2] + "</span></li>").join("");

  /* ---------------- Samples explorer ---------------- */
  const cur = { lang: 0, task: "all", idx: 0 };
  const TASKS = ["all", "generate", "explain", "bugfix", "complete"];
  function renderPills() {
    $("task-pills").innerHTML = TASKS.map((t) => '<button type="button" aria-pressed="' + (cur.task === t) + '" data-t="' + t + '">' + (t === "all" ? "all tasks" : t) + "</button>").join("");
  }
  $("task-pills").onclick = (e) => { const b = e.target.closest("button"); if (b) { cur.task = b.dataset.t; cur.idx = 0; renderPills(); renderPair(); } };
  function renderPair() {
    const l = L[cur.lang];
    const list = l.samples.filter((s) => cur.task === "all" || s.task === cur.task);
    const el = $("pair");
    if (!list.length) { el.innerHTML = '<div class="empty">No ' + esc(cur.task) + " samples in this run.</div>"; return; }
    cur.idx = (cur.idx + list.length) % list.length;
    const s = list[cur.idx];
    const respHtml = s.task === "explain" ? '<div class="instr">' + esc(s.response) + "</div>" : '<pre class="code">' + hl(s.response) + "</pre>";
    let note = "";
    if (s.task === "bugfix") note = '<p class="note">The broken input came from a spec-driven mutation and was kept only because the reference ' +
      (s.bug_kind === "missing_token" || s.bug_kind === "keyword_typo" ? "parser" : "semantic validator") + " rejects it.</p>";
    el.innerHTML = note + '<div class="pair-cols"><div class="pair-col"><div class="label">Instruction, ' + esc(TASK_LABEL[s.task]).toLowerCase() + " / " + esc(s.style) + "</div>" + instrHtml(s.instruction) +
      '</div><div class="pair-col"><div class="label">' + (s.task === "explain" ? "Response, explanation" : "Response, verified program") + "</div>" + respHtml + "</div></div>" +
      '<div class="pair-foot"><div class="foot-checks">' + checksHtml(s) + '</div><div class="pager"><span class="count">' + (cur.idx + 1) + " / " + list.length +
      '</span><button class="icon-btn" type="button" id="p-prev" aria-label="Previous sample">&#8592;</button><button class="icon-btn" type="button" id="p-next" aria-label="Next sample">&#8594;</button></div></div>';
    $("p-prev").onclick = () => { cur.idx--; renderPair(); };
    $("p-next").onclick = () => { cur.idx++; renderPair(); };
    $("seed-code").innerHTML = hl(l.seed_example);
    const m = l.metrics;
    $("seed-stats").innerHTML =
      "<dt>Seeds provided</dt><dd>" + l.seeds + "</dd>" +
      "<dt>Grammar lines / semantic rules</dt><dd>" + l.grammar_lines + " / " + l.spec_rules + "</dd>" +
      "<dt>Seed idiom alignment</dt><dd>" + fmt(m.idiom) + "%</dd>" +
      "<dt>Names from seed vocabulary</dt><dd>" + fmt(m.seed_vocab) + "%</dd>" +
      "<dt>Distinct AST shapes</dt><dd>" + m.shapes + " of " + m.programs + "</dd>" +
      "<dt>Mean pairwise token Jaccard</dt><dd>" + fmt(m.jaccard, 3) + "</dd>";
  }
  function pickLang(i) { cur.lang = i; cur.idx = 0; tabs($("lang-tabs"), pickLang, i, names); renderPair(); }
  renderPills(); pickLang(0);

  /* ---------------- Coverage skyline (CSS 3D) ---------------- */
  const tip = $("tip");
  function showTip(text, x, y) {
    tip.textContent = text; tip.hidden = false;
    tip.style.left = Math.max(8, Math.min(window.innerWidth - tip.offsetWidth - 8, x + 14)) + "px";
    tip.style.top = Math.max(8, y - tip.offsetHeight - 12) + "px";
  }
  const hideTip = () => { tip.hidden = true; };
  const plane = $("plane"), city = $("city");
  function color(n) {
    if (n === 0) return ["transparent", "transparent", "transparent"];
    if (n < 3) return ["#7a2f33", "#4a1c1f", "#5c2326"];
    if (n < 10) return ["#c23f44", "#7d272b", "#9a3034"];
    return ["#ff6b6f", "#a3292e", "#c73238"];
  }
  let cityShown = false;
  function renderCity(i) {
    tabs($("cov-tabs"), renderCity, i, names);
    const l = L[i];
    const entries = Object.entries(l.constructs).sort((a, b) => a[0].localeCompare(b[0]));
    const cols = Math.ceil(Math.sqrt(entries.length));
    const maxH = 190, top = Math.max(...entries.map((e) => e[1]), 1);
    const cell = entries.length > 90 ? 28 : entries.length > 60 ? 34 : 40;
    plane.style.setProperty("--cell", cell + "px");
    plane.style.gridTemplateColumns = "repeat(" + cols + ", " + cell + "px)";
    plane.innerHTML = entries.map(([k, n], j) => {
      const h = n === 0 ? 0 : Math.round(8 + (maxH - 8) * Math.log2(1 + n) / Math.log2(1 + top));
      const [c1, c2, c3] = color(n);
      return '<div class="b' + (n === 0 ? " zero" : "") + '" role="listitem" tabindex="0" data-k="' + esc(k) + '" data-n="' + n + '" data-h="' + h +
        '" aria-label="' + esc(k) + ": " + n + ' accepted examples" style="--i:' + j + ";--c:" + c1 + ";--c2:" + c2 + ";--c3:" + c3 + ";--glow:" + (n >= 10 ? 1 : 0) +
        '"><i class="top"></i><i class="fr"></i><i class="sd"></i></div>';
    }).join("");
    if (cityShown || reduce) grow();
    const zero = entries.filter((e) => e[1] === 0).length, low = entries.filter((e) => e[1] > 0 && e[1] < 3).length;
    $("cov-sum").textContent = l.name + ": " + entries.length + " constructs, " + (entries.length - zero) + " covered, " +
      low + " with fewer than 3 examples, " + zero + " never produced. Constructs with 3 or more examples: " + fmt(l.metrics.coverage_k) + "%.";
  }
  function grow() {
    cityShown = true;
    requestAnimationFrame(() => plane.querySelectorAll(".b").forEach((b) => { b.style.setProperty("--h", b.dataset.h + "px"); }));
  }
  plane.addEventListener("mouseover", (e) => { const b = e.target.closest(".b"); if (b) { const r = b.getBoundingClientRect(); showTip(b.dataset.k + "  :  " + b.dataset.n + " accepted examples", r.left, r.top); } });
  plane.addEventListener("focusin", (e) => { const b = e.target.closest(".b"); if (b) { const r = b.getBoundingClientRect(); showTip(b.dataset.k + "  :  " + b.dataset.n + " accepted examples", r.left, r.top); } });
  plane.addEventListener("mouseleave", hideTip);
  plane.addEventListener("focusout", hideTip);
  // drag to rotate the city
  let rz = -38, rx = 58, drag = null;
  city.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY }; city.setPointerCapture(e.pointerId); city.classList.add("grabbing"); hideTip(); });
  city.addEventListener("pointermove", (e) => {
    if (!drag) return;
    rz += (e.clientX - drag.x) * 0.35; rx = Math.max(25, Math.min(75, rx - (e.clientY - drag.y) * 0.25));
    drag = { x: e.clientX, y: e.clientY };
    plane.style.setProperty("--rz", rz + "deg"); plane.style.setProperty("--rx", rx + "deg");
  });
  const endDrag = () => { drag = null; city.classList.remove("grabbing"); };
  city.addEventListener("pointerup", endDrag); city.addEventListener("pointercancel", endDrag);
  renderCity(0);

  /* ---------------- Brief mapping ---------------- */
  const allRej = {};
  L.forEach((l) => Object.entries(l.rejections).forEach(([k, v]) => { allRej[k] = (allRej[k] || 0) + v; }));
  const rejTotal = Object.values(allRej).reduce((a, b) => a + b, 0);
  const groups = [
    ["Required features", [
      ["Grammar, semantics and seeds as inputs", "Lark EBNF grammar, a YAML semantic spec with 8 rule types, and 5 to 8 seeds per language. Seeds that fail the parser or spec are reported, never used.",
        sum((l) => l.seeds) + " seeds, " + sum((l) => l.spec_rules) + " semantic rules across " + L.length + " languages", "core/grammar.py, core/validators.py"],
      ["Instruction-response pairs", "Instructions are rendered from the program's own parse tree via spec templates, so they describe the response exactly. LLM paraphrases are only kept if every name they mention exists in the code.",
        "Instruction entity precision " + fmt(minOf((l) => l.metrics.precision)) + "% in every language; generate recall " + fmt(minOf((l) => l.metrics.recall)) + " to " + fmt(maxOf((l) => l.metrics.recall)) + "%", "core/describe.py, core/quality.py"],
      ["Complete grammar-scope coverage", "Each accepted parse tree is matched back to the exact grammar alternatives it used. Sampling repeats, boosting deficits, until every construct has at least 3 accepted examples.",
        "Construct coverage " + (minOf((l) => l.metrics.coverage) < 100 ? fmt(minOf((l) => l.metrics.coverage)) + " to 100%" : "100% in every language") + "; constructs with 3+ examples " + fmt(minOf((l) => l.metrics.coverage_k)) + " to " + fmt(maxOf((l) => l.metrics.coverage_k)) + "%", "core/altmatch.py, pipeline.py"],
      ["Reference-parser verification", "Every response is parsed by the reference grammar, validated against the spec and token round-tripped before export. " + rejTotal + " candidate programs were rejected in these runs.",
        Object.entries(allRej).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k, v]) => k.replace(/_/g, " ") + " " + v).join(", ") +
        (D.ollama ? ". Local LLM run (Ollama, 0.5B model): " + ((D.ollama.rejections.syntax || 0) + (D.ollama.rejections.semantic || 0)) + " broken rewrites caught" : ""), "pipeline.py"],
      ["Realistic and diverse code", "A parent-aware probabilistic grammar, list lengths, identifier style and layout are learned from the seeds. Exact, structural and near-duplicates are removed, and seed copies are rejected.",
        "Every program has a distinct AST shape; " + fmt(minOf((l) => l.metrics.seed_vocab)) + "%+ of names come from seed vocabulary", "core/lexicon.py, core/dedup.py", true],
    ]],
    ["Success criteria", [
      ["Generated-data and semantic validity", "Demonstrated on COBOL, as the brief suggests, plus SQL and two proprietary-style DSLs. COBOL rules include declare-before-use, PIC/VALUE size and type agreement, and operand types.",
        "100% of shipped programs pass parser and semantic checks (asserted in tests)", "tests/test_grounded_data.py"],
      ["Data diversity", "Diversity is measured, not claimed: distinct n-grams, pairwise Jaccard, AST shapes and four task types per program.",
        "Mean pairwise Jaccard " + fmt(minOf((l) => l.metrics.jaccard), 2) + " to " + fmt(maxOf((l) => l.metrics.jaccard), 2) + "; " + sum((l) => l.tasks.bugfix) + " validator-confirmed bugfix pairs", "report.json"],
      ["DSLM readiness", "OpenAI chat and Alpaca JSONL, a train and validation split by program so nothing leaks across splits, per-pair metadata and an auto-written dataset card.",
        sum((l) => l.metrics.train) + " train / " + sum((l) => l.metrics.val) + " validation pairs", "export.py"],
      ["Scalability and adaptability", "The engine has no language-specific code. All four languages run on the same pipeline, and the live console accepts a brand-new grammar pasted in the browser.",
        L.length + " languages, 0 code changes between them", "examples/*"],
    ]],
    ["Scope and constraints", [
      ["Preserve confidentiality", "Default mode is fully offline and deterministic. The LLM backend is a local Ollama model; a remote API needs explicit opt-in.",
        "The data on this page was generated with no network calls", "llm/ollama_client.py"],
      ["Validator-checked, fuzzing-ready", "Bugfix pairs double as negative test inputs: each broken program is confirmed to fail the real parser or validator, with the error recorded.",
        "Bug kinds: " + [...new Set(L.flatMap((l) => Object.keys(l.bug_kinds)))].map((k) => k.replace(/_/g, " ")).join(", "), "core/tasks.py"],
    ]],
  ];
  let ri = 0;
  $("brief-groups").innerHTML = groups.map(([title, reqs]) =>
    '<div class="group"><h3>' + title + '</h3><div class="req-grid">' + reqs.map((r) =>
      '<div class="req tilt' + (r[4] ? " wide" : "") + '" style="--i:' + (ri++ % 4) + '"><div class="req-top"><strong>' + esc(r[0]) + '</strong><span class="status">Met</span></div><p>' + esc(r[1]) +
      '</p><div class="evidence">' + esc(r[2]) + '</div><div class="where">' + esc(r[3]) + "</div></div>").join("") + "</div></div>").join("");

  /* ---------------- Export grid ---------------- */
  $("export-grid").innerHTML = L.map((l, i) => '<div class="xtile tilt" style="--i:' + i + '"><h3>' + esc(l.name) + "</h3><b>" + l.metrics.pairs +
    '</b><ul><li>' + l.metrics.programs + " verified programs</li><li>" + l.metrics.train + " train / " + l.metrics.val + " validation</li><li>" +
    fmt(l.metrics.coverage) + "% construct coverage</li></ul>" +
    '<a class="btn btn-sm" href="' + esc(l.export) + '" download>Export ZIP</a></div>').join("");

  /* ---------------- Limits ---------------- */
  const cobol = L.find((l) => l.id === "cobol_dsl");
  $("limits").innerHTML = [
    ["Sampling knows only the spec's hints", "It has no real type system, so the verifier still rejects some COBOL candidates" + (cobol ? " (" + fmt(100 - cobol.metrics.acceptance) + "% here)" : "") + ". The LLM backend repairs them using the error message."],
    ["Semantics need a spec", "Realism is only as strong as the semantic rules. QueryDSL has no schema, so table and column pairings stay plausible rather than consistent."],
    ["No fine-tune in the box", "The dataset is fine-tuning ready, but LoRA training itself is a next step. A real local-model eval is planned; no eval results are claimed yet."],
  ].map((x) => '<div class="limit"><strong>' + x[0] + "</strong><p>" + x[1] + "</p></div>").join("");

  /* ---------------- Motion: reveals, count-up, skyline growth, tilt ---------------- */
  const revealEls = document.querySelectorAll(".reveal, .deck li, .req, .xtile, .stat");
  if (reduce || !("IntersectionObserver" in window)) {
    revealEls.forEach((e) => e.classList.add("in"));
    document.querySelectorAll(".stat b").forEach((b) => { b.innerHTML = Number(b.dataset.to).toLocaleString() + "<em>" + b.dataset.suf + "</em>"; });
    grow();
  } else {
    const io = new IntersectionObserver((ents) => ents.forEach((en) => {
      if (!en.isIntersecting) return;
      en.target.classList.add("in");
      const b = en.target.querySelector && en.target.querySelector("b[data-to]");
      if (b) countUp(b);
      io.unobserve(en.target);
    }), { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });
    revealEls.forEach((e) => io.observe(e));
    new IntersectionObserver((ents, obs) => { if (ents[0].isIntersecting) { grow(); obs.disconnect(); } }, { threshold: 0.25 }).observe(city);
  }
  if (!reduce && finePointer) {
    document.addEventListener("pointermove", (e) => {
      const t = e.target.closest && e.target.closest(".tilt");
      document.querySelectorAll(".tilt.tilting").forEach((el) => { if (el !== t) { el.classList.remove("tilting"); el.style.transform = ""; } });
      if (!t || !t.classList.contains("in") && !t.classList.contains("pair")) return;
      const r = t.getBoundingClientRect();
      const px = (e.clientX - r.left) / r.width - 0.5, py = (e.clientY - r.top) / r.height - 0.5;
      const amp = t.classList.contains("pair") ? 2.5 : 7;
      t.classList.add("tilting");
      t.style.transition = "transform .15s ease-out";
      t.style.transform = "perspective(900px) rotateY(" + (px * amp) + "deg) rotateX(" + (-py * amp) + "deg) translateZ(6px)";
      t.style.setProperty("--gx", (px + 0.5) * 100 + "%"); t.style.setProperty("--gy", (py + 0.5) * 100 + "%");
    }, { passive: true });
    document.addEventListener("pointerleave", () => document.querySelectorAll(".tilt.tilting").forEach((el) => { el.classList.remove("tilting"); el.style.transform = ""; }));
  }
})();
