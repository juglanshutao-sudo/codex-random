(function (root) {
  'use strict';

  const storagePrefix = 'paper-chime.cases.v1.';
  const stepsPerBar = 8;
  const tines = 15;
  const commissions = [
    {
      id: 'eaves', bar: 0,
      story: '修伞的阿婆把纸带寄了过来。旧补丁盖住了两处孔，她还记得那串雨滴落下的声音。',
      task: '在第 1 小节打出两个缺失的旋律孔。',
      damage: [
        [2, 7, '第一滴高音落下后，旋律先向下，再往上走一级。找找这段折返里空着的位置。'],
        [5, 11, '小节后半段，低音之后有一滴雨溅得最高。原样里这一格应当有孔。'],
      ],
    },
    {
      id: 'bird-post', bar: 3,
      story: '候鸟观察站随信附上一张纸带。转抄鸟鸣时，记录员多点了两下，回声变得拥挤。',
      task: '在第 4 小节填掉两个多余的孔。',
      damage: [
        [26, 9, '鸟儿应在第二拍停一停。比对原样，找出这一拍开头闯进来的孔。'],
        [27, 7, '停顿之后只有一只鸟回答。对照原样，答声下面多打了一个孔。'],
      ],
    },
    {
      id: 'midnight-local', bar: 2,
      story: '末班车的乘务员把报站曲夹在车票里。一个音偏了一行，下一盏站灯亮起前的高音也丢了。',
      task: '在第 3 小节移正一个错位孔，再打出一个缺失的孔。',
      damage: [
        [20, 9, '小节中间，车轮声重复开头的双音。第二组的高音偏高了一行，先填掉偏高的孔。'],
        [20, 8, '第三拍应当重复第一拍的双音。把两列对齐看，较高的一行应当也有孔。'],
        [23, 11, '这列车进站前还有一声高音。看看末拍的后半拍，那里漏了一个孔。'],
      ],
    },
  ];

  function cell(step, pitch) { return step * tines + pitch; }
  function coordinates(key) { return [Math.floor(key / tines), key % tines]; }
  function pitchName(pitch) { return 'CDEFGAB'[pitch % 7] + (4 + Math.floor(pitch / 7)); }

  function scoreWithNotes(preset, notes) {
    const { id, title, description, bpm, steps } = preset;
    return Object.freeze({ id, title, description, bpm, steps, notes: Object.freeze(notes) });
  }

  function create(presets, storage) {
    if (storage === undefined) {
      try { storage = root.localStorage; } catch { /* Private browsing may disable local storage. */ }
    }

    function read(key) {
      try {
        const value = storage?.getItem(storagePrefix + key);
        if (value != null) return JSON.parse(value);
      } catch { /* Start with the commission as originally received. */ }
      return undefined;
    }

    function readProgress(id, bar) {
      const saved = read(id);
      const start = cell(bar * stepsPerBar, 0);
      const end = start + stepsPerBar * tines;
      if (typeof saved?.completed !== 'boolean' || !Array.isArray(saved.changes) ||
        saved.changes.length > stepsPerBar * tines || new Set(saved.changes).size !== saved.changes.length ||
        !saved.changes.every(key => Number.isInteger(key) && key >= start && key < end)) return null;
      return saved;
    }

    const states = new Map();
    for (const { id, story, bar, task, damage } of commissions) {
      const preset = presets.find(song => song.id === id);
      if (!preset) throw new TypeError('找不到修复委托所需的原曲：' + id);
      const entry = Object.freeze({ id, title: preset.title, story, bar, presetId: id, task });
      const target = scoreWithNotes(preset, preset.notes.map(note => Object.freeze([...note])));
      const clues = new Map(damage.map(([step, pitch, text]) => [cell(step, pitch), text]));
      const saved = readProgress(id, bar);
      states.set(id, {
        entry, target, clues, original: new Set(target.notes.map(([s, p]) => cell(s, p))),
        changes: new Set(saved?.changes ?? clues.keys()), completed: saved?.completed ?? false,
        undo: [], redo: [], hintKey: null, hintLevel: 0, score: null,
      });
    }
    const entries = Object.freeze([...states.values()].map(state => state.entry));
    const selected = read('selection');
    let activeId = selected === null || states.has(selected) ? selected : entries[0].id;
    const current = () => states.get(activeId);
    const pending = new Map();

    // Write each case independently so activity on another commission keeps its own progress.
    function save(key, value) {
      pending.set(key, JSON.stringify(value));
      try {
        if (!storage) return;
        for (const [id, serialized] of pending) {
          storage.setItem(storagePrefix + id, serialized);
          pending.delete(id);
        }
      } catch { /* In-memory play continues; the next save retries these writes. */ }
    }

    function saveCase(state) {
      save(state.entry.id, { changes: [...state.changes], completed: state.completed });
    }

    function refresh(state) {
      if (!state || pending.has(state.entry.id)) return;
      const saved = readProgress(state.entry.id, state.entry.bar);
      if (!saved) return;
      state.completed = saved.completed;
      if (saved.changes.length === state.changes.size && saved.changes.every(key => state.changes.has(key))) return;
      state.changes = new Set(saved.changes);
      state.score = null;
      state.undo.length = 0;
      state.redo.length = 0;
    }

    function present(state) {
      if (!state) return null;
      if (!state.score) {
        const notes = state.target.notes.filter(([s, p]) => !state.changes.has(cell(s, p)));
        for (const key of state.changes) {
          if (!state.original.has(key)) notes.push(Object.freeze(coordinates(key)));
        }
        notes.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
        state.score = scoreWithNotes(state.target, notes);
      }
      return state.score;
    }

    function flip(state, key) {
      if (!state.changes.delete(key)) state.changes.add(key);
      state.score = null;
      saveCase(state);
      return true;
    }

    function restore(from, to) {
      const state = current();
      refresh(state);
      if (!state?.[from].length) return false;
      const key = state[from].pop();
      state[to].push(key);
      return flip(state, key);
    }

    function select(id) {
      if (activeId === id || (id !== null && !states.has(id))) return false;
      activeId = id;
      refresh(current());
      save('selection', id);
      return true;
    }

    return {
      entries,
      get activeId() { return activeId; },
      get current() { return current()?.entry ?? null; },
      get score() { return present(current()); },
      get target() { return current()?.target ?? null; },
      get isComplete() { return current()?.changes.size === 0; },
      get canUndo() { return Boolean(current()?.undo.length); },
      get canRedo() { return Boolean(current()?.redo.length); },

      select,
      leave() { return select(null); },
      completed(id = activeId) { return Boolean(states.get(id)?.completed); },

      toggle(step, pitch) {
        const state = current();
        if (!state || !Number.isInteger(step) || Math.floor(step / stepsPerBar) !== state.entry.bar ||
          !Number.isInteger(pitch) || pitch < 0 || pitch >= tines) return false;
        const key = cell(step, pitch);
        const wasChanged = state.changes.has(key);
        refresh(state);
        if (state.changes.has(key) !== wasChanged) return true; // Another tab already made this edit.
        state.undo.push(key);
        if (state.undo.length > 100) state.undo.shift();
        state.redo.length = 0;
        return flip(state, key);
      },
      undo() { return restore('undo', 'redo'); },
      redo() { return restore('redo', 'undo'); },

      check() {
        const state = current();
        if (!state) return { solved: false, missing: 0, extra: 0 };
        refresh(state);
        let missing = 0;
        for (const key of state.changes) if (state.original.has(key)) missing++;
        const solved = state.changes.size === 0;
        if (solved && !state.completed) {
          state.completed = true;
          saveCase(state);
        }
        return { solved, missing, extra: state.changes.size - missing };
      },

      hint() {
        const state = current();
        if (!state) return { text: '请选择一份修复委托。', step: null };
        if (!state.changes.size) return { text: '孔位都已对齐，可以校验纸带了。', step: null };
        const key = state.changes.values().next().value;
        if (state.hintKey !== key) {
          state.hintKey = key;
          state.hintLevel = 0;
        }
        state.hintLevel = Math.min(3, state.hintLevel + 1);
        const [step, pitch] = coordinates(key);
        const offset = step % stepsPerBar;
        const missing = state.original.has(key);
        const where = '第 ' + (state.entry.bar + 1) + ' 小节第 ' + (Math.floor(offset / 2) + 1) + ' 拍' + (offset % 2 ? '后半拍' : '正拍');
        if (state.hintLevel === 1) {
          const half = offset < 4 ? '前半段' : '后半段';
          const action = missing ? '少了一个孔' : '多了一个孔';
          return { text: state.clues.get(key) || '看看小节的' + half + '，这里' + action + '。', step };
        }
        if (state.hintLevel === 2) {
          return { text: '找到' + where + '。' + (missing ? '这一列还缺一个孔。' : '这一列有一个孔需要填平。'), step };
        }
        return { text: '在' + where + '的 ' + pitchName(pitch) + ' 行' + (missing ? '打孔。' : '填掉这个孔。'), step, pitch };
      },

      reset(id = activeId) {
        const state = states.get(id);
        if (!state) return false;
        state.changes = new Set(state.clues.keys());
        state.score = null;
        state.completed = false;
        state.undo.length = 0;
        state.redo.length = 0;
        state.hintKey = null;
        saveCase(state);
        return true;
      },
    };
  }

  const api = { create };
  root.ChimeCases = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(globalThis);
