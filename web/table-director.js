"use strict";

const TABLE_HOLD = 5000;
const QUICK_SCENES = new Set(['host', 'departure', 'voyage', 'landfall', 'arrival', 'port-visit', 'trade', 'news', 'return']);

class TableDirector {
  constructor(show, clock = () => Date.now()) {
    this.show = show; this.clock = clock; this.reset(null);
  }
  reset(game) {
    this.game = game; this.cursor = null; this.queue = []; this.current = null; this.group = null;
    this.seen = new Set(); this.news = new Set(); this.last = null; this.until = 0;
    this.paused = false; this.linger = false; this.serial = 0; this.travel = null;
    this.hidden = false; this.deliveryMode = false; this.deliveryLevel = null;
    this.eventNumber = null; this.catchUp = 0; this.gap = false; this.recovering = false;
    this.campaignYear = null; this.pendingChapter = null;
  }
  enqueue(key, beats, priority = 2, category = '') {
    if (!beats.length || this.seen.has(key)) return;
    this.seen.add(key);
    if (this.seen.size > 2000) this.seen.delete(this.seen.values().next().value);
    const created = this.clock();
    const scenes = beats.map((b, i) => ({ ...b, key: key + ':' + i, sequence: key, beatIndex: i, beatCount: beats.length,
      priority, created, quick: QUICK_SCENES.has(b.kind),
      duration: b.duration || (QUICK_SCENES.has(b.kind) ? TABLE_HOLD :
        Math.min(TABLE_HOLD, Math.max(3400, 1600 + (b.text || '').length * 40))) }));
    if (category.startsWith('round:')) this.queue = this.queue.filter(g => g.category !== category);
    if (this.current?.kind === 'chapter' && priority >= 6) this.until = 0;
    if (priority >= 8 && this.group && this.group.priority < 6 && this.group.n == null) {
      this.group.scenes = []; this.until = 0; this.linger = false;
      this.queue = this.queue.filter(g => g.n != null || g.priority >= 6);
    }
    this.queue.push({ key, scenes, priority, category, created, n: this.eventNumber, serial: ++this.serial });
    // Core story sequences keep their chronology; bulletins and routine receipts wait for the stage.
    this.queue.sort((a, b) => Number(b.n != null) - Number(a.n != null) ||
      (a.n != null || (a.priority >= 6 && b.priority >= 6) ? a.serial - b.serial : b.priority - a.priority || a.serial - b.serial));
    if (this.queue.length > 20) this.queue = this.queue.filter((g, i) => g.n != null || g.priority >= 6 || i < 12);
  }
  host(key, base, line, mood = 'host') {
    return { ...base, kind: 'host', hostKey: key, who: 'gamemaster', mood,
      text: line?.text || '', clips: line?.clip ? [line.clip] : [], hostLine: line };
  }
  customs(report, base, clips = [], text = '', bridge = null) {
    const root = 'customs:' + base.pid + ':' + report.turn + ':' + report.port;
    const common = { ...base, port: report.port, report, who: report.officer || 'officer_' + report.port };
    if (report.status !== 'verdict') {
      this.enqueue(root + ':welcome', [{ ...common, kind: 'customs', text: report.welcome, mood: 'speaking', clips }], 6);
      return;
    }
    const r = report.result || {};
    const bought = (r.lines || []).some(l => l.units && !l.back);
    const mood = r.caught ? 'angry' : 'happy', ruling = r.caught ? 'caught' : bought ? 'buyout' : 'tax';
    this.enqueue(root + ':verdict', [
      { ...common, kind: 'customs', phase: 'verdict', text: report.line || text, mood, ruling, clips },
      { ...common, kind: 'reckoning', source: 'customs', mood, ruling, text: '', duration: 6500 },
      { ...this.host('gm.return', common, bridge, 'sly'), kind: 'return', duration: 5000 }
    ], 7);
  }
  storm(report, base, voice = {}) {
    const root = 'storm:' + base.pid + ':' + report.turn + ':' + report.id;
    const common = { ...base, report, who: 'narrator', mood: 'storm', voice };
    this.enqueue(root, [
      { ...common, kind: 'storm', textKey: report.lines?.open, clips: voice.storm?.open ? [voice.storm.open] : [] },
      { ...common, kind: 'reckoning', source: 'storm', textKey: report.lines?.close,
        clips: voice.storm?.close ? [voice.storm.close] : [], duration: 6500 },
      ...(Array.isArray(report.ships) && report.ships.length ? [
        { ...common, kind: 'storm-aftermath', port: report.landing?.port || base.port,
          focus: base.focus && {...base.focus, port: report.landing?.port || base.port}, text: '', duration: 5000 }
      ] : [])
    ], 10);
  }
  robbery(report, base, voice = {}) {
    const line=voice.robbery;
    this.enqueue('robbery:'+base.pid+':'+report.turn+':'+report.id,[{...base,kind:'robbery',port:report.port,
      who:'thieves',mood:'sly',report,text:line?.text || '',clips:line?.clip?[line.clip]:[],duration:7000}],8);
  }
  promotion(report, base, voice = {}) {
    if (!report?.title || report.kind==='tier') return;
    const common={...base,port:report.port || base.port,report,who:'mayor',mood:'happy',voice};
    this.enqueue('promotion:'+base.pid+':'+report.id,[
      {...common,kind:'milestone',phase:'rank',text:'',duration:4500},
      {...common,kind:'promotion',text:report.text || ''},
      {...common,kind:'milestone',phase:'commission',text:'',duration:6500}
    ],6);
  }
  battle(report, base, voice, ended = false) {
    const id = ended ? report.id : 'now';
    const frames = report.beat?.frames || [];
    const orders = report.orders || (this.travel?.pid === base.pid && this.travel?.turn === base.turn ? this.travel.passage?.orders : null);
    const travel = this.travel?.pid === base.pid && this.travel?.turn === base.turn ? this.travel : null;
    const encounterRoute = travel?.origin && travel?.dest ? {from:travel.origin, to:travel.dest, voyage:'voyage:' + travel.n} : null;
    const common = { ...base, report, voice, fightId: id, orders, encounterRoute };
    if (report.kind === 'pirates' || report.kind === 'lord') {
      const focus = ended && Array.isArray(report.ships) && report.ships.length ?
        {...base.focus, ships: report.ships.map(s => ({type:s.type, name:s.name, hull:s.hull0}))} : base.focus;
      const approach = {...common,kind:'pirate-approach',who:'bosun',orders,focus,passage:travel?.passage,text:'',duration:4500};
      this.enqueue('pirate-approach:'+base.pid+':'+base.turn, [approach],9);
    }
    const beats = [];
    const cleanEscape = ended && report.outcome==='away' && !frames.some(frame=>frame.moment!=='got_away' && frame.moment!=='sighting');
    (cleanEscape ? [] : frames).forEach((frame, i) => {
      if (frame.moment === 'ship_lost') return;
      const ours = voice.battle?.[id]?.[i], foe = voice.battle_foe?.[id]?.[i];
      const who = ours?.c || 'bosun';
      beats.push({ ...common, kind: 'battle', frame, beat: i, text: frame.say || '', who, mood: frame.mood || 'speaking',
        side: 'left', peer: frame.foe_by, clips: ours ? [ours] : [] });
      if (frame.foe && frame.foe_by) beats.push({ ...common, kind: 'battle', frame, beat: i, text: frame.foe,
        who: frame.foe_by, mood: frame.foe_mood || 'speaking', side: 'right', peer: who, clips: foe ? [foe] : [] });
    });
    if (!beats.length && !ended) beats.push({ ...common, kind: 'battle', who: 'bosun', mood: 'speaking', text: report.tell || '' });
    if (ended) beats.push({ ...common, kind: 'reckoning', source: 'battle', who: 'bosun',
      mood: ['won','ransomed'].includes(report.outcome) ? 'happy' : ['wrecked','plundered'].includes(report.outcome) ? 'angry' : 'speaking', duration: 7000 });
    if (ended && Array.isArray(report.ships) && report.ships.length) {
      beats.push({...common,kind:'battle-aftermath',who:'bosun',text:'',duration:7500});
      if (report.outcome!=='wrecked' && report.ships.some(s=>s.lost===false && s.hull1>0)) {
        beats.push({...common,kind:'battle-homeward',who:'narrator',text:'',duration:5000});
      }
    }
    const root = ended ? 'fight:' + id : 'round:' + base.pid + ':' + base.turn + ':' + report.kind + ':' + report.step;
    if (ended) this.queue = this.queue.filter(g => !g.category.startsWith('round:' + base.pid + ':'));
    this.enqueue(root, beats, 9, ended ? '' : 'round:' + base.pid + ':' + report.kind);
  }
  voyageEndpoint(scene) {
    const next = this.queue[0]?.scenes[0];
    return next?.kind === 'pirate-approach' && next.encounterRoute?.voyage === scene.sequence ? .5 : 1;
  }
  legend(l, base, voice) {
    const root = 'legend:' + base.pid + ':' + l.id + ':' + l.chapter_id + ':' + l.node + ':' + l.step;
    const respondent = (l.beats || []).find(b => b.side === 'right')?.who;
    const beats = (l.beats || []).map((b, i) => ({ ...base, kind: 'legend', who: b.who || l.teller,
      peer: b.side === 'right' ? l.teller : respondent, side: b.side, report: l, beat: i,
      text: b.text, clips: voice.legend?.[i] ? [voice.legend[i]] : [] }));
    this.enqueue(root, beats, 8);
  }
  checkpoint() {
    const pending = [this.group, ...this.queue].find(g => g?.n != null);
    return pending ? Math.min(this.cursor, pending.n - 1) : this.cursor;
  }
  updateCatchUp() {
    if (!this.deliveryMode) return;
    const queued = this.queue.reduce((ms, g) => ms + g.scenes.reduce((sum, s) => sum + s.duration, 0), 0);
    const estimate = queued + (this.group?.scenes.reduce((ms, s) => ms + s.duration, 0) || 0);
    this.catchUp = estimate > 90000 || (this.catchUp === 2 && estimate > 45000) ? 2 :
      estimate > 30000 || (this.catchUp && estimate > 15000) ? 1 : 0;
  }
  ingest(feed) {
    const delivery = feed.delivery;
    if (feed.game_id !== this.game || (delivery && feed.level !== this.deliveryLevel)) {
      const {hidden, paused, pausedAt, current} = this;
      this.reset(feed.game_id);
      this.hidden = hidden;
      this.paused = paused;
      this.pausedAt = pausedAt;
      this.deliveryLevel = feed.level;
      if (current) this.show(null);
    }
    this.deliveryMode = Boolean(delivery);
    const s = feed.state, p = feed.focus, events = feed.events || [];
    if (!s) return;
    const initial = this.cursor === null;
    if (delivery) {
      this.cursor = delivery.from;
      this.gap ||= delivery.gap;
    }
    const base = { pid: p?.id, port: p?.port, turn: s.turn, focus: p, state: s, host: feed.host || {}, voice: feed.voice || {} };
    const year = feed.campaign?.year;
    if (Number.isInteger(year) && s.phase === 'port') {
      if (this.campaignYear !== null && year > this.campaignYear) {
        this.pendingChapter = {...base, kind:'chapter', year, port:null, duration:3400};
      }
      this.campaignYear = year;
    } else if (!feed.campaign || s.phase === 'ended') {
      this.pendingChapter = null;
      this.campaignYear = null;
    }
    const top = events.reduce((n, e) => Math.max(n, e.n), 0);
    if (initial && !delivery) {
      for (const f of p?.fights || []) this.seen.add('fight:' + f.id);
    }
    if (delivery || !initial) for (const e of events) {
      if (e.n <= this.cursor) continue;
      this.eventNumber = delivery ? e.n : null;
      const type = e.type, report = e.report;
      const shot = { ...base, pid: e.pid, turn: e.turn, port: e.port || p?.port, date: e.date,
        state: { ...s, turn: e.turn, date: e.date || s.date },
        focus: e.focus || (p && { ...p, port: e.port || p.port, ships: e.ships || p.ships }), voice: e.voice || {} };
      if (type === 'sailed') {
        this.travel = e;
        shot.focus = { ...shot.focus, port: e.origin };
        shot.passage = e.passage;
        shot.fleetSnapshot = e.focus?.ships || e.ships || [];
        this.enqueue('voyage:' + e.n, [
          ...(e.visit ? [{...shot, kind: 'port-visit', report: e.visit, port: e.origin, who: 'bosun'}] : []),
          { ...this.host('gm.departure', shot, e.bridge, 'sly'), kind: 'departure', port: e.origin, dest: e.dest },
          { ...shot, kind: 'voyage', from: e.origin, port: e.dest, who: 'narrator', mood: 'voyage', sea: e.sea,
            text: e.narration?.text || '', clips: e.narration?.clip ? [e.narration.clip] : [], duration: 6500 }
        ], 7);
      } else if (type === 'arrived') {
        const origin = this.travel?.pid === e.pid && this.travel?.dest === shot.port ? this.travel.origin : null;
        this.enqueue('arrival:' + e.n, [
          { ...this.host('gm.arrival', shot, e.bridge), kind: 'landfall', from: origin },
          { ...shot, kind: 'arrival', who: 'mayor', mood: 'happy', text: e.welcome || '', clips: e.clips || [], duration: 7500 }
        ], 7);
      } else if (type === 'customs_open' && report) this.customs(report, shot, e.clips || []);
      else if (type === 'customs_declare' && report) this.customs(report, shot, e.clips || [], e.text, e.bridge);
      else if (type === 'storm_report' && report) this.storm(report, shot, e.voice || {});
      else if (type === 'battle_result' && report) this.battle(report, shot, e.voice || {}, true);
      else if (type === 'robbery_story' && report) this.robbery(report,shot,e.voice || (p?.robbery?.id===report.id && p.robbery.turn===report.turn ? feed.voice : {}) || {});
      else if (type === 'legend_story' && report) this.legend(report, shot, e.voice || {});
      else if (type==='promotion' && e.milestone) this.promotion(e.milestone,shot,p?.promotion?.id===e.milestone.id?feed.voice:{});
      else if (type==='estate' && e.milestone) this.enqueue('estate:'+e.n,[
        {...shot,kind:'milestone',phase:'estate',report:e.milestone,who:'mayor',mood:'happy',text:'',duration:5000},
        {...shot,kind:'milestone',phase:'estate-summary',report:e.milestone,who:'mayor',mood:'happy',text:'',duration:6500}
      ],6);
      else if (['estate','promotion'].includes(type)) continue;
      else if (!['sail','stay','battle','round','storm','legend','won','ransom','retreat','broke_off','paid','offcourse','ship_lost'].includes(type)) {
        this.enqueue('event:' + e.n, [{ ...shot, ...e, kind: 'trade', text: e.text,
          mood: ['sell','promotion','promoted'].includes(type) ? 'happy' : 'speaking', duration: 6500 }], ['shipwreck','seized'].includes(type) ? 9 : 2);
      }
    }
    this.eventNumber = null;
    this.cursor = delivery ? delivery.through : Math.max(this.cursor || 0, top);
    this.recovering = Boolean(delivery?.more);
    if (delivery?.more) {
      this.updateCatchUp();
      return;
    }
    if (p) {
      const outstanding = p.storm || p.battle || p.legend || p.robbery || p.jail?.jail || p.jail?.plea;
      if (p.storm) this.storm(p.storm, base, feed.voice || {});
      if (!delivery && !initial) for (const f of p.fights || []) this.battle(f, base, feed.voice || {}, true);
      if (!p.storm && p.battle) this.battle(p.battle, base, feed.voice || {});
      if (!p.storm && !p.battle && !p.legend && p.robbery) this.robbery(p.robbery,base,feed.voice || {});
      if (!outstanding && p.customs) this.customs(p.customs, base, feed.voice?.customs?.filter(Boolean) || [], '', feed.host?.['gm.return']);
      if (!p.storm && !p.battle && p.legend) {
        this.legend(p.legend, base, feed.voice || {});
      } else if (!outstanding && p.promotion) this.promotion(p.promotion,base,feed.voice || {});
      else if (!p.storm && !p.battle && (p.jail?.jail || p.jail?.plea)) {
        const j = p.jail.jail || p.jail.plea, beats = [];
        for (const key of j.fresh ? ['caught','warden'] : ['warden']) {
          const line = feed.voice?.jail?.[key];
          if (line?.text) beats.push({ ...base, kind:'jail', who:line.clip?.c || (key === 'caught' ? j.by || 'mayor' : j.warden),
            report:p.jail, text:line.text, clips:line.clip ? [line.clip] : [] });
        }
        beats.push({ ...base, kind:'reckoning', source:'jail', who:j.warden || 'warden_' + p.port, report:p.jail, duration:6500 });
        this.enqueue('jail:' + s.turn + ':' + p.port + ':' + j.since + ':' + Boolean(j.fresh), beats, 8);
      }
    }
    (s.news || []).slice().reverse().forEach(text => {
      if (!initial && !this.news.has(text)) {
        const clip = s.voice?.news?.[s.news.indexOf(text)];
        this.enqueue('news:' + text, [{ ...base, kind:'news', who:clip?.c || 'crier', text, clips:clip ? [clip] : [] }], 1);
      }
      this.news.add(text);
    });
    if (this.last && this.last.turn !== s.turn && this.pendingChapter?.turn !== s.turn) this.enqueue('month:' + s.turn,
      [this.host('gm.month_open', base, feed.host?.['gm.month_open'])], 3);   // the server draws the line from the whole bank
    this.last = { turn:s.turn, port:p?.port, phase:s.phase };
    this.tick();
  }
  tick() {
    if (this.paused || this.hidden || this.linger || (this.recovering && !this.current)) return;
    if (this.current && this.until > 0) {
      if (this.canAdvance ? !this.canAdvance(this.current, this.until) : this.clock() < this.until) return;
    }
    if (!this.group?.scenes.length) {
      this.queue = this.queue.filter(g => g.n != null || g.priority >= 6 || this.clock() - g.created < 45000);
      this.group = this.queue.shift() || null;
    }
    if (!this.group) {
      if (this.pendingChapter) {
        const chapter = this.pendingChapter;
        this.pendingChapter = null;
        if (this.last?.phase === 'port' && this.last.turn - chapter.turn < 12) {
          this.current = {...chapter, key:'chapter:' + chapter.year, quick:true, startedAt:this.clock()};
          this.until = this.current.startedAt + this.current.duration;
          this.show(this.current);
          return;
        }
      }
      if (this.current) { this.current = null; this.until = 0; this.show(null); }
      return;
    }
    this.updateCatchUp();
    if (this.catchUp && this.group.scenes.some(s => !['departure','landfall','return'].includes(s.kind))) {
      this.group.scenes = this.group.scenes.filter(s => !['departure','landfall','return'].includes(s.kind));
    }
    this.current = this.group.scenes.shift();
    this.current.fast = this.catchUp === 2;
    if (this.current.fast && !['arrival', 'port-visit', 'legend'].includes(this.current.kind)) {
      this.current.duration = Math.min(2800, this.current.duration);
    }
    this.current.startedAt = this.clock();
    this.until = this.clock() + this.current.duration;
    this.show(this.current);
  }
  skip() { this.linger = false; this.until = 0; this.tick(); }
  board() { this.queue = []; this.group = null; this.current = null; this.pendingChapter = null; this.until = 0; this.linger = false; this.show(null); }
  hold(field, value) {
    const held = this.paused || this.hidden;
    this[field] = value;
    if (!held && (this.paused || this.hidden)) this.pausedAt = this.clock();
    else if (held && !this.paused && !this.hidden) {
      const elapsed = this.clock() - this.pausedAt;
      this.until += elapsed;
      if (this.current) this.current.startedAt += elapsed;
      this.tick();
    }
  }
  pause() { this.hold('paused', !this.paused); return this.paused; }
  visibility(hidden) { this.hold('hidden', hidden); }
}
if (typeof module !== "undefined") module.exports = TableDirector;
