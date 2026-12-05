"use strict";

const TableMotion = {
  viewport(width,height) {
    const scale=Math.min(Math.max(1,width)/1000,Math.max(1,height)/600);
    return {width:1000*scale,height:600*scale,left:(width-1000*scale)/2,top:(height-600*scale)/2};
  },
  chartTransform(viewWidth, viewHeight, zoom, cx, cy) {
    zoom = Math.max(zoom, viewWidth / 3000, viewHeight / 1800);
    const marginX = (viewWidth - 1000) / 2, marginY = (viewHeight - 600) / 2;
    return {
      zoom,
      x: Math.min(1000 * zoom - marginX, Math.max(1000 + marginX - 2000 * zoom, 500 - cx * zoom)),
      y: Math.min(600 * zoom - marginY, Math.max(600 + marginY - 1200 * zoom, 300 - cy * zoom)),
    };
  },
  fleetTag(fleet, size, chart, obstacles, leaders, previous, blend, sharedAnchor = false) {
    const center = r => ({x:(r.left+r.right)/2,y:(r.top+r.bottom)/2});
    const overlaps = (a,b) => a.left < b.right+5 && a.right > b.left-5 && a.top < b.bottom+5 && a.bottom > b.top-5;
    const edge = (box, toward) => {
      const p = center(box), dx = toward.x-p.x, dy = toward.y-p.y;
      const scale = Math.max(Math.abs(dx)/Math.max(1,p.x-box.left),Math.abs(dy)/Math.max(1,p.y-box.top),1);
      return {x:p.x+dx/scale,y:p.y+dy/scale};
    };
    const crosses = (a,b,c,d) => {
      const side = (p,q,r) => (q.x-p.x)*(r.y-p.y)-(q.y-p.y)*(r.x-p.x);
      return side(a,b,c)*side(a,b,d)<0 && side(c,d,a)*side(c,d,b)<0;
    };
    const crossesBox = (a,b,box) => {
      const corners = [{x:box.left,y:box.top},{x:box.right,y:box.top},{x:box.right,y:box.bottom},{x:box.left,y:box.bottom}];
      return corners.some((p,i)=>crosses(a,b,p,corners[(i+1)%4]));
    };
    const {width:w,height:h} = size;
    const pad = 10;
    if (w+pad*2>chart.width || h+pad*2>chart.height) return null;
    const place = (x,y) => {
      const left=Math.max(pad,Math.min(chart.width-w-pad,x));
      const top=Math.max(pad,Math.min(chart.height-h-pad,y));
      const box={left,top,right:left+w,bottom:top+h};
      if ([fleet,...obstacles].some(r=>overlaps(box,r))) return null;
      const a=edge(box,center(fleet)), b=edge(fleet,center(box));
      if (obstacles.some(r => {
        const atAnchor = sharedAnchor && b.x >= r.left && b.x <= r.right && b.y >= r.top && b.y <= r.bottom;
        return !atAnchor && crossesBox(a,b,r);
      }) || leaders.some(l=>crosses(a,b,l.a,l.b)||crossesBox(l.a,l.b,box))) return null;
      return {box,a,b};
    };
    const {x,y}=center(fleet);
    const offsets=[0,-w*.7,w*.7];
    const candidates = (sharedAnchor ? [26,74,130] : [26]).flatMap(gap => [
      ...offsets.map(dx=>[x-w/2+dx,fleet.top-h-gap]),
      [fleet.left-w-gap,y-h/2], [fleet.right+gap,y-h/2],
      ...offsets.map(dx=>[x-w/2+dx,fleet.bottom+gap]),
    ]);
    let fallback=null;
    for (const [left,top] of candidates) {
      const target=place(left,top);
      if (!target) continue;
      if (!previous) return target;
      fallback ||= target;
      const box=target.box;
      const eased=place(previous.left+(box.left-previous.left)*blend,previous.top+(box.top-previous.top)*blend);
      if (eased) return eased;
    }
    return fallback;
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
  frame(course, viewport) {
    const xs=course.points.map(p=>p.x),ys=course.points.map(p=>p.y);
    const left=Math.min(...xs),right=Math.max(...xs),top=Math.min(...ys),bottom=Math.max(...ys);
    const zoom = viewport
      ? Math.min(2, viewport.viewWidth / (right-left+190), viewport.viewHeight / (bottom-top+160))
      : Math.min(1.65,1000/(right-left+400),600/(bottom-top+240));
    return {cx:(left+right)/2,cy:(top+bottom)/2,zoom};
  },
  shot(kind, course, port) {
    return {
      level: kind === 'voyage' && course ? 'voyage' : port ? 'port' : 'world',
      focus: port ? {x:port.x,y:port.y} : {x:500,y:300},
      overview: course ? this.frame(course) : {cx:500,cy:300,zoom:1}
    };
  },
  formation(ships, maxColumns = 5) {
    if (!Array.isArray(ships)) return [];
    const count=ships.length, columns=Math.min(maxColumns,count), spacing=Math.min(42,180/Math.max(1,columns));
    const rows=Math.ceil(count/Math.max(1,columns));
    return ships.map((ship,index)=>{
      const row=Math.floor(index/columns), inRow=Math.min(columns,count-row*columns);
      return {x:(index%columns-(inRow-1)/2)*spacing,y:(row-(rows-1)/2)*42};
    });
  },
  fleetRepresentatives(ships, classes, minimum = 1) {
    const ordered = [...ships].sort((a,b) => Number(this.isFlagship(b, classes)) - Number(this.isFlagship(a, classes)));
    const byRole = new Set(), byClass = new Set();
    const distinctRoles = [], distinctClasses = [], repeats = [];
    for (const ship of ordered) {
      const role = this.isFlagship(ship, classes) ? 'flagship' : classes[ship.type]?.role || 'trader';
      if (!byRole.has(role)) distinctRoles.push(ship);
      else if (!byClass.has(ship.type)) distinctClasses.push(ship);
      else repeats.push(ship);
      byRole.add(role);
      byClass.add(ship.type);
    }
    return [...distinctRoles, ...distinctClasses, ...repeats].slice(0, Math.max(minimum, Math.ceil(ships.length / 4)));
  },
  isFlagship(ship, classes) {
    return ship.type === 'flagship' || classes[ship.type]?.role === 'flagship';
  },
  singleFile(course, distance, count) {
    const gap = Math.min(50, course.length * .19, course.length * .8 / Math.max(1, count - 1));
    return Array.from({length:count},(_,index)=>{
      const back = distance-index*gap;
      return back < 0 ? null : this.sample(course,back/course.length);
    });
  },
  intercept(course, land) {
    const contact=this.sample(course,.5), frame=this.frame(course);
    const width=1000/frame.zoom, height=600/frame.zoom;
    const left=Math.max(0,Math.min(1000-width,frame.cx-width/2)), top=Math.max(0,Math.min(600-height,frame.cy-height/2));
    const touchesLand = ({x,y}) => land.some(poly=>{
      let inside=false;
      for(let i=0,j=poly.length-1;i<poly.length;j=i++) {
        const a=poly[i], b=poly[j];
        if ((a.y>y)!==(b.y>y) && x < (b.x-a.x)*(y-a.y)/(b.y-a.y)+a.x) inside=!inside;
      }
      return inside;
    });
    const safe = ({x,y}) => {
      const r=Math.min(6,Math.hypot(x-contact.x,y-contact.y)/4);
      return x>=left+12 && x<=left+width-12 && y>=top+12 && y<=top+height-12 &&
        ![[0,0],[r,0],[-r,0],[0,r],[0,-r]].some(([dx,dy])=>touchesLand({x:x+dx,y:y+dy}));
    };
    if (!safe(contact)) return null;
    for (const distance of [145,112,78,50,30]) for (const heading of [-25,15,-55,45,-90,90,-130,135,180]) {
      const angle=heading*Math.PI/180;
      const lane=this.course([{x:contact.x+Math.cos(angle)*distance,y:contact.y+Math.sin(angle)*distance},contact]);
      const steps=Math.ceil(lane.length/2);
      if (Array.from({length:steps+1},(_,i)=>this.sample(lane,i/steps)).every(safe)) return lane;
    }
    return null;
  },
  encounter(course, lane, orders, count, elapsed, duration, reduced = false) {
    const fade = this.progress(elapsed,720,reduced);
    const moving = this.progress(elapsed-360,Math.max(1,duration-930),reduced);
    const start = Math.min(38,lane.length*.19)*Math.max(0,count-1);
    const end = orders==='fight' ? lane.length : lane.length*.72;
    const retreat = orders==='run' ? Math.min(course.length*.36,145)*moving : 0;
    return {ours:course.length*.5+retreat,pirates:start+(end-start)*(orders ? moving : 0),opacity:fade,
      contact:orders==='fight'&&moving>=1};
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
    const tracking={cx:mix(wide.cx,point.x,enter),cy:mix(wide.cy,point.y,enter),zoom:mix(wide.zoom,1.7,enter)};
    const destination=course.points[course.points.length-1];
    return {cx:mix(tracking.cx,destination.x,leave),cy:mix(tracking.cy,destination.y,leave),zoom:mix(tracking.zoom,1.35,leave)};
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
