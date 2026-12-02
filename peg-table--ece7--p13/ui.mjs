import {
  ranks,
  suits,
  face,
  deal,
  play,
  legal,
  replay,
  targetFor,
  endgameChoices,
} from './engine.mjs'

const $ = (id) => document.getElementById(id)
const key = 'peg-table.session.v1'
const defaultSpec = { mode: 'table', seed: '0317' }
const red = (c) => c.suit === 1 || c.suit === 3
const suitNames = ['黑桃', '红心', '梅花', '方片']
const spoken = (c) => suitNames[c.suit] + ranks[c.rank - 1]
const printed = (c) =>
  '<span class="' + (red(c) ? 'red' : '') + '">' + face(c) + '</span>'
let spec = defaultSpec,
  root = deal(spec),
  state = root,
  goal = targetFor(root, spec)
let saveOK = true,
  loadWarning = ''
function record() {
  return {
    format: 'peg-table',
    version: 1,
    spec: { ...spec },
    moves: state.log.map((e) => e.col),
  }
}
function load(data) {
  if (!data || data.format !== 'peg-table' || data.version !== 1)
    throw Error('牌谱版本或格式不支持')
  const candidate = { mode: data.spec?.mode, seed: data.spec?.seed }
  const next = replay(candidate, data.moves)
  setup(candidate, next)
}
function setup(nextSpec, nextState) {
  spec = { ...nextSpec }
  root = deal(spec)
  goal = targetFor(root, spec)
  state = nextState ?? root
}
function save() {
  try {
    localStorage.setItem(key, JSON.stringify(record()))
    saveOK = true
    loadWarning = ''
  } catch {
    saveOK = false
  }
}
try {
  const data = localStorage.getItem(key)
  if (data) load(JSON.parse(data))
} catch {
  loadWarning = '未能读取上局进度，已打开初始牌局'
}
const pipLayout = {
  2: [
    [50, 12],
    [50, 88],
  ],
  3: [
    [50, 10],
    [50, 50],
    [50, 90],
  ],
  4: [
    [18, 10],
    [82, 10],
    [18, 90],
    [82, 90],
  ],
  5: [
    [18, 10],
    [82, 10],
    [50, 50],
    [18, 90],
    [82, 90],
  ],
  6: [
    [18, 10],
    [82, 10],
    [18, 50],
    [82, 50],
    [18, 90],
    [82, 90],
  ],
  7: [
    [18, 10],
    [82, 10],
    [50, 30],
    [18, 50],
    [82, 50],
    [18, 90],
    [82, 90],
  ],
  8: [
    [18, 10],
    [82, 10],
    [50, 29],
    [18, 50],
    [82, 50],
    [50, 71],
    [18, 90],
    [82, 90],
  ],
  9: [
    [18, 9],
    [82, 9],
    [18, 36],
    [82, 36],
    [50, 50],
    [18, 64],
    [82, 64],
    [18, 91],
    [82, 91],
  ],
  10: [
    [18, 9],
    [82, 9],
    [50, 22],
    [18, 36],
    [82, 36],
    [18, 64],
    [82, 64],
    [50, 78],
    [18, 91],
    [82, 91],
  ],
}
function cardFace(c) {
  const rank = ranks[c.rank - 1],
    suit = suits[c.suit]
  const corner = rank + '<small>' + suit + '</small>'
  const art =
    c.rank === 1
      ? '<span class="single">' + suit + '</span>'
      : c.rank > 10
        ? '<canvas aria-hidden="true" class="portrait" width="160" height="240" data-rank="' +
          c.rank +
          '" data-suit="' +
          c.suit +
          '"></canvas>'
        : '<span class="pips">' +
          pipLayout[c.rank]
            .map(
              ([x, y]) =>
                '<i class="pip ' +
                (y > 50 ? 'down' : '') +
                '" style="left:' +
                x +
                '%;top:' +
                y +
                '%">' +
                suit +
                '</i>',
            )
            .join('') +
          '</span>'
  return (
    '<span class="corner">' +
    corner +
    '</span>' +
    art +
    '<span class="corner bottom">' +
    corner +
    '</span>'
  )
}
function portrait(canvas) {
  const ctx = canvas.getContext('2d'),
    rank = Number(canvas.dataset.rank),
    suit = Number(canvas.dataset.suit)
  const ink = suit % 2 ? '#97382f' : '#274339',
    gold = '#b29050',
    paper = '#f6edcf'
  function shape(coords, fill) {
    ctx.beginPath()
    coords.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)))
    ctx.closePath()
    ctx.fillStyle = fill
    ctx.fill()
    ctx.strokeStyle = ink
    ctx.lineWidth = 2.4
    ctx.stroke()
  }
  ctx.fillStyle = paper
  ctx.fillRect(0, 0, 160, 240)
  ctx.strokeStyle = gold
  ctx.lineWidth = 2
  for (let i = -250; i < 220; i += 12) {
    ctx.beginPath()
    ctx.moveTo(i, 0)
    ctx.lineTo(i + 230, 240)
    ctx.stroke()
  }
  for (let side = 0; side < 2; side++) {
    ctx.save()
    if (side) {
      ctx.translate(160, 240)
      ctx.rotate(Math.PI)
    }
    shape(
      [
        [3, 120],
        [10, 96],
        [43, 79],
        [67, 83],
        [93, 80],
        [144, 111],
        [157, 126],
        [102, 137],
        [57, 121],
      ],
      ink,
    )
    shape(
      [
        [16, 107],
        [41, 90],
        [55, 85],
        [106, 127],
        [90, 131],
      ],
      gold,
    )
    shape(
      [
        [60, 83],
        [56, 48],
        [70, 26],
        [100, 32],
        [108, 44],
        [111, 52],
        [121, 61],
        [113, 65],
        [112, 76],
        [99, 82],
        [91, 95],
      ],
      paper,
    )
    shape(
      [
        [46, 46],
        [51, 29],
        [74, 20],
        [96, 32],
        [97, 42],
        [79, 44],
        [73, 64],
        [79, 86],
        [67, 92],
        [52, 75],
        [45, 80],
        [40, 68],
      ],
      ink,
    )
    if (rank === 13)
      shape(
        [
          [47, 33],
          [38, 12],
          [53, 22],
          [60, 5],
          [74, 20],
          [89, 7],
          [90, 23],
          [102, 17],
          [99, 35],
          [69, 31],
        ],
        gold,
      )
    if (rank === 12)
      shape(
        [
          [45, 34],
          [44, 19],
          [55, 26],
          [66, 10],
          [79, 24],
          [89, 13],
          [99, 28],
          [98, 36],
          [65, 32],
        ],
        gold,
      )
    if (rank === 11)
      shape(
        [
          [40, 31],
          [53, 13],
          [80, 11],
          [98, 19],
          [109, 30],
          [90, 33],
          [65, 28],
        ],
        gold,
      )
    ctx.strokeStyle = ink
    ctx.lineWidth = 3
    ctx.beginPath()
    ctx.moveTo(94, 50)
    ctx.lineTo(105, 50)
    ctx.moveTo(101, 54)
    ctx.lineTo(103, 54)
    ctx.moveTo(105, 70)
    ctx.lineTo(112, 69)
    ctx.stroke()
    ctx.fillStyle = gold
    ctx.font = '22px Georgia'
    ctx.fillText(suits[suit], 23, 119)
    ctx.restore()
  }
  ctx.strokeStyle = ink
  ctx.lineWidth = 5
  ctx.strokeRect(1, 1, 158, 238)
}
function board() {
  const el = $('pegboard'),
    w = el.clientWidth,
    h = el.clientHeight
  if (w < 60 || h < 32) return
  const dpr = window.devicePixelRatio || 1
  el.width = Math.round(w * dpr)
  el.height = Math.round(h * dpr)
  const ctx = el.getContext('2d')
  ctx.scale(dpr, dpr)
  const wood = ctx.createLinearGradient(0, 0, w, h)
  wood.addColorStop(0, '#dfc092')
  wood.addColorStop(0.52, '#ccac7e')
  wood.addColorStop(1, '#c09867')
  ctx.fillStyle = wood
  ctx.fillRect(0, 0, w, h)
  for (let y = 3; y < h; y += 3) {
    ctx.beginPath()
    ctx.strokeStyle = y % 2 ? '#69492718' : '#fff7d525'
    ctx.moveTo(0, y)
    ctx.bezierCurveTo(
      w * 0.32,
      y + Math.sin(y * 0.3) * 3,
      w * 0.6,
      y - 2,
      w,
      y + 1,
    )
    ctx.stroke()
  }
  const rows = Math.max(2, Math.floor(Math.max(state.score, goal) / 10) + 1)
  const x0 = 28,
    dx = (w - 2 * x0) / 9,
    dy = (h - 28) / (rows - 1),
    r = Math.min(4, dx * 0.24)
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.font = 'bold 9px monospace'
  const position = (n) => [
    x0 + (Math.floor(n / 10) % 2 ? 9 - (n % 10) : n % 10) * dx,
    14 + Math.floor(n / 10) * dy,
  ]
  ctx.beginPath()
  for (let n = 0; n < rows * 10; n++) {
    const [x, y] = position(n)
    if (n) ctx.lineTo(x, y)
    else ctx.moveTo(x, y)
  }
  ctx.strokeStyle = '#6e4c2b6b'
  ctx.lineWidth = 1.2
  ctx.stroke()
  for (let row = 0; row < rows; row++) {
    ctx.fillStyle = '#533b26'
    ctx.fillText(String(10 * row), row % 2 ? w - 12 : 12, 14 + row * dy)
  }
  for (let n = 0; n < rows * 10; n++) {
    const [x, y] = position(n)
    ctx.beginPath()
    ctx.arc(x, y + 0.8, r + 1, 0, 7)
    ctx.fillStyle = '#efd3a4'
    ctx.fill()
    ctx.beginPath()
    ctx.arc(x, y, r, 0, 7)
    ctx.fillStyle = '#634c34'
    ctx.fill()
    if (n === goal) {
      ctx.beginPath()
      for (const [i, [rx, ry]] of [
        [0, -1],
        [1, 0],
        [0, 1],
        [-1, 0],
      ].entries()) {
        const px = x + rx * (r + 4.2),
          py = y + ry * (r + 4.2)
        if (i === 0) ctx.moveTo(px, py)
        else ctx.lineTo(px, py)
      }
      ctx.closePath()
      ctx.fillStyle = '#ffe29c'
      ctx.fill()
      ctx.strokeStyle = '#68491c'
      ctx.lineWidth = 1.5
      ctx.stroke()
    }
    if (n === state.score) {
      ctx.beginPath()
      ctx.arc(x, y - 1, r + 2.5, 0, 7)
      ctx.fillStyle = '#a63c2c'
      ctx.fill()
      ctx.strokeStyle = '#f9e4b5'
      ctx.lineWidth = 1.4
      ctx.stroke()
    }
  }
  el.setAttribute(
    'aria-label',
    '钉板当前位置 ' +
      state.score +
      ' 分，目标 ' +
      goal +
      ' 分，覆盖 0 至 ' +
      (rows * 10 - 1) +
      ' 分',
  )
  $('boardGoal').textContent = goal + ' 分'
}
function awards(e) {
  return e.awards.map((a) => a.name + ' +' + a.pts).join(' · ')
}
function render() {
  const last = state.log.at(-1),
    list = legal(state)
  $('title').textContent = spec.mode === 'lesson' ? '八张残局' : '四列挑战'
  $('intro').textContent =
    spec.mode === 'lesson'
      ? '八张全公开，挑战十八分。先看次牌，再决定先手。'
      : '选择一张列顶牌。凑出组合，沿钉板前进。'
  $('seedLabel').textContent = spec.mode === 'lesson' ? 'END-08' : spec.seed
  $('round').textContent = '第 ' + String(state.hand).padStart(2, '0') + ' 轮'
  $('left').textContent = '余牌 ' + state.left + ' / ' + root.left
  $('count').textContent = String(state.count).padStart(2, '0')
  $('sequence').innerHTML = state.tail.length
    ? state.tail
        .map((c) => '<span class="seqcard">' + printed(c) + '</span>')
        .join('')
    : '<span class="muted-felt">' +
      (state.left ? '等待开牌' : '本局结束') +
      '</span>'
  $('rack').innerHTML = state.columns
    .map((col, i) => {
      const c = col[0],
        next = col[1],
        can = list.includes(i)
      const label =
        '列 ' +
        (i + 1) +
        (c ? '，' + spoken(c) : '，已空') +
        (c && !can ? '，超过 31' : '')
      return (
        '<div class="column"><div class="col-label">列 0' +
        (i + 1) +
        ' <span>' +
        col.length +
        ' 张</span></div><button class="playing ' +
        (!c ? 'empty' : red(c) ? 'red' : '') +
        '" data-col="' +
        i +
        '" aria-label="' +
        label +
        '" ' +
        (can ? '' : 'disabled') +
        '>' +
        (c ? cardFace(c) : '空列') +
        (c && !can ? '<span class="blocked-tag">超出 31</span>' : '') +
        '</button><div class="next">下张 <b>' +
        (next ? face(next) : '—') +
        '</b></div></div>'
      )
    })
    .join('')
  document.querySelectorAll('.portrait').forEach(portrait)
  $('score').textContent = state.score
  $('target').textContent = goal
  $('pegboard').style.setProperty(
    '--peg-rows',
    Math.max(2, Math.floor(Math.max(state.score, goal) / 10) + 1),
  )
  board()
  const scored = state.log
    .filter((e) => e.delta)
    .slice(-3)
    .reverse()
  $('ledger').innerHTML = scored.length
    ? scored
        .map(
          (e) =>
            '<div class="log-row"><span class="log-card">' +
            printed(e.card) +
            '</span><span>' +
            e.awards.map((a) => a.name).join('、') +
            '</span><span class="log-points">+' +
            e.delta +
            '</span></div>',
        )
        .join('')
    : '<p class="log-none">首个得分组合将在这里记下。</p>'
  $('notice').innerHTML = last
    ? '第 ' +
      (last.col + 1) +
      ' 列 ' +
      face(last.card) +
      ' → ' +
      last.count +
      ' 点' +
      (last.delta ? '　<b>' + awards(last) + '</b>' : '　无组合') +
      (last.stop && state.left ? '　· 新轮归零' : '')
    : '选列顶牌或按 1–4。凑 15 / 31 得 2 分，末尾成对或成顺也得分。'
  $('finish').hidden = !!state.left
  if (!state.left) {
    $('finishTitle').textContent =
      state.score >= goal ? '通关 · 目标达成' : '结算 · 未达目标'
    $('finishText').textContent =
      '打完 ' +
      root.left +
      ' 张，获得 ' +
      state.score +
      ' 分。' +
      (state.score < goal ? '距目标还差 ' + (goal - state.score) + ' 分。' : '')
  }
  $('replayBtn').disabled = !last
  $('saveStatus').textContent =
    loadWarning ||
    (saveOK ? '进度自动保存在此浏览器' : '此处无法自动保存，可导出牌谱')
}
function choose(i, fromKeyboard = false) {
  if (!legal(state).includes(i)) return
  state = play(state, i)
  save()
  render()
  if (!state.left) {
    $('finish').focus()
    return
  }
  if (fromKeyboard)
    document
      .querySelector(
        '[data-col="' + (legal(state).includes(i) ? i : legal(state)[0]) + '"]',
      )
      ?.focus({ preventScroll: true })
}
$('rack').addEventListener('click', (e) => {
  const b = e.target.closest('button[data-col]')
  if (b) choose(Number(b.dataset.col), e.detail === 0)
})
document.addEventListener('keydown', (e) => {
  if (
    !$('dialog').open &&
    !e.repeat &&
    !e.ctrlKey &&
    !e.metaKey &&
    !e.altKey &&
    /^[1-4]$/.test(e.key)
  ) {
    e.preventDefault()
    choose(Number(e.key) - 1, true)
  }
})
function dialog(title, html) {
  $('dialogTitle').textContent = title
  $('dialogBody').innerHTML = html
  if (!$('dialog').open) $('dialog').showModal()
}
$('close').onclick = () => $('dialog').close()
$('help').onclick = () =>
  dialog(
    '玩法与计分',
    '<p>每次从四列中选一张顶牌；下方预告是拿走顶牌后会露出的牌。出完所有牌并达到目标分即可通关。</p><ul class="rules"><li>A 算 1，J、Q、K 各算 10，其余按牌面。本轮点数不能超过 31。</li><li>正好 15 或 31，得 2 分；31 后从零开新轮。</li><li>连续相同点级的末两、三、四张，各得 2、6、12 分。J 和 Q 不成对。</li><li>末尾至少三张点级连续且互异，按最长一组的张数得分，出牌顺序不限。A 只能作低牌。</li><li>所有列都无法续牌或打完末张时，收尾得 1 分并归零。正好 31 时，收尾只计 31 的 2 分。其他组合可以叠加。</li></ul><p><small>四列挑战用一副 52 张牌。目标取本局即时得分贪心路线的总分向下取整至 5 分，最低为 1。</small></p>',
  )
