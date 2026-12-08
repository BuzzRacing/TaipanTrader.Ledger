"use strict";
/* Voices of the harbor (/stats): who the cast are heard saying. harbor-activity.js hands over the days the page's
   filters keep (render below); this file draws the chapter's card. The feed (harbor_activity.py, harbor_voices.py):
   day.sp {speaker: [shown, heard]} by day and by hour, day.ln {line key: [shown, heard]} by day only, and
   activity.lines {key: {w: speaker, t: words, a: saved recording or ""}}. */

const VOICE_LISTS = {
  heard: {label: "Most heard", rank: ([shown, heard]) => heard, keep: ([shown, heard]) => heard > 0},
  shown: {label: "Most shown", rank: ([shown]) => shown, keep: ([shown]) => shown > 0},
  /* Skipped: put in front of a captain and not played. Only lines that have been played at least once in the dates
     count, so a line that is never read aloud is not called skipped. */
  skipped: {label: "Most skipped", rank: ([shown, heard]) => shown - heard, keep: ([shown, heard]) => heard > 0 && shown - heard > 0},
};

/* {key: [shown, heard]} over these days, for the lines a speaker (or anyone, null) says. */
function lineTotals(days, lines, who) {
  const out = {};
  for (const day of days) for (const [key, [shown, heard]] of Object.entries(day.ln || {})) {
    const line = lines[key];
    if (!line || (who && line.w !== who)) continue;
    const pair = out[key] || (out[key] = [0, 0]);
    pair[0] += shown;
    pair[1] += heard;
  }
  return out;
}

/* {speaker: [shown, heard]} over these days; "" is lines with no speaker. */
function speakerTotals(days) {
  const out = {};
  for (const day of days) for (const [who, [shown, heard]] of Object.entries(day.sp || {})) {
    const pair = out[who] || (out[who] = [0, 0]);
    pair[0] += shown;
    pair[1] += heard;
  }
  return out;
}

/* Lines ranked for a list, best first; ties go to the line shown more, then by key so the order holds. */
function rankLines(totals, list) {
  const {rank, keep} = VOICE_LISTS[list];
  return Object.entries(totals).filter(([, pair]) => keep(pair))
    .sort((a, b) => rank(b[1]) - rank(a[1]) || b[1][0] - a[1][0] || (a[0] < b[0] ? -1 : 1));
}

/* Each speaker's share of the lines shown now and in the period before, in points; null without a period before. */
function shareShift(now, before) {
  if (!before) return null;
  const total = pairs => Object.entries(pairs).reduce((sum, [who, [shown]]) => sum + (who ? shown : 0), 0);
  const nowAll = total(now), beforeAll = total(before);
  if (!nowAll || !beforeAll) return null;
  const out = {};
  for (const who of Object.keys(now)) if (who) out[who] = ((now[who][0] / nowAll) - ((before[who] || [0])[0] / beforeAll)) * 100;
  return out;
}

/* The hour of the day a speaker has the most lines shown, or null. */
function peakHour(days, who) {
  const hours = Array(24).fill(0);
  for (const day of days) for (const [hour, bucket] of Object.entries(day.hx || {})) hours[Number(hour)] += ((bucket.sp || {})[who] || [0])[0];
  const most = Math.max(...hours);
  return most > 0 ? hours.indexOf(most) : null;
}

/* Tilly's notebook: at most three notes, each about a different speaker where it can be, never about the host
   writing it. speakers: [[who, [shown, heard]]] most shown first. */
