"use strict";

const currency = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
const money = number => currency.format(number);
const portKey = location.hash.slice(1).toLowerCase();
const port = Object.hasOwn(portPreviews, portKey) ? portPreviews[portKey] : null;
const points = port?.points || {
  exchange: [520, 130], bank: [640, 180], customs: [770, 115],
  warehouse: [770, 235], shipyard: [860, 315], fleet: [350, 370]
};
const cast = {
  market: {
    name: "Lau Siu-wah", role: "Exchange · Comprador",
    art: "lau-exchange.webp", focus: "50% 17%"
  },
  bank: {
    name: "Moira Haig", role: "Bank · Chief cashier",
    art: "moira-bank.webp", focus: "50% 15%"
  },
  warehouse: {
    name: "Lau Siu-wah", role: "Warehouse · Comprador",
    art: "lau-warehouse.webp", focus: "50% 17%"
  },
  shipyard: {
    name: "Graça Nhambe", role: "Shipyard · Shipmaster",
    art: "graca-shipyard.webp", focus: "50% 14%"
  },
  customs: {
    name: "Senhora Isabel Rebelo", role: "Customs · Collector",
    art: "isabel-customs.webp", focus: "50% 16%"
  },
  fleet: {
    name: "Peggy “Powder” O’Rourke", role: "Silver Fern fleet · Bosun",
    art: "peggy-fleet.webp", focus: "50% 15%"
  }
};
const sampleEvents = [
  {
    id: "buy", title: "Jade bought", value: "−$1,854,360",
    unit: "from ship’s cash", shortValue: "−$1,854,360", place: "Exchange", icon: "◇",
    action: "40 units of jade came aboard", pins: ["exchange", "fleet"], persona: "market",
    facts: [["Cargo", "40 units × $46,359"], ["Jade aboard", "32 → 72 units"]],
    balance: { label: "Ship’s cash", before: 6500000, after: 4645640 },
    token: "cargo"
  },
  {
    id: "sell", title: "Ginseng sold", value: "+$247,200",
    unit: "into ship’s cash", shortValue: "+$247,200", place: "Exchange", icon: "◇",
    action: "16 units of ginseng went ashore", pins: ["exchange", "fleet"], persona: "market",
    facts: [["Cargo", "16 units × $15,450"], ["Ginseng aboard", "28 → 12 units"]],
    balance: { label: "Ship’s cash", before: 4645640, after: 4892840 },
    token: "cargo"
  },
  {
    id: "bank", title: "Silver deposited", value: "$1,200,000",
    unit: "moved to the bank", shortValue: "$1,200,000", place: "Bank", icon: "●",
    action: "Silver transferred from ship to bank", pins: ["bank", "fleet"], persona: "bank",
    facts: [["Ship’s cash", "$4,892,840 → $3,692,840"]],
    balance: { label: "Bank balance", before: 8400000, after: 9600000 },
    token: "silver"
  },
  {
    id: "warehouse", title: "Jade taken into storage", value: "18 units",
    unit: "moved ashore", shortValue: "18 jade", place: "Warehouse", icon: "▣",
    action: "18 units of jade moved to the godown", pins: ["warehouse", "fleet"], persona: "warehouse",
    facts: [["Jade aboard", "72 → 54 units"], ["Jade stored", "0 → 18 units"]],
    token: "cargo"
  },
  {
    id: "launch", title: "Clipper joined the fleet", value: "17 → 18 ships",
    unit: "one clipper added", shortValue: "+1 clipper", place: "Shipyard", icon: "⚓︎",
    action: "A new clipper sailed from the slipway to berth", pins: ["shipyard", "fleet"], persona: "shipyard",
    facts: [["Purchase", "$920,000"], ["Berth", "Silver Fern anchorage"]],
    balance: { label: "Ship’s cash", before: 3692840, after: 2772840 },
    token: "ship"
  },
  {
    id: "customs", title: "Cargo cleared", value: "Cleared",
    unit: "after inspection", shortValue: "Cleared", place: "Customs", icon: "⚑",
    action: "The customs tender inspected the fleet", pins: ["customs", "fleet"], persona: "customs",
    facts: [["Declared", "54 jade · 12 ginseng"], ["Restricted cargo", "None declared"]],
    token: "boat"
  },
  {
    id: "orders", title: "Fleet orders logged", value: "Singapore",
    unit: "next port", shortValue: "18 ships", place: "Silver Fern anchorage", icon: "➤",
    action: "Singapore orders signalled across the anchorage", pins: ["fleet"], persona: "fleet",
    facts: [["Fleet assigned", "18 ships"], ["If attacked", "Run"], ["Status", "Awaiting departure"]],
    token: "orders"
  }
];

