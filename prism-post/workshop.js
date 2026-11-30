/* The share record contains dimensions, UTF-8 text, and two bytes per piece. */
(function (root) {
  'use strict'

  const TYPES = ['source', 'receiver', 'mirror', 'splitter', 'wall']
  const DIRECTIONS = ['E', 'S', 'W', 'N']
  const TOOLS = [
    ['source', '光源'], ['receiver', '收件口'], ['mirror', '反射镜'],
    ['splitter', '分光镜'], ['wall', '挡板'], ['erase', '橡皮']
  ]
  const COLORS = ['红', '绿', '黄（红＋绿）', '蓝', '品红（红＋蓝）', '青（绿＋蓝）', '白（红＋绿＋蓝）']
  const DRAFT_KEY = 'prism-post.workshop.1'
  const BAD_RECORD = '这份光路图纸已损坏，请重新复制完整的分享链接。'
  const encoder = new TextEncoder()
  const decoder = new TextDecoder('utf-8', { fatal: true })
  let draft = null
  let opened = null

  function cleanText(value, limit) {
    if (typeof value !== 'string') return ''
    const clean = value.replace(/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/gu, ' ').trim()
    return Array.from(clean).slice(0, limit).join('')
  }

  function newBoard() {
    return { id: 'draft', title: '未命名光路', brief: '', w: 8, h: 6, tiles: [] }
  }

  function copyBoard(level) {
    return {
      id: 'draft', title: cleanText(level.title, 48), brief: cleanText(level.brief, 180),
      w: level.w, h: level.h, tiles: level.tiles.map(tile => ({ ...tile }))
    }
  }

  function isOptic(tile) {
    return tile && (tile.type === 'mirror' || tile.type === 'splitter')
  }

  function isMovable(tile) {
    return isOptic(tile) && !tile.fixed
  }

  function toBase64Url(bytes) {
    return btoa(String.fromCharCode(...bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/u, '')
  }

  function pack(level) {
    const title = encoder.encode(cleanText(level.title, 48))
    const brief = encoder.encode(cleanText(level.brief, 180))
    const bytes = [level.w, level.h, title.length, brief.length >> 8, brief.length & 255, ...title, ...brief]
    const tiles = [...level.tiles].sort((a, b) => a.y - b.y || a.x - b.x)
    for (const tile of tiles) {
      let flags = 0
      if (tile.type === 'source') flags = (DIRECTIONS.indexOf(tile.dir) << 3) | tile.color
      if (tile.type === 'receiver') flags = tile.color
      if (isOptic(tile)) flags = tile.turn | (tile.fixed ? 2 : 0)
      bytes.push(tile.y * level.w + tile.x, (TYPES.indexOf(tile.type) << 5) | flags)
    }
    return '1.' + toBase64Url(bytes)
  }

  function unpack(record) {
    if (typeof record !== 'string' || record.length > 1538 || !/^1\.[A-Za-z0-9_-]{7,1536}$/u.test(record)) {
      throw new Error(BAD_RECORD)
    }
    let bytes
    try {
      bytes = Uint8Array.from(atob(record.slice(2).replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0))
    } catch {
      throw new Error(BAD_RECORD)
    }
    const [w, h, titleLength, briefHi, briefLo] = bytes
    const briefLength = briefHi * 256 + briefLo
    const textEnd = 5 + titleLength + briefLength
    const tileBytes = bytes.length - textEnd
    if (w < 4 || w > 10 || h < 4 || h > 8 || titleLength > 192 || briefLength > 720 ||
        tileBytes < 0 || tileBytes % 2 || tileBytes > w * h * 2 || toBase64Url(bytes) !== record.slice(2)) {
      throw new Error(BAD_RECORD)
    }

    let title, brief
    try {
      title = decoder.decode(bytes.slice(5, 5 + titleLength))
      brief = decoder.decode(bytes.slice(5 + titleLength, textEnd))
    } catch {
      throw new Error(BAD_RECORD)
    }
    if (cleanText(title, 48) !== title || cleanText(brief, 180) !== brief) throw new Error(BAD_RECORD)

    const tiles = []
    const occupied = new Set()
    for (let i = textEnd; i < bytes.length; i += 2) {
      const index = bytes[i]
      const type = TYPES[bytes[i + 1] >> 5]
      const flags = bytes[i + 1] & 31
      if (!type || index >= w * h || occupied.has(index)) throw new Error(BAD_RECORD)
      const tile = { x: index % w, y: Math.floor(index / w), type }
      if (type === 'source' || type === 'receiver') {
        tile.color = flags & 7
        if (!tile.color || (type === 'receiver' && flags > 7)) throw new Error(BAD_RECORD)
        if (type === 'source') tile.dir = DIRECTIONS[flags >> 3]
      } else if (isOptic(tile)) {
        if (flags > 3) throw new Error(BAD_RECORD)
        tile.turn = flags & 1
        if (flags & 2) tile.fixed = true
      } else if (flags) {
        throw new Error(BAD_RECORD)
      }
      tiles.push(tile)
      occupied.add(index)
    }
    if (tiles.filter(isMovable).length > 12) throw new Error('一份图纸最多可放置 12 面活动镜。')
    tiles.sort((a, b) => a.y - b.y || a.x - b.x)
    const level = { title, brief, w, h, tiles }
    let hash = 2166136261
    const canonical = pack(level)
    for (let i = 0; i < canonical.length; i++) hash = Math.imul(hash ^ canonical.charCodeAt(i), 16777619)
    level.id = 'custom-' + (hash >>> 0).toString(36)
    return level
  }

  function solutionFor(level) {
    const error = root.Optics.validate(level)
    if (error) throw new Error(error)
    const moves = root.Optics.solve(level)
    if (moves === null) throw new Error('目前没有可行路线。调整光源、收件口或镜片的位置后再验证。')
    if (!moves.length) throw new Error('开局时所有收件口都已点亮。请改变镜片的初始朝向。')
    return moves
  }

  function encode(level) {
    solutionFor(level)
    if (!cleanText(level.title, 48)) throw new Error('请先给光路起个名字。')
    return pack(level)
  }

  function decode(record) {
    const level = unpack(record)
    if (!level.title) throw new Error('这份图纸缺少名称。')
    solutionFor(level)
    return level
  }

  function readDraft() {
    if (draft) return copyBoard(draft)
    try {
      const saved = root.localStorage.getItem(DRAFT_KEY)
      if (saved) return unpack(saved)
    } catch { /* Storage can be unavailable on offline pages. */ }
    return null
  }

  function saveDraft(level) {
    draft = copyBoard(level)
    try { root.localStorage.setItem(DRAFT_KEY, pack(draft)) } catch { /* Keep the in-memory draft. */ }
  }

  function addOption(select, value, name) {
    const option = document.createElement('option')
    option.value = value
    option.textContent = name
    select.append(option)
  }

  function open({ level, onPlay, onClose } = {}) {
    if (opened) {
      opened.focus()
      return opened
    }
    let current = readDraft() || newBoard()
    let tool = 'source'
    let verified = null
    const history = []
    const dialog = document.createElement('dialog')
    opened = dialog
    dialog.className = 'pw-dialog'
    dialog.setAttribute('aria-labelledby', 'pw-heading')
    dialog.innerHTML = `
      <div class="pw-shell">
        <header class="pw-header">
          <h2 id="pw-heading" tabindex="-1" autofocus>自制光路</h2>
          <button class="pw-close" type="button" aria-label="关闭制图室">×</button>
        </header>
        <div class="pw-document">
          <label class="pw-text-label pw-title-label">图纸名称<input class="pw-title" autocomplete="off" spellcheck="false"></label>
          <label class="pw-text-label pw-brief-label">投递说明（选填，限 180 字）<textarea class="pw-brief" rows="2" placeholder="给试投者留一句提示"></textarea></label>
          <div class="pw-file-actions"><button type="button" data-action="blank">新建空白</button><button type="button" data-action="copy">复制当前关</button><button type="button" data-action="undo">撤销编辑</button></div>
        </div>
        <div class="pw-workbench">
          <div class="pw-canvas"><div class="pw-board"></div><div class="pw-caption"><span class="pw-size"></span><span class="pw-count"></span></div></div>
          <section class="pw-tools" aria-labelledby="pw-tools-title">
            <h3 id="pw-tools-title">器件盒</h3>
            <div class="pw-brushes" role="group" aria-label="选择器件"></div>
            <div class="pw-properties">
              <label data-field="color">投递颜色<select class="pw-color"></select></label>
              <label data-field="dir">发光方向<select class="pw-dir"></select></label>
              <label data-field="turn">初始朝向<select class="pw-turn"></select></label>
              <label data-field="fixed" class="pw-fixed"><input type="checkbox">固定镜片</label>
            </div>
            <p class="pw-help"></p>
          </section>
        </div>
        <footer class="pw-footer">
          <p class="pw-feedback" role="status" aria-live="polite" aria-atomic="true"></p>
          <div class="pw-submit"><button type="button" data-action="verify">验证光路</button><button type="button" data-action="play" class="pw-primary">开始试投 <span aria-hidden="true">→</span></button></div>
        </footer>
      </div>`
    const find = selector => dialog.querySelector(selector)
    const title = find('.pw-title')
    const brief = find('.pw-brief')
    const color = find('.pw-color')
    const direction = find('.pw-dir')
    const turn = find('.pw-turn')
    const fixed = find('.pw-fixed input')
    const feedback = find('.pw-feedback')
    const undo = find('[data-action="undo"]')
    const currentCopy = find('[data-action="copy"]')
    const brushes = find('.pw-brushes')

    for (const [value, label] of TOOLS) {
      const button = document.createElement('button')
      button.type = 'button'
      button.dataset.tool = value
      const icon = document.createElement('span')
      icon.setAttribute('aria-hidden', 'true')
      icon.className = 'pw-icon pw-icon-' + value
      button.append(icon, document.createTextNode(label))
      brushes.append(button)
    }
    COLORS.forEach((name, i) => addOption(color, String(i + 1), name))
    const directionLabels = ['向右 →', '向下 ↓', '向左 ←', '向上 ↑']
    directionLabels.forEach((name, i) => addOption(direction, DIRECTIONS[i], name))
    addOption(turn, '0', '右倾 ／')
    addOption(turn, '1', '左倾 ＼')

    function message(text, kind = '') {
      feedback.textContent = text
      feedback.dataset.kind = kind
    }

    function refreshTools() {
      for (const button of brushes.querySelectorAll('button')) button.setAttribute('aria-pressed', String(button.dataset.tool === tool))
      const colored = tool === 'source' || tool === 'receiver'
      const optic = tool === 'mirror' || tool === 'splitter'
      find('.pw-properties').hidden = !colored && !optic
      find('[data-field="color"]').hidden = !colored
      find('[data-field="dir"]').hidden = tool !== 'source'
      find('[data-field="turn"]').hidden = !optic
      find('[data-field="fixed"]').hidden = !optic
      find('.pw-help').textContent = tool === 'erase' ? '点选图纸上的器件即可移除。' : '点选方格放置器件，可覆盖已有器件。'
    }

    function redraw() {
      title.value = current.title
      brief.value = current.brief
      undo.disabled = !history.length
      const trace = root.Optics.trace(current, {})
      board.render(current, {}, trace, { editing: true })
      find('.pw-size').textContent = current.w + ' × ' + current.h + ' 方格'
      find('.pw-count').textContent = '收件口亮起 ' + trace.matched + ' / ' + trace.total
    }

    function remember() {
      history.push(copyBoard(current))
      if (history.length > 48) history.shift()
    }

    function change() {
      verified = null
      message('')
      saveDraft(current)
      redraw()
    }

    function paint(x, y) {
      const index = current.tiles.findIndex(tile => tile.x === x && tile.y === y)
      const old = current.tiles[index]
      let tile = null
      if (tool !== 'erase') {
        tile = { x, y, type: tool }
        if (tool === 'source') tile.dir = direction.value
        if (tool === 'receiver' || tool === 'source') tile.color = Number(color.value)
        if (isOptic(tile)) {
          tile.turn = Number(turn.value)
          if (fixed.checked) tile.fixed = true
        }
      }
      if (!tile && !old) return
      if (tile && old && Object.keys(tile).every(key => tile[key] === old[key]) && Boolean(tile.fixed) === Boolean(old.fixed)) return
      if (isMovable(tile) && !isMovable(old) && current.tiles.filter(isMovable).length >= 12) {
        message('已有 12 面活动镜。可固定这面镜片，或先移除一面活动镜。', 'error')
        return
      }
      remember()
      if (old) current.tiles.splice(index, 1)
      if (tile) current.tiles.push(tile)
      change()
    }

    const board = root.PrismBoard.mount(find('.pw-board'), { onCell: paint })
    currentCopy.disabled = !level
    brushes.addEventListener('click', event => {
      const button = event.target.closest('[data-tool]')
      if (!button) return
      tool = button.dataset.tool
      refreshTools()
    })
    function bindText(field, property, limit) {
      let editing = false
      function update() {
        const value = Array.from(field.value).slice(0, limit).join('')
        if (field.value !== value) field.value = value
        if (current[property] === value) return
        if (!editing) remember()
        editing = true
        current[property] = value
        undo.disabled = false
        verified = null
        message('')
        saveDraft(current)
      }
      field.addEventListener('input', event => {
        if (!event.isComposing) update()
      })
      field.addEventListener('compositionend', update)
      field.addEventListener('blur', () => { editing = false })
    }
    bindText(title, 'title', 48)
    bindText(brief, 'brief', 180)
    find('[data-action="blank"]').addEventListener('click', () => {
      remember()
      current = newBoard()
      change()
    })
    currentCopy.addEventListener('click', () => {
      if (!level) return
      remember()
      current = copyBoard(level)
      change()
    })
    undo.addEventListener('click', () => {
      if (!history.length) return
      current = history.pop()
      change()
    })
    let playOnClose = null
    function verify(play) {
      try {
        if (!cleanText(current.title, 48)) {
          title.focus()
          throw new Error('请先给光路起个名字。')
        }
        if (!verified) verified = solutionFor(current)
        if (play) {
          playOnClose = unpack(pack(current))
          dialog.close()
        } else {
          message('验证通过。最少旋转 ' + verified.length + ' 次即可投递。', 'success')
        }
      } catch (error) {
        message(error.message, 'error')
      }
    }
    find('[data-action="verify"]').addEventListener('click', () => verify(false))
    find('[data-action="play"]').addEventListener('click', () => verify(true))
    find('.pw-close').addEventListener('click', () => dialog.close())
    dialog.addEventListener('close', () => {
      saveDraft(current)
      if (board.destroy) board.destroy()
      dialog.remove()
      opened = null
      if (playOnClose) {
        if (onPlay) onPlay(playOnClose)
      } else if (onClose) onClose()
    }, { once: true })
    document.body.append(dialog)
    redraw()
    refreshTools()
    dialog.showModal()
    return dialog
  }

  root.PrismWorkshop = Object.freeze({ open, encode, decode })
})(typeof globalThis === 'object' ? globalThis : window)
