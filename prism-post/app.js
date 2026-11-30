(() => {
  'use strict'
  const {Optics, DispatchLevels: levels, PrismBoard, PrismStamps, PrismWorkshop} = window
  const byId = id => document.getElementById(id)
  const saveKey = 'prism-post:dispatch:v1'
  const colors = ['无', '红', '绿', '黄', '蓝', '品红', '青', '白']
  const inks = ['', '#e66e56', '#62a77e', '#d7b147', '#5d93bc', '#be719a', '#5aadae', '#f4f0d9']
  const coordinate = (x, y) => String.fromCharCode(65 + x) + (y + 1)
  const isMovable = tile => (tile.type === 'mirror' || tile.type === 'splitter') && !tile.fixed
  const two = number => String(number).padStart(2, '0')
  const span = (tag, value, css) => {
    const el = document.createElement(tag)
    el.textContent = value
    if (css) el.className = css
    return el
  }
  const buttonIcon = (button, symbol, label) => {
    const use = button.querySelector('use')
    use.setAttribute('href', '#i-' + symbol)
    button.querySelector('span').textContent = label
  }
  const bestScores = {}
  const validBest = value => Number.isSafeInteger(value) && value > 0
  let saved = {}
  let storageAvailable = true
  function refreshProgress() {
    if (storageAvailable) {
      try {
        const latest = JSON.parse(localStorage.getItem(saveKey))
        if (latest && typeof latest === 'object' && !Array.isArray(latest)) saved = latest
      } catch { /* A damaged save can be replaced on the next move. */ }
    }
    for (const route of levels) {
      const best = saved.best?.[route.id]
      if (validBest(best)) bestScores[route.id] = Math.min(bestScores[route.id] ?? Infinity, best)
    }
  }
  refreshProgress()
  let level, turns, moves, currentTrace, hint, feedback
  let customPayload = ''
  let customBest = null
  let transferring = 'import'
  const board = PrismBoard.mount(byId('board'), {onCell: selectCell})
  const inCampaign = () => levels.includes(level)
  const archiveCount = () => Object.keys(bestScores).length
  function persist() {
    refreshProgress()
    saved.best = bestScores
    if (inCampaign()) {
      saved.last = level.id
      saved.logs = {...saved.logs, [level.id]: moves}
    } else {
      if (saved.custom === customPayload && validBest(saved.customBest)) {
        customBest = Math.min(customBest ?? Infinity, saved.customBest)
      }
      Object.assign(saved, {last: 'custom', custom: customPayload, customMoves: moves, customBest})
    }
    if (storageAvailable) {
      try { localStorage.setItem(saveKey, JSON.stringify(saved)) } catch { storageAvailable = false }
    }
  }
  function showDialog(dialog) {
    document.querySelectorAll('dialog[open]').forEach(open => open.close())
    dialog.showModal()
  }
  function selectLevel(route, resume = true) {
    refreshProgress()
    level = route
    const previous = inCampaign() ? saved.logs?.[level.id] : (customPayload === saved.custom ? saved.customMoves : [])
    const movable = new Map(level.tiles.filter(isMovable).map(tile => [Optics.key(tile.x, tile.y), tile]))
    moves = resume && Array.isArray(previous) && previous.length <= 100000 ? previous.filter(key => movable.has(key)) : []
    turns = {}
    for (const key of moves) turns[key] = 1 - (turns[key] ?? movable.get(key).turn)
    hint = null
    feedback = ''
    currentTrace = Optics.trace(level, turns)
    persist()
    render()
  }
  function selectCell(x, y) {
    const tile = level.tiles.find(t => t.x === x && t.y === y)
    if (!tile || !isMovable(tile)) return
    const k = Optics.key(x, y)
    moves.push(k)
    turns[k] = 1 - (turns[k] ?? tile.turn)
    updateTrace()
  }
  function updateTrace() {
    const wasSolved = currentTrace.solved
    hint = null
    feedback = ''
    currentTrace = Optics.trace(level, turns)
    if (currentTrace.solved && !wasSolved) {
      if (inCampaign()) {
        bestScores[level.id] = Math.min(bestScores[level.id] ?? Infinity, moves.length)
        feedback = '投递成功，本关邮票已收入邮路册。'
      } else {
        customBest = Math.min(customBest ?? Infinity, moves.length)
        feedback = '自制邮路投递成功。'
      }
    }
    persist()
    render()
  }
  function undo() {
    if (!moves.length) return
    const k = moves.pop()
    turns[k] = 1 - turns[k]
    updateTrace()
  }
  function render() {
    const index = levels.indexOf(level)
    const id = inCampaign() ? level.id : 'EX'
    byId('route-number').textContent = id
    document.querySelector('.ticket-label span:last-child').textContent = 'WAYBILL / ' + id
    byId('route-title').textContent = level.title || '自制邮路'
    byId('brief').textContent = level.brief || '转动镜片，让每个收件口收到指定颜色。'
    byId('route-stamp').innerHTML = PrismStamps.draw(index >= 0 ? index : 6)
    byId('route-stamp').classList.toggle('postmarked', currentTrace.solved)
    const recipients = level.tiles.filter(tile => tile.type === 'receiver')
    const address = tile => colors[tile.color] + '光送到 ' + coordinate(tile.x, tile.y)
    byId('mobile-goal').textContent = (inCampaign() ? level.title : '自制邮路') + ' · ' +
      (recipients.length === 1 ? '将' + address(recipients[0]) : '投递 ' + recipients.length + ' 个收件口')
    byId('board-size').textContent = level.w + ' × ' + level.h
    byId('receiver-count').textContent = currentTrace.matched + ' / ' + currentTrace.total
    byId('receivers').replaceChildren(...recipients.map(tile => {
      const light = currentTrace.received[Optics.key(tile.x, tile.y)]
      const correct = light === tile.color
      const line = document.createElement('li')
      const marker = span('i', '', 'receiver-marker')
      marker.style.setProperty('--marker', inks[tile.color])
      const state = correct ? '已签收' : light ? '收到' + colors[light] + '光' : '待投递'
      line.append(marker, span('strong', coordinate(tile.x, tile.y)), span('span', colors[tile.color] + '色件'),
        span('span', state, 'recv-state' + (correct ? ' correct' : '')))
      return line
    }))
    byId('moves').textContent = moves.length
    const best = inCampaign() ? bestScores[level.id] : customBest
    byId('best').textContent = best ? best + ' 步' : '—'
    byId('undo').disabled = byId('reset').disabled = !moves.length
    byId('collected').firstChild.textContent = two(archiveCount()) + ' '
    byId('collected').querySelector('small').textContent = '/ ' + two(levels.length)
    byId('share').hidden = inCampaign()
    const done = currentTrace.solved
    byId('mobile-next').hidden = !done
    byId('mobile-next').textContent = index >= 0 && index < levels.length - 1 ? '已签收 · 下一单' : '已签收 · 查看邮路册'
    const button = byId('primary')
    button.classList.toggle('delivered', done)
    buttonIcon(button, done ? 'check' : 'hint', done ? (index >= 0 && index < levels.length - 1 ? '下一份邮单' : '查看邮路册') : '提示一步')
    byId('feedback').textContent = feedback || (done ? '所有收件口均已签收。' : '')
    board.render(level, turns, currentTrace, {hint})
  }
  function archive() {
    refreshProgress()
    const list = byId('archive-list')
    byId('register-progress').textContent = '已集 ' + archiveCount() + ' / ' + levels.length + ' 枚邮票。选择一条邮路开工。'
    list.replaceChildren(...levels.map((route, index) => {
      const record = bestScores[route.id]
      const b = document.createElement('button')
      b.type = 'button'
      b.className = 'archive-item' + (record ? ' earned' : '') + (route === level ? ' is-selected' : '')
      const art = span('span', '', 'archive-art')
      art.setAttribute('aria-hidden', 'true')
      art.innerHTML = PrismStamps.draw(index)
      const text = document.createElement('span')
      text.append(span('small', 'ROUTE ' + route.id), span('strong', route.title),
        span('em', record ? '已签收 · 最佳 ' + record + ' 步' : '待签收'))
      b.append(art, text)
      b.addEventListener('click', () => {
        byId('archive').close()
        removeRouteHash()
        selectLevel(route)
      })
      return b
    }))
    showDialog(byId('archive'))
  }
  function showPrimary() {
    if (currentTrace.solved) {
      const next = levels[levels.indexOf(level) + 1]
      if (inCampaign() && next) {
        selectLevel(next)
        if (matchMedia('(max-width:720px)').matches) byId('board').scrollIntoView({block:'nearest'})
      } else archive()
      return
    }
    const path = Optics.solve(level, turns)
    if (path?.length) {
      hint = path[0]
      const [x, y] = hint.split(',').map(Number)
      feedback = '转动 ' + coordinate(x, y) + ' 的镜片，再沿光线往下看。'
    } else feedback = '这份邮单暂无可用路线。'
    render()
    if (hint) {
      const [x, y] = hint.split(',').map(Number)
      board.focusCell(x, y)
      document.activeElement.scrollIntoView({block:'nearest'})
    }
  }
  function removeRouteHash() {
    if (!location.hash.startsWith('#route=')) return
    try { history.replaceState(null, '', location.href.split('#')[0]) } catch {}
  }
  function openCustom(route, payload, resume = false) {
    if (payload !== customPayload) customBest = null
    customPayload = payload
    selectLevel(route, resume)
  }
  function workshop() {
    document.querySelectorAll('dialog[open]').forEach(dialog => dialog.close())
    PrismWorkshop.open({level, onPlay(route) {
      const payload = PrismWorkshop.encode(route)
      removeRouteHash()
      openCustom(route, payload)
    }})
  }
  function shareValue() {
    return /^https?:$/.test(location.protocol) ? location.href.split('#')[0] + '#route=' + customPayload : customPayload
  }
  function transfer(mode) {
    transferring = mode
    const sharing = mode === 'share'
    byId('transfer-title').textContent = sharing ? '寄出这份邮单' : '导入邮路'
    byId('transfer-note').textContent = sharing ? '把下方内容发给朋友。离线玩家可从邮路册导入。' : '粘贴朋友寄来的邮路码或完整链接，即可开始投递。'
    byId('mailcode').value = sharing ? shareValue() : ''
    byId('mailcode').readOnly = sharing
    byId('transfer-action').textContent = sharing ? '复制邮路' : '开始投递'
    byId('transfer-result').textContent = ''
    showDialog(byId('transfer'))
    byId('mailcode').focus()
    if (sharing) byId('mailcode').select()
  }
  async function submitTransfer() {
    const field = byId('mailcode')
    if (transferring === 'share') {
      field.focus()
      field.select()
      let copied = false
      try { await navigator.clipboard.writeText(field.value); copied = true } catch {
        try { copied = document.execCommand('copy') } catch {}
      }
      byId('transfer-result').textContent = copied ? '邮路已复制。' : '邮路已选中，请用系统复制命令复制。'
      return
    }
    try {
      const value = field.value.trim()
      const marker = value.indexOf('#route=')
      const payload = marker >= 0 ? value.slice(marker + 7) : value
      const route = PrismWorkshop.decode(payload)
      byId('transfer').close()
      removeRouteHash()
      openCustom(route, payload)
    } catch (err) { byId('transfer-result').textContent = err.message || '邮路码无效。' }
  }
  document.querySelectorAll('[data-action]').forEach(b => b.addEventListener('click', () => {
    switch (b.dataset.action) {
      case 'archive': archive(); break
      case 'edit': workshop(); break
      case 'desk': byId('desk').scrollIntoView({block:'start'}); break
      case 'guide': showDialog(byId('guide')); break
      case 'import': transfer('import'); break
    }
  }))
  document.querySelectorAll('[data-close]').forEach(b => b.addEventListener('click', () => b.closest('dialog').close()))
  for (const d of document.querySelectorAll('.paper-dialog')) {
    d.setAttribute('aria-labelledby', d.querySelector('h2').id ||= d.id + '-title')
    d.addEventListener('click', ev => {
      if (ev.target !== d) return
      const r = d.getBoundingClientRect()
      if (ev.clientX < r.left || ev.clientX > r.right || ev.clientY < r.top || ev.clientY > r.bottom) d.close()
    })
  }
  byId('primary').addEventListener('click', showPrimary)
  byId('mobile-next').addEventListener('click', showPrimary)
  byId('undo').addEventListener('click', undo)
  byId('reset').addEventListener('click', () => selectLevel(level, false))
  byId('share').addEventListener('click', () => transfer('share'))
  byId('transfer-action').addEventListener('click', submitTransfer)
  document.addEventListener('keydown', ev => {
    if (document.querySelector('dialog[open]') || ev.shiftKey || ev.altKey || ev.key.toLowerCase() !== 'z' || !(ev.ctrlKey || ev.metaKey)) return
    ev.preventDefault()
    undo()
  })
  function loadSharedHash() {
    if (!location.hash.startsWith('#route=')) return false
    const payload = location.hash.slice(7)
    try {
      const route = PrismWorkshop.decode(payload)
      openCustom(route, payload, true)
      return true
    } catch (error) {
      removeRouteHash()
      transfer('import')
      byId('transfer-result').textContent = error.message || '邮路码无效。'
      return false
    }
  }
  let restored = false
  if (location.hash.startsWith('#route=')) restored = loadSharedHash()
  if (!restored && saved.last === 'custom' && typeof saved.custom === 'string') {
    try { openCustom(PrismWorkshop.decode(saved.custom), saved.custom, true); restored = true } catch {}
  }
  if (!restored) {
    const route = levels.find(r => r.id === saved.last) || levels[0]
    selectLevel(route)
  }
  window.addEventListener('hashchange', loadSharedHash)
})()
