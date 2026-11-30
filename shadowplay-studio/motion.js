(() => {
  'use strict';

  const scenes = [
    { id: 'borrow', name: '蕉荫借扇', synopsis: '悟空趋前作揖，铁扇公主把芭蕉扇轻轻一收。' },
    { id: 'gale', name: '风起翠云', synopsis: '公主振袖挥扇，一阵疾风把悟空掀得连退数步。' },
    { id: 'farewell', name: '拜别西行', synopsis: '悟空低身拜谢，回望翠云山，踏上西行路。' }
  ];

  // Each beat gives the time, then the foot position and three joint angles
  // for Wukong and the Princess. Repeated poses let a gesture read on stage.
  const scores = {
    borrow: [
      [0,   [340, 410,  0,   0,   0], [675, 410,  0,   0,   0]],
      [0.8, [363, 399, -3,   9, -10], [675, 410,  0,   0,   0]],
      [1.5, [401, 410,  5,  -9, -12], [675, 410, -3,   4,   6]],
      [2.3, [409, 420, 20, -32, -22], [675, 410, -3,   4,   6]],
      [3,   [409, 420, 20, -32, -22], [681, 409,  5,  18,  20]],
      [3.8, [409, 417, 13, -38, -12], [697, 410, 10,  35,  32]],
      [4.6, [402, 410,  2, -23,  -5], [697, 410, 10,  35,  32]],
      [6,   [400, 410,  4, -16,  -8], [693, 410,  5,  23,  27]]
    ],
    gale: [
      [0,   [345, 410,  3,  -6,  -5], [675, 410,   0,  10,  13]],
      [0.8, [360, 409,  9, -15, -12], [683, 412,  12,  49,  24]],
      [1.3, [360, 412, 10, -16, -12], [690, 416,  17,  57,  34]],
      [1.6, [344, 391, -9, -38, -20], [653, 402, -19, -24, -15]],
      [2.1, [290, 358,-22, -61, -33], [650, 406, -15, -29, -19]],
      [2.7, [255, 423,-16, -34,  15], [654, 410,  -7, -12,  -6]],
      [3.2, [239, 395, -8, -28,   4], [661, 409,  -3,   0,   5]],
      [3.8, [228, 414, 10, -14, -12], [665, 410,   0,  14,  16]],
      [5,   [237, 410,  4, -12, -19], [665, 410,   0,  14,  16]]
    ],
    farewell: [
      [0,   [344, 410,  0,   0,   0], [675, 410,   0,   0,   0]],
      [1,   [368, 409,  5, -19, -15], [670, 409,  -6,  10,   9]],
      [1.9, [377, 425, 23, -33, -18], [666, 414, -13,  23,  13]],
      [2.6, [377, 425, 23, -33, -18], [666, 414, -13,  23,  13]],
      [3.4, [365, 410,  5, -18,  -9], [672, 410,  -4,  35,  17]],
      [4.2, [320, 397, -9,   8, -17], [672, 410,  -4,  35,  17]],
      [4.9, [285, 410,  5, -24, -10], [672, 410,  -3,  23,   7]],
      [5.6, [285, 410,  5, -24, -10], [672, 410,  -3,  12,   5]],
      [6.3, [249, 395,-12,   5, -15], [673, 410,  -2,   7,   4]],
      [7,   [211, 410, -4,   2,  -4], [673, 410,  -2,   7,   4]]
    ]
  };

  const ranges = {
    x: [150, 850], y: [350, 445],
    body: [-24, 24], arm: [-65, 65], elbow: [-70, 70]
  };
  const channels = Object.keys(ranges);
  const cast = ['monkey', 'princess'];
  const storageVersion = 1;
  const storageKey = id => 'shadowplay-studio:scene:' + id;
  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
  const snap = time => Math.round(time * 10) / 10;

  function pose([x, y, body, arm, elbow]) {
    return { x, y, body, arm, elbow };
  }

  function newScene(id) {
    if (!Object.hasOwn(scores, id)) throw new RangeError('未知场次');
    const frames = scores[id].map(([time, monkey, princess]) => ({
      time, monkey: pose(monkey), princess: pose(princess)
    }));
    return { id, duration: frames[frames.length - 1].time, frames };
  }

  function copyPoses(frame) {
    return { monkey: { ...frame.monkey }, princess: { ...frame.princess } };
  }

  function sample(scene, time) {
    const frames = scene.frames;
    const t = clamp(Number.isFinite(time) ? time : 0, 0, scene.duration);
    const rightIndex = frames.findIndex(frame => frame.time >= t);
    const right = frames[rightIndex];
    if (right.time === t) return copyPoses(right);
    const left = frames[rightIndex - 1];
    const progress = (t - left.time) / (right.time - left.time);
    const eased = progress * progress * (3 - 2 * progress);
    const result = { monkey: {}, princess: {} };
    for (const actor of cast) {
      for (const channel of channels) {
        const start = left[actor][channel];
        result[actor][channel] = start + (right[actor][channel] - start) * eased;
      }
    }
    return result;
  }

  function upsertFrame(scene, time, poses) {
    if (!Number.isFinite(time)) return -1;
    const target = snap(clamp(time, 0, scene.duration));
    const frame = { time: target, monkey: {}, princess: {} };
    for (const actor of cast) {
      for (const channel of channels) {
        const value = poses?.[actor]?.[channel];
        if (!Number.isFinite(value)) return -1;
        frame[actor][channel] = clamp(value, ...ranges[channel]);
      }
    }
    const index = scene.frames.findIndex(existing => existing.time >= target);
    const replace = scene.frames[index].time === target;
    scene.frames.splice(index, replace ? 1 : 0, frame);
    return index;
  }

  function deleteFrame(scene, time) {
    const index = scene.frames.findIndex(frame => frame.time === snap(time));
    if (index <= 0 || index === scene.frames.length - 1) return false;
    scene.frames.splice(index, 1);
    return true;
  }

  function validPose(value) {
    return channels.every(channel => {
      const [min, max] = ranges[channel];
      const number = value?.[channel];
      return Number.isFinite(number) && number >= min && number <= max;
    });
  }

  function validScene(scene, id) {
    if (!Object.hasOwn(scores, id) || scene?.id !== id) return false;
    const score = scores[id];
    const duration = score[score.length - 1][0];
    const frames = scene.frames;
    if (scene.duration !== duration || !Array.isArray(frames) || frames.length < 2 ||
        frames.length > duration * 10 + 1 || frames[0]?.time !== 0 ||
        frames[frames.length - 1]?.time !== duration) return false;
    return frames.every((frame, i) => {
      const time = frame?.time;
      return Number.isFinite(time) && time === snap(time) &&
        (i === 0 || time > frames[i - 1].time) && cast.every(actor => validPose(frame[actor]));
    });
  }

  function saveScene(scene) {
    try {
      if (!validScene(scene, scene?.id)) return false;
      const entry = JSON.stringify({ version: storageVersion, scene });
      globalThis.localStorage.setItem(storageKey(scene.id), entry);
      return true;
    } catch {
      return false;
    }
  }

  function loadScene(id) {
    try {
      const entry = JSON.parse(globalThis.localStorage.getItem(storageKey(id)));
      if (entry?.version === storageVersion && validScene(entry.scene, id)) return entry.scene;
    } catch {
      // Some browsers disable storage for file URLs or private windows.
    }
    return newScene(id);
  }

  globalThis.ShadowMotion = { scenes, newScene, sample, upsertFrame, deleteFrame, saveScene, loadScene };
})();
