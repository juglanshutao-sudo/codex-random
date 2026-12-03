/* Shared by the local browser game and Node's test runner. */
(function (scope) {
  'use strict';
  const ports = ['北埠', '芦汊', '盐湾'];
  const conditions = {'*':'所有元音前', a:'仅在 a 前', i:'仅在 i 前', u:'仅在 u 前', iu:'在 i、u 前'};
  const cases = [
    {
      id:'key', number:'01', name:'潮纹铜钥', group:'锁具', register:'A–017', item:'铜钥',
      detail:'钥柄上刻着一道弯潮。北埠寄来实物，芦汊寄来词牌，只等盐湾开封。',
      material:'黄铜', location:'北埠仓房', onsets:['p','t'], rime:'um',
      rules:[['p','t','*'],['p','t','i'],['t','s','i']],
      seen:['tum','pum'], seal:'pum',
      rows:[
        ['系船钉','pan',['tan','pan','pan']],['灯笼骨','tan',['tan','tan','tan']],['篓边扣','pil',['til','til','pil']],['渡牌绳','til',['til','til','sil']],
        ['笠沿圈','pun',['tun','pun','pun']],['帘脚锤','tun',['tun','tun','tun']],['网角坠','pal',['tal','pal','pal']],['芦篷针','tim',['tim','tim','sim']]
      ],
      ending:'盐湾来领仓钥。芦汊的一张词牌，足以把旧声母 p 从北埠的同音词里找回来。'
    },
    {
      id:'shuttle', number:'02', name:'缺口骨梭', group:'织具', register:'B–026', item:'骨梭',
      detail:'梭眼裂了一角，两处渡口却把它喊成同一个音。修梭人的配件单或许记着另一段线索。',
      material:'骨片', location:'芦汊织坊', onsets:['k','g'], rime:'im',
      rules:[['g','k','*'],['g','k','i'],['k','h','i']],
      seen:['kim','kim'], seal:'gim',
      witnesses:[
        {name:'北埠梭芯单', port:0, family:true, observed:'kan'},
        {name:'芦汊梭芯单', port:1, family:true, observed:'gan'},
        {name:'北埠旧抄本', port:0, family:false, observed:'kim'}
      ],
      rows:[
        ['绕线骨','kam',['kam','kam','kam']],['穿杼针','gam',['kam','gam','gam']],['经轴环','kin',['kin','kin','hin']],['筘齿尺','gin',['kin','kin','gin']],
        ['染绳轮','kul',['kul','kul','kul']],['络纱盖','gul',['kul','gul','gul']],['织工铃','kal',['kal','kal','kal']],['靛泥匙','gan',['kan','gan','gan']]
      ],
      ending:'芦汊的梭芯单把旧声母留下了。登记员将骨梭和修好的梭芯装进同一只布袋。'
    },
    {
      id:'weight', number:'03', name:'双鱼秤砣', group:'衡器', register:'C–041', item:'秤砣',
      detail:'秤砣的两尾鱼共用一片鳞。该怎样填写认领簿，才能留下证据许可的每一种旧读法？',
      material:'铸铁', location:'盐湾鱼市', onsets:['s','z'], rime:'un',
      rules:[['z','s','*'],['z','s','u'],['z','s','iu']],
      seen:['sun','sun'], seal:'sun',
      rows:[
        ['鱼市戳','sam',['sam','sam','sam']],['秤杆环','zam',['sam','zam','zam']],['贝钮扣','sil',['sil','sil','sil']],['提秤钩','zil',['sil','zil','sil']],
        ['盐袋口','sum',['sum','sum','sum']],['秤盘耳','zum',['sum','sum','sum']],['铜砝盒','sin',['sin','sin','sin']],['麻布签','zan',['san','zan','zan']]
      ],
      ending:'两种旧读法一同入档。三个渡口都能领回这枚秤砣，即使已经没人能从词牌上分出原来的声母。'
    }
  ];

  function derive(root, rule) {
    const [from, to, when] = rule;
    const matches = root[0] === from && (when === '*' || when.includes(root[1]));
    return matches ? to + root.slice(1) : root;
  }
  function ruleFor(file, port, condition = file.rules[1][2]) {
    return port === 1 ? [file.rules[1][0], file.rules[1][1], condition] : file.rules[port];
  }
  function rowForms(file, root) {
    return file.rules.map(rule => derive(root, rule));
  }
  function counterexample(file, condition) {
    const proposed = ruleFor(file, 1, condition);
    for (const [name, root, observed] of file.rows) {
      const predicted = derive(root, proposed);
      const actual = observed[1];
      if (actual !== predicted) return {name, root, predicted, actual};
    }
    return null;
  }
  function allRoots(file) {
    return file.onsets.map(onset => onset + file.rime);
  }
  function fromWitness(file, root, card) {
    const word = card.family ? root[0] + 'an' : root;
    return derive(word, file.rules[card.port]);
  }
  function conflict(file, root, opened = []) {
    for (const [port, observed] of file.seen.entries()) {
      const predicted = derive(root, file.rules[port]);
      if (predicted !== observed) return {where:ports[port], predicted, observed};
    }
    for (const index of opened) {
      const card = file.witnesses[index];
      const predicted = fromWitness(file, root, card);
      if (predicted !== card.observed) return {where:card.name, predicted, observed:card.observed};
    }
    return null;
  }
  function candidates(file, opened = []) {
    return allRoots(file).filter(root => !conflict(file, root, opened));
  }
  function guesses(file, opened = []) {
    return [...new Set(candidates(file, opened).map(root => derive(root, file.rules[2])))];
  }
  function explanation(file, root, port) {
    const [from, to, when] = file.rules[port];
    if (root[0] !== from) return '声母 ' + root[0] + ' 保留';
    if (when !== '*' && !when.includes(root[1])) return '元音 ' + root[1] + ' 不触发变读';
    return from + ' → ' + to + '（' + conditions[when] + '）';
  }
  const api = {ports, conditions, cases, derive, ruleFor, rowForms, counterexample, allRoots, fromWitness, conflict, candidates, guesses, explanation};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else scope.Locker = api;
})(globalThis);