function newDialog() {
  dialog(
    '选择牌局',
    '<label for="mode">模式</label><select id="mode"><option value="table">四列挑战 · 52 张</option><option value="lesson">八张残局 · 目标 18 分</option></select><div id="seedGroup"><label for="seedInput">牌局编号</label><input id="seedInput" maxlength="48" placeholder="同一编号会得到相同牌列"><small>留空随机发牌，输入编号可重打同局。</small></div><p id="loadError" class="error" role="alert"></p><div class="button-row"><button class="primary" id="begin">开始并替换本局</button><button class="secondary" id="importBtn">导入牌谱</button></div>',
  )
  $('mode').value = spec.mode
  const toggle = () => ($('seedGroup').hidden = $('mode').value === 'lesson')
  $('mode').onchange = toggle
  toggle()
  $('begin').onclick = () => {
    const mode = $('mode').value
    const seed =
      mode === 'lesson'
        ? 'END-08'
        : $('seedInput').value.trim() ||
          String(Math.floor(Math.random() * 1e8)).padStart(8, '0')
    setup({ mode, seed })
    save()
    $('dialog').close()
    render()
  }
  $('importBtn').onclick = () => {
    $('file').value = ''
    $('file').click()
  }
}
$('new').onclick = newDialog
$('file').onchange = async () => {
  const f = $('file').files[0]
  if (!f) return
  try {
    if (f.size > 65536) throw Error('牌谱文件超过 64 KB')
    load(JSON.parse(await f.text()))
    save()
    $('dialog').close()
    render()
    if (!state.left) $('finish').focus()
  } catch (e) {
    $('loadError').textContent = '导入失败，当前牌局已保留。' + e.message
  }
}
$('again').onclick = () => {
  setup(spec)
  save()
  render()
  document.querySelector('.playing:enabled')?.focus()
}
$('exportBtn').onclick = () => {
  const blob = new Blob([JSON.stringify(record(), null, 2) + '\n'], {
    type: 'application/json',
  })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  const url = link.href
  link.download =
    'peg-table-' + spec.seed.replace(/[^A-Za-z0-9_-]/g, '_') + '.json'
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
function compareEndgame(position, actual, step) {
  const section = $('comparison')
  const choices = endgameChoices(position)
  const best = choices.reduce((leader, choice) =>
    choice.score > leader.score ? choice : leader,
  )
  const played = choices.find((choice) => choice.col === actual)
  let summary = '发牌后最高可得 ' + best.score + ' 分。'
  if (played) {
    summary =
      played.score === best.score
        ? '实走列 ' + (actual + 1) + ' 保留了最高终分 ' + best.score + ' 分。'
        : '实走列 ' +
          (actual + 1) +
          ' 最多 ' +
          played.score +
          ' 分，改走列 ' +
          (best.col + 1) +
          ' 可得 ' +
          best.score +
          ' 分，多 ' +
          (best.score - played.score) +
          ' 分。'
  }
  section.innerHTML =
    '<h3>第 ' +
    step +
    ' 手出牌前</h3><p>' +
    summary +
    '</p><small>选一列，查看从这一步可达到的最高终分。</small><div class="alternatives" id="options"></div><div class="witness" id="witness" aria-live="polite"></div>'
  for (const choice of choices) {
    const button = document.createElement('button')
    button.type = 'button'
    button.dataset.option = String(choice.col)
    button.innerHTML =
      '<small>列 ' +
      (choice.col + 1) +
      (actual === choice.col ? '·实走' : '') +
      '</small><b>' +
      printed(choice.line[0].card) +
      '</b><span>' +
      choice.score +
      ' 分</span>'
    button.onclick = () => select(choice)
    $('options').append(button)
  }
  function select(choice) {
    for (const button of $('options').children) {
      button.setAttribute(
        'aria-pressed',
        String(Number(button.dataset.option) === choice.col),
      )
    }
    const peak = choice.line.reduce((leader, e) =>
      e.delta > leader.delta ? e : leader,
    )
    $('witness').innerHTML =
      '<strong>列 ' +
      (choice.col + 1) +
      ' 的一条最优续法</strong><p>列序　' +
      choice.line.map((e) => e.col + 1).join(' → ') +
      '</p><p>单手最高　' +
      printed(peak.card) +
      ' · ' +
      awards(peak) +
      '</p>'
  }
  select(played || best)
}

$('replayBtn').onclick = () => {
  const n = state.log.length
  dialog(
    '逐手复盘',
    '<p><small>拖动或逐手查看本局的列顶、点数和分账。</small></p><div class="replay-box" id="frame" aria-live="polite"></div><label for="step">回放进度 <b id="stepLabel"></b></label><input class="replay-step" id="step" type="range" min="0" max="' +
      n +
      '" value="' +
      n +
      '"><div class="button-row"><button id="prev" class="secondary">上一手</button><button id="next" class="secondary">下一手</button></div><section id="comparison" aria-label="残局选择推演"></section>',
  )
  const moves = state.log.map((e) => e.col)
  function show(i) {
    const s = replay(spec, moves.slice(0, i)),
      e = s.log.at(-1)
    $('frame').innerHTML =
      (e
        ? '<p><span class="replay-card">' +
          printed(e.card) +
          '</span>　第 ' +
          e.hand +
          ' 轮 · 列 ' +
          (e.col + 1) +
          ' · ' +
          e.count +
          ' 点</p><p>' +
          ((awards(e) || '无组合') + '　累计 ' + s.score + ' 分') +
          '</p>'
        : '<p>发牌 · 0 分</p>') +
      '<p><small>列顶　' +
      s.columns.map((c) => (c[0] ? face(c[0]) : '—')).join('　') +
      '</small></p>'
    if (spec.mode === 'lesson') {
      const before = replay(spec, moves.slice(0, Math.max(0, i - 1)))
      compareEndgame(before, e?.col, Math.max(i, 1))
    }
    $('stepLabel').textContent = i + ' / ' + n
    $('step').value = i
    $('prev').disabled = i === 0
    $('next').disabled = i === n
  }
  $('step').oninput = () => show(Number($('step').value))
  $('prev').onclick = () => show(Number($('step').value) - 1)
  $('next').onclick = () => show(Number($('step').value) + 1)
  show(n)
}
$('quick').open = true
new ResizeObserver(board).observe($('pegboard'))
render()
