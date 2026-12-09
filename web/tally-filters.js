/* The Tally Book's career filters (9 Dec 2026): game length and waters, so a 10-year Typhoon campaign is only
   compared with other 10-year Typhoon campaigns. The server does the filtering (/api/stats years= level=);
   this builds the bar, with each choice's count taken from every game, and keeps the choice for the session. */
const TallyFilters = (() => {
  const KEY = "seatrader_tally_filters";
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function save(f) {
    try { sessionStorage.setItem(KEY, JSON.stringify({ years: f.years, level: f.level })); } catch (e) { /* private browsing */ }
  }

  function set(f, which, value) {
    if (which === "years") f.years = /^\d+$/.test(String(value)) ? Number(value) : null;
    if (which === "level") f.level = Waters.KEYS.includes(value) ? value : null;
    save(f);
    return f;
  }

  function load() {
    const f = { years: null, level: null };
    try {
      const s = JSON.parse(sessionStorage.getItem(KEY) || "{}");
      if (s.years != null) set(f, "years", s.years);
      if (s.level != null) set(f, "level", s.level);
    } catch (e) { /* a bad saved value just means no filter */ }
    return f;
  }

  function params(f) {
    const p = {};
    if (f.years != null) p.years = f.years;
    if (f.level != null) p.level = f.level;
    return p;
  }

  const active = f => f.years != null || f.level != null;

  function choice(act, value, on, label, n) {
    return `<button type="button" data-act="${act}" data-v="${esc(value)}" aria-pressed="${on}" class="tf-pick${on ? " on" : ""}">${label}${
      n == null ? "" : `<small>${n}</small>`}</button>`;
  }

  /* lengths: the lobby's game lengths; all: [{years, difficulty}] for every game; t: the page's text lookup. */
  function bar({ lengths, all, f, t }) {
    const count = (k, v) => (all || []).filter(g => g[k] === v).length;
    const years = [...new Set([...(lengths || []), ...(all || []).map(g => g.years)])].filter(y => y != null).sort((a, b) => a - b);
    const len = choice("f_years", "", f.years == null, esc(t("st.f.all"))) +
      years.map(y => choice("f_years", y, f.years === y, esc(t("st.f.years", { n: y })), count("years", y))).join("");
    const lvl = choice("f_level", "", f.level == null, esc(t("st.f.all"))) +
      Waters.KEYS.map(k => choice("f_level", k, f.level === k, Waters.chip(k, t("waters.short." + k)), count("difficulty", k))).join("");
    return `<div class="tf-bar"><div class="tf-row"><span class="tf-label">${esc(t("st.f.length"))}</span><div class="tf-picks">${len}</div></div>
      <div class="tf-row"><span class="tf-label">${esc(t("st.f.waters"))}</span><div class="tf-picks">${lvl}</div></div></div>`;
  }

  const summary = (n, t) => n === 1 ? t("st.f.in_view_one") : t("st.f.in_view", { n });
  const empty = t => `<p class="tf-none">${esc(t("st.f.none"))}</p>`;

  return { load, set, params, active, bar, summary, empty };
})();