function notebook(speakers, shift, days, host) {
  const notes = [], named = new Set(host ? [host] : []);
  const add = (kind, who, extra) => { if (who && notes.length < 3) { notes.push({kind, who, ...extra}); named.add(who); } };
  const heardMost = speakers.filter(([who]) => !named.has(who)).sort((a, b) => b[1][1] - a[1][1])[0];
  if (heardMost && heardMost[1][1] > 0) add("favourite", heardMost[0]);
  if (shift) {
    const moves = Object.entries(shift).filter(([who]) => !named.has(who)).sort((a, b) => b[1] - a[1]);
    if (moves.length && moves[0][1] >= 2) add("rising", moves[0][0]);
    const drop = moves.filter(([who]) => !named.has(who)).pop();
    if (drop && drop[1] <= -2) add("falling", drop[0]);
  }
  const shown = speakers.reduce((sum, [, [lines]]) => sum + lines, 0), heard = speakers.reduce((sum, [, [, plays]]) => sum + plays, 0);
  const skipped = speakers.filter(([who, [lines, plays]]) => !named.has(who) && lines >= 20 && plays > 0 && plays / lines < heard / shown)
    .sort((a, b) => a[1][1] / a[1][0] - b[1][1] / b[1][0])[0];
  if (skipped) add("skipped", skipped[0]);
  const talker = speakers.find(([who]) => !named.has(who));
  const hour = talker ? peakHour(days, talker[0]) : null;
  if (talker && hour !== null) add("chatty", talker[0], {hour});
  return notes;
}

if (typeof module !== "undefined") module.exports = {lineTotals, speakerTotals, rankLines, shareShift, peakHour, notebook, VOICE_LISTS};

