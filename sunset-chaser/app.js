(() => {
  'use strict';
  const cities = {
    rek: { name: '雷克雅未克', en: 'Reykjavík', code: 'REK', lat: 64.1466, lon: -21.9426 },
    quito: { name: '基多', en: 'Quito', code: 'UIO', lat: -0.1807, lon: -78.4678 },
    tromso: { name: '特罗姆瑟', en: 'Tromsø', code: 'TOS', lat: 69.6492, lon: 18.9553 },
    london: { name: '伦敦', en: 'London', code: 'LON', lat: 51.5074, lon: -0.1278 },
    shanghai: { name: '上海', en: 'Shanghai', code: 'SHA', lat: 31.2304, lon: 121.4737 },
    tokyo: { name: '东京', en: 'Tokyo', code: 'TYO', lat: 35.6762, lon: 139.6503 },
    newyork: { name: '纽约', en: 'New York', code: 'NYC', lat: 40.7128, lon: -74.0060 },
    sydney: { name: '悉尼', en: 'Sydney', code: 'SYD', lat: -33.8688, lon: 151.2093 },
    auckland: { name: '奥克兰', en: 'Auckland', code: 'AKL', lat: -36.8509, lon: 174.7645 },
  };
  const presets = {
    reykjavik: { city:'rek', offset:-30, speed:900 },
    quito: { city:'quito', offset:-30, speed:900 },
    comeback: { city:'tromso', offset:15, speed:900 },
  };
  const $ = id => document.getElementById(id);
  const dials = Object.fromEntries(['city','date','offset','duration','speed','rate','seek','play'].map(id => [id,$(id)]));
  const time = mins => {
    const m = Math.max(0, Math.round(mins));
    return String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0');
  };
  const pretty = (mins, sign='') => {
    const total = Math.round(Math.abs(mins));
    const hours = Math.floor(total / 60);
    const remain = total % 60;
    return sign + (hours ? hours + '<small>小时</small>' : '') + (remain || !hours ? remain + '<small>分</small>' : '');
  };
  function coordinate(point) {
    const axis = (n, a, b) => Math.abs(n).toFixed(2) + '°' + (n < 0 ? b : a);
    return axis(point.lat,'N','S') + '  /  ' + axis(point.lon,'E','W');
  }
  Object.entries(cities).forEach(([key,city]) => dials.city.add(new Option(city.name + ' · ' + city.code, key)));
  let config, origin, destination, minute = 0, playing = false, animation = 0, lastDraw = 0, lastTime = 0, pendingResize = 0;
  let reportedDate = '';
  const updateRange = input => input.style.setProperty('--progress', ((input.value - input.min) / (input.max - input.min) * 100) + '%');
  const elevationText = angle => (Math.abs(angle) < .05 ? '0.0' : (angle > 0 ? '+' : '−') + Math.abs(angle).toFixed(1)) + '°';
  function paint() {
    if (!config) return;
    const point = Solar.at(config, minute);
    const model = { ...point, minute, direction:config.direction };
    Sky.draw($('sky'), model);
    FlightMap.draw($('map'), { ...config, ...model, startLon:config.lon, endLon:destination.lon, cityName:origin.name });
    SunChart.draw($('chart'), { config, minute });
    $('position').textContent = coordinate(point);
    $('sky-angle').textContent = elevationText(point.elevation);
    $('sky').setAttribute('aria-label', '模拟舷窗，当前太阳高度 ' + elevationText(point.elevation));
    $('map').setAttribute('aria-label', origin.name + '出发，当前坐标 ' + coordinate(point));
    $('chart').setAttribute('aria-label', '太阳高度对照。飞行 ' + Math.round(minute) + ' 分钟时，机上 ' + elevationText(point.elevation) + '，原地 ' + elevationText(point.groundElevation));
    $('distance').textContent = '已飞 ' + Math.round(point.km).toLocaleString('zh-CN') + ' km';
    const iso = new Date(point.ms).toISOString();
    $('utc').textContent = iso.slice(5,10) + ' ' + iso.slice(11,16) + ' UTC';
    dials.seek.value = Math.round(minute);
    const elapsed = time(minute);
    dials.seek.setAttribute('aria-valuetext', '已飞 ' + elapsed.slice(0,2) + ' 小时 ' + elapsed.slice(3) + ' 分钟');
    $('elapsed').textContent = elapsed;
    $('scene-state').textContent = playing ? '模拟飞行中' : minute >= config.duration ? '回放结束' : minute > 0 ? '回放暂停' : '等待起飞';
    updateRange(dials.seek);
  }
  function setPlaying(value) {
    playing = value;
    cancelAnimationFrame(animation);
    const label = playing ? '暂停模拟' : minute >= config?.duration ? '重新播放模拟' : '播放模拟';
    dials.play.setAttribute('aria-label', label);
    dials.play.title = label;
    dials.play.querySelector('use').setAttribute('href', playing ? '#i-pause' : '#i-play');
    if (playing) {
      lastTime = performance.now();
      lastDraw = 0;
      animation = requestAnimationFrame(frame);
    }
  }
  function frame(now) {
    if (!playing) return;
    minute = Math.min(config.duration, minute + (now - lastTime) / 1000 * Number(dials.rate.value));
    lastTime = now;
    if (minute >= config.duration) {
      setPlaying(false);
      paint();
      return;
    }
    if (now - lastDraw >= 80) {
      paint();
      lastDraw = now;
    }
    animation = requestAnimationFrame(frame);
  }
  function updateEvents(result) {
    const eventLine = $('flight-event');
    eventLine.replaceChildren();
    if (!result.events.length) {
      eventLine.textContent = result.minutesAloft > config.duration / 2 ? '整个航程里，机上都能看到太阳。' : '整个航程里，太阳都在机上地平线下。';
      return;
    }
    const fragment = document.createDocumentFragment();
    for (const event of result.events) {
      const button = document.createElement('button');
      const name = event.type === 'sunset' ? '日落' : '日出';
      const rounded = Math.round(event.minute);
      button.type = 'button';
      button.textContent = '机上' + name + ' · ' + time(rounded);
      button.title = '回放跳至这次' + name;
      button.addEventListener('click', () => {
        minute = Math.max(0, Math.min(event.minute, config.duration));
        setPlaying(false);
        paint();
      });
      fragment.append(button);
    }
    eventLine.append(fragment);
  }
  function configure() {
    if (!dials.date.validity.valid || !dials.date.value) return;
    reportedDate = dials.date.value;
    origin = cities[dials.city.value];
    const anchor = Solar.departure(origin, reportedDate, Number(dials.offset.value));
    config = {lat:origin.lat, lon:origin.lon, speed:Number(dials.speed.value), startMs:anchor.ms,
      direction:Number(document.querySelector('input[name=direction]:checked').value), duration:Number(dials.duration.value)};
    minute = 0;
    setPlaying(false);
    destination = Solar.at(config, config.duration);
    const result = Solar.analyze(config);
    const gain = Math.round(result.gain);
    $('gain-label').textContent = gain < 0 ? '预计少见到的白昼' : '预计多留住的白昼';
    $('gain').innerHTML = pretty(gain, gain < 0 ? '−' : gain > 0 ? '+' : '');
    $('air-day').innerHTML = pretty(result.minutesAloft);
    $('ground-day').innerHTML = pretty(result.minutesGround);
    $('city-title').textContent = origin.name;
    $('city-eng').textContent = origin.code + '  /  ' + origin.en.toUpperCase();
    $('speed-output').innerHTML = config.speed.toLocaleString('zh-CN') + ' <small>km/h</small>';
    dials.speed.setAttribute('aria-valuetext', config.speed + ' 公里每小时');
    updateRange(dials.speed);
    $('polar').hidden = anchor.anchored;
    Array.from(dials.offset.options).forEach(option => {
      const n = Number(option.value);
      if (!option.dataset.regular) option.dataset.regular = option.textContent;
      option.textContent = anchor.anchored ? option.dataset.regular : n === 0 ? '平太阳时 18:00' : '18:00 ' + (n < 0 ? '前 ' : '后 ') + Math.abs(n) + ' 分钟';
    });
    $('total').textContent = time(config.duration);
    dials.seek.max = config.duration;
    $('match').textContent = '≈ ' + Math.round(Solar.speedToMatch(config.lat)).toLocaleString('zh-CN') + ' km/h';
    $('match-desc').textContent = '在' + origin.name + '的纬度，维持近似相同地方太阳时所需的向西地速。';
    updateEvents(result);
    paint();
  }
  function loadPreset(key) {
    const preset = presets[key];
    dials.city.value = preset.city;
    dials.date.value = '2026-09-23';
    dials.offset.value = preset.offset;
    dials.speed.value = preset.speed;
    dials.duration.value = 360;
    dials.rate.value = 10;
    document.querySelector('input[name=direction][value="-1"]').checked = true;
    configure();
  }
  dials.play.addEventListener('click', () => {
    if (!playing && minute >= config.duration) minute = 0;
    setPlaying(!playing);
    paint();
  });
  dials.seek.addEventListener('input', () => {
    minute = Number(dials.seek.value);
    setPlaying(false);
    paint();
  });
  ['city','date','offset','duration'].forEach(k => dials[k].addEventListener('change',configure));
  dials.date.addEventListener('blur', () => {
    if (!dials.date.validity.valid) dials.date.value = reportedDate;
  });
  dials.speed.addEventListener('input',configure);
  document.querySelectorAll('[name=direction]').forEach(el => el.addEventListener('change',configure));
  $('reset').addEventListener('click', () => loadPreset('reykjavik'));
  document.querySelectorAll('[data-preset]').forEach(button => button.addEventListener('click',() => {
    loadPreset(button.dataset.preset);
    $('top').scrollIntoView({block:'start'});
    dials.play.focus({preventScroll:true});
  }));
  const guide = $('guide');
  $('show-help').addEventListener('click',() => { setPlaying(false); paint(); guide.showModal(); });
  $('close-guide').addEventListener('click',() => guide.close());
  guide.addEventListener('click', e => { if (e.target === guide) {
    const box = guide.getBoundingClientRect();
    if (e.clientX < box.left || e.clientX > box.right || e.clientY < box.top || e.clientY > box.bottom) guide.close();
  }});
  function resize() {
    cancelAnimationFrame(pendingResize);
    pendingResize = requestAnimationFrame(paint);
  }
  if ('ResizeObserver' in window) {
    const observer = new ResizeObserver(resize);
    ['scene','map','chart'].forEach(id => observer.observe($(id)));
  } else window.addEventListener('resize', resize);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && playing) { setPlaying(false); paint(); }
  });
  if (document.documentElement.hasAttribute('data-offline')) $('offline').href = location.href;
  loadPreset('reykjavik');
})();
