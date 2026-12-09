/* The Web Admin's difficulty levels (9 Dec 2026): a card per level instead of one wide table, each with its own
   restore, a mark on every dial that differs from the shipped number, and the running game's level with the
   numbers it started with. admin.js hands over its own control() so the fields save like every other. */
const AdminLevels = (() => {
  const GROUPS = [["At sea", ["pirates", "storms", "seizure", "jail", "customs_view", "battle_view"]],
                  ["Money & markets", ["start_cash", "start_debt", "interest", "spread", "purse", "swings", "shocks"]]];
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const same = (a, b) => (typeof a === "number" || typeof b === "number") ? Number(a) === Number(b) : a === b;

  function groups(columns) {
    const by = Object.fromEntries(columns.map(c => [c.key, c]));
    const used = new Set(["name"]);
    const out = GROUPS.map(([title, keys]) => [title, keys.filter(k => by[k]).map(k => (used.add(k), by[k]))]);
    const rest = columns.filter(c => !used.has(c.key));
    if (rest.length) out[out.length - 1][1].push(...rest);       // a dial added later still shows
    return out;
  }

  function card(tb, key, row, shipped, control) {
    const attrs = c => `data-t="${tb.path}" data-r="${esc(key)}" data-c="${c.key}"`;
    const nameCol = tb.columns.find(c => c.key === "name");
    const differ = [];
    const body = groups(tb.columns).map(([title, cols]) => `<h3>${esc(title)}</h3>` + cols.map(c => {
      const changed = shipped && !same(row[c.key], shipped[c.key]);
      if (changed) differ.push(`${c.label} (shipped ${shipped[c.key]})`);
      return `<label class="lv-dial${changed ? " changed" : ""}" title="${esc(c.help || "")}"><span>${esc(c.label)}</span>${control(c, row[c.key], attrs(c))}</label>`;
    }).join("")).join("");
    const foot = differ.length ? `${differ.length} ${differ.length === 1 ? "dial differs" : "dials differ"} from shipped: ${esc(differ.join(", "))}.`
      : "All at shipped defaults.";
    return `<div class="lv-card waters-${key}"><header>${Waters.mark(key, row.name || key)}
        <button type="button" class="link" data-reset="${tb.path}.${esc(key)}">restore ${esc(row.name || key)}</button></header>
      ${nameCol ? `<label class="lv-dial lv-name"><span>${esc(nameCol.label)}</span>${control(nameCol, row.name, attrs(nameCol))}</label>` : ""}
      ${body}<footer>${foot}</footer></div>`;
  }

  function locked(tb, game) {
    if (!game || !game.key) return "";
    const labels = Object.fromEntries(tb.columns.map(c => [c.key, c.label]));
    const nums = game.dials ? `<details class="lv-frozen"><summary>Numbers as started</summary><dl>${
      Object.keys(game.dials).filter(k => k !== "name" && labels[k]).map(k => `<dt>${esc(labels[k])}</dt><dd>${esc(game.dials[k])}</dd>`).join("")}</dl></details>` : "";
    return `<div class="lv-game"><div><b>This game</b><small>${game.dials ? "Set when the first month began. It can't change while the game runs; edits here apply to the next game."
        : "Still in the lobby: the host can change it until the first month begins."}</small></div>
      <div class="lv-locked">${Waters.mark(game.key, game.name)}${game.dials ? '<span class="lv-lock" aria-label="Locked">&#128274;</span>' : ""}</div>${nums}</div>`;
  }

  /* opts: tb (the presets table spec), rows (its value), defaults (shipped rows), control(spec, value, attrs), game. */
  function html({ tb, rows, defaults, control, game }) {
    const keys = (tb.fixed_keys || Object.keys(rows)).filter(k => rows[k]);
    return `<section class="card lv-levels"><div class="head"><h2>${esc(tb.title)}</h2></div>
      ${tb.help ? `<p class="help">${esc(tb.help)}</p>` : ""}${locked(tb, game)}
      <div class="lv-cards">${keys.map(k => card(tb, k, rows[k], (defaults || {})[k], control)).join("")}</div></section>`;
  }

  return { html };
})();
