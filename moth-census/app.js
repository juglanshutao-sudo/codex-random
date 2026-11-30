(() => {
  'use strict';

  const { generate, evaluate, estimate, traits } = MothEngine;
  const get = id => document.getElementById(id);
  const storageKey = 'moth-census.survey.v1';
  const defaultSeed = 7;
  const maxSeed = 4294967295;
  const pad = n => String(n).padStart(2, '0');
  const decisionName = value => value === 'new' ? '初见' : '重访 ' + value;
  const say = message => { get('live').textContent = message; };
  let survey;
  let state;
  let cards;
  let dots;
  let result;
  let saveMessage = '';

  function initialState(seed) {
    return {
      version: 1, seed, answers: Array(5).fill(null), cursor: 0,
      complete: false, candidate: null, aligned: false
    };
  }

  function validSeed(seed) {
    return Number.isInteger(seed) && seed >= 0 && seed <= maxSeed;
  }

  function validDraft(value) {
    if (!value || value.version !== 1 || !validSeed(value.seed) ||
        !Number.isInteger(value.cursor) || value.cursor < 0 || value.cursor > 4 ||
        !Array.isArray(value.answers) || value.answers.length !== 5 ||
        typeof value.complete !== 'boolean') return false;
    const used = new Set();
    for (const answer of value.answers) {
      if (answer === null || answer === 'new') continue;
      if (typeof answer !== 'string' || !/^A0[1-6]$/.test(answer) || used.has(answer)) return false;
      used.add(answer);
    }
    if (value.complete && value.answers.includes(null)) return false;
    if (value.aligned !== undefined && typeof value.aligned !== 'boolean') return false;
    const candidate = value.candidate;
    return candidate == null || (typeof candidate === 'string' && /^A0[1-6]$/.test(candidate) &&
      !value.answers.some((answer, i) => i !== value.cursor && answer === candidate));
  }

  function save() {
    try {
      // Each tab owns its survey. Reloading this tab restores its progress.
      sessionStorage.setItem(storageKey, JSON.stringify(state));
      saveMessage = '进度已保存在本标签页';
    } catch {
      saveMessage = '存储不可用，进度仅在当前页面保留';
    }
    get('save-state').textContent = saveMessage;
  }

  function restore() {
    state = initialState(defaultSeed);
    try {
      const raw = sessionStorage.getItem(storageKey);
      if (raw === null) {
        save();
        return;
      }
      let saved;
      try { saved = JSON.parse(raw); } catch { /* Start a fresh survey below. */ }
      if (validDraft(saved)) {
        state = {
          ...initialState(saved.seed), answers: saved.answers, cursor: saved.cursor, complete: saved.complete,
          candidate: saved.candidate === undefined
            ? (saved.answers[saved.cursor] === 'new' ? null : saved.answers[saved.cursor]) : saved.candidate,
          aligned: saved.aligned ?? false
        };
        saveMessage = '进度已保存在本标签页';
      } else {
        saveMessage = '旧记录无法读取，已打开默认调查';
      }
    } catch {
      saveMessage = '存储不可用，进度仅在当前页面保留';
    }
    get('save-state').textContent = saveMessage;
  }

  function traitsOf(observation) {
    return Object.entries(traits)
      .map(([name, labels]) => labels[observation.specimen[name]])
      .join('、');
  }

  function plate(observation, aligned) {
    return MothPlate.render(observation.specimen, { angle: aligned ? 0 : observation.angle });
  }

  function buildCards() {
    cards = survey.first.map(observation => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'archive-card';
      button.dataset.ref = observation.id;
      button.innerHTML = '<span class="tile-art">' + plate(observation, false) + '</span>' +
        '<span class="tile-caption"><b class="ref-id"></b><span class="ref-state"></span></span>';
      button.querySelector('.ref-id').textContent = observation.id;
      button.addEventListener('click', () => {
        state.candidate = observation.id;
        drawRecord();
        save();
        say('正在比对 ' + survey.second[state.cursor].id + ' 和 ' + observation.id);
      });
      return button;
    });
    get('archive').replaceChildren(...cards);
    dots = survey.second.map((observation, i) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = pad(i + 1);
      button.addEventListener('click', () => moveTo(i));
      return button;
    });
    get('dots').replaceChildren(...dots);
  }

  function drawEnlargement(container, observation) {
    if (!observation) {
      container.replaceChildren();
      container.removeAttribute('aria-label');
      container.removeAttribute('role');
      return;
    }
    container.innerHTML = plate(observation, state.aligned);
    container.setAttribute('role', 'img');
    container.setAttribute('aria-label', observation.id + '，' + traitsOf(observation));
  }

  function drawRecord() {
    const { cursor, answers, candidate } = state;
    const current = survey.second[cursor];
    const confirmed = answers[cursor];
    const chosen = survey.first.find(ref => ref.id === candidate);
    const pending = !!chosen && chosen.id !== confirmed;
    const logged = answers.filter(answer => answer !== null).length;
    get('align').checked = state.aligned;
    get('current-id').textContent = current.id;
    get('progress').textContent = pad(cursor + 1) + ' / ' + pad(answers.length);
    get('logged').textContent = logged + ' / ' + answers.length;
    get('decision').textContent = pending
      ? (confirmed === null ? '尚未登记' : '已登记 · ' + decisionName(confirmed)) + '，待确认 ' + candidate
      : confirmed === null ? '尚未登记' : '已登记 · ' + decisionName(confirmed);
    drawEnlargement(get('current'), current);
    drawEnlargement(get('reference'), chosen);
    get('reference-label').textContent = chosen?.id || '';
    get('comparison').classList.toggle('paired', !!chosen);
    const firstBlank = answers.indexOf(null);
    for (const [i, button] of dots.entries()) {
      const done = answers[i] !== null;
      button.disabled = i !== cursor && !done && i !== firstBlank;
      button.classList.toggle('current', i === cursor);
      button.classList.toggle('done', done);
      if (i === cursor) button.setAttribute('aria-current', 'step');
      else button.removeAttribute('aria-current');
      button.setAttribute('aria-label',
        '观察 ' + survey.second[i].id + '，' + (done ? '已登记' : '待登记'));
    }
    survey.first.forEach((ref, i) => {
      const button = cards[i];
      const owner = answers.indexOf(ref.id);
      const elsewhere = owner !== -1 && owner !== cursor;
      const annotation = elsewhere ? '已配 ' + survey.second[owner].id
        : confirmed === ref.id ? '已登记' : ref.id === candidate ? '比对中' : '';
      button.disabled = elsewhere;
      button.classList.toggle('selected', ref.id === candidate);
      button.setAttribute('aria-pressed', String(ref.id === candidate));
      button.querySelector('.ref-state').textContent = annotation;
      button.setAttribute('aria-label', ref.id + '，' + traitsOf(ref) + (annotation ? '，' + annotation : ''));
    });
    get('assign').disabled = !chosen;
    get('assign').setAttribute('aria-pressed', String(!!chosen && chosen.id === confirmed));
    get('new').setAttribute('aria-pressed', String(confirmed === 'new'));
    get('prev').disabled = cursor === 0;
    get('next').disabled = confirmed === null || pending;
    get('next').textContent = logged === answers.length ? '查看报告 →' : '下一只 →';
  }

  function showWork() {
    get('seed-label').textContent = String(state.seed);
    get('work').hidden = false;
    get('report').hidden = true;
    drawRecord();
  }

  function focusRecord() {
    const heading = get('obs-heading');
    heading.tabIndex = -1;
    heading.focus();
  }

  function moveTo(index) {
    state.cursor = index;
    const answer = state.answers[index];
    state.candidate = answer === 'new' ? null : answer;
    drawRecord();
    save();
    focusRecord();
  }

  function commit(answer) {
    if (answer !== 'new' && (!survey.first.some(ref => ref.id === answer) ||
        state.answers.some((value, i) => i !== state.cursor && value === answer))) return;
    state.answers[state.cursor] = answer;
    state.candidate = answer === 'new' ? null : answer;
    drawRecord();
    save();
    say(survey.second[state.cursor].id + ' 已登记为' + decisionName(answer));
  }

  function sensitivity(n1, n2, matches) {
    const values = [matches - 1, matches, matches + 1].filter(m => m >= 0 && m <= Math.min(n1, n2));
    return values.map(m => '<li' + (m === matches ? ' class="current"' : '') + '><span>' +
      (m === matches ? '当前记录' : m < matches ? '少认一只' : '多认一只') + ' · m = ' + m +
      '</span><strong>' + estimate(n1, n2, m) + ' 只</strong></li>').join('');
  }

  function showReport(focus = false) {
    result = evaluate(survey, state.answers);
    if (!result) return;
    const n1 = survey.first.length;
    const n2 = survey.second.length;
    const m = result.matches;
    const difference = m - result.trueMatches;
    let interpretation;
    if (difference !== 0) {
      const verb = difference > 0 ? '多认' : '少认';
      const direction = difference > 0 ? '降到' : '升到';
      interpretation = '你' + verb + '了 ' + Math.abs(difference) + ' 只重访，估计从 ' +
        result.trueEstimate + ' 只' + direction + ' ' + result.estimate + ' 只。';
    } else {
      interpretation = result.correct === n2 ? '五次身份判定全部正确。' :
        '有个体配错，但你登记的重访总数与真实重访数相同，估计值相同。';
    }
    interpretation += '按真实身份得到的估计为 ' + result.trueEstimate + ' 只，模拟种群实际有 ' +
      survey.population + ' 只。' + (result.trueEstimate === survey.population ?
        '这一次估计恰好命中真值。' : '这部分差异来自两夜抽样。');
    const report = get('report');
    get('work').hidden = true;
    get('seed-label').textContent = String(state.seed);
    report.hidden = false;
    report.innerHTML =
      '<div class="report-heading"><div><span class="kicker">双夜重捕模拟</span>' +
      '<h1 id="report-title" tabindex="-1">两夜调查报告</h1><p>第一夜留下 ' + n1 +
      ' 份档案，第二夜观察到 ' + n2 + ' 只。你登记了 ' + m + ' 次重访。</p></div>' +
      '<div class="report-actions"><button type="button" id="review" class="btn outline">复核记录</button>' +
      '<button type="button" id="csv" class="btn ink">下载 CSV</button></div></div>' +
      '<div class="report-stats"><div><span>身份判定正确</span><strong>' + result.correct + ' / ' + n2 +
      '</strong></div><div><span>按记录估算的种群</span><strong>' + result.estimate +
      ' 只</strong></div><div><span>模拟种群真值</span><strong>' + survey.population + ' 只</strong></div></div>' +
      '<div class="report-details"><section class="report-table"><h2>个体核对</h2>' +
      '<table><thead><tr><th scope="col">观察</th><th scope="col">你的登记</th><th scope="col">真实身份</th>' +
      '<th scope="col">结果</th></tr></thead><tbody id="result-rows"></tbody></table></section>' +
      '<section class="report-model"><h2>种群估算</h2><p>Chapman 估计用两夜的样本数和重访数 m 推算种群大小。</p>' +
      '<p class="equation">N̂ = (' + n1 + ' + 1) × (' + n2 + ' + 1) / (' + m +
      ' + 1) − 1 ≈ ' + result.estimate + '</p><p>按真实身份核对，重访 ' + result.trueMatches +
      ' 只。</p><p>' + interpretation + '</p>' +
      (m === 0 ? '<p class="zero-note">零重访时公式给出 ' + result.estimate + '。若身份判定无误，两夜至少见到 ' +
        (n1 + n2) + ' 只不同个体，仅凭这两次观察无法确定种群上限。</p>' : '') +
      '<h3>重访数变动一只</h3><ul class="sensitivity">' + sensitivity(n1, n2, m) +
      '</ul><h3>估计成立的条件</h3><p>两夜间种群封闭，个体标记稳定且辨认准确。每只个体被观察到的机会相同，两夜的抽样相互独立。</p>' +
      '</section></div>';
    const body = get('result-rows');
    result.rows.forEach((row, i) => {
      const tr = document.createElement('tr');
      tr.dataset.correct = String(row.correct);
      [survey.second[i].id, decisionName(row.answer), decisionName(row.truth), row.correct ? '正确' : '错误']
        .forEach((value, column) => {
          const cell = document.createElement(column === 0 ? 'th' : 'td');
          if (column === 0) cell.scope = 'row';
          cell.textContent = value;
          tr.append(cell);
        });
      body.append(tr);
    });
    get('review').addEventListener('click', () => {
      state.complete = false;
      state.cursor = state.answers.length - 1;
      state.candidate = state.answers[state.cursor] === 'new' ? null : state.answers[state.cursor];
      showWork();
      save();
      focusRecord();
    });
    get('csv').addEventListener('click', downloadCsv);
    if (focus) get('report-title').focus();
  }

  function downloadCsv() {
    const rows = [['seed', 'observation', 'recorded', 'truth', 'correct', 'first_count',
      'second_count', 'recorded_matches', 'estimate', 'true_population']];
    result.rows.forEach((row, i) => rows.push([
      state.seed, survey.second[i].id, row.answer, row.truth, row.correct ? '正确' : '错误',
      survey.first.length, survey.second.length, result.matches, result.estimate, survey.population
    ]));
    const csv = '\ufeff' + rows.map(row => row.join(',')).join('\r\n') + '\r\n';
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'moth-census-' + state.seed + '.csv';
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60_000);
    say('调查表已生成');
  }

  get('align').addEventListener('change', event => {
    state.aligned = event.target.checked;
    drawRecord();
    save();
  });
  get('assign').addEventListener('click', () => commit(state.candidate));
  get('new').addEventListener('click', () => commit('new'));
  get('prev').addEventListener('click', () => moveTo(state.cursor - 1));
  get('next').addEventListener('click', () => {
    const next = state.answers.indexOf(null);
    if (next !== -1) {
      moveTo(next);
      return;
    }
    state.complete = true;
    save();
    showReport(true);
  });

  get('help').addEventListener('click', () => get('guide-modal').showModal());
  for (const modal of document.querySelectorAll('dialog')) {
    modal.querySelector('.dialog-close').addEventListener('click', () => modal.close());
  }
  get('new-survey').addEventListener('click', () => {
    let random = crypto.getRandomValues(new Uint32Array(1))[0];
    if (random === state.seed) random = (random + 1) >>> 0;
    get('seed').value = random;
    get('seed-error').textContent = '';
    get('seed').removeAttribute('aria-invalid');
    get('seed-modal').showModal();
    get('seed').select();
  });
  function startSurvey() {
    const field = get('seed');
    const raw = field.value.trim();
    const seed = Number(raw);
    if (!/^\d+$/.test(raw) || !validSeed(seed)) {
      get('seed-error').textContent = '请输入 0 到 4294967295 之间的整数。';
      field.setAttribute('aria-invalid', 'true');
      field.focus();
      return;
    }
    state = initialState(seed);
    survey = generate(seed);
    result = null;
    buildCards();
    get('seed-modal').close();
    showWork();
    save();
    focusRecord();
    say('已开始新调查');
  }
  get('start-survey').addEventListener('click', startSurvey);
  get('seed').addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.isComposing) {
      event.preventDefault();
      startSurvey();
    }
  });

  restore();
  survey = generate(state.seed);
  buildCards();
  if (state.complete) showReport();
  else showWork();
})();
