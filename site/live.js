/* GrammaForge live console: talks to the local server in grammaforge/web.py. */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const fmt = (n, d = 1) => (n == null ? "n/a" : Number(n).toFixed(d).replace(/\.0+$/, ""));
  const hl = (code) => esc(code).replace(/(&quot;[^&\n]*?&quot;|'[^'\n]*')|(\b\d+(?:\.\d+)?\b)/g, (m, s, n) =>
    s ? '<span class="s">' + s + "</span>" : '<span class="n">' + n + "</span>");
  const instrHtml = (text) => String(text).split(/```\n?([\s\S]*?)```/).map((p, i) =>
    i % 2 ? '<pre class="code">' + hl(p.replace(/\n$/, "")) + "</pre>" : '<div class="instr">' + esc(p.trim()) + "</div>").join("");

  const STAGES = ["loading model", "ingest", "sample", "generate", "export", "eval", "done"];
  const STAGE_LABEL = { "loading model": "load model", ingest: "ingest", sample: "sample", generate: "generate + verify", export: "export", eval: "eval", done: "done" };
  const form = $("run-form"), status = $("con-status");
  let limits = { mock: 200, ollama: 30 }, ollama = { available: false, models: [] };
  let jobId = null, poll = null, samples = [], sIdx = 0;

  /* Example custom language, so the "bring your own language" path can be tried in one click */
  const LEDGER = {
    grammar: [
      "start: stmt+",
      "stmt: account | transfer | report",
      'account: "account" NAME "opens" INT ";"',
      'transfer: "transfer" INT "from" NAME "to" NAME ";"',
      'report: "report" NAME ";"',
      "NAME: /[a-z_][a-z0-9_]*/",
      "INT: /[0-9]+/",
      "%ignore /\\s+/",
    ].join("\n"),
    spec: [
      "name: ledger_dsl",
      "display_name: LedgerDSL",
      "artifact: script",
      "semantic_rules:",
      "  - type: unique_names",
      "    node: account",
      "    field: NAME",
      "  - type: declared_before_use",
      "    declare_node: account",
      "    use_node: transfer",
      "    field: NAME",
      "  - type: declared_before_use",
      "    declare_node: account",
      "    use_node: report",
      "    field: NAME",
      "  - type: value_range",
      "    node: transfer",
      "    field: INT",
      "    min: 1",
      "    max: 100000",
      "describe:",
      '  start: "script that {children}"',
      '  account: "opens the account `{NAME}` with {INT}"',
      '  transfer: "moves {INT} from `{NAME}` to `{NAME#2}`"',
      '  report: "reports on `{NAME}`"',
    ].join("\n"),
    seeds: [
      "account ops opens 5000 ;\naccount payroll opens 1200 ;\ntransfer 300 from ops to payroll ;\nreport payroll ;",
      "account savings opens 20000 ;\naccount checking opens 800 ;\ntransfer 1500 from savings to checking ;\nreport checking ;\nreport savings ;",
      "account vendor_fund opens 9000 ;\naccount tax_reserve opens 0 ;\ntransfer 2250 from vendor_fund to tax_reserve ;",
      "account petty_cash opens 400 ;\nreport petty_cash ;",
      "account main opens 75000 ;\naccount bonus_pool opens 0 ;\naccount ops opens 3000 ;\ntransfer 5000 from main to bonus_pool ;\ntransfer 1200 from main to ops ;\nreport main ;",
    ].join("\n---\n"),
  };

  function setStatus(text, cls) { status.textContent = text; status.className = "con-status " + (cls || ""); }

  async function api(path, opts) {
    const r = await fetch(path, Object.assign({ headers: { "Content-Type": "application/json" } }, opts || {}));
    let body = {};
    try { body = await r.json(); } catch (e) { /* non-JSON */ }
    if (!r.ok) throw new Error(body.error || "HTTP " + r.status);
    return body;
  }

  /* ---------------- init ---------------- */
  async function init() {
    let health, langs;
    try {
      [health, langs] = await Promise.all([api("/api/health"), api("/api/languages")]);
    } catch (e) {
      setStatus("Server offline", "warn");
      $("con-offline").hidden = false;
      form.setAttribute("aria-disabled", "true");
      return;
    }
    limits = langs.limits || limits;
    ollama = health.ollama || ollama;
    $("f-lang").innerHTML = langs.languages.map((l) => '<option value="' + esc(l.id) + '">' + esc(l.name) + " (" + l.seeds + " seeds)</option>").join("") +
      '<option value="__custom">Custom language (paste your own)</option>';
    const ol = $("f-ollama");
    if (ollama.available && ollama.models.length) {
      $("ollama-sub").textContent = ollama.models.length + " local model" + (ollama.models.length > 1 ? "s" : "");
      $("f-model").innerHTML = ollama.models.map((m) => '<option value="' + esc(m) + '">' + esc(m) + "</option>").join("");
      setStatus("Server ready, Ollama connected", "ok");
    } else {
      ol.disabled = true;
      $("ollama-sub").textContent = ollama.available ? "no models pulled" : "not running";
      setStatus("Server ready, Ollama not detected", "");
    }
    $("c-grammar").value = LEDGER.grammar;
    $("c-spec").value = LEDGER.spec;
    $("c-seeds").value = LEDGER.seeds;
    syncForm();
  }

  let lastBackend = "mock";
  function backend() { return form.querySelector('input[name="backend"]:checked').value; }
  function syncForm() {
    const b = backend();
    $("model-field").hidden = b !== "ollama";
    $("custom-box").hidden = $("f-lang").value !== "__custom";
    const n = $("f-n");
    n.max = limits[b];
    if (b !== lastBackend) { n.value = b === "ollama" ? 6 : 20; lastBackend = b; }
    if (+n.value > limits[b]) n.value = limits[b];
    $("f-n-help").textContent = b === "ollama"
      ? "Up to " + limits.ollama + ". Every LLM rewrite is verified; on a CPU expect about a minute per few programs."
      : "Up to " + limits.mock + ". Each program becomes 4 to 5 training pairs.";
  }
  form.addEventListener("change", syncForm);

  /* ---------------- run ---------------- */
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    $("form-error").textContent = "";
    const body = { n: +$("f-n").value || 20, backend: backend(), model: $("f-model").value };
    const seed = $("f-seed").value.trim();
    if (seed) body.seed = +seed;
    if ($("f-lang").value === "__custom") {
      body.custom = {
        grammar: $("c-grammar").value, spec: $("c-spec").value,
        seeds: $("c-seeds").value.split(/^\s*---\s*$/m).map((s) => s.trim()).filter(Boolean),
      };
    } else body.dsl = $("f-lang").value;
    $("run-btn").disabled = true;
    try {
      const r = await api("/api/run", { method: "POST", body: JSON.stringify(body) });
      jobId = r.id;
      $("results").hidden = true;
      $("live").hidden = false;
      $("cancel-btn").hidden = false;
      $("run-btn").textContent = "Running";
      renderLive({ status: "running", progress: {}, elapsed: 0, n: r.n, backend: body.backend });
      clearInterval(poll);
      poll = setInterval(tick, 700);
    } catch (err) {
      $("form-error").textContent = err.message;
      $("run-btn").disabled = false;
    }
  });

  $("cancel-btn").addEventListener("click", async () => {
    if (!jobId) return;
    $("cancel-btn").disabled = true;
    try { await api("/api/jobs/" + jobId + "/cancel", { method: "POST" }); } catch (e) { /* ignore */ }
  });

  async function tick() {
    let job;
    try { job = await api("/api/jobs/" + jobId); } catch (e) { setStatus("Lost connection to the server", "warn"); return; }
    renderLive(job);
    if (job.status === "running") return;
    clearInterval(poll);
    $("run-btn").disabled = false;
    $("run-btn").textContent = "Run again";
    $("cancel-btn").hidden = true;
    $("cancel-btn").disabled = false;
    if (job.status === "done") renderResults(job);
    else if (job.status === "cancelled") $("form-error").textContent = "Run cancelled.";
    else $("form-error").textContent = job.error || "The run failed.";
  }

  function renderLive(job) {
    const p = job.progress || {};
    const llm = job.backend === "ollama";
    const stage = job.status === "done" ? "done" : (p.stage || (llm ? "loading model" : "ingest"));
    const shown = llm ? STAGES : STAGES.slice(1);
    const at = shown.indexOf(stage);
    $("stages").style.gridTemplateColumns = "repeat(" + shown.length + ", 1fr)";
    $("stages").innerHTML = shown.map((s, i) => '<li class="' + (i < at ? "done" : i === at ? "now" : "") + '">' + STAGE_LABEL[s] + "</li>").join("");
    const enrich = p.enriched_total ? p.enriched_done + " / " + p.enriched_total : "0";
    const cells = [
      ["Candidates", p.generated || 0], ["Accepted programs", (p.accepted || 0) + " (target " + job.n + ")"],
      ["Rejected", p.rejected || 0], ["Construct coverage", fmt(p.coverage_pct || 0) + "%"],
      [llm ? "LLM rewrites done" : "Candidates checked", enrich], ["Training pairs", p.samples || 0],
    ];
    if (llm) cells.push(["LLM rewrites kept", (p.llm_kept || 0) + " kept, " + (p.llm_fallback || 0) + " fixed"]);
    else cells.push(["Round", p.round || 0]);
    cells.push(["Elapsed", fmt(job.elapsed, 0) + " s"]);
    $("counters").innerHTML = cells.map((c) => "<div><dt>" + c[0] + "</dt><dd>" + esc(c[1]) + "</dd></div>").join("");
    if (job.status === "running") setStatus(stage === "loading model" ? "Loading " + job.model + " into memory" :
      (llm ? "Ollama (" + job.model + ") " : "Offline engine ") + STAGE_LABEL[stage], "ok");
  }

  const FILE_LABEL = {
    "dataset_chat.jsonl": "Chat JSONL (OpenAI)", "dataset_alpaca.jsonl": "Alpaca JSONL", "train.jsonl": "train.jsonl",
    "val.jsonl": "val.jsonl", "report.json": "report.json", "rejected.jsonl": "rejected.jsonl", "DATASET_CARD.md": "Dataset card",
  };

  function renderResults(job) {
    const r = job.result;
    samples = job.samples || [];
    sIdx = 0;
    setStatus("Finished in " + fmt(job.elapsed, 0) + " s", "ok");
    const rej = Object.entries(r.rejections || {}).sort((a, b) => b[1] - a[1]).map(([k, v]) => k.replace(/_/g, " ") + " " + v).join(", ") || "none";
    const tasks = Object.entries(r.tasks || {}).map(([k, v]) => k + " " + v).join(", ");
    let warn = "";
    if (r.seed_failures && r.seed_failures.length) warn += '<p class="warnbox">' + r.seed_failures.length + " seed(s) were skipped because they do not parse or validate: " + esc(r.seed_failures.slice(0, 2).join("; ")) + "</p>";
    if (job.backend === "ollama" && job.progress) warn += '<p class="warnbox">Ollama rewrites: ' + (job.progress.llm_kept || 0) + " passed verification and were kept, " + (job.progress.llm_fallback || 0) + " broke the grammar or spec and were replaced by the verified original" + (job.warmup_secs ? ". Model load took " + fmt(job.warmup_secs) + " s" : "") + ".</p>";
    if (r.eval && job.backend === "ollama") warn += '<p class="warnbox">A/B eval with ' + esc(job.model) + ": plain prompt " + fmt(r.eval.prompt_a_syntax_pct) + "% valid, few-shot from this dataset " + fmt(r.eval.prompt_b_syntax_pct) + "% valid (n=" + r.eval.n_eval + ").</p>";
    $("results").innerHTML =
      '<div class="res-head"><strong>' + r.pairs + " verified pairs from " + r.programs + " programs</strong><span class=\"muted small\">" + esc(r.language || job.dsl) + ", " + (job.backend === "ollama" ? "Ollama " + esc(job.model) : "offline engine") + "</span></div>" +
      '<dl class="res-metrics">' +
      "<div><dt>Construct coverage</dt><dd>" + fmt(r.coverage) + "% of " + r.constructs + "</dd></div>" +
      "<div><dt>Constructs with " + r.min_hits + "+ examples</dt><dd>" + fmt(r.coverage_k) + "%</dd></div>" +
      "<div><dt>Instruction precision</dt><dd>" + fmt(r.precision) + "%</dd></div>" +
      "<div><dt>Generate recall</dt><dd>" + fmt(r.recall) + "%</dd></div>" +
      "<div><dt>Verifier acceptance</dt><dd>" + fmt(r.acceptance) + "%</dd></div>" +
      "<div><dt>Train / val</dt><dd>" + r.train + " / " + r.val + "</dd></div></dl>" +
      '<p class="muted small">Tasks: ' + esc(tasks) + ". Rejected: " + esc(rej) + ".</p>" + warn +
      '<div class="export-box"><strong>Export this dataset</strong>' +
      '<div class="export-row"><a class="btn" href="/api/jobs/' + job.id + '/export.zip" download>Export ZIP</a>' +
      '<span class="muted small">All formats, report, rejected candidates and dataset card.</span></div>' +
      '<div class="export-row">' + r.files.map((f) => '<a class="file-link" href="/api/jobs/' + job.id + "/files/" + f + '" download>' + esc(FILE_LABEL[f] || f) + "</a>").join("") + "</div></div>" +
      '<div class="res-sample" id="res-sample"></div>';
    $("results").hidden = false;
    renderSample();
  }

  function renderSample() {
    const el = $("res-sample");
    if (!el) return;
    if (!samples.length) { el.innerHTML = '<div class="empty">No samples were produced. Try more programs or check the rejection reasons.</div>'; return; }
    sIdx = (sIdx + samples.length) % samples.length;
    const s = samples[sIdx];
    const resp = s.task === "explain" ? '<div class="instr">' + esc(s.response) + "</div>" : '<pre class="code">' + hl(s.response) + "</pre>";
    el.innerHTML = '<div class="pair-cols"><div class="pair-col"><div class="label">Instruction (' + esc(s.task) + " / " + esc(s.style) + ")</div>" + instrHtml(s.instruction) +
      '</div><div class="pair-col"><div class="label">Response</div>' + resp + "</div></div>" +
      '<div class="pair-foot"><div class="foot-checks">' + ["parse", "semantic", "roundtrip", "unique"].filter((k) => (s.checks || {})[k]).map((k) => '<span class="check">' + k + " ok</span>").join("") +
      (s.precision != null ? '<span class="check">entity precision ' + fmt(s.precision * 100, 0) + "%</span>" : "") +
      '</div><div class="pager"><span class="count">' + (sIdx + 1) + " / " + samples.length +
      '</span><button class="icon-btn" type="button" id="r-prev" aria-label="Previous sample">&#8592;</button><button class="icon-btn" type="button" id="r-next" aria-label="Next sample">&#8594;</button></div></div>';
    $("r-prev").onclick = () => { sIdx--; renderSample(); };
    $("r-next").onclick = () => { sIdx++; renderSample(); };
  }

  init();
})();
