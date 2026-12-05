"use strict";

const TablePortLanding = {
  types: {
    bank: ["Bank transfer", "Bank", "banker"],
    loan: ["Loan booked", "Moneylender", "lender"],
    shares: ["Harbour shares", "Port office", "mayor"],
    repair: ["Repairs completed", "Shipyard", "shipwright"],
    ship: ["A ship joined the fleet", "Shipyard", "shipwright"],
    guns: ["Fleet armed", "Fleet", "bosun"],
    dues: ["Harbour dues", "Port office", "mayor"],
    gift: ["Gift recorded", "Port office", "mayor"],
    warehouse: ["Warehouse transfer", "Warehouse", "comprador"],
    depot: ["Warehouse business", "Warehouse", "comprador"],
    sail: ["Fleet orders recorded", "Fleet", "bosun"],
    stay: ["Fleet staying in port", "Fleet", "bosun"],
    customs_declare: ["Customs declaration", "Port Authority", "officer"],
    contract_taken: ["Commission accepted", "Port office", "mayor"],
    contract_done: ["Commission completed", "Port office", "mayor"],
    protect: ["Protection secured", "Harbour agent", "agent"]
  },
  port(scene, phase, focus, chart) {
    if (chart) return null;
    if (!scene) return phase === "port" ? focus?.port : null;
    if (scene.kind === "arrival" || scene.kind === "port-visit") return scene.port;
    if (scene.kind === "trade" && (Object.hasOwn(this.types, scene.type) ||
        ["buy","sell","buy_lot","buy_ship"].includes(scene.type))) return scene.port;
    return null;
  },
  layout(port, original) {
    if (port === "hongkong") return {
      width: 1672, height: 941, painting: "/assets/table/hong-kong-port-landing.webp",
      anchors: { dock: [585, 695], anchorage: [585, 695], exchange: [869, 245],
        bank: [1070, 339], customs: [1287, 216], warehouse: [1287, 442], shipyard: [1438, 593] }
    };
    if (!original) return null;
    const [dockX, dockY] = original.anchors.dock;
    const [storeX, storeY] = original.anchors.warehouse;
    const [anchorX, anchorY] = original.anchors.anchorage;
    return { ...original, anchors: {
      ...original.anchors,
      anchorage: [Math.max(anchorX, original.width * .39), anchorY],
      dock: [Math.max(anchorX, original.width * .39), Math.min(Math.max(anchorY, original.height * .59), original.height * .78)],
      exchange: [dockX, Math.max(0, Math.min(dockY, storeY + original.height * .12))]
    }};
  },
  entries(visit, scene) {
    const rows = Array.isArray(visit?.entries) ? visit.entries.filter(entry => Number.isSafeInteger(entry?.n)) : [];
    if (scene?.kind !== "trade") return rows;
    const n = Number.isSafeInteger(scene.n) ? scene.n : scene.key;
    const recorded = rows.find(entry => entry.n === n);
    return [...rows.filter(entry => entry.n !== n), { ...scene, ...recorded, n }].sort((a,b) => a.n - b.n);
  },
  describe(entry, data, money, family = false, unitPrice = money) {
    if (!entry) return null;
    const type = entry.type === "buy_lot" ? "buy" : entry.type === "buy_ship" ? "ship" : entry.type;
    const good = data.goods?.[entry.good]?.name;
    const amounts = [];
    const balance = field => {
      const pair = entry[field];
      return Array.isArray(pair) && pair.length === 2 && pair.every(Number.isFinite) ? pair : null;
    };
    let [title, place, who] = Object.hasOwn(this.types, type) ? this.types[type] :
      ["Port business recorded", "Harbour", ""];
    let value = "", activity = null;
    if (type === "buy" || type === "sell") {
      const buying = type === "buy";
      title = (good || "Cargo") + (buying ? " bought" : " sold");
      place = "Exchange"; who = "comprador";
      if (Number.isFinite(entry.total)) value = (buying ? "−" : "+") + money(entry.total);
      if (good && entry.qty > 0) {
        amounts.push(["Cargo", entry.qty.toLocaleString() + " " + good]);
        activity = { kind:"cargo", from:buying ? "exchange" : "dock", to:buying ? "dock" : "exchange", payment:Number.isFinite(entry.total) && entry.total > 0 };
      }
      if (entry.unit > 0) amounts.push(["Per unit", unitPrice(entry.unit)]);
    } else if (type === "bank" && balance("bank")) {
      const [before, after] = balance("bank"), delta = after - before;
      if (delta) {
        title = delta > 0 ? "Silver deposited" : "Silver withdrawn";
        value = money(Math.abs(delta));
        activity = {kind:"silver", from:delta > 0 ? "dock" : "bank", to:delta > 0 ? "bank" : "dock"};
      }
    } else if (type === "warehouse" && ["store","load"].includes(entry.op)) {
      title = entry.op === "store" ? "Cargo stored ashore" : "Cargo loaded from storage";
      if (good && entry.qty > 0) {
        amounts.push(["Cargo", entry.qty.toLocaleString() + " " + good]);
        activity = {kind:"cargo", from:entry.op === "store" ? "dock" : "warehouse", to:entry.op === "store" ? "warehouse" : "dock"};
      }
    } else if (type === "ship" && data.ships?.[entry.ship]) {
      if (entry.name && !family) amounts.push(["Ship", entry.name]);
      amounts.push(["Class", data.ships[entry.ship].name]);
      if (Number.isFinite(entry.price)) value = "−" + money(entry.price);
      activity = {kind:"launch", from:"shipyard", to:"dock"};
    } else if (type === "repair") {
      activity = {kind:"repair", from:"shipyard", to:"shipyard"};
    } else if (type === "dues" && entry.total > 0) {
      value = "−" + money(entry.total);
      activity = {kind:"silver", from:"dock", to:"customs"};
    } else if (type === "customs_declare") {
      activity = {kind:"inspection", from:"customs", to:"dock"};
    } else if (type === "sail" || type === "stay") {
      const destination = data.ports?.[entry.dest]?.name;
      if (destination) {
        value = destination;
        activity = {kind:"orders", from:"dock", to:"orders"};
      } else title = "Fleet staying in port";
      if (["run","fight"].includes(entry.orders)) amounts.push(["If attacked", entry.orders === "run" ? "Run" : "Fight"]);
    } else if (type === "contract_taken" || type === "contract_done") {
      const destination = data.ports?.[entry.dest || entry.commission?.port]?.name;
      if (destination) amounts.push(["Destination", destination]);
    }
    for (const [field, label] of [["cash","Silver aboard"],["bank","Bank balance"],["debt","Debt"]]) {
      const pair = balance(field);
      if (pair) amounts.push([label, money(pair[0]) + " → " + money(pair[1])]);
    }
    return {title, place, who, value, amounts, activity};
  },
  plan(layout, scene, activity, focus, art, label) {
    const [x, y] = layout.anchors.dock;
    const anchors = { ...layout.anchors, orders: [Math.min(layout.width * .92, x + layout.width * .17), Math.min(layout.height * .89, y + layout.height * .08)] };
    const actions = activity ? [{...activity, bend:-18}] : [];
    if (activity?.payment) actions.push({kind:"silver", from:activity.to, to:activity.from, bend:-54, label:"Silver"});
    return {
      layout:{...layout, anchors}, actions, landing:true, profile:art,
      paintedFleet:Boolean(layout.painting), shipLabel:label,
      ships:Array.isArray(focus?.ships) ? focus.ships.length : focus?.ships,
      arriving:scene?.kind === "arrival" && !layout.painting, duration:3400
    };
  }
};

if (typeof module !== "undefined") module.exports = TablePortLanding;