if (typeof document !== "undefined") window.HarborVoices = (() => {
  const view = {who: null, list: "heard", allLines: false, numbers: false};
  const faces = {};          // speaker -> the picture her card shows, kept while the page is open
  const player = new Audio();
  let ctx = null, playing = null;

  const nameOf = who => ctx.activity.castNames[who] || who;
  const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, field) => values[field] ?? "");

  function face(who) {
    if (!(who in faces)) {
      const library = typeof Media !== "undefined" && Media.items ? Media.items("persona", [who], "", false) : [];
      faces[who] = library.length ? Media.pickFace(library, who, {primary: true}) : null;
    }
    const pick = faces[who];
    return pick ? `<img src="${ctx.escape(pick.u)}" alt="" loading="lazy">`
      : `<span class="hv-monogram" aria-hidden="true">${ctx.escape(nameOf(who).charAt(0))}</span>`;
  }

  function playButton(key, line) {
    if (!line.a) return "";
    const on = playing === key;
    return `<button type="button" class="hv-play" data-play="${ctx.escape(key)}" aria-pressed="${on}" aria-label="${on ? "Stop" : "Play"} ${ctx.escape(nameOf(line.w))}’s line">`
      + `<span aria-hidden="true">${on ? "■" : "▶"}</span>${on ? "Stop" : "Play"}</button>`;
  }

  function figures([shown, heard]) {
    const {number} = ctx;
    if (view.list === "skipped") return `<b>${number.format(shown - heard)}</b> skipped <small>of ${number.format(shown)} shown</small>`;
    if (view.list === "shown") return `<b>${number.format(shown)}</b> shown <small>${number.format(heard)} played</small>`;
    return `<b>${number.format(heard)}</b> played <small>of ${number.format(shown)} shown</small>`;
  }

  function quotes(ranked) {
    const {escape, activity} = ctx;
    if (!ranked.length) return `<p class="empty">${view.list === "skipped" ? "No line was skipped in these dates." : "No line to quote in these dates."}</p>`;
    const [[topKey, topPair], ...rest] = ranked, top = activity.lines[topKey];
    const runners = rest.slice(0, view.allLines ? 14 : 4);
    return `<figure class="hv-spot">
        <div class="hv-spot-face">${face(top.w)}</div>
        <blockquote><p>${escape(top.t)}</p></blockquote>
        <figcaption><strong>${escape(nameOf(top.w))}</strong><span class="hv-figures">${figures(topPair)}</span>${playButton(topKey, top)}</figcaption>
      </figure>
      ${runners.length ? `<ol class="hv-lines" start="2">${runners.map(([key, pair]) => {
        const line = activity.lines[key];
        return `<li><q>${escape(line.t)}</q><span class="hv-by">${view.who ? "" : `${escape(nameOf(line.w))} · `}${figures(pair)}</span>${playButton(key, line)}</li>`;
      }).join("")}</ol>` : ""}
      ${rest.length > 4 ? `<button type="button" class="more" data-hv="lines">${view.allLines ? "Show fewer lines" : "Show more lines"}</button>` : ""}`;
  }

  function lineup(speakers, shift) {
    const {escape, number, percent} = ctx;
    return `<ul class="hv-cast">${speakers.map(([who, [shown, heard]]) => {
      const best = rankLines(lineTotals(ctx.lineDays, ctx.activity.lines, who), "heard")[0];
      const move = shift && who in shift ? shift[who] : null;
      const moved = move === null || Math.abs(move) < 1 ? "" : `<span class="change ${move > 0 ? "up" : "down"}">${move > 0 ? "▲" : "▼"} ${Math.abs(move).toFixed(0)} pts</span>`;
      return `<li><button type="button" class="hv-card" data-who="${escape(who)}" aria-label="${escape(nameOf(who))}: ${number.format(shown)} lines shown, ${percent(heard, shown)}% heard. Show her lines">
        <span class="hv-face">${face(who)}<strong>${escape(nameOf(who))}</strong></span>
        <span class="hv-card-figures"><b>${number.format(shown)}</b> lines ${moved}</span>
        <span class="hv-heard"><span class="bar-track"><i class="bar-fill" style="--length:${percent(heard, shown)}%"></i></span><small>${percent(heard, shown)}% heard</small></span>
        ${best ? `<q class="hv-signature">${escape(ctx.activity.lines[best[0]].t)}</q>` : ""}
      </button></li>`;
    }).join("")}</ul>`;
  }

  function table(speakers, silent) {
    const {escape, number, percent} = ctx;
    return `<div class="table-wrap"><table>
        <thead><tr><th scope="col">Speaker</th><th scope="col">Lines shown</th><th scope="col">Audio starts</th><th scope="col">Heard</th></tr></thead>
        <tbody>${speakers.map(([who, [lines, plays]]) => `<tr><th scope="row">${escape(nameOf(who))}</th>
          <td>${number.format(lines)}</td><td>${number.format(plays)}</td><td>${lines ? `${percent(plays, lines)}%` : "—"}</td></tr>`).join("")}
          ${silent ? `<tr class="quiet-row"><th scope="row">Lines with no speaker</th><td>${number.format(silent[0])}</td><td>${number.format(silent[1])}</td><td>${silent[0] ? `${percent(silent[1], silent[0])}%` : "—"}</td></tr>` : ""}</tbody>
      </table></div>`;
  }

  function draw() {
    const {activity, days, before, lineDays, escape, number, percent, get} = ctx;
    const dated = ctx.datedDays, start = dated[0].date, end = dated[dated.length - 1].date;
    get("voice-dek").textContent = !activity.voiceSince || end < activity.voiceSince ? "Dialogue records are unavailable for these dates"
      : start < activity.voiceSince ? `Dialogue records begin ${ctx.dayLabel(activity.voiceSince)}` : "Lines put in front of captains, and the ones they played";
    const cast = speakerTotals(days), silent = cast[""];
    const speakers = Object.entries(cast).filter(([who]) => who).sort((a, b) => b[1][0] - a[1][0]);
    if (view.who && !cast[view.who]) view.who = null;
    const shift = shareShift(cast, before && speakerTotals(before));
    const [shown, heard] = view.who ? cast[view.who] : [days.reduce((sum, day) => sum + day.shown, 0), days.reduce((sum, day) => sum + day.heard, 0)];
    const ranked = rankLines(lineTotals(lineDays, activity.lines, view.who), view.list);
    const notes = view.who ? [] : notebook(speakers, shift, dated, activity.hosts && activity.hosts.voices);
    const hourNote = ctx.hour !== null ? `<p class="chart-note">The quoted lines follow the dates${ctx.weekday ? " and weekday" : ""} chosen, not the hour: lines are counted by day.</p>` : "";

    get("voice-body").innerHTML = !shown && !speakers.length ? `<p class="empty">No line was shown in these dates${ctx.clockFiltered ? " and hours" : ""}.</p>` : `
      ${view.who ? `<div class="detail-head hv-head"><button type="button" class="back" data-hv="all">All voices</button>
        <span class="hv-head-face">${face(view.who)}</span><strong>${escape(nameOf(view.who))}</strong></div>` : ""}
      <div class="card-tools hv-tools">
        <div class="segmented" id="hv-list" role="group" aria-label="Which lines to quote">${Object.entries(VOICE_LISTS).map(([key, {label}]) =>
          `<button type="button" data-list="${key}" aria-pressed="${view.list === key}">${label}</button>`).join("")}</div>
        ${view.who ? "" : `<div class="chips hv-chips" role="group" aria-label="Show one speaker">${speakers.slice(0, 8).map(([who, [lines]]) =>
          `<button type="button" class="chip" data-who="${escape(who)}">${escape(nameOf(who))}<span>${number.format(lines)}</span></button>`).join("")}</div>`}
      </div>
      <dl class="trio">
        <div><dt>Lines shown</dt><dd>${number.format(shown)}</dd></div>
        <div><dt>Played</dt><dd>${number.format(heard)}</dd></div>
        <div><dt>Heard</dt><dd>${shown ? `${(heard / shown * 100).toFixed(1)}%` : "—"}</dd></div>
      </dl>
      ${quotes(ranked)}
      ${hourNote}
      ${notes.length ? `<aside class="hv-notebook" aria-label="From Tilly’s notebook"><h3>From Tilly’s notebook</h3><ul>${notes.map(note =>
        `<li>${escape(fill(activity.voiceNotes[note.kind] || "", {name: nameOf(note.who), hour: note.hour === undefined ? "" : ctx.hourLabel(note.hour)}))}</li>`).join("")}</ul></aside>` : ""}
      ${view.who || !speakers.length ? "" : `<h3 class="hv-subhead">The cast</h3>${lineup(speakers, shift)}`}
      ${speakers.length ? `<button type="button" class="more" data-hv="numbers" aria-expanded="${view.numbers}">${view.numbers ? "Hide the numbers" : "Show the numbers"}</button>
        ${view.numbers ? table(view.who ? speakers.filter(([who]) => who === view.who) : speakers, view.who ? null : silent) : ""}` : ""}`;
  }

  function stop() {
    player.pause();
    playing = null;
  }

  function play(key) {
    const line = ctx.activity.lines[key];
    if (playing === key || !line || !line.a) {
      stop();
    } else {
      player.src = line.a;
      playing = key;
      player.play().catch(error => {
        console.error("Voices of the harbor: the recording would not play.", line.a, error);
        playing = null;
        draw();
      });
    }
    draw();
  }

  player.addEventListener("ended", () => { playing = null; if (ctx) draw(); });

  document.addEventListener("click", event => {
    const body = document.getElementById("voice-body");
    if (!ctx || !body || !body.contains(event.target)) return;
    const button = event.target.closest("button");
    if (!button) return;
    const focusAgain = selector => { const again = body.querySelector(selector); if (again) again.focus({preventScroll: true}); };
    if (button.dataset.play !== undefined) {
      play(button.dataset.play);
      focusAgain(`[data-play="${CSS.escape(button.dataset.play)}"]`);
    } else if (button.dataset.list) {
      view.list = button.dataset.list;
      view.allLines = false;
      draw();
      focusAgain(`[data-list="${button.dataset.list}"]`);
    } else if (button.dataset.who !== undefined) {
      view.who = button.dataset.who;
      view.allLines = false;
      stop();
      draw();
      focusAgain(".hv-head .back");
      document.getElementById("voices-chapter").querySelector(".card").scrollIntoView({behavior: "smooth", block: "start"});
    } else if (button.dataset.hv === "all") {
      const was = view.who;
      view.who = null;
      stop();
      draw();
      focusAgain(`.hv-card[data-who="${CSS.escape(was)}"]`);
    } else if (button.dataset.hv === "lines") {
      view.allLines = !view.allLines;
      draw();
      focusAgain('[data-hv="lines"]');
    } else if (button.dataset.hv === "numbers") {
      view.numbers = !view.numbers;
      draw();
      focusAgain('[data-hv="numbers"]');
    }
  });

  /* The cast's pictures arrive after the figures (/api/info): draw again once they are in. */
  window.addEventListener("harbor-cast", () => { for (const who of Object.keys(faces)) if (!faces[who]) delete faces[who]; if (ctx) draw(); });

  return {
    render(context) {
      if (ctx && context.activity !== ctx.activity) { stop(); for (const who of Object.keys(faces)) delete faces[who]; }
      ctx = context;
      draw();
    },
  };
})();
