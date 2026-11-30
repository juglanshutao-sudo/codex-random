(() => {
  'use strict';

  const controls = `
    <section class="ticket-replay" aria-label="行车票回放">
      <div class="replay-readout">
        <div><time class="replay-clock"></time><span class="replay-minute"></span></div>
        <span class="replay-arrivals"></span>
      </div>
      <div class="replay-figure" role="img">
        <div class="replay-map" aria-hidden="true" inert></div>
      </div>
      <div class="replay-timeline">
        <button type="button" class="replay-prev">上一分钟</button>
        <div class="replay-track">
          <input type="range" min="0" step="1" aria-label="回放时刻">
          <div class="replay-bounds" aria-hidden="true"><span></span><span></span></div>
        </div>
        <button type="button" class="replay-next">下一分钟</button>
      </div>
      <div class="replay-log">
        <h3>本分钟行车记录</h3>
        <ul aria-live="polite" aria-atomic="true"></ul>
      </div>
    </section>`;

  function record(label, detail) {
    const entry = document.createElement('li');
    const name = document.createElement('b');
    name.textContent = label;
    entry.append(name, document.createTextNode(detail));
    return entry;
  }

  function minuteEvents(level, frame, previous) {
    const entries = [];
    const station = key => NightRail.nodes[key].name;
    for (const train of level.trains) {
      const from = previous?.positions[train.id];
      const to = frame.positions[train.id];
      if (frame.delivered.includes(train.id) && !previous?.delivered.includes(train.id)) {
        entries.push(record(train.id, '准点抵达' + station(train.to)));
      } else if (to) {
        entries.push(record(train.id, from ? station(from) + ' → ' + station(to) : '从' + station(to) + '发车'));
      }
    }
    for (const key of Object.keys(level.settings)) {
      const setting = frame.switches[key];
      if (setting !== (previous?.switches ?? level.settings)[key]) {
        entries.push(record('道岔 ' + key, '切至' + (setting ? '转线' : '直行')));
      }
    }
    return entries;
  }

  function open({level, frames}, {showDialog}) {
    showDialog('行车票回放 · ' + level.title, controls);
    const root = document.querySelector('#dialog-body .ticket-replay');
    const find = selector => root.querySelector(selector);
    const map = find('.replay-map');
    const clock = find('.replay-clock');
    const previous = find('.replay-prev');
    const next = find('.replay-next');
    const slider = find('input');
    const last = frames.length - 1;
    const time = frame => NightRail.time(level.start + frame.tick);
    slider.max = String(last);
    find('.replay-bounds span:first-child').textContent = time(frames[0]);
    find('.replay-bounds span:last-child').textContent = time(frames[last]);

    function render(index) {
      const frame = frames[index];
      const when = time(frame);
      const minute = index === 0 ? '开班' : index === last ? '交班' : '第 ' + frame.tick + ' 分钟';
      slider.value = String(index);
      slider.setAttribute('aria-valuetext', when + '，' + minute);
      if ((index === 0 && document.activeElement === previous) ||
          (index === last && document.activeElement === next)) {
        slider.focus({preventScroll: true});
      }
      previous.disabled = index === 0;
      next.disabled = index === last;
      clock.dateTime = when;
      clock.textContent = when;
      find('.replay-minute').textContent = minute;
      find('.replay-arrivals').textContent = index === last
        ? '全部 ' + frame.delivered.length + ' 趟准点到站'
        : '已到站 ' + frame.delivered.length + ' / ' + level.trains.length;
      const settings = Object.entries(frame.switches).map(([key, value]) => key + (value ? ' 转线' : ' 直行'));
      find('.replay-figure').setAttribute('aria-label', when + ' 线路图，道岔 ' + settings.join('、'));
      NightBoard.draw(map, level, {...frame, status: 'won'}, null);
      // A scrubbed frame must immediately show the recorded train positions.
      for (const animation of map.getAnimations({subtree: true})) animation.cancel();
      find('.replay-log ul').replaceChildren(...minuteEvents(level, frame, frames[index - 1]));
    }

    previous.addEventListener('click', () => render(slider.valueAsNumber - 1));
    next.addEventListener('click', () => render(slider.valueAsNumber + 1));
    slider.addEventListener('input', () => render(slider.valueAsNumber));
    render(0);
    slider.focus({preventScroll: true});
  }

  globalThis.NightReplay = {open};
})();
