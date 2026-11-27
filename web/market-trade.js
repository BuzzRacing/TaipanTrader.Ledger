"use strict";

/* THE TRADE SUMS AND THE TRADE BAR, shared by the Captain's screen (player.js) and the Manual's lessons
   (lesson.js) so a lesson can never show a different price from the game. Moved out of player.js unchanged,
   27 Nov 2026. They read two globals the page owns:
     S.me    {prices: {good: price}, spread, purse: {good: [left, size]}}
     D       {impact, goods: {good: {depth}}, market: {purse_over}} */

function quote(good, qty, side) {
  const mid = S.me.prices[good], k = D.impact * qty / D.goods[good].depth;
  if (side === "buy") return Math.ceil(qty * (mid + mid * (1 + k)) / 2 * (1 + S.me.spread));
  return purseCut(good, Math.floor(qty * (mid + mid / (1 + k)) / 2 * (1 - S.me.spread)));
}

/* THE DEALERS' PURSE (Game 3 review, 19 Nov 2026). Each port's dealers have only so much silver a month
   for each cargo (me.purse[good] = [left, size]); silver a sale asks past what is left is paid at
   D.market.purse_over. The same rule as engine.Game._purse_pay. */
function purseLeft(good) {
  const row = S.me && S.me.purse && S.me.purse[good];
  return row && D.market && D.market.purse_over != null ? row[0] : null;
}

function purseCut(good, total) {
  const left = purseLeft(good);
  if (left == null || total <= left) return total;
  return Math.floor(left + (total - left) * D.market.purse_over);
}

/* THE PURSE CONFIRM (Game 5 review, Phase 2, 21 Nov 2026). A sale that would run past the dealers' purse (the
   red warning, fullSale > purseLeft) waits for "Sell anyway" or "Keep it" before it is made. It covers the
   Sell button, Trade all and Trade all cargo, and can be switched off in Admin (rules.market.purse_confirm).
   The server still takes any sale: this is only the player's second look. */
function pursePast(good, qty) {
  const left = purseLeft(good);
  return left != null && fullSale(good, qty) > left;
}

function fullSale(good, qty) {
  const mid = S.me.prices[good], k = D.impact * qty / D.goods[good].depth;
  return Math.floor(qty * (mid + mid / (1 + k)) / 2 * (1 - S.me.spread));
}

function barStyle(tr) {
  // Positions follow the thumb's centre, which travels from half a thumb in to half a thumb short.
  const at = v => `calc(var(--tw) / 2 + (100% - var(--tw)) * ${tr.max ? (v / tr.max).toFixed(4) : 0})`;
  const h = at(tr.have), lo = at(Math.min(tr.have, tr.at)), hi = at(Math.max(tr.have, tr.at));
  const tick = `linear-gradient(90deg,transparent calc(${h} - 2px),var(--bar-tick) calc(${h} - 2px) calc(${h} + 2px),transparent calc(${h} + 2px))`;
  // The sealed-in-bond share is hatched: it is aboard but cannot be sold in this port.
  const sl = tr.sealed ? at(tr.sealed) : null;
  const seal = sl ? `repeating-linear-gradient(135deg,rgba(0,0,0,.45) 0 4px,transparent 4px 8px) 0 0/${sl} 100% no-repeat,` : "";
  const fill = tr.side === "buy"
    ? `linear-gradient(90deg,var(--bar-held) 0 ${lo},var(--bar-buy) ${lo} ${hi},var(--bar-empty) ${hi} 100%)`
    : tr.side === "sell"
      ? `linear-gradient(90deg,var(--bar-held) 0 ${lo},var(--bar-sell) ${lo} ${hi},var(--bar-empty) ${hi} 100%)`
      : `linear-gradient(90deg,var(--bar-held) 0 ${h},var(--bar-empty) ${h} 100%)`;
  return `background:${seal}${tick},${fill}`;
}

/* WHAT A BIG TRADE REALLY COSTS (19 Nov 2026). A big trade moves the price as it goes, so the average
   paid (or got) per unit drifts from the posted price. The bar shows that average and how many times the
   posted price it is: amber past rules.market.avg_amber, red past avg_red (sales: the same line upside down). */
function avgOf(g, qty, side) {
  const mid = S.me.prices[g], total = quote(g, qty, side), avg = qty > 0 ? total / qty : 0;
  return { avg, x: mid > 0 ? avg / mid : 1 };
}
