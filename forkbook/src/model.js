(() => {
  'use strict';

  const arts = ['magpie', 'sparrow', 'swallow', 'leaf', 'none'];
  const tones = ['paper', 'sage', 'rose'];

  // Landscape sheet viewed from its printed side. Turn the top row 180°.
  const sheet = Object.freeze([
    Object.freeze([5, 4, 3, 2]),
    Object.freeze([6, 7, 8, 1])
  ]);

  function fresh() {
    return {
      version: 1,
      pages: [
        {
          title: '街角寻鸟',
          body: '天刚泛白，一张观鸟记录贴上我的鞋。纸角沾着面粉，背面画了三只鸟。趁晨走队还没散，我得把它还给失主。',
          art: 'magpie', tone: 'paper',
          choices: [{ label: '我去问面包师', to: 2 }, { label: '我看看鸟画', to: 3 }]
        },
        {
          title: '晨炉边的铅笔',
          body: '面包师拍掉袖口的粉。「有个女孩借了铅笔，说要找一只白尾巴。」她朝河堤扬扬下巴，又指给我看广场上的观鸟摊。',
          art: 'sparrow', tone: 'sage',
          choices: [{ label: '我赶去河堤', to: 4 }, { label: '我打听观鸟摊', to: 5 }]
        },
        {
          title: '第三根电线',
          body: '纸上三只鸟，两只尾尖涂黑，一只留白。我抬头，三根电线正兜着一排麻雀。一头牵到广场的喇叭，一头绕进河堤的柳梢。',
          art: 'magpie', tone: 'paper',
          choices: [{ label: '我往广场去', to: 5 }, { label: '我沿柳梢找', to: 4 }]
        },
        {
          title: '河堤的缺页',
          body: '栏杆边的女孩正翻一本缺页的线圈本。纸边的小孔像一排豁牙。她低头的时候，一截白尾巴从柳梢闪进长椅底下。',
          art: 'leaf', tone: 'rose',
          choices: [{ label: '我对齐纸边', to: 6 }, { label: '我指给她看', to: 7 }]
        },
        {
          title: '空凳上的书包',
          body: '观鸟摊上压着一块「今日鸟讯」的木牌。女孩从书包里抽出线圈本，正缺我手里这一页。「摊子要收啦，那只白尾巴还没记上。」',
          art: 'leaf', tone: 'sage',
          choices: [{ label: '我陪她找鸟', to: 7 }, { label: '我帮她收鸟讯', to: 8 }]
        },
        {
          title: '失而复得的一页',
          body: '撕口一齿一齿合上。女孩用面包袋的封口贴补好纸缝。「这是我头一回自己数鸟。」她把本子抱在胸前，追上了晨走队的末尾。',
          art: 'swallow', tone: 'paper', choices: []
        },
        {
          title: '两个人的签名',
          body: '我蹲下来，和女孩一起等。那只麻雀终于跳上长椅，尾尖像蘸了牛奶。她接过记录，在末行写下「两个人同时看见」，把铅笔递给我。',
          art: 'sparrow', tone: 'rose', choices: []
        },
        {
          title: '五种笔迹',
          body: '女孩接过记录，在摊头摊平。我添了一栏「你在哪儿见过它？」晨走队散时，那页纸上多了五种笔迹，还有一幅歪歪扭扭的街角地图。',
          art: 'leaf', tone: 'paper', choices: []
        }
      ]
    };
  }

  function isRecord(value) {
    return value !== null && typeof value === 'object' && !Array.isArray(value);
  }

  function readChoices(choices, where) {
    if (!Array.isArray(choices) || choices.length > 2) {
      throw new Error(`${where}的选项须为列表，每页最多两项。`);
    }
    return choices.map((choice, index) => {
      const which = `${where}的第 ${index + 1} 个选项`;
      if (!isRecord(choice) || typeof choice.label !== 'string') {
        throw new Error(`${which}缺少选项文字。`);
      }
      const label = choice.label.trim();
      if (!label || label.length > 8 || /[\r\n\u2028\u2029]/.test(choice.label)) {
        throw new Error(`${which}的文字须为一行，长度为 1 至 8。`);
      }
      if (!Number.isInteger(choice.to) || choice.to < 1 || choice.to > 8) {
        throw new Error(`${which}的目标页须为 1 至 8 的整数。`);
      }
      return { label, to: choice.to };
    });
  }

  function readPage(page, index) {
    const where = `第 ${index + 1} 页`;
    if (!isRecord(page)) throw new Error(`${where}的页面格式有误。`);
    const { title, body, art, tone } = page;
    if (typeof title !== 'string' || typeof body !== 'string') {
      throw new Error(`${where}的标题和正文都需要是文本。`);
    }
    if (title.length > 16 || /[\r\n]/.test(title)) {
      throw new Error(`${where}的标题限一行，长度上限为 16。`);
    }
    const normalizedBody = body.replace(/\r\n?/g, '\n');
    if (normalizedBody.length > 72 || normalizedBody.split('\n').length > 4) {
      throw new Error(`${where}的正文最多 4 行，长度上限为 72。`);
    }
    if (!arts.includes(art)) throw new Error(`${where}的插画选项有误。`);
    if (!tones.includes(tone)) throw new Error(`${where}的纸色选项有误。`);
    return { title, body: normalizedBody, art, tone, choices: readChoices(page.choices, where) };
  }

  function parse(text) {
    if (typeof text !== 'string') throw new Error('请导入 JSON 文本。');
    let data;
    try {
      data = JSON.parse(text);
    } catch {
      throw new Error('文件里的 JSON 格式有误，请检查原文件。');
    }
    if (!isRecord(data)) throw new Error('文件里缺少折页数据。');
    if (data.version !== 1) throw new Error('无法读取这个折页版本。');
    if (!Array.isArray(data.pages) || data.pages.length !== 8) {
      throw new Error('每份折页需要恰好 8 页。');
    }
    return { version: 1, pages: data.pages.map(readPage) };
  }

  const model = { fresh, parse, sheet };
  globalThis.FoldModel = model;
  if (typeof module === 'object' && module.exports) module.exports = model;
})();