function previewEvents(preview) {
  const visit = Object.fromEntries(sampleEvents.map(event => [event.id, { ...event }]));
  const [[buyGood, buyPrice], [sellGood, sellPrice]] = preview.market;
  const ashore = preview.services.includes("warehouse") ? 18 : 0;
  const afterBuy = 6500000 - 40 * buyPrice;
  const afterSell = afterBuy + 16 * sellPrice;
  const afterBank = afterSell - 1200000;
  Object.assign(visit.buy, {
    title: buyGood + " bought", value: "−" + money(40 * buyPrice), shortValue: "−" + money(40 * buyPrice),
    action: "40 units of " + buyGood.toLowerCase() + " came aboard",
    facts: [["Cargo", "40 units × " + money(buyPrice)], [buyGood + " aboard", "32 → 72 units"]],
    balance: { label: "Ship’s cash", before: 6500000, after: afterBuy }
  });
  Object.assign(visit.sell, {
    title: sellGood + " sold", value: "+" + money(16 * sellPrice), shortValue: "+" + money(16 * sellPrice),
    action: "16 units of " + sellGood.toLowerCase() + " went ashore",
    facts: [["Cargo", "16 units × " + money(sellPrice)], [sellGood + " aboard", "28 → 12 units"]],
    balance: { label: "Ship’s cash", before: afterBuy, after: afterSell }
  });
  visit.bank.facts = [["Ship’s cash", money(afterSell) + " → " + money(afterBank)]];
  Object.assign(visit.warehouse, {
    title: buyGood + " taken into storage", shortValue: "18 " + buyGood.toLowerCase(),
    action: "18 units of " + buyGood.toLowerCase() + " moved ashore",
    facts: [[buyGood + " aboard", "72 → 54 units"], [buyGood + " stored", "0 → 18 units"]]
  });
  const shipCash = preview.services.includes("bank") ? afterBank : afterSell;
  visit.launch.balance = { label: "Ship’s cash", before: shipCash, after: shipCash - 920000 };
  visit.customs.facts = [["Declared", (72 - ashore) + " " + buyGood.toLowerCase() + " · 12 " + sellGood.toLowerCase()],
    ["Restricted cargo", "None declared"]];
  const ships = preview.services.includes("shipyard") ? "18 ships" : "17 ships";
  Object.assign(visit.orders, {
    value: "Hong Kong", shortValue: ships, action: "Hong Kong orders signalled across the anchorage",
    facts: [["Fleet assigned", ships], ["If attacked", "Run"], ["Status", "Awaiting departure"]]
  });
  const serviceByEvent = { bank: "bank", warehouse: "warehouse", launch: "shipyard" };
  return Object.values(visit).filter(event => !serviceByEvent[event.id] || preview.services.includes(serviceByEvent[event.id]));
}

function transferPath(start, end, bend) {
  const [x0, y0] = start;
  const [x1, y1] = end;
  const dx = (x1 - x0) / 3;
  const dy = (y1 - y0) / 3;
  return "M" + start.join(" ") + " C" + [x0 + dx, y0 + dy + bend, x1 - dx, y1 - dy + bend, x1, y1].join(" ");
}

function routesFor(event) {
  const [shore, fleet] = event.pins.map(pin => points[pin]);
  if (event.id === "orders") {
    const [x, y] = shore;
    const turn = Math.min(x + 180, 940);
    const end = Math.min(x + 54, 920);
    return ["M" + shore.join(" ") + " C" + [turn, y - 27, turn, y + 82, end, y + 54].join(" ")];
  }
  if (event.id === "buy") return [transferPath(shore, fleet, 22), transferPath(fleet, shore, 2)];
  if (event.id === "sell") return [transferPath(fleet, shore, 22), transferPath(shore, fleet, 2)];
  if (event.id === "launch" || event.id === "customs") return [transferPath(shore, fleet, 38)];
  return [transferPath(fleet, shore, 35)];
}

