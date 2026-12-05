"use strict";

const TableHarbour = {
  validate(data) {
    if (!data?.ports || typeof data.ports !== 'object' || Array.isArray(data.ports)) {
      throw new Error('Harbour layouts require a ports object');
    }
    for (const [port, layout] of Object.entries(data.ports)) {
      if (typeof layout?.mediaId !== 'string' || !layout.mediaId ||
          !Number.isFinite(layout.width) || layout.width <= 0 ||
          !Number.isFinite(layout.height) || layout.height <= 0) {
        throw new Error('Invalid harbour painting dimensions or media ID: ' + port);
      }
      for (const name of ['dock', 'warehouse', 'bank', 'customs', 'shipyard', 'anchorage']) {
        const point = layout.anchors?.[name];
        if (!Array.isArray(point) || point.length !== 2 || !point.every(Number.isFinite) ||
            point[0] < 0 || point[0] > layout.width || point[1] < 0 || point[1] > layout.height) {
          throw new Error('Invalid harbour anchor: ' + port + '.' + name);
        }
      }
    }
    return data;
  },
  plan(scene, layouts, activity) {
    const layout = layouts?.ports?.[scene?.port];
    const portScene = ['arrival', 'port-visit', 'trade', 'customs'].includes(scene?.kind) ||
      (scene?.kind === 'reckoning' && scene.source === 'customs');
    if (!layout || !portScene) return null;
    const actions = [];
    const add = (kind, from, to, label) => actions.push({kind, from, to, label});
    const goods = values => values && typeof values === 'object' && !Array.isArray(values) &&
      Object.values(values).some(qty => Number.isFinite(qty) && qty > 0);
    if (scene.kind === 'port-visit') {
      const report = scene.report || {};
      if (goods(report.sell)) add('cargo', 'dock', 'warehouse', 'Cargo sold');
      if (goods(report.buy)) add('cargo', 'warehouse', 'dock', 'Cargo bought');
      if (Number.isFinite(report.bank_moves?.deposit) && report.bank_moves.deposit > 0) add('silver', 'dock', 'bank', 'Bank deposit');
      if (Number.isFinite(report.bank_moves?.withdraw) && report.bank_moves.withdraw > 0) add('silver', 'bank', 'dock', 'Bank withdrawal');
      if (Number.isFinite(report.dues) && report.dues > 0) add('silver', 'dock', 'customs', 'Harbour dues paid');
      if (Number.isInteger(report.counts?.repair) && report.counts.repair > 0) add('repair', 'shipyard', 'shipyard', 'Repairs recorded');
      if (Number.isInteger(report.counts?.ship) && report.counts.ship > 0) add('launch', 'shipyard', 'dock', 'New ship joins');
    } else if (scene.kind === 'customs') {
      if (scene.report?.status === 'declare') add('inspection', 'customs', 'dock', 'Customs inspection');
    } else if (scene.kind === 'trade') {
      if (!activity || activity.kind === 'commission') return null;
      if (activity.kind === 'cargo') add('cargo', activity.toShip ? 'warehouse' : 'dock', activity.toShip ? 'dock' : 'warehouse', activity.label);
      if (activity.kind === 'silver') add('silver', activity.toShip ? 'bank' : 'dock', activity.toShip ? 'dock' : 'bank', activity.label);
      if (activity.kind === 'repair') add('repair', 'shipyard', 'shipyard', activity.label);
      if (activity.kind === 'launch') add('launch', 'shipyard', 'dock', activity.label);
    }
    const ships = Array.isArray(scene.focus?.ships) ? scene.focus.ships.filter(ship => ship && typeof ship.type === 'string') : [];
    return {layout, actions, summary: scene.kind === 'port-visit',
      arriving: scene.kind === 'arrival', ships: ships.length, duration: scene.duration};
  },
  position(action, layout, elapsed, duration, index = 0, reduced = false) {
    const progress = Math.max(0, Math.min(1, elapsed / Math.max(1, duration)));
    const t = reduced ? 1 : Math.max(0, Math.min(1, (progress - .04 - index * .07) / .65));
    const eased = t * t * (3 - 2 * t);
    const from = layout.anchors[action.from], to = layout.anchors[action.to];
    return {x: from[0] + (to[0] - from[0]) * eased,
      y: from[1] + (to[1] - from[1]) * eased + (action.bend == null ?
        -Math.sin(t * Math.PI) * 18 : action.bend * 4 * eased * (1 - eased)),
      progress: t, opacity: reduced || t >= 1 ? 0 : Math.min(1, t * 10)};
  },
  markup(plan, art, escape, portName) {
    const {layout, actions} = plan;
    const boat = '<path class="harbour-hull" d="M-48 0Q0 20 48 0L32 18H-30Z"/><path class="harbour-mast" d="M0 0V-74"/><path class="harbour-sail" d="M-4 -70L-35 -12H-4ZM4 -60L33 -10H4Z"/>';
    const labels = new Map();
    for (const action of actions) labels.set(action.kind === 'repair' ? 'shipyard' : action.to, action.label);
    const markers = [...labels].map(([name, label]) => {
      const [x, y] = layout.anchors[name];
      const labelPosition = name === 'dock' ? 'x="80" y="30" style="text-anchor:start"' : 'y="-26"';
      return `<g class="harbour-marker" transform="translate(${x} ${y})"><title>${escape(label)}</title><circle r="16"/>${plan.summary || plan.landing ? '' : `<text ${labelPosition}>${escape(label)}</text>`}</g>`;
    }).join('');
    const moves = actions.map((action, job) => {
      const from = layout.anchors[action.from], to = layout.anchors[action.to];
      const path = action.bend == null ? `L${to[0]} ${to[1]}` :
        `Q${(from[0] + to[0]) / 2} ${(from[1] + to[1]) / 2 + action.bend * 2} ${to[0]} ${to[1]}`;
      const route = action.from === action.to ? '' :
        `<path class="harbour-transfer-path" d="M${from[0]} ${from[1]}${path}"/>`;
      const tokens = Array.from({length: ['launch','inspection'].includes(action.kind) ? 1 : 4}, (_, index) => {
        const prop = action.kind === 'silver' ? '<ellipse class="harbour-silver" rx="9" ry="5"/>' :
          action.kind === 'repair' ? '<path class="harbour-spark" d="M-10 0H10M0 -10V10M-7 -7L7 7M7 -7L-7 7"/>' :
          action.kind === 'orders' ? '<path class="harbour-signal" d="M-12 -8L13 0L-12 8L-7 0Z"/>' :
          plan.landing && action.kind === 'launch' && plan.profile ?
            `<image href="${escape(plan.profile)}" x="-44" y="-56" width="88" height="59"/>` :
          ['launch','inspection'].includes(action.kind) ? `<g transform="scale(.6)">${boat}</g>` :
          '<rect class="harbour-crate" x="-10" y="-9" width="20" height="18"/><path class="harbour-crate-band" d="M-10 -9L10 9M10 -9L-10 9"/>';
        return `<g class="harbour-prop" data-job="${job}" data-index="${index}">${prop}</g>`;
      }).join('');
      return route + tokens;
    }).join('');
    const profile = plan.landing && plan.profile ?
      `<image href="${escape(plan.profile)}" x="-102" y="-142" width="204" height="136"/>` : boat;
    const fleet = plan.ships > 0 ? `<g class="harbour-fleet" aria-label="Recorded fleet, ${plan.ships} ships">
      ${plan.paintedFleet ? '' : profile}<text y="${plan.landing ? 8 : 48}">${plan.landing && plan.shipLabel ? escape(plan.shipLabel) + ' · ' : ''}${plan.ships} ${plan.ships === 1 ? 'ship' : 'ships'}</text></g>` : '';
    const painting = plan.summary ? '' : `<image href="${escape(art.u)}" width="${layout.width}" height="${layout.height}"${plan.landing ? ' class="harbour-painting" preserveAspectRatio="none"' : ''}/>`;
    const fit = plan.landing ? 'none' : plan.summary ? 'xMidYMid slice' : 'xMidYMid meet';
    return `<svg viewBox="0 0 ${layout.width} ${layout.height}" preserveAspectRatio="${fit}" role="img" aria-label="${escape(portName)} harbour">${painting}<g class="harbour-work">${markers}${moves}${fleet}</g></svg>`;
  },
  fit(stage, plan) {
    const bounds = stage.getBoundingClientRect();
    const vertical = bounds.height / plan.layout.height;
    const scale = Math.min(bounds.width / plan.layout.width, vertical);
    if (scale <= 0) return;
    stage.querySelectorAll('text').forEach(text => { text.style.fontSize = plan.landing ? 17 / vertical + 'px' : 20 / scale + 'px'; });
    plan.propScale = Math.max(1, .75 / scale);
  },
  animate(stage, plan, elapsed, reduced) {
    const fleet = stage.querySelector('.harbour-fleet');
    if (fleet) {
      const point = plan.arriving ?
        this.position({from: 'anchorage', to: 'dock'}, plan.layout, elapsed, plan.duration, 0, reduced) :
        {x: plan.layout.anchors.dock[0], y: plan.layout.anchors.dock[1]};
      fleet.setAttribute('transform', `translate(${point.x} ${point.y})`);
    }
    stage.querySelectorAll('.harbour-prop').forEach(prop => {
      const action = plan.actions[Number(prop.dataset.job)];
      const index = Number(prop.dataset.index);
      const point = this.position(action, plan.layout, elapsed, plan.duration, index, reduced);
      const x = point.x + (action.kind === 'repair' ? index % 2 * 20 - 10 : 0);
      const y = point.y + (action.kind === 'repair' ? Math.floor(index / 2) * 20 - 10 : 0);
      prop.setAttribute('transform', `translate(${x} ${y}) scale(${plan.propScale || 1})`);
      prop.style.opacity = action.kind === 'repair' && !reduced && point.progress > 0 && point.progress < 1 ?
        .4 + .6 * Math.abs(Math.sin(elapsed / 150 + index)) : point.opacity;
    });
  }
};
if (typeof module !== 'undefined') module.exports = TableHarbour;
