/**
 * Harbor: seven junks moored along a quay, one for each day of the week, sails
 * furled to uneven heights. The junk under the pointer sets its sail, and its
 * neighbours raise theirs part of the way, staggered outwards from it. A lamp
 * on the quay is the bright mark at rest, and gives it up to the chosen junk.
 * The slider is how high a full sail stands.
 *
 * The pattern: discrete items in a single row. Tweens, a stagger by distance,
 * a reach that falls off to nothing, and a hit test on the resting centres.
 */
const {
  Cam, facing, fillet, fit, poly, prism, proj, rings, seg,
  tdone, tset, tval, tween, disposer, mk, place, pointer, put, register, solid,
} = HL;

const N = 7, GAP = 30, HW = 9, Y0 = 6, Y1 = 46, HZ = 7, MY = 26, SW = 11, S0 = 13;
const REST = [9, 14, 7, 12, 18, 10, 6], REACH = [1, 0.45, 0.15], STEP = 45;
const DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
const QX0 = -18, QX1 = (N - 1) * GAP + 18, QY0 = -26, QY1 = -9, QZ = 11, LAMPS = [0, 90, 180], LAMP_Y = -17, POST = 17;

/** Junk i's sail, standing h high in the plane of its mast: a battened lug sail, taller at the luff. */
function sail(P, i, h) {
  const x = i * GAP, w = (u, v) => P(u, MY, v);
  const shape = fillet([[x - SW, S0], [x + SW, S0], [x + SW * 0.8, S0 + h], [x - SW, S0 + h * 0.84]], [1.4, 1.4, 3, 2]);
  const battens = h > 10 ? [0.34, 0.67].map((f) => seg(w(x - SW + 1, S0 + h * f * 0.9), w(x + SW - 1.6, S0 + h * f))).join("") : "";
  return { face: poly(shape.map((p) => w(p[0], p[1]))), battens };
}

function mount({ stage, svg, read }, value) {
  const bag = disposer();
  let full = value;

  // Fitted to the tallest sail the slider allows, so nothing leaves the frame.
  const C = Cam(45, 0.5, 1.3);
  const TOP = S0 + 46 + 4;
  fit(C, [[QX0, QY0, 0], [QX1, QY0, 0], [QX0, Y1, 0], [QX1, Y1, 0], [0, MY, TOP], [(N - 1) * GAP, MY, TOP], [QX0, QY0, QZ + POST]], 200, 166);
  const P = proj(C), front = facing(C);
  const g = mk("g", {}, svg);

  // The quay and its lamps: the far side, painted first.
  const [qr, qi] = rings(QX0, QY0, QX1, QY1, 3, 1.3);
  put(solid(g), prism(P, front, qr, qi, 0, QZ));
  const lamps = LAMPS.map((x) => {
    mk("path", { d: seg(P(x, LAMP_Y, QZ), P(x, LAMP_Y, QZ + POST)), class: "nf" }, g);
    const dot = mk("circle", { r: 2.4, class: "dot m" }, g);
    place(dot, P(x, LAMP_Y, QZ + POST));
    return dot;
  });

  // The junks, far to near: hull, mast, then the sail that hides the mast behind it.
  const junks = [];
  for (let i = 0; i < N; i++) {
    const x = i * GAP, grp = mk("g", {}, g);
    const hull = solid(grp), [hr, hi] = rings(x - HW, Y0, x + HW, Y1, 8, 1.4);
    put(hull, prism(P, front, hr, hi, 0, HZ));
    const mast = mk("path", { class: "nf" }, grp);
    const face = mk("path", { class: "sil" }, grp), battens = mk("path", { class: "nf lo" }, grp);
    junks.push({ hull, mast, face, battens, h: tween(REST[i]), drawn: -1 });
  }

  function draw(i, h) {
    const jk = junks[i];
    if (h === jk.drawn) return;
    jk.drawn = h;
    const q = sail(P, i, h);
    jk.mast.setAttribute("d", seg(P(i * GAP, MY, HZ), P(i * GAP, MY, S0 + h + 4)));
    jk.face.setAttribute("d", q.face);
    jk.battens.setAttribute("d", q.battens);
  }

  const B = register(stage, (_dt, now) => {
    let moving = false;
    junks.forEach((jk, i) => { draw(i, tval(jk.h, now)); if (!tdone(jk.h, now)) moving = true; });
    return moving;
  });
  bag.add(B.unregister);

  // Hit test on the RESTING sails: the junk whose rest centre is nearest the pointer's x, within the harbor's height.
  const centre = REST.map((h, i) => P(i * GAP, MY, S0 + h / 2));
  const reach = (centre[1][0] - centre[0][0]) * 0.75, yTop = P(0, MY, TOP)[1] - 6, yLow = P(QX1, Y1, 0)[1] + 6;
  function hit([x, y]) {
    if (y < yTop || y > yLow) return -1;
    let best = -1, near = reach;
    centre.forEach((c, i) => { const d = Math.abs(c[0] - x); if (d < near) { near = d; best = i; } });
    return best;
  }

  let act = -1;
  /** Sets junk a's sail (-1 furls them all). The lift spreads out from the junk chosen, or the one let go. */
  function setActive(a, force) {
    if (a === act && !force) return;
    const now = performance.now(), from = a >= 0 ? a : act;
    act = a;
    junks.forEach((jk, i) => {
      const far = Math.abs(i - a), lift = a < 0 ? 0 : REACH[far] || 0;
      tset(jk.h, REST[i] + Math.max(0, full - REST[i]) * lift, now, Math.abs(i - from) * STEP);
      jk.hull.sil.classList.toggle("hi", i === a);
      jk.face.classList.toggle("hi", i === a);
    });
    lamps[1].setAttribute("class", a < 0 ? "dot" : "dot m");
    read.textContent = a < 0 ? "rest" : DAYS[a];
    B.wake();
  }

  junks.forEach((_jk, i) => draw(i, REST[i]));
  setActive(-1, true);
  bag.add(pointer(stage, { move: (p) => setActive(hit(p)), leave: () => setActive(-1) }));
  bag.add(() => svg.replaceChildren());

  return {
    set: (v) => { full = v; setActive(act, true); },
    destroy: bag.dispose,
  };
}

hairline({
  name: "harbor",
  means: "Seven junks at a quay, one for each day: the one under the pointer sets its sail and its neighbours follow part of the way.",
  rules: [1, 2, 3, 5],
  range: [22, 34, 46],
  tour: [[150, 150], [200, 170], [260, 190], null],
  mount,
});
