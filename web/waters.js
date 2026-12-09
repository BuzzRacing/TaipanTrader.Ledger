/* The difficulty level's mark (9 Dec 2026): one sign and colour per level, used on every screen that shows it.
   Calm waters = swells, Trade winds = a sail, Typhoon season = the eye of a storm. Styles in waters.css. */
const Waters = (() => {
  const KEYS = Object.freeze(["easy", "normal", "hard"]);
  const PATHS = {
    easy: '<path d="M3 10c2.5-1.6 4.5-1.6 7 0s4.5 1.6 7 0 3-1 4-1"/><path d="M3 15c2.5-1.6 4.5-1.6 7 0s4.5 1.6 7 0 3-1 4-1"/>',
    normal: '<path d="M11 3v15"/><path d="M11 4c4 2 7 6 7 11h-7"/><path d="M11 7c-2.5 2-4 4.5-4 8h4"/>' +
            '<path d="M4 20c2.5 1.2 5 1.2 8 0s5.5-1.2 8 0"/>',
    hard: '<circle cx="12" cy="12" r="2.2"/><path d="M14 4.5c-6.5-1-10 3-9.5 7.5"/><path d="M10 19.5c6.5 1 10-3 9.5-7.5"/>' +
          '<path d="M5 12c.3 3 2.4 5 5 5.4"/><path d="M19 12c-.3-3-2.4-5-5-5.4"/>',
  };
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const key = k => (KEYS.includes(k) ? k : "normal");

  function icon(k) {
    return '<svg class="waters-icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" ' +
      'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' + PATHS[key(k)] + "</svg>";
  }
  const mark = (k, name) => `<span class="waters-mark waters-${key(k)}">${icon(k)}<span>${esc(name)}</span></span>`;
  const chip = (k, short) => `<span class="waters-chip waters-${key(k)}">${icon(k)}<span>${esc(short)}</span></span>`;

  return { KEYS, icon, mark, chip };
})();
