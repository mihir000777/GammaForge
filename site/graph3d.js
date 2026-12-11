/* GrammaForge: dependency-free 3D renderer for a grammar's rule graph (Canvas 2D + perspective).
 * Nodes = grammar rules (layered by distance from `start`), edges = rule references,
 * node glow = accepted examples covering that rule, particles = tokens flowing through the grammar. */
(function () {
  "use strict";
  const TAU = Math.PI * 2;

  function css(name, fallback) {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  }
  function hexToRgb(h) {
    const m = /^#?([\da-f]{2})([\da-f]{2})([\da-f]{2})$/i.exec(h);
    return m ? [parseInt(m[1], 16), parseInt(m[2], 16), parseInt(m[3], 16)] : [229, 72, 77];
  }
  const ease = (t) => 1 - Math.pow(1 - t, 3);

  class Graph3D {
    constructor(canvas, opts) {
      this.c = canvas;
      this.ctx = canvas.getContext("2d");
      this.reduce = !!(opts && opts.reduce);
      this.centerX = (opts && opts.centerX) || 0.5;
      this.onHover = (opts && opts.onHover) || null;
      this.rotY = 0.7; this.rotX = -0.32; this.spin = this.reduce ? 0 : 0.0022;
      this.vel = 0; this.drag = null; this.hover = -1;
      this.nodes = []; this.edges = []; this.parts = [];
      this.visible = true; this.morph = 1; this.morphStart = 0;
      this.accent = hexToRgb(css("--accent", "#e5484d"));
      this.text = css("--text", "#f1f1f3");
      this._bind();
      this._resize();
      this._loop = this._loop.bind(this);
      requestAnimationFrame(this._loop);
    }

    _bind() {
      new ResizeObserver(() => this._resize()).observe(this.c);
      new IntersectionObserver((e) => { this.visible = e[0].isIntersecting; }, { threshold: 0 }).observe(this.c);
      const c = this.c;
      c.addEventListener("pointerdown", (e) => {
        this.drag = { x: e.clientX, y: e.clientY, lx: e.clientX };
        c.setPointerCapture(e.pointerId); c.classList.add("grabbing");
      });
      c.addEventListener("pointermove", (e) => {
        const r = c.getBoundingClientRect();
        this.mx = e.clientX - r.left; this.my = e.clientY - r.top;
        if (!this.drag) return;
        const dx = e.clientX - this.drag.x, dy = e.clientY - this.drag.y;
        this.rotY += dx * 0.006;
        this.rotX = Math.max(-1.2, Math.min(1.2, this.rotX + dy * 0.004));
        this.vel = (e.clientX - this.drag.lx) * 0.0009;
        this.drag.x = e.clientX; this.drag.y = e.clientY; this.drag.lx = e.clientX;
        if (this.reduce) this._draw();
      });
      const up = () => { this.drag = null; c.classList.remove("grabbing"); };
      c.addEventListener("pointerup", up);
      c.addEventListener("pointercancel", up);
      c.addEventListener("pointerleave", () => { this.mx = this.my = -1; if (this.reduce) this._draw(); });
    }

    _resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const r = this.c.getBoundingClientRect();
      this.w = r.width; this.h = r.height;
      this.c.width = Math.max(1, Math.round(r.width * dpr));
      this.c.height = Math.max(1, Math.round(r.height * dpr));
      this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      if (this.reduce) this._draw();
    }

    setGraph(g) {
      const maxD = Math.max(1, ...g.nodes.map((n) => n.depth));
      const byD = {};
      g.nodes.forEach((n, i) => { (byD[n.depth] = byD[n.depth] || []).push(i); });
      const pos = g.nodes.map(() => [0, 0, 0]);
      // layered Fibonacci shells: depth -> radius
      Object.keys(byD).forEach((d) => {
        const ids = byD[d], k = ids.length, rad = d == 0 ? 0 : 0.35 + 0.75 * (d / maxD);
        ids.forEach((id, j) => {
          if (rad === 0) { pos[id] = [0, 0, 0]; return; }
          const y = k === 1 ? 0 : 1 - (2 * (j + 0.5)) / k;
          const rr = Math.sqrt(1 - y * y), th = j * 2.399963 + d * 1.3;
          pos[id] = [Math.cos(th) * rr * rad, y * rad * 0.8, Math.sin(th) * rr * rad];
        });
      });
      // brief spring relaxation so connected rules sit closer together
      for (let it = 0; it < 80; it++) {
        g.edges.forEach(([a, b]) => {
          const pa = pos[a], pb = pos[b];
          const dx = pb[0] - pa[0], dy = pb[1] - pa[1], dz = pb[2] - pa[2];
          const dist = Math.hypot(dx, dy, dz) || 1e-3, f = (dist - 0.42) * 0.02;
          if (a !== 0) { pa[0] += dx / dist * f; pa[1] += dy / dist * f; pa[2] += dz / dist * f; }
          if (b !== 0) { pb[0] -= dx / dist * f; pb[1] -= dy / dist * f; pb[2] -= dz / dist * f; }
        });
        for (let i = 1; i < pos.length; i++) for (let j = i + 1; j < pos.length; j++) {
          const pa = pos[i], pb = pos[j];
          const dx = pb[0] - pa[0], dy = pb[1] - pa[1], dz = pb[2] - pa[2];
          const d2 = dx * dx + dy * dy + dz * dz + 1e-4;
          if (d2 > 0.25) continue;
          const f = 0.0035 / d2;
          pa[0] -= dx * f; pa[1] -= dy * f; pa[2] -= dz * f; pb[0] += dx * f; pb[1] += dy * f; pb[2] += dz * f;
        }
      }
      const prev = this.nodes;
      const maxHits = Math.max(1, ...g.nodes.map((n) => n.hits));
      this.nodes = g.nodes.map((n, i) => ({
        id: n.id, hits: n.hits, alts: n.alts, depth: n.depth,
        to: pos[i], from: prev.length ? prev[i % prev.length].p || [0, 0, 0] : [0, 0, 0], p: [0, 0, 0],
        heat: Math.log2(1 + n.hits) / Math.log2(1 + maxHits),
      }));
      this.edges = g.edges;
      this.parts = this.reduce ? [] : g.edges.flatMap((e, i) => [0, 1].map((k) => ({ e: i, t: Math.random(), s: 0.0025 + Math.random() * 0.004, k })));
      this.morph = 0; this.morphStart = performance.now();
      if (this.reduce) { this.morph = 1; this.nodes.forEach((n) => { n.p = n.to; }); this._draw(); }
    }

    _project(p) {
      const cy = Math.cos(this.rotY), sy = Math.sin(this.rotY), cx = Math.cos(this.rotX), sx = Math.sin(this.rotX);
      let x = p[0] * cy - p[2] * sy, z = p[0] * sy + p[2] * cy;
      let y = p[1] * cx - z * sx; z = p[1] * sx + z * cx;
      const D = 3.0, S = Math.min(this.w * 0.62, this.h) * 1.15;
      const k = S / (z + D);
      return { x: this.w * this.centerX + x * k, y: this.h * 0.5 + y * k, z, k };
    }

    _loop(ts) {
      requestAnimationFrame(this._loop);
      if (!this.visible || this.reduce || !this.nodes.length) return;
      if (!this.drag) {
        this.vel *= 0.95;
        this.rotY += this.spin + this.vel;
      }
      if (this.morph < 1) this.morph = Math.min(1, (ts - this.morphStart) / 1100);
      this.parts.forEach((pt) => { pt.t += pt.s; if (pt.t > 1) pt.t -= 1; });
      this._draw();
    }

    _draw() {
      const ctx = this.ctx, A = this.accent;
      ctx.clearRect(0, 0, this.w, this.h);
      if (!this.nodes.length) return;
      const m = ease(this.morph);
      this.nodes.forEach((n) => {
        n.p = [0, 1, 2].map((i) => n.from[i] + (n.to[i] - n.from[i]) * m);
        n.s = this._project(n.p);
      });
      // edges
      ctx.lineWidth = 1;
      this.edges.forEach(([a, b]) => {
        const pa = this.nodes[a].s, pb = this.nodes[b].s;
        const depth = Math.max(0.08, Math.min(1, 1.05 - (pa.z + pb.z) * 0.35));
        const hi = this.hover === a || this.hover === b;
        ctx.strokeStyle = hi ? `rgba(${A},0.9)` : `rgba(255,255,255,${0.10 * depth})`;
        ctx.beginPath(); ctx.moveTo(pa.x, pa.y); ctx.lineTo(pb.x, pb.y); ctx.stroke();
      });
      // token particles
      this.parts.forEach((pt) => {
        const [a, b] = this.edges[pt.e];
        const pa = this.nodes[a].p, pb = this.nodes[b].p;
        const t = pt.k ? 1 - pt.t : pt.t;
        const s = this._project([pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t, pa[2] + (pb[2] - pa[2]) * t]);
        const r = Math.max(0.8, s.k * 0.006);
        ctx.fillStyle = `rgba(${A},${0.35 + 0.5 * (1 - Math.min(1, Math.max(0, s.z + 0.6)))})`;
        ctx.beginPath(); ctx.arc(s.x, s.y, r, 0, TAU); ctx.fill();
      });
      // hover pick
      let best = -1, bd = 1e9;
      if (this.mx >= 0 && !this.drag) {
        this.nodes.forEach((n, i) => {
          const d = Math.hypot(n.s.x - this.mx, n.s.y - this.my);
          if (d < Math.max(14, n.r || 0) + 4 && d < bd) { bd = d; best = i; }
        });
      }
      if (best !== this.hover) { this.hover = best; this.c.style.cursor = best >= 0 ? "pointer" : ""; if (this.onHover) this.onHover(best >= 0 ? this.nodes[best] : null); }
      // nodes back to front
      const order = this.nodes.map((n, i) => i).sort((i, j) => this.nodes[j].s.z - this.nodes[i].s.z);
      order.forEach((i) => {
        const n = this.nodes[i], s = n.s;
        const r = (n.depth === 0 ? 9 : 4 + 9 * n.heat) * s.k / 260;
        n.r = r;
        const fog = Math.max(0.25, Math.min(1, 1.1 - s.z * 0.45));
        if (n.hits === 0) {
          ctx.strokeStyle = `rgba(255,255,255,${0.6 * fog})`; ctx.setLineDash([2, 3]);
          ctx.beginPath(); ctx.arc(s.x, s.y, r, 0, TAU); ctx.stroke(); ctx.setLineDash([]);
          return;
        }
        const g = ctx.createRadialGradient(s.x, s.y, 0, s.x, s.y, r * 3.2);
        g.addColorStop(0, `rgba(${A},${0.55 * fog * (0.4 + n.heat)})`);
        g.addColorStop(1, `rgba(${A},0)`);
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(s.x, s.y, r * 3.2, 0, TAU); ctx.fill();
        ctx.fillStyle = `rgba(${Math.round(A[0] + (255 - A[0]) * n.heat * 0.6)},${Math.round(A[1] + (255 - A[1]) * n.heat * 0.6)},${Math.round(A[2] + (255 - A[2]) * n.heat * 0.6)},${fog})`;
        ctx.beginPath(); ctx.arc(s.x, s.y, r, 0, TAU); ctx.fill();
        if (i === this.hover) {
          ctx.strokeStyle = this.text; ctx.lineWidth = 1.5;
          ctx.beginPath(); ctx.arc(s.x, s.y, r + 4, 0, TAU); ctx.stroke(); ctx.lineWidth = 1;
        }
      });
      // labels: root, hovered, and the hottest near-side rules
      const label = (n, strong) => {
        const s = n.s, txt = strong ? `${n.id}  ${n.hits} hits, ${n.alts} alt${n.alts === 1 ? "" : "s"}` : n.id;
        ctx.font = (strong ? "600 12px " : "11px ") + "ui-monospace, Cascadia Code, Consolas, monospace";
        const w = ctx.measureText(txt).width + 14, x = Math.min(this.w - w - 6, s.x + (n.r || 4) + 8), y = s.y - 11;
        ctx.fillStyle = strong ? "rgba(241,241,243,0.95)" : "rgba(17,17,20,0.72)";
        ctx.beginPath(); ctx.roundRect ? ctx.roundRect(x, y, w, 22, 11) : ctx.rect(x, y, w, 22); ctx.fill();
        ctx.fillStyle = strong ? "#111114" : "rgba(241,241,243,0.86)";
        ctx.fillText(txt, x + 7, y + 15);
      };
      const near = this.w < 700 ? [] : order.slice(-5).filter((i) => this.nodes[i].heat > 0.55 && i !== this.hover);
      near.forEach((i) => label(this.nodes[i], false));
      if (this.hover >= 0) label(this.nodes[this.hover], true);
    }
  }
  window.Graph3D = Graph3D;
})();