const events = port ? previewEvents(port) : sampleEvents;
if (port) {
  const { people } = port;
  Object.assign(cast.customs, people.customs);
  if (people.keeper) {
    Object.assign(cast.market, people.keeper, { role: "Exchange · Keeper" });
    Object.assign(cast.warehouse, people.keeper, { role: "Warehouse · Keeper" });
  }
  if (people.shipmaster) Object.assign(cast.shipyard, people.shipmaster);
  else if (port.services.includes("shipyard")) cast.shipyard = { ...cast.fleet, role: "Shipyard · Fleet bosun" };
}

const elements = {};
for (const id of [
  "events", "ledger-count", "receipt", "receipt-title",
  "receipt-value", "receipt-unit", "receipt-facts", "scene-icon", "scene-place", "scene-action",
  "business-portrait", "business-role", "business-name",
  "route-shadow", "route-line", "counter-route", "map-effects", "previous", "play", "next",
  "play-icon", "play-label", "progress", "announcement"
]) {
  elements[id] = document.getElementById(id);
}

const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
const duration = 2600;
const tokenIcons = { cargo: "▣", silver: "●", ship: "", boat: "", orders: "➤" };
const pins = [...document.querySelectorAll("[data-pin]")];
let selected = 0;
let playback = "finished";
let previousTime = null;
let elapsed = 0;
let frame;
let actors = [];

function element(tag, value, className) {
  const node = document.createElement(tag);
  if (value != null) node.textContent = value;
  if (className) node.className = className;
  return node;
}

function setPoint(node, [x, y]) {
  node.style.setProperty("--x", (x / 10) + "%");
  node.style.setProperty("--y", (y / 5) + "%");
}

for (const pin of pins) {
  pin.hidden = !events.some(event => event.id === pin.dataset.event);
  setPoint(pin, points[pin.dataset.pin]);
}
setPoint(document.getElementById("quay-count"), points.fleet);

if (port) {
  document.title = port.name + " at Port · SeaTrader Table";
  document.getElementById("port-title").textContent = port.name;
  document.getElementById("harbour-name").textContent = "Harbour";
  document.getElementById("status-port").textContent = port.name;
  const painting = document.getElementById("painting");
  painting.style.backgroundImage = 'url("' + port.art + '")';
  painting.setAttribute("aria-label", "Painted view of " + port.name + " harbour");
  const ship = document.getElementById("preview-clipper");
  setPoint(ship, [points.fleet[0], points.fleet[1] - 12]);
  ship.hidden = false;
  const prices = port.market.map(([good, price]) => {
    const row = element("div");
    row.append(element("dt", good), element("dd", money(price)));
    return row;
  });
  document.getElementById("market-board").replaceChildren(...prices);
  document.getElementById("customs-status").textContent = "Cargo cleared";
  document.getElementById("customs-note").textContent = port.people.customs.name;
}

const journalButtons = events.map(event => {
  const row = element("li");
  const button = element("button");
  button.type = "button";
  button.dataset.event = event.id;
  const icon = element("span", event.icon, "event-icon");
  icon.setAttribute("aria-hidden", "true");
  const label = element("span", event.title, "event-text");
  label.append(element("small", event.place));
  button.append(icon, label, element("span", event.shortValue, "event-value"));
  row.append(button);
  elements.events.append(row);
  return button;
});
elements["ledger-count"].textContent = events.length + " recorded events";

function addFact(label, value) {
  const row = element("div");
  const detail = element("dd", value);
  row.append(element("dt", label), detail);
  elements["receipt-facts"].append(row);
}

function addActor(token, path, delay) {
  const node = element("span", tokenIcons[token], "map-token " + token);
  elements["map-effects"].append(node);
  actors.push({ node, path, length: path.getTotalLength(), delay });
}

