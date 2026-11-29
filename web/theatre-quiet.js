"use strict";

/* Scene Theatre stage, loaded first: the stage borrows the real story screens, so it must keep their traffic and
   memory to itself. */
(() => {
  // A story already told in this tab would jump to its last screen: every scene starts from the top.
  try {
    sessionStorage.removeItem("seatrader_jail_told");
    sessionStorage.removeItem("seatrader_legend_told");
    sessionStorage.removeItem("seatrader_promo_told");
    // the Standing Story keeps what it has told for each game: the throwaway games' notes are swept out
    Object.keys(localStorage).filter(k => k.startsWith("ct.bands.theatre-")).forEach(k => localStorage.removeItem(k));
  } catch (e) { /* private mode: nothing was remembered */ }

  // The stage never takes the speaking turn from a real screen, and its plays are not counted as heard.
  const real = window.fetch.bind(window);
  window.fetch = (url, opts) => {
    const path = String((url && url.url) || url);
    if (path === "/api/voice/floor" || path === "/api/voice/heard") {
      return Promise.resolve(new Response('{"ok":true,"granted":true}', { headers: { "Content-Type": "application/json" } }));
    }
    // The finale asks for the live game's book: it gets the book of the game on the stage (theatre-stage.js).
    if (path === "/api/finale") {
      return Promise.resolve(new Response(JSON.stringify(window.theatreBook || { ok: false }), { headers: { "Content-Type": "application/json" } }));
    }
    return real(url, opts);
  };
  navigator.sendBeacon = () => true;
})();
