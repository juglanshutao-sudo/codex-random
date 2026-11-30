(() => {
  'use strict';

  const entities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;' };
  const escape = value => String(value).replace(/[&<>"']/g, character => entities[character]);
  const turnoutKeys = ['A', 'B', 'C'];

  function shiftRecord(level, history, current) {
    if (current.status !== 'won') throw new Error('完成本班调度后可领取纪念票。');
    const arrived = new Map();
    const minutes = [];
    let switches = level.settings;
    let flips = 0;
    for (const state of [...history, current]) {
      for (const key of Object.keys(switches)) {
        if (switches[key] !== state.switches[key]) flips++;
      }
      switches = state.switches;
      // Each toggle overwrites this minute until the trains actually move.
      if (state.tick < current.tick) {
        minutes[state.tick] = switches.A | (switches.B << 1) | (switches.C << 2);
      }
      for (const id of state.delivered) {
        if (!arrived.has(id)) arrived.set(id, state.tick);
      }
    }
    const digits = minutes.join('');
    if (digits.length !== current.tick) throw new Error('本班的分钟记录不完整。');
    return { arrived, flips, digits };
  }

  function simulate(level, digits) {
    const rail = globalThis.NightRail;
    const deadline = Math.max(...level.trains.map(train => train.due));
    if (digits.length > deadline) throw new Error('回放时长超过本班的最晚到站时间。');
    const frames = [];
    let state = rail.initial(level);
    for (const digit of digits) {
      if (state.status === 'won') throw new Error('回放包含收班后的多余记录。');
      const mask = Number(digit);
      for (const [bit, key] of turnoutKeys.entries()) {
        if (state.switches[key] !== ((mask >> bit) & 1)) state = rail.toggle(level, state, key);
      }
      frames.push(state);
      state = rail.step(level, state);
      if (state.status === 'lost') throw new Error('此回放未能完成调度。' + state.message);
    }
    if (state.status !== 'won') throw new Error('回放在全部列车到站前结束。');
    frames.push(state);
    return { level, frames };
  }

  function replay(level, history, current) {
    const { digits } = shiftRecord(level, history, current);
    return simulate(level, digits);
  }

  function metadataText(source) {
    const invalid = () => new Error('请选择含有完整回放记录的 SVG 纪念票。');
    if (typeof source !== 'string' || source.length > 256 * 1024 || /<!DOCTYPE/i.test(source)) {
      throw invalid();
    }
    if (typeof DOMParser !== 'function') {
      if (typeof process === 'undefined' || !process.versions?.node) throw invalid();
      // Node's engine checks consume only the exact document layout emitted below.
      const envelope = /^<svg xmlns="http:\/\/www\.w3\.org\/2000\/svg" [^>]*>\s*<title id="title">[^<]*<\/title>\s*<desc id="desc">[^<]*<\/desc>\s*<metadata id="night-switch-replay">([^<]{1,72})<\/metadata>\s*<defs>[\s\S]*<\/g>\s*<\/svg>$/;
      const match = envelope.exec(source.trim());
      if (!match || source.indexOf('id="night-switch-replay"') !== source.lastIndexOf('id="night-switch-replay"')) throw invalid();
      return match[1];
    }
    // Inspect an inert XML document. Only its replay string leaves this function.
    const xml = new DOMParser().parseFromString(source, 'application/xml');
    const root = xml.documentElement;
    if (root.localName !== 'svg' || root.namespaceURI !== 'http://www.w3.org/2000/svg' ||
        xml.getElementsByTagNameNS('*', 'parsererror').length) throw invalid();
    const matches = xml.querySelectorAll('[id="night-switch-replay"]');
    const tag = matches[0];
    if (matches.length !== 1 || tag.parentNode !== root || tag.localName !== 'metadata' ||
        tag.namespaceURI !== root.namespaceURI || tag.childNodes.length !== 1 ||
        tag.firstChild.nodeType !== 3) throw invalid();
    return tag.firstChild.data;
  }

  function read(sourceText) {
    const record = metadataText(sourceText);
    const match = /^NS1\/([1-9]\d{0,2})\/([0-7]{1,64})$/.exec(record);
    if (!match || match[0] !== record) throw new Error('纪念票中缺少可识别的回放记录。');
    const level = globalThis.NightRail.levels.find(item => item.id === Number(match[1]));
    if (!level) throw new Error('未找到纪念票所记录的班次。');
    return simulate(level, match[2]);
  }

  function create(level, history, current) {
    const { nodes, time } = globalThis.NightRail;
    const { arrived, flips, digits } = shiftRecord(level, history, current);
    const end = level.start + current.tick;
    const nextDay = Math.floor(end / 1440) > Math.floor(level.start / 1440);
    const latest = Math.max(current.tick, ...level.trains.map(train => train.due), 1);
    const plotX = tick => (431 + tick / latest * 129).toFixed(2);
    const rowHeight = 202 / level.trains.length;
    const title = escape(level.title);
    const shift = escape(String(level.id).padStart(2, '0'));
    const finish = time(end);
    const tableRows = level.trains.map((train, index) => {
      const arrival = arrived.get(train.id);
      const rowEnd = 190 + rowHeight * (index + 1);
      const y = rowEnd - rowHeight / 2;
      const departX = plotX(train.at);
      const arriveX = plotX(arrival);
      const dueX = plotX(train.due);
      return `<g>
        <path d="M42 ${rowEnd}H572" class="fine"/>
        <text x="45" y="${y + 5}" class="mono train">${escape(train.id)}</text>
        <text x="119" y="${y + 5}" class="route">${escape(nodes[train.from].name)} → ${escape(nodes[train.to].name)}</text>
        <text x="245" y="${y + 5}" class="mono">${time(level.start + train.due)}</text>
        <text x="332" y="${y + 5}" class="mono train">${time(level.start + arrival)}</text>
        <path d="M431 ${y}H560" class="guide"/>
        <path d="M${departX} ${y}H${arriveX}" class="journey"/>
        <rect x="${Number(departX) - 2.5}" y="${y - 2.5}" width="5" height="5"/>
        <path d="M${dueX} ${y - 7}v14" class="limit"/>
        <circle cx="${arriveX}" cy="${y}" r="4" class="actual"/>
      </g>`;
    }).join('');

    return `<svg xmlns="http://www.w3.org/2000/svg" xml:lang="zh-CN" role="img" aria-labelledby="title desc" width="800" height="480" viewBox="0 0 800 480">
      <title id="title">夜班道岔 · ${title}调度纪念票</title>
      <desc id="desc">第 ${shift} 班，${time(level.start)} 开班，${nextDay ? '次日 ' : ''}${finish} 收班。共接送 ${arrived.size} 列，扳道 ${flips} 次。</desc>
      <metadata id="night-switch-replay">NS1/${escape(level.id)}/${digits}</metadata>
      <defs>
        <mask id="paper" maskUnits="userSpaceOnUse" x="0" y="0" width="800" height="480">
          <rect x="6" y="7" width="788" height="466" rx="5" fill="white"/>
          ${Array.from({ length: 15 }, (_, i) => `<circle cx="6" cy="${30 + i * 30}" r="4"/><circle cx="794" cy="${30 + i * 30}" r="4"/>`).join('')}
          <circle cx="602" cy="7" r="8"/><circle cx="602" cy="473" r="8"/>
          <circle cx="761" cy="49" r="8"/>
        </mask>
        <style>
          text{font-family:"Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif}
          .serif{font-family:"Noto Serif CJK SC","Songti SC",SimSun,serif;font-weight:700}
          .mono,.small-en{font-family:"DejaVu Sans Mono",Consolas,"Courier New",monospace}
          .mono{font-size:16px}
          .small-en{font-size:10px;letter-spacing:1.4px}
          .label{font-size:13px}
          .train{font-weight:700}
          .route{font-size:15px}
          .fine,.guide,.journey,.limit{fill:none;stroke:#254c40}
          .fine{stroke-opacity:.42;stroke-width:.8}
          .guide{stroke-opacity:.22;stroke-dasharray:1.5 3}
          .journey{stroke-width:2}
          .limit{stroke-width:1.3}
          .actual{fill:#ae412a;stroke:#f4e9cb;stroke-width:.9}
        </style>
      </defs>
      <g mask="url(#paper)" fill="#21483d">
        <rect width="800" height="480" fill="#f4e9cb"/>
        <path d="M601 7h193v466H601z" fill="#ecddba"/>
        <rect x="21" y="20" width="758" height="440" rx="2" fill="none" stroke="#51705b" stroke-width="1"/>
        <path d="M602 12v455" stroke="#706d54" stroke-width="1" stroke-dasharray="3 5"/>
        <circle cx="761" cy="49" r="11" fill="none" stroke="#8b896b" stroke-width=".8"/>
        <g transform="translate(41 34) scale(.75)">
          <path d="M4 32 17 8h6L10 32zm10 0L27 8h6L20 32zm10 0 6-11 6 11z"/>
        </g>
        <text x="79" y="53" font-size="16" font-weight="700">夜行铁路局</text>
        <text x="177" y="53" class="small-en">NIGHT RAILWAY BUREAU</text>
        <path d="M42 70h530" stroke="#21483d" stroke-width="1.6"/>
        <text x="42" y="119" font-size="39" class="serif">${title}</text>
        <text x="570" y="116" text-anchor="end" font-size="19" class="serif">第 ${shift} 班</text>
        <text x="43" y="153" font-size="16" font-weight="700">列车到站记录</text>
        <path d="M155 147h417" class="fine"/>
        <g class="label"><text x="45" y="180">车次</text><text x="119" y="180">起讫站</text><text x="245" y="180">最晚到站</text><text x="332" y="180">实到</text><text x="431" y="180">行车区间</text></g>
        <path d="M42 190h530" stroke="#21483d" stroke-width="1.2"/>
        ${tableRows}
        <g class="label">
          <rect x="45" y="416" width="6" height="6"/><text x="60" y="424">发车</text>
          <circle cx="115" cy="419" r="4" class="actual"/><text x="126" y="424">实到</text>
          <path d="M180 412v14" class="limit"/><text x="191" y="424">最晚到站</text>
          ${nextDay ? '<text x="570" y="424" text-anchor="end">零点起为次日</text>' : ''}
        </g>
        <text x="628" y="53" font-weight="700" font-size="19">调度纪念票</text>
        <text x="629" y="74" class="small-en">NIGHT SWITCH</text>
        <path d="M626 94h128" class="fine"/>
        <text x="629" y="127" class="label">开班</text>
        <text x="627" y="158" class="mono" style="font-size:32px">${time(level.start)}</text>
        <text x="629" y="192" class="label">收班${nextDay ? ' · 次日' : ''}</text>
        <text x="627" y="223" class="mono" style="font-size:32px">${finish}</text>
        <path d="M626 243h128" class="fine"/>
        <text x="629" y="273" class="label">接送列车</text><text x="752" y="273" text-anchor="end" font-size="16">${arrived.size} 列</text>
        <text x="629" y="303" class="label">扳道次数</text><text x="752" y="303" text-anchor="end" font-size="16">${flips} 次</text>
        <g transform="translate(692 384) rotate(-10)" fill="#a33b29" text-anchor="middle">
          <ellipse rx="67" ry="49" fill="none" stroke="#a33b29" stroke-width="3"/>
          <ellipse rx="62" ry="44" fill="none" stroke="#a33b29" stroke-width="1"/>
          <text y="-19" font-size="11" letter-spacing="1.4">夜行铁路局</text>
          <path d="M-45 -13h90M-45 15h90" stroke="#a33b29"/>
          <text y="9" class="serif" font-size="20">准点到站</text>
          <text y="32" class="mono" style="font-size:13px">${finish}</text>
        </g>
      </g>
    </svg>`;
  }

  globalThis.NightTicket = { create, read, replay };
})();
