/* MONEY IN MOTION (7 Dec 2026). A figure drawn as <… data-mm="key" data-v="n" data-f="short|full"> that
   changed since the last redraw counts from its old value to the new one instead of jumping, tinted jade
   going up and oxblood going down. A market price (key "px-<port>-<good>") also gets a pill with the change
   under the cargo name that fades after a few seconds. Keys carry the port, so sailing somewhere new never animates.
   render() redraws whole regions from strings, so a count in progress looks its element up again every
   frame and live pills are put back after each redraw.
   Behaviour ported from the 21st.dev references in design/21st-refs/. */
const MoneyMotion = (() => {
  const COUNT_MS = { short: 1100, full: 750 }, PILL_MS = 5000, FADE_MS = 600;
  const seen = new Map(), counts = new Map(), pills = new Map();
  let root = null;
  const still = () => window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  const ease = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  const fmt = (f, n) => f === "short" ? moneyShort(n) : money(n);
  const find = key => root && root.querySelector('[data-mm="' + key + '"]');
  const ARROW = `<svg viewBox="0 0 12 12" aria-hidden="true" focusable="false"><path fill="currentColor" d="M6 1.5 10.5 7H7.4v3.5H4.6V7H1.5z"/></svg>`;

  function count(key, from, to, f) {
    const t0 = performance.now(), ms = COUNT_MS[f] || COUNT_MS.full, dir = to > from ? "mm-up" : "mm-dn";
    counts.set(key, t0);
    const step = now => {
      if (counts.get(key) !== t0) return;
      const p = Math.min(1, (now - t0) / ms), el = find(key);
      if (el) {
        el.textContent = fmt(f, p < 1 ? from + (to - from) * ease(p) : to);
        el.classList.toggle(dir, p < 1);
      }
      if (p < 1) requestAnimationFrame(step); else counts.delete(key);
    };
    requestAnimationFrame(step);
  }

  function pillHtml(pl) {
    const pct = Math.abs(pl.pct * 100), txt = (pct >= 10 ? pct.toFixed(0) : pct.toFixed(1)) + "%";
    return `<span class="mm-pill ${pl.up ? "up" : "dn"}" data-mm-pill="${pl.key}">${ARROW}${txt}</span>`;
  }

  function showPills() {
    const now = performance.now();
    pills.forEach((pl, key) => {
      if (now >= pl.until) { pills.delete(key); return; }
      const el = find(key), row = el && el.closest("tr"), home = row && row.querySelector(".mk-name");
      if (!home || home.querySelector('[data-mm-pill="' + key + '"]')) return;
      home.insertAdjacentHTML("beforeend", pillHtml(pl));
      if (pl.until - now < FADE_MS) home.lastElementChild.classList.add("out");
    });
  }

  function fadePill(key) {
    const pl = pills.get(key);
    setTimeout(() => {
      if (pills.get(key) !== pl) return;
      const el = root && root.querySelector('[data-mm-pill="' + key + '"]');
      if (el) el.classList.add("out");
    }, PILL_MS - FADE_MS);
    setTimeout(() => {
      if (pills.get(key) !== pl) return;
      pills.delete(key);
      const el = root && root.querySelector('[data-mm-pill="' + key + '"]');
      if (el) el.remove();
    }, PILL_MS);
  }

  /* After each redraw (player.js render). */
  function sync(app) {
    root = app;
    const calm = still();
    app.querySelectorAll("[data-mm]").forEach(el => {
      const key = el.dataset.mm, to = Number(el.dataset.v), f = el.dataset.f || "full";
      if (!Number.isFinite(to)) return;
      const last = seen.get(key);
      seen.set(key, to);
      if (last === undefined || last === to) return;
      if (!calm) { el.textContent = fmt(f, last); count(key, last, to, f); }
      if (key.startsWith("px-") && last > 0) {
        pills.set(key, { key, up: to > last, pct: to / last - 1, until: performance.now() + PILL_MS });
        fadePill(key);
      }
    });
    showPills();
  }

  return { sync };
})();
