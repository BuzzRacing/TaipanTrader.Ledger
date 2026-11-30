"use strict";

/* THE TRADE SUMS AND THE TRADE BAR, shared by the Captain's screen (player.js) and the Manual's lessons
   (lesson.js) so a lesson can never show a different price from the game. Moved out of player.js unchanged,
   27 Nov 2026. They read two globals the page owns:
     S.me    {prices: {good: price}, spread, gouge, purse: {good: [left, size]}}
     D       {impact, goods: {good: {depth}},
              market: {purse_over, avg_amber, avg_red, sellback_depths, buy_confirm, buy_confirm_share}} */

function quote(good, qty, side) {
  const mid = S.me.prices[good], k = D.impact * qty / D.goods[good].depth;
  if (side === "buy") return Math.ceil(Math.ceil(qty * (mid + mid * (1 + k)) / 2 * (1 + S.me.spread)) * (S.me.gouge || 1));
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

/* THE ROT PREVIEW (28 Nov 2026). rotForecast is rot.py forecast, the same sum: have units of an average age
   plus buy fresh ones, sold at rate units a month from the next landing, an even share of the lot rotting
   each month past the grace period. */
function rotForecast(have, age, buy, rate, grace, share, limit = 120) {
  let left = have + buy, lost = 0;
  const sold = [];
  if (left <= 0 || rate <= 0) return { lost: 0, sold };
  age = age * have / left;
  while (left > .5 && sold.length < limit) {
    age += 1;                                    // the month-end comes before the landing
    if (age > grace) { const gone = left * share; left -= gone; lost += gone; }
    const cut = Math.min(rate, left);
    left -= cut;
    sold.push(cut);
  }
  return { lost, sold };
}
/* What selling u units in one month fetches at net a unit (the price pushed down as the lot sells), and the
   units a month a purse of that much silver takes. */
function rotSale(u, net, depth, impact) { return u * net * (1 + 1 / (1 + impact * u / depth)) / 2; }
function rotRate(silver, net, depth, impact) {
  let u = silver / net;
  for (let i = 0; i < 8; i++) u = silver / (net * (1 + 1 / (1 + impact * u / depth)) / 2);
  return Math.max(1, Math.floor(u));
}
/* 0 nothing rots, 1 some, 2 orange, 3 red (a large share, or a loss once some of it rots). */
function rotLevel(share, net, warn, hot) {
  if (share < .01) return 0;
  return share >= hot || (net !== null && net <= 0) ? 3 : share >= warn ? 2 : 1;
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
  if (tr.side === "buy" && tr.rot > 0) {
    // The share likely to rot: mould at the far end of the lined-up buy, its stripes creeping (.mk-range.rotting).
    const mid = at(tr.at - (tr.at - tr.have) * Math.min(1, tr.rot));
    const cover = `linear-gradient(90deg,var(--bar-held) 0 ${lo},var(--bar-buy) ${lo} ${mid},transparent ${mid} ${hi},var(--bar-empty) ${hi} 100%)`;
    const stripes = "linear-gradient(135deg,#4c4712 25%,transparent 25% 50%,#4c4712 50% 75%,transparent 75%) 0 0/14px 14px";
    return `background:${tick},${cover},${stripes},#9a8f2c`;
  }
  return `background:${seal}${tick},${fill}`;
}

/* WHAT A BIG TRADE REALLY COSTS (19 Nov 2026). A big trade moves the price as it goes, so the average
   paid (or got) per unit drifts from the posted price. The bar shows that average and how many times the
   posted price it is: amber past rules.market.avg_amber, red past avg_red (sales: the same line upside down). */
function avgOf(g, qty, side) {
  const mid = S.me.prices[g], total = quote(g, qty, side), avg = qty > 0 ? total / qty : 0;
  return { avg, x: mid > 0 ? avg / mid : 1 };
}

/* SELL-BACK PRICE (Game 5 review, Phase 2, 21 Nov 2026). What a buy would fetch if it were sold straight
   back here. The buy lifts the price from mid to mid * (1 + k); selling the same units brings it back
   down, so the dealers pay the average of the two less their margin, and the purse cuts it like any other
   sale (a buy never uses the purse up). It is quote(buy) then quote(sell) of engine.Game, run on the
   state before the buy. A buy of rules.market.sellback_depths x the cargo's depth or more is "big". */
function fullSellBack(good, qty) {
  const mid = S.me.prices[good], k = D.impact * qty / D.goods[good].depth;
  return Math.floor(qty * (mid * (1 + k) + mid) / 2 * (1 - S.me.spread));
}
function sellBackOf(good, qty) { return purseCut(good, fullSellBack(good, qty)); }
function bigBuy(good, qty) {
  const depths = D.market && D.market.sellback_depths;
  return qty > 0 && depths != null && qty >= depths * D.goods[good].depth;
}
/* "ok", "amber" or "red": how little of the cost comes back, on the same lines as the trade bar's average
   (rules.market.avg_amber and avg_red, upside down). */
function backHeat(cost, back) {
  const mk = D.market || {}, share = cost > 0 ? back / cost : 1;
  return share <= 1 / (mk.avg_red || 2.5) ? "red" : share <= 1 / (mk.avg_amber || 1.5) ? "amber" : "ok";
}
/* THE BIG-BUY CONFIRM (Game 6 review, 22 Nov 2026). A big buy (bigBuy) that would sell straight back for
   rules.market.buy_confirm_share of its cost or less waits for "Buy anyway" or "Keep it" too, on the same
   modal. Switched off by rules.market.buy_confirm. The server still takes any buy. */
function buyPast(good, qty) {
  const mk = D.market || {};
  if (mk.buy_confirm === false || !S.me || !S.me.prices || !bigBuy(good, qty)) return false;
  const cost = quote(good, qty, "buy");
  return cost > 0 && sellBackOf(good, qty) / cost <= (mk.buy_confirm_share != null ? mk.buy_confirm_share : 0.67);
}

/* THE BANK AND LOAN TRANSFER BAR (player.js serviceSlider): one bar, two directions, nothing-moved in the middle
   when both are open. The bar's value is a position, SVC_STEPS a side. */
const SVC_STEPS = 1000;

/* Where a transfer of delta (- left, + right) sits, with have to move left and room to move right. */
function serviceBar(have, room, delta) {
  const side = delta < 0 ? "sell" : delta > 0 ? "buy" : "";
  // Where things sit along the bar, 0..1: nothing-moved in the middle when both directions are open.
  const zero = have && room ? .5 : have ? 1 : 0;
  const frac = delta < 0 ? zero * (1 + delta / have) : delta > 0 ? zero + (1 - zero) * delta / room : zero;
  const pos = delta < 0 ? -Math.max(1, Math.round(-delta / have * SVC_STEPS))
    : delta > 0 ? Math.max(1, Math.round(delta / room * SVC_STEPS)) : 0;
  return { pos, side, bar: { max: 1, have: zero, at: frac, side } };
}

/* A bar position back to the amount it stands for (- left, + right); both ends are exact. */
function serviceAmount(range) {
  const p = +range.value || 0, have = +range.dataset.have || 0, room = +range.dataset.room || 0;
  return p < 0 ? -Math.round(-p / SVC_STEPS * have) : Math.round(p / SVC_STEPS * room);
}

/* The Set sail card's line icons (player.js chartTab; the Manual's Storms lesson). */
function sailIcon(kind) {
  const paths = {
    calm: '<path d="M3 13c2-2 4-2 6 0s4 2 6 0 4-2 6 0M5 17c2-1.7 4-1.7 6 0s4 1.7 6 0"/>',
    fair: '<circle cx="12" cy="12" r="3.5"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2.1 2.1M16.9 16.9 19 19M19 5l-2.1 2.1M7.1 16.9 5 19"/>',
    squalls: '<path d="M6 15a4 4 0 0 1 .7-7.9A5.5 5.5 0 0 1 17.4 9 3.2 3.2 0 0 1 18 15H6Z"/><path d="m8 18-1 2M13 18l-1 2M18 18l-1 2"/>',
    typhoon: '<path d="M20 7.5c-2.8-3.6-8.7-4.4-12.4-1.7C4.2 8.3 3.5 13 5.8 16.1c2 2.8 6 3.5 8.7 1.4 2.4-1.8 2.9-5.3 1.1-7.6-1.5-2-4.4-2.4-6.3-.9-1.6 1.2-1.9 3.6-.7 5.1"/>',
    distance: '<circle cx="12" cy="12" r="8.5"/><path d="m15.5 8.5-2.1 4.9-4.9 2.1 2.1-4.9 4.9-2.1Z"/>',
    intel: '<path d="M2.5 12s3.5-5.5 9.5-5.5 9.5 5.5 9.5 5.5-3.5 5.5-9.5 5.5S2.5 12 2.5 12Z"/><circle cx="12" cy="12" r="2.4"/>',
    standing: '<path d="M12 2.5 20 6v5.8c0 4.7-3.2 7.7-8 9.7-4.8-2-8-5-8-9.7V6l8-3.5Z"/><path d="m9 12 2 2 4-4"/>',
    best: '<path d="M3 17 9 11l4 4 8-8"/><path d="M15 7h6v6"/>',
    run: '<path d="M4 8h14l-3.5-3.5M20 16H6l3.5 3.5"/>',
    danger: '<path d="M12 3a7 7 0 0 0-7 7c0 2.4 1.2 4.2 3 5.3V18h8v-2.7c1.8-1.1 3-2.9 3-5.3a7 7 0 0 0-7-7Z"/><circle cx="9.3" cy="10.5" r="1.4"/><circle cx="14.7" cy="10.5" r="1.4"/><path d="M10 18v3M14 18v3"/>',
  };
  return `<svg class="dest-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">${paths[kind] || paths.distance}</svg>`;
}

/* The hot tip's flame (player.js pin, log and Market badge; the Manual's Tips lesson). */
const HOT_FLAME = `<svg viewBox="0 0 16 16" width="1em" height="1em" aria-hidden="true"><path fill="currentColor" d="M8.6 1c.3 2.2-1 3.4-2.1 4.6C5.4 6.8 4.5 8 4.5 9.8A3.6 3.6 0 0 0 8 13.5a3.6 3.6 0 0 0 3.5-3.7c0-1.3-.6-2.3-1.2-3 .1 1-.3 1.8-1 2.1.3-2.6-.4-5.6-1.7-7.9zM8 15a5 5 0 0 1-5-5c0-2.4 1.3-3.9 2.4-5.1C6.6 3.6 7.6 2.6 7 0c3.3 1.6 5.5 5.3 5.5 9.8A4.9 4.9 0 0 1 8 15z"/></svg>`;

/* The books: short figures, the profit and loss groups and its total (player.js, ledger.js and the Manual). */
function moneyShort(n) {
  const v = Math.round(Number(n) || 0), a = Math.abs(v), sign = v < 0 ? "-" : "";
  if (a < 10000) return money(v);
  const [div, unit] = a >= 1e9 ? [1e9, "B"] : a >= 1e6 ? [1e6, "M"] : [1e3, "K"];
  const x = a / div, dp = x >= 100 ? 0 : x >= 10 ? 1 : 2;
  let s = (Math.floor(x * 10 ** dp + 1e-6) / 10 ** dp).toFixed(dp);
  if (dp) s = s.replace(/\.?0+$/, "");
  return sign + CUR + s + unit;
}
const PL_GROUPS = [
  ["trade", ["sales", "pa_sold", "cost"]],
  ["port", ["dues", "gift", "depot", "wh_rent", "repairs", "protection", "upkeep", "estate_upkeep", "pa_tax", "pa_fine", "pa_bribe", "pa_premium", "tips"]],
  ["money", ["interest", "bank_interest", "contracts", "remit_fee", "remit_lost", "bankrupt"]],
  ["perils", ["booty", "parley", "plundered", "seized", "fines", "overboard", "rot", "ships_lost", "wreck", "wreck_cargo", "robbed", "wh_robbed",
              "jail_drink", "jail_spoil", "legend"]],
];
const plTotal = lines => Object.values(lines || {}).reduce((a, b) => a + b, 0);
