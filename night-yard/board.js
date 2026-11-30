(() => {
  'use strict';

  const lineNames = ['发车线', '北侧线', '南侧线'];
  const colors = ['#e8bd68', '#db9272', '#8fc2a8', '#8eb6cf', '#bcaccb', '#d7c8a1'];
  const views = new WeakMap();
  const ink = '#213c34';

  function carSwatch(id) {
    return colors[id - 1] || colors[5];
  }

  function wagonBody(id) {
    switch (id) {
      case 1: // Ribbed boxcar, with a sliding center door.
        return `<path d="M8 12 15 7H85L92 12V35H8Z"/>
          <path class="yb-metal-light" d="M11 12H89M11 32H89"/>
          <path class="yb-detail" d="M17 14v16m7-16v16m7-16v16m38-16v16m7-16v16m7-16v16M33 34V13h34v21"/>
          <path class="yb-detail" d="M9 10h82"/>`;
      case 2: // Tapered open hopper with two unloading gates.
        return `<path d="M6 10h88v5l-8 16-9 5H24l-10-6-8-15Z"/>
          <path class="yb-metal-light" d="M9 12h82"/>
          <path class="yb-detail" d="m15 16 7 14m2-14 5 15m47-15-6 15m15-15-6 14M30 33l4 5h7m19-5 4 5h7"/>
          <path class="yb-detail" d="M9 15h82"/>`;
      case 3: // Cylindrical tank wagon, complete with manway and bands.
        return `<path d="M22 10h56a12 12 0 0 1 0 24H22a12 12 0 0 1 0-24Z"/>
          <path d="M42 9V6h13v3m-16-4h20" stroke-linecap="round"/>
          <path class="yb-metal-light" d="M19 14h62"/>
          <path class="yb-detail" d="M25 11v22m4-22v22m43-22v22m4-22v22m-55-2-2 5h12l-2-5m40 0-2 5h12l-2-5"/>
          <path class="yb-detail" d="M19 30h61"/>`;
      case 4: // Covered hopper, sloped roof and sloping ends.
        return `<path d="M8 14 18 8h63l11 6-2 11-10 10H21L10 25Z"/>
          <path d="M24 7V5h13v2m8 0V5h13v2m8 0V5h12v2"/>
          <path class="yb-metal-light" d="M12 14h77"/>
          <path class="yb-detail" d="m17 16 4 12m4-12 4 15m43-15-4 15m14-15-5 13M15 31h71"/>`;
      case 5: // High-sided gondola with external bracing.
        return `<path d="M7 11h86v5l-3 1v17H10V17l-3-1Z"/>
          <path class="yb-metal-light" d="M10 13h80"/>
          <path class="yb-detail" d="M13 17h74M16 18v12l13-12v12m41-12v12l13-12v12M11 31h79"/>
          <path class="yb-detail" d="M12 34h77"/>`;
      default: // Insulated van with a shallow rounded roof and corner ladders.
        return `<path d="M9 13Q13 7 25 7h50q13 0 16 6v22H9Z"/>
          <path class="yb-metal-light" d="M12 13h76"/>
          <path class="yb-detail" d="M17 15v17m7-17v17m52-17v17m7-17v17M18 18h5m-5 5h5m-5 5h5m53-10h6m-6 5h6m-6 5h6M33 32V14h34v18"/>
          <path class="yb-detail" d="M10 32h80"/>`;
    }
  }

  function wagon(id) {
    const number = String(id).padStart(2, '0');
    return `<svg aria-hidden="true" focusable="false" viewBox="0 0 100 48" preserveAspectRatio="none" class="yb-wagon">
      <g stroke="${ink}" stroke-linejoin="round" stroke-width="1.35">
        <g fill="#8f9983"><path d="M1 36h6v-2h86v2h6v3h-6v-1H7v1H1Z"/></g>
        <path fill="#506557" d="M9 34h82v5H9Z"/>
        <g fill="#243e34" stroke="#a3a58d" stroke-width="1.2">
          <circle cx="18" cy="41" r="4.3"/><circle cx="27" cy="41" r="4.3"/>
          <circle cx="73" cy="41" r="4.3"/><circle cx="82" cy="41" r="4.3"/>
        </g>
        <path fill="#657464" d="M12 38h21l-4 4H16Zm55 0h21l-4 4H71Z"/>
        <g fill="${carSwatch(id)}">${wagonBody(id)}</g>
      </g>
      <text class="yb-car-number" x="50" y="29.5" text-anchor="middle" fill="${ink}">${number}</text>
    </svg>`;
  }

  // Build a continuous rail pair from offset centerline samples. The sleepers
  // follow the tangent, including through each turnout.
  function railRoute(start, end, y, trunk, switchStart) {
    const path = [];
    if (y === trunk) {
      path.push({x:0,y}, {x:end,y});
    } else {
      for (let step = 0; step <= 40; step++) {
        const t = step / 40;
        path.push({x:switchStart + (start - switchStart) * t, y:trunk + (y-trunk) * t*t*(3-2*t)});
      }
      path.push({x:end,y});
    }
    const edges = [[],[]];
    const ties = [];
    let distance = 0;
    let nextTie = 4;
    const coord = (x, y) => x.toFixed(1) + ' ' + y.toFixed(1);
    path.forEach((point, i) => {
      const a = path[Math.max(0, i-1)];
      const b = path[Math.min(path.length-1, i+1)];
      const length = Math.hypot(b.x-a.x, b.y-a.y);
      const nx = -(b.y-a.y) / length;
      const ny = (b.x-a.x) / length;
      [-1,1].forEach((sign, side) => {
        edges[side].push((i ? 'L' : 'M') + coord(point.x + 2.8*nx*sign, point.y + 2.8*ny*sign));
      });
      if (!i) return;
      const dx = point.x-a.x, dy = point.y-a.y;
      const segment = Math.hypot(dx,dy);
      while (nextTie <= distance + segment) {
        const t = (nextTie-distance) / segment;
        const x = a.x+dx*t, sy = a.y+dy*t;
        ties.push('M'+coord(x+dy/segment*5.4,sy-dx/segment*5.4)+'L'+coord(x-dy/segment*5.4,sy+dx/segment*5.4));
        nextTie += 10.5;
      }
      distance += segment;
    });
    return {ties:ties.join(''),rails:edges.map(edge=>edge.join('')).join('')};
  }

  function geometry(width, tracks) {
    const compact = width < 480;
    const left = Math.max(40,Math.min(width * (compact ? .18 : .216), 163));
    const end = width - (compact ? 14 : 30);
    const slotsVisible = compact ? Math.max(4, ...tracks.map(cars=>cars.length)) : 5;
    const slot = Math.min((end-left-8)/slotsVisible, compact ? 78 : 100);
    const artHeight = Math.max(34, slot*.48);
    const carTargetHeight = Math.max(44, Math.ceil(artHeight+3));
    const rowHeight = 44 + carTargetHeight + 2;
    const positions = [0,1,2].map(i=>rowHeight + 5 + i*rowHeight);
    // The shorter sidings allow three wagons and finish before the departure line.
    const caps = [end, Math.min(end, left + slot * 4.25), Math.min(end, left + slot * 3.75)];
    return {width, compact, height:positions[2]+16, left, slot, positions, caps, rowHeight, artHeight, carTargetHeight};
  }

  function trackDrawing(g, hint, selection, solved, tracks, capacities) {
    const trunk = g.positions[1];
    const routes = g.positions.map((y,i)=>railRoute(g.left-2,g.caps[i],y,trunk,(i===0 ? .13 : .26)*g.left));
    const ties = routes.map(r=>`<path d="${r.ties}"/>`).join('');
    const rails = routes.map((r,i)=>{
      const accent = hint?.to === i || (selection && selection.from!==i && tracks[i].length+selection.count<=capacities[i]);
      return `<path d="${r.rails}" class="${accent&&!solved?'yb-route-lit':''}"/>`;
    }).join('');
    const buffers = g.positions.map((y,i)=>`<g transform="translate(${g.caps[i]} ${y})">
      <path d="m-8-4 6-5m-6 13 6-5" stroke="#a8ad8e" stroke-width="1.8"/>
      <rect x="-3" y="-9" width="5" height="18" rx="1" fill="#acaf90"/>
      <path d="m-2-4 3-2m-3 8 3-2m-3 8 3-2" stroke="#4b6458" stroke-width="2"/>
    </g>`).join('');
    const leverX = Math.max(10, g.left*.20);
    return `<svg aria-hidden="true" focusable="false" class="yb-plan" viewBox="0 0 ${g.width} ${g.height}">
      <g stroke="#728472" stroke-opacity=".65" stroke-width="2.1">${ties}</g>
      <g fill="none" stroke="#b2bba0" stroke-width="1.25" stroke-linejoin="round">${rails}</g>${buffers}
      <g transform="translate(${leverX} ${trunk})" stroke="#9da589" fill="none" stroke-width="1.3">
        <path d="M0-4v-11l4-5"/><circle cx="4" cy="-20" r="2.4" fill="#d7b86e"/>
      </g>
    </svg>`;
  }

  function actionButton(type, label, key, handler) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = type;
    button.dataset.ybKey = key;
    button.setAttribute('aria-label', label);
    button.addEventListener('click', handler);
    return button;
  }

  function draw(container, view) {
    const state = view.state;
    const {tracks,capacities,selection,hint,solved} = state;
    const g = geometry(container.clientWidth || 640, tracks);
    const focused = container.contains(document.activeElement) ? document.activeElement.dataset.ybKey : null;
    const scene = document.createElement('div');
    scene.className = 'yb-scene' + (g.compact ? ' yb-compact':'');
    scene.style.height = g.height+'px';
    scene.innerHTML = trackDrawing(g,hint,selection,solved,tracks,capacities);
    const prefix = id=>String(id).padStart(2,'0');

    tracks.forEach((cars,row)=>{
      const name = lineNames[row];
      const canReceive = !solved && selection && selection.from!==row && cars.length+selection.count<=capacities[row];
      const hintTarget = !solved && hint?.to===row;
      const status = hintTarget?'提示移入':canReceive?'可移入':'';
      const label = `${name}，${cars.length} 节，容量 ${capacities[row]} 节${status?'，'+status:''}`;
      const track = actionButton('yb-track',label,'track-'+row,()=>state.onTrack(row));
      if (hintTarget || canReceive) track.classList.add('yb-destination');
      if (selection?.from===row) track.classList.add('yb-source');
      track.disabled = Boolean(solved);
      track.style.left = Math.round(g.left)+'px';
      track.style.top = (5 + row*g.rowHeight)+'px';
      track.innerHTML = `<span class="yb-plate"><span class="yb-mark" aria-hidden="true">${hintTarget || canReceive ? '↳':' '}</span><span class="yb-track-name">${name}</span><span class="yb-count">${cars.length}<span>/</span>${capacities[row]}</span></span>`;
      scene.append(track);
      const slot = g.slot;
      // Park consists toward the buffer ends, leaving room to prepend new cars.
      const emptySpace = Math.max(0, g.caps[row] - g.left - cars.length*slot - 7);
      const first = g.left + emptySpace * (row===0 ? .37 : .60);
      if (cars.length && !selection && !hint && !solved) {
        const cue = document.createElement('span');
        cue.className = 'yb-coupling-cue';
        cue.setAttribute('aria-hidden','true');
        cue.style.left = (first-12)+'px';
        cue.style.top = (g.positions[row]-g.artHeight*.23-4)+'px';
        scene.append(cue);
      }
      cars.forEach((id,index)=>{
        const selected = selection?.from===row && index<selection.count;
        const isHint = !solved && hint?.from===row && index<hint.count;
        const label = `${name} ${prefix(id)} 号车厢${isHint?'，提示选取':''}${selected?'，已选中':''}`;
        const car = actionButton('yb-car',label,'car-'+id,()=>state.onCar(row,index));
        car.setAttribute('aria-pressed',String(Boolean(selected)));
        car.disabled = Boolean(solved);
        if(isHint) car.classList.add('yb-car-hint');
        if(state.lastMove?.to===row && index<state.lastMove.count) car.classList.add('yb-arriving');
        const carWidth = slot;
        const artHeight = g.artHeight;
        car.style.setProperty('--yb-art',artHeight+'px');
        car.style.width=carWidth+'px';
        car.style.height=g.carTargetHeight+'px';
        car.style.left = (first + index*slot)+'px';
        car.style.bottom = (g.height-g.positions[row]+1)+'px';
        car.innerHTML = wagon(id);
        scene.append(car);
      });
    });
    container.replaceChildren(scene);
    view.width = g.width;
    if(focused) {
      const match = Array.from(scene.querySelectorAll('button')).find(el=>el.dataset.ybKey===focused);
      if(match && !match.disabled) match.focus({preventScroll:true});
    }
  }

  function render(container,state) {
    let view = views.get(container);
    if (!view) {
      view = {};
      views.set(container,view);
      if (window.ResizeObserver) {
        const observer = new ResizeObserver(()=>{
          if(container.clientWidth && container.clientWidth!==view.width) draw(container,view);
        });
        observer.observe(container);
      }
    }
    view.state = state;
    draw(container,view);
  }
  window.YardBoard = {render,carSwatch};
})();