function renderEvent() {
  const event = events[selected];
  const persona = cast[event.persona];
  const portrait = elements["business-portrait"];
  const source = "portraits/" + persona.art;
  if (portrait.getAttribute("src") !== source) {
    portrait.src = source;
    portrait.style.objectPosition = persona.focus;
  }
  elements["business-role"].textContent = persona.role;
  elements["business-name"].textContent = persona.name;
  elements["receipt-title"].textContent = event.title;
  elements["receipt-value"].textContent = event.value;
  elements["receipt-unit"].textContent = event.unit;
  elements["receipt-facts"].replaceChildren();
  for (const [label, value] of event.facts) addFact(label, value);
  if (event.balance) {
    const { label, before, after } = event.balance;
    addFact(label, money(before) + " → " + money(after));
  }
  elements["scene-icon"].textContent = event.icon;
  elements["scene-place"].textContent = event.place;
  elements["scene-action"].textContent = event.action;
  elements.previous.disabled = selected === 0;
  elements.next.disabled = selected === events.length - 1;

  journalButtons.forEach((button, index) => {
    if (index === selected) button.setAttribute("aria-current", "true");
    else button.removeAttribute("aria-current");
  });
  for (const pin of pins) pin.classList.toggle("is-active", event.pins.includes(pin.dataset.pin));

  const [path, reverse] = routesFor(event);
  elements["route-shadow"].setAttribute("d", path);
  elements["route-line"].setAttribute("d", path);
  elements["counter-route"].setAttribute("d", reverse || "");
  elements["map-effects"].replaceChildren();
  actors = [];
  addActor(event.token, elements["route-line"], 0);
  if (event.token === "cargo" || event.token === "silver" || event.token === "orders") {
    addActor(event.token, elements["route-line"], .20);
  }
  if (reverse) addActor("silver", elements["counter-route"], .08);
}

function paint(progress) {
  elements.progress.value = progress;
  for (const { node, path, length, delay } of actors) {
    const fraction = Math.max(0, Math.min(1, (progress - delay) / (1 - delay)));
    const eased = fraction * fraction * (3 - 2 * fraction);
    const distance = (.95 - delay * .65) * eased;
    const point = path.getPointAtLength(length * distance);
    node.style.left = (point.x / 10) + "%";
    node.style.top = (point.y / 5) + "%";
    node.style.opacity = Math.min(.9, fraction * 9);
  }
}

function updatePlayback() {
  const labels = {
    playing: ["Ⅱ", "Pause scene"], paused: ["▶", "Resume scene"], finished: ["↻", "Replay scene"]
  };
  const [icon, label] = labels[playback];
  elements["play-icon"].textContent = icon;
  elements["play-label"].textContent = label;
  elements.play.setAttribute("aria-label", label);
}

function finish() {
  playback = "finished";
  elapsed = duration;
  paint(1);
  elements.receipt.classList.add("settled");
  updatePlayback();
}

function tick(timestamp) {
  if (previousTime !== null) elapsed += timestamp - previousTime;
  previousTime = timestamp;
  if (elapsed >= duration) {
    finish();
    return;
  }
  paint(elapsed / duration);
  frame = requestAnimationFrame(tick);
}

function play() {
  if (reduceMotion.matches) {
    finish();
    return;
  }
  elements.receipt.classList.remove("settled");
  playback = "playing";
  previousTime = null;
  paint(elapsed / duration);
  updatePlayback();
  frame = requestAnimationFrame(tick);
}

function select(index, announce = true) {
  cancelAnimationFrame(frame);
  selected = index;
  elapsed = 0;
  renderEvent();
  play();
  if (announce) {
    const event = events[selected];
    elements.announcement.textContent = cast[event.persona].name + ". " + event.title + ". " + event.value + " " + event.unit + ".";
  }
}

document.querySelectorAll("[data-event]:not([hidden])").forEach(button => {
  button.addEventListener("click", () => select(events.findIndex(event => event.id === button.dataset.event)));
});
window.addEventListener("hashchange", () => location.reload());
elements.previous.addEventListener("click", () => select(selected - 1));
elements.next.addEventListener("click", () => select(selected + 1));
elements.play.addEventListener("click", () => {
  if (playback === "playing") {
    cancelAnimationFrame(frame);
    playback = "paused";
    updatePlayback();
  } else {
    if (playback === "finished") elapsed = 0;
    play();
  }
});
reduceMotion.addEventListener("change", () => {
  if (reduceMotion.matches) {
    cancelAnimationFrame(frame);
    finish();
  }
});

select(0, false);
