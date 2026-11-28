"use strict";

const TableMotion = {
  viewport(width,height) {
    const scale=Math.min(Math.max(1,width)/1000,Math.max(1,height)/600);
    return {width:1000*scale,height:600*scale,left:(width-1000*scale)/2,top:(height-600*scale)/2};
  },
  validate(network) {
    if (!network?.nodes || !network?.ports || !Array.isArray(network.edges)) throw new Error('Sea routes require nodes, ports and edges');
    const keys = new Set([...Object.keys(network.nodes), ...Object.keys(network.ports)]);
    for (const [name, point] of Object.entries(network.nodes)) {
      if (!Array.isArray(point) || point.length !== 2 || !point.every(Number.isFinite)) throw new Error('Invalid sea waypoint: ' + name);
    }
    for (const edge of network.edges) {
      if (!Array.isArray(edge) || edge.length !== 2 || edge.some(key => !keys.has(key))) throw new Error('Invalid sea route edge: ' + edge);
    }
    for (const [port, node] of Object.entries(network.ports)) {
      if (!network.nodes[node]) throw new Error('Invalid harbour approach: ' + port);
    }
    return network;
  },
  plan(network, ports, from, to) {
    if (!network || !network.ports[from] || !network.ports[to] || !ports[from] || !ports[to]) return null;
    const points = Object.fromEntries(Object.entries(network.nodes).map(([id, [lon, lat]]) => [id, {x:(lon-85)*20, y:(35-lat)*600/45}]));
    for (const key of Object.keys(network.ports)) if (ports[key]) points[key] = {x:ports[key].x,y:ports[key].y};
    const links = new Map(Object.keys(points).map(key => [key, new Set()]));
    const edges = [...network.edges, ...Object.entries(network.ports)];
    for (const [a,b] of edges) {
      if (links.has(a) && links.has(b)) { links.get(a).add(b); links.get(b).add(a); }
    }
    const distance = new Map([[from,0]]), previous = new Map(), pending = new Set(links.keys());
    while (pending.size) {
      let closest = null;
      for (const key of pending) if (closest === null || (distance.get(key) ?? Infinity) < (distance.get(closest) ?? Infinity)) closest = key;
      if (!Number.isFinite(distance.get(closest))) break;
      pending.delete(closest);
      if (closest === to) break;
      for (const next of links.get(closest)) {
        const a = points[closest], b = points[next];
        const value = distance.get(closest) + Math.hypot(a.x-b.x,a.y-b.y);
        if (value < (distance.get(next) ?? Infinity)) { distance.set(next,value); previous.set(next,closest); }
      }
    }
    if (!distance.has(to)) return null;
    const keys = [to];
    while (keys[0] !== from) keys.unshift(previous.get(keys[0]));
    return {...this.course(keys.map(key=>points[key])), keys};
  },
  course(waypoints) {
    const points = [waypoints[0]];
    for (let i=1;i<waypoints.length-1;i++) {
      const a=waypoints[i-1], b=waypoints[i], c=waypoints[i+1];
      const before=Math.hypot(a.x-b.x,a.y-b.y), after=Math.hypot(c.x-b.x,c.y-b.y);
      const radius=Math.min(10,before*.2,after*.2);
      if (!radius) { points.push(b); continue; }
      const enter={x:b.x+(a.x-b.x)*radius/before,y:b.y+(a.y-b.y)*radius/before};
      const exit={x:b.x+(c.x-b.x)*radius/after,y:b.y+(c.y-b.y)*radius/after};
      points.push(enter);
      for(let step=1;step<=12;step++) {
        const t=step/12,u=1-t;
        points.push({x:u*u*enter.x+2*u*t*b.x+t*t*exit.x,y:u*u*enter.y+2*u*t*b.y+t*t*exit.y});
      }
    }
    points.push(waypoints[waypoints.length-1]);
    let length=0;
    const stops=points.map((p,i)=> { if(i) length+=Math.hypot(p.x-points[i-1].x,p.y-points[i-1].y);return length; });
    return {points,stops,length,path:points.map((p,i)=>`${i?'L':'M'}${p.x} ${p.y}`).join(' ')};
  },
  frame(course) {
    const xs=course.points.map(p=>p.x),ys=course.points.map(p=>p.y);
    const left=Math.min(...xs),right=Math.max(...xs),top=Math.min(...ys),bottom=Math.max(...ys);
    return {cx:(left+right)/2,cy:(top+bottom)/2,zoom:Math.max(1,Math.min(2,1000/(right-left+200),600/(bottom-top+130)))};
  },
  shot(kind, course, port) {
    return {
      level: kind === 'voyage' && course ? 'voyage' : port ? 'port' : 'world',
      focus: port ? {x:port.x,y:port.y} : {x:500,y:300},
      overview: course ? this.frame(course) : {cx:500,cy:300,zoom:1}
    };
  },
  formation(ships) {
    if (!Array.isArray(ships)) return [];
    const count=ships.length, columns=Math.min(5,count), spacing=Math.min(42,180/Math.max(1,columns));
    const rows=Math.ceil(count/Math.max(1,columns));
    return ships.map((ship,index)=>{
      const row=Math.floor(index/columns), inRow=Math.min(columns,count-row*columns);
      return {x:(index%columns-(inRow-1)/2)*spacing,y:(row-(rows-1)/2)*42};
    });
  },
  bloom(progress, reduced = false) {
    if (reduced) return 0;
    return this.progress((progress-.06)*100,20)*(1-this.progress((progress-.8)*100,20));
  },
  encounter(orders, progress, reduced = false) {
    const t = reduced ? 1 : Math.max(0, Math.min(1, progress));
    if (orders === 'run') return {
      ours: {x: -45 - 95 * t, y: 15 + 45 * t, angle: -25 - 35 * t},
      pirates: {x: 145 - 35 * t, y: -75 + 20 * t, angle: -30}
    };
    if (orders === 'fight') return {
      ours: {x: -45 + 50 * t, y: 15 - 35 * t, angle: -25 + 55 * t},
      pirates: {x: 145 - 75 * t, y: -75 + 45 * t, angle: -30}
    };
    return {ours: {x: -45, y: 15, angle: -25}, pirates: {x: 145, y: -75, angle: -30}};
  },
  camera(shot, course, progress, reduced = false) {
    const mix = (a,b,t) => a+(b-a)*t;
    if (shot.level !== 'voyage' || !course) {
      return {cx:shot.focus.x,cy:shot.focus.y,zoom:shot.level === 'port' ? 1.55 : 1};
    }
    if (reduced) return shot.overview;
    const point=this.sample(course,progress);
    const enter=this.progress(progress*100,22), leave=this.progress((progress-.78)*100,22);
    const wide=shot.overview;
    const tracking={cx:mix(wide.cx,point.x,enter),cy:mix(wide.cy,point.y,enter),zoom:mix(wide.zoom,2.25,enter)};
    const destination=course.points[course.points.length-1];
    return {cx:mix(tracking.cx,destination.x,leave),cy:mix(tracking.cy,destination.y,leave),zoom:mix(tracking.zoom,1.55,leave)};
  },
  focusRight(shot, course, reduced = false) {
    // Compose a sailing shot at its midpoint so captions never swap sides in flight.
    const frame=this.camera(shot,course,.5,reduced);
    const target=shot.level==='voyage' && course ? this.sample(course,.5) : shot.focus;
    const offset=Math.min(0,Math.max(1000-1000*frame.zoom,500-frame.cx*frame.zoom));
    return offset+target.x*frame.zoom>620;
  },
  progress(elapsed, duration, reduced = false) {
    if (reduced) return 1;
    const t = Math.max(0, Math.min(1, elapsed / Math.max(1, duration)));
    return t * t * (3 - 2 * t);
  },
  duration(length) {
    return Math.max(6500,Math.min(16000,3000+length*10));
  },
  sample(course, progress) {
    const distance=Math.max(0,Math.min(1,progress))*course.length;
    let index=1;
    while(index<course.stops.length-1 && course.stops[index]<distance) index++;
    const a=course.points[index-1],b=course.points[index];
    const span=course.stops[index]-course.stops[index-1];
    const t=span ? (distance-course.stops[index-1])/span : 0;
    return {
      x:a.x+(b.x-a.x)*t,
      y:a.y+(b.y-a.y)*t,
      angle:Math.atan2(b.y-a.y,b.x-a.x)*180/Math.PI+90
    };
  }
};
if (typeof module !== 'undefined') module.exports = TableMotion;
