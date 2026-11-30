(() => {
  'use strict';

  const ROWS = Object.freeze([
    'C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4',
    'C5', 'D5', 'E5', 'F5', 'G5', 'A5', 'B5', 'C6',
  ]);
  const STEP_COUNT = 32;

  // Each line is one 4/4 bar. Spaces advance the strip by one eighth note.
  // A plus joins simultaneous punches, and a dash leaves the paper intact.
  const library = [
    {
      id: 'night-train', title: '夜行列车', bpm: 92, mood: '小调夜曲',
      bars: [
        'E4+E5 B4 G5 - G4+B4 B4 D5 E5',
        'C4+E5 G4 D5 - E4+C5 G4 B4 -',
        'A4+E5 E4 G5 A5 C5+G5 E4 E5 D5',
        'G4+D5 B4 G5 - D4+B4 A4 B4 -',
      ],
    },
    {
      id: 'rain', title: '檐下听雨', bpm: 68, mood: '雨声慢板',
      bars: [
        'F4+A5 - - C6 C5+G5 - E5 -',
        'C4+G5 - E5 - G4+D5 - - E5',
        'D4+F5 - - A5 A4+E5 - F5 D5',
        'G4+C5 - D5 - G4+B4 - D5 -',
      ],
    },
    {
      id: 'kite', title: '纸鸢', bpm: 116, mood: '轻快小品',
      bars: [
        'C4+C5 E5 G4 A5 - G5 E5 -',
        'F4+C5 D5 A4 G5 - A5 C6 -',
        'A4+E5 G5 C5 C6 - A5 G5 E5',
        'G4+D5 G5 B4 D5 G4 - B4 D5',
      ],
    },
  ];
  const PRESETS = Object.freeze(library.map(({ id, title, bpm, mood }) =>
    Object.freeze({ id, title, bpm, mood })));

  function validate(value) {
    if (!value || typeof value.title !== 'string') throw new TypeError('纸带缺少曲名');
    const title = value.title.trim();
    if (!title || Array.from(title).length > 40) throw new RangeError('曲名应为 1 至 40 个字');
    if (!Number.isInteger(value.bpm) || value.bpm < 50 || value.bpm > 180) {
      throw new RangeError('速度应为 50 至 180 之间的整数');
    }
    if (!Array.isArray(value.steps) || value.steps.length !== STEP_COUNT) {
      throw new TypeError('纸带应含有 32 个八分音符位置');
    }
    const steps = Array.from(value.steps, chord => {
      if (!Array.isArray(chord)) throw new TypeError('每个位置应含有一个音符列表');
      for (const row of chord) {
        if (!Number.isInteger(row) || row < 0 || row >= ROWS.length) {
          throw new RangeError('音符超出纸带音域');
        }
      }
      return Array.from(new Set(chord)).sort((a, b) => a - b);
    });
    return { title, bpm: value.bpm, steps };
  }

  function newScore(presetId = 'night-train') {
    const preset = library.find(entry => entry.id === presetId);
    if (!preset) throw new RangeError('未知的预设纸带');
    const steps = preset.bars.join(' ').split(' ').map(event =>
      event === '-' ? [] : event.split('+').map(pitch => ROWS.indexOf(pitch)));
    return validate({ title: preset.title, bpm: preset.bpm, steps });
  }

  function blankScore() {
    return { title: '未命名纸带', bpm: 92, steps: Array.from({ length: STEP_COUNT }, () => []) };
  }

  function copyScore(score) {
    return { ...score, steps: score.steps.map(chord => chord.slice()) };
  }

  function createHistory(initial) {
    const snapshots = [validate(initial)];
    let position = 0;

    function replace(value) {
      const next = validate(value);
      if (JSON.stringify(next) === JSON.stringify(snapshots[position])) return false;
      snapshots.splice(position + 1, snapshots.length, next);
      position += 1;
      return true;
    }

    return {
      get score() { return copyScore(snapshots[position]); },
      get canUndo() { return position > 0; },
      get canRedo() { return position < snapshots.length - 1; },
      replace,
      toggle(stepIndex, rowIndex) {
        if (!Number.isInteger(stepIndex) || stepIndex < 0 || stepIndex >= STEP_COUNT ||
            !Number.isInteger(rowIndex) || rowIndex < 0 || rowIndex >= ROWS.length) {
          throw new RangeError('打孔位置超出纸带');
        }
        const next = copyScore(snapshots[position]);
        const chord = next.steps[stepIndex];
        const index = chord.indexOf(rowIndex);
        if (index < 0) chord.push(rowIndex);
        else chord.splice(index, 1);
        return replace(next);
      },
      undo() {
        if (position === 0) return false;
        position -= 1;
        return true;
      },
      redo() {
        if (position === snapshots.length - 1) return false;
        position += 1;
        return true;
      },
    };
  }

  const model = Object.freeze({ ROWS, PRESETS, newScore, blankScore, validate, createHistory });
  if (typeof window !== 'undefined') window.PianolaScore = model;
  if (typeof module === 'object' && module.exports) module.exports = model;
})();
