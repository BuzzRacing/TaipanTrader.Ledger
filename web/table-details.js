"use strict";

const TableDetails = {
  stormLosses(report) {
    const cargo = Array.isArray(report?.cargo) ? report.cargo.filter(item =>
      typeof item.good === 'string' && Number.isFinite(item.qty) && item.qty > 0) : [];
    const count = value => Number.isInteger(value) && value >= 0 ? value : null;
    return {cargo, guns: count(report?.guns_lost), cannons: count(report?.cannons_lost)};
  },
  aftermath(report) {
    if (!Array.isArray(report?.ships) || !report.ships.length) return null;
    const ships=report.ships.filter(s=>typeof s.type==='string' && typeof s.name==='string' && typeof s.lost==='boolean' && [s.hull0,s.hull1,s.max].every(Number.isFinite) && s.max>0 && s.hull0>=0 && s.hull1>=0)
      .map(s=>({...s,before:Math.min(1,s.hull0/s.max),after:s.lost?0:Math.min(1,s.hull1/s.max)}));
    if (ships.length!==report.ships.length) return null;
    return {ships,lost:ships.filter(s=>s.lost).length,survivors:ships.filter(s=>!s.lost).length};
  },
  pirates(scene) {
    if (!['pirate-approach','battle'].includes(scene?.kind) || !['pirates','lord'].includes(scene.report?.kind)) return null;
    const count=scene.kind==='pirate-approach' ? scene.report.n ?? scene.report.left : scene.report.left ?? scene.report.n;
    return {count:Number.isInteger(count)&&count>=0?count:null,orders:['fight','run'].includes(scene.orders || scene.report.orders)?scene.orders || scene.report.orders:null};
  },
  weatherArt(items,level,region) {
    if (!Number.isInteger(level) || level<0 || level>3) return null;
    const tags=item=>(item.g || []).flatMap(tag=>String(tag).split(/[\s,]+/));
    const all=items.filter(item=>item.t==='image' && tags(item).includes('weather-'+['calm','fair','squalls','typhoon'][level]));
    const regional=all.filter(item=>tags(item).includes('region-'+region));
    const candidates=regional.length ? regional : all.filter(item=>!tags(item).some(tag=>tag.startsWith('region-')));
    return candidates.find(item=>item.p) || candidates[0] || null;
  },
  activity(scene) {
    if (scene?.kind === 'customs' && scene.report?.status === 'declare') return {kind:'inspection',label:'Customs inspection'};
    if (scene?.kind !== 'trade') return null;
    if (scene.type === 'ship' && typeof scene.ship==='string') return {kind:'launch',ship:scene.ship,label:'New ship joins the fleet'};
    if (['contract_taken','contract_done'].includes(scene.type) && scene.commission && typeof scene.commission.port==='string') {
      return {kind:'commission',dest:scene.commission.port,label:scene.type==='contract_done'?'Commission completed':'Commission accepted'};
    }
    const receipt=this.receipt(scene);
    if (receipt) return {kind:'cargo',toShip:receipt.buying,label:receipt.buying?'Loading cargo':'Unloading cargo',receipt};
    if (scene.type === 'repair') return {kind:'repair',label:'Shipyard at work'};
    const bank=scene.bank;
    if (scene.type === 'bank' && Array.isArray(bank) && bank.length===2 && bank.every(Number.isFinite) && bank[0]!==bank[1]) {
      return {kind:'silver',toShip:bank[1]<bank[0],label:bank[1]>bank[0]?'Silver to the bank':'Silver aboard'};
    }
    return null;
  },
  activityProgress(elapsed,index,reduced=false) {
    if (reduced) return 1;
    return Math.max(0,Math.min(1,(elapsed-index*550)/3000));
  },
  passage(scene) {
    const source = scene?.passage;
    if (!source || !['departure','voyage'].includes(scene.kind)) return null;
    const nonnegative = value => Number.isFinite(value) && value >= 0;
    const m = source.manifest;
    return {
      sea: Number.isInteger(source.sea) && source.sea >= 0 && source.sea <= 3 ? source.sea : null,
      orders: ['run','fight'].includes(source.orders) ? source.orders : null,
      protect: nonnegative(source.protect) ? Math.floor(source.protect) : null,
      weather: source.weather && typeof source.weather === 'object' && !Array.isArray(source.weather)
        && Object.values(source.weather).every(value => Number.isInteger(value) && value >= 0 && value <= 3) ? {...source.weather} : null,
      manifest: m && ['ships','used','capacity','guns','cannons','hull'].every(key => nonnegative(m[key])) ? {
        ...m, hull: Math.min(100,m.hull),
        cargo: Object.entries(m.cargo || {}).filter(([,qty]) => nonnegative(qty) && qty > 0)
      } : null
    };
  },
  receipt(scene) {
    if (scene?.kind !== 'trade' || !['buy','sell'].includes(scene.type)) return null;
    if (typeof scene.good !== 'string' || !Number.isFinite(scene.qty) || scene.qty <= 0 || !Number.isFinite(scene.total) || scene.total < 0) return null;
    const cash = Array.isArray(scene.cash) && scene.cash.length === 2 && scene.cash.every(Number.isFinite) ? scene.cash : null;
    return { good:scene.good, quantity:scene.qty, total:scene.total, buying:scene.type === 'buy',
      cashAfter:cash ? cash[1] : null, delta:cash ? cash[1]-cash[0] : null };
  }
};
if (typeof module !== 'undefined') module.exports = TableDetails;
