/* The text is authored in full. ice/river are the two continuations of a word. */
(function (root) {
  'use strict';
  const words = ['碗','槽','铃','绳','姓','灯'];
  const titles = ['雪线以上','分水口','起雾之前','两岸之间','除夕前夜','封河之日','尾声'];
  const pairs = [
    {words:['碗','槽'], question:'第一勺雪水，送到哪里？', effects:['灶间的寡婆煮粥','坡上的羊羔饮水']},
    {words:['铃','绳'], question:'雾把岸抹掉，留下哪一种路？', effects:['渡婆听铃撑船','学童牵绳过桥']},
    {words:['姓','灯'], question:'给没回来的人，留下什么？', effects:['刻字匠将姓刻入碑面','船家为无名者留灯']}
  ];
  // Kept in reading order. Each line ends in its actual terminal word.
  const stanzas = [
    [
      ['碗','我把整个冬天扣在村头，像一只碗'],
      ['槽','羊倌来过，肩上还扛着半截木槽'],
      ['铃','雾里走丢的渡口，有人托我收着铃'],
      ['绳','桥桩只剩一颗，孩子向我讨一根绳'],
      ['姓','山脚埋着空棺，石匠问我那个人的姓'],
      ['灯','我瞒着群山，在冰肚里点一盏灯']
    ],
    [
      ['灯','天不亮，雪洞先漏出一滴，亮得像灯'],
      ['碗','我听见寡婆刮锅底，末了才收起碗','我进了寡婆的灶间，米花翻出了碗'],
      ['姓','水薄到贴住石头，像纸贴住一个姓'],
      ['槽','羊羔把乳齿磕响，我还空着那半截槽','我从一排乳齿下经过，羊倌添满了槽'],
      ['绳','我这里天晴，影子在桥桩上拧成绳'],
      ['铃','渡婆站在山脚，把暖气呵进铃']
    ],
    [
      ['铃','渡婆用袖口擦铜绿，让雾来试她的铃'],
      ['灯','我留着一线薄冰，好给夜船折一盏灯'],
      ['绳','桥这头，孩子挨个把书包系上绳'],
      ['碗','我数她橱里剩下的日子，一日一只空碗','我被她吹凉，先给隔壁病人分半碗'],
      ['槽','干木头裂了一声，羊倌用铁丝箍紧槽','我把奶腥味带进土里，新草围上槽'],
      ['姓','石匠在碑阴试刀，试的是自己的姓']
    ],
    [
      ['姓','雾把祠堂擦成白墙，墙内还在争一个姓'],
      ['铃','我压住渡婆的桨，空船一晃也无铃','我托起渡婆的船，她在雾中摇响铃'],
      ['槽','羊群转往别村，我这里横着一道空槽','我送羊群下坡，蹄声还绕着饮饱的槽'],
      ['灯','正午上游仍蓝，我的肋骨是一排灯'],
      ['碗','寡婆来我脚下，想用霜化出半碗','我被舀上病人的唇，唇边有豁口的碗'],
      ['绳','孩子在岸上等晴，我收着无人敢放的绳','我经过孩子鞋底，他们攀着新结的绳']
    ],
    [
      ['绳','我看见鞋印折回，课本仍拴在那根绳','我捎过最后一个孩子，替她松开书包绳'],
      ['姓','石匠用白粉比画，碑面浮起一个姓'],
      ['碗','我把霜结厚一层，她临走时留下碗','我又回到灶间，窗纸上映出两只碗'],
      ['铃','渡婆把船翻扣过冬，舱里埋着铃','我在对岸放下乘客，她袖中还暖着铃'],
      ['灯','岸边没名的衣冠，今夜也来借灯'],
      ['槽','我替空坡存一声叫，叫声落进槽','我钻出木缝，冬草边倒扣着羊羔的槽']
    ],
    [
      ['槽','我最后一片雪，盖住羊倌带不走的槽','我从木纹里结冰，羊倌给新羔凿开槽'],
      ['绳','我守着缺课的孩子，白霜一寸寸捻紧绳','我记得每只手的温度，冰下还绷着绳'],
      ['灯','我把黑夜留给无名者，岸边收了灯','我送无名者回家，船家挨窗留下灯'],
      ['姓','我吹走石匠的白粉，石面空出了姓','我冲净凿下的石屑，碑上露出渡工的姓'],
      ['铃','我把空船还给浅滩，草上凝着铃','我合拢两岸的雾，冰底留一声铃'],
      ['碗','我退到她够不到的高度，门槛还放着碗','我在豁口处停了一冬，春天还她一只碗']
    ]
  ];
  // Index uses one bit per decision from upstream to downstream.
  const envois = [
    ['槽底空着，碑上新凿的，是撑船人的姓','废桥垂下绳，渡婆过碑前，低低按住铃','寡婆吹了灯，把头一勺热粥送进缺口的碗'],
    ['羊倌扛走干槽，河岸一夜多出许多没有姓','的人家。书包还系在绳上，彼岸先传来铃','寡婆把粥端到船头，灯在水里也有一只碗'],
    ['空槽积了雪，孩子在碑阴认出祖父的姓','他们排着队握绳，背书声盖过那枚哑了一冬的铃','寡婆在窗台摆好灯，等最迟放学的那只碗'],
    ['槽向上张着嘴，雪落下来，从来不问姓','女孩放开绳，空船里躺着一只不必响的铃','她跟着无名人的灯，去寡婆家洗第二只碗'],
    ['新羔挤到槽边，碑上另一把凿子在写姓','孩子解不开湿绳，渡婆又摇响收班的铃','寡婆早早熄了灯，墙钉上挂着倒扣的碗'],
    ['羊倌把耳朵贴上槽，听见水喊不出的姓','渡船擦过桥桩，绳头在雾里碰了一下铃','无名人的灯漂到灶窗，照亮一只未动的碗'],
    ['羊从槽边抬头，孩子念出石头上新刻的姓','一只手松开绳，替倒扣的渡船解下铃','寡婆没有点灯，伸手接雪，用的还是那只碗'],
    ['羊羔喝尽槽里最后一颗星，星也没有姓','孩子拽一下绳，送给空船一只看不见的铃','下游家家为陌生人举灯，山上落雪盛满碗']
  ];
  function routeCode(choices) {
    if (!Array.isArray(choices) || choices.length !== 3 ||
        choices.some((value,i) => !pairs[i].words.includes(value))) throw Error('请选择三次，每次一个当节的词。');
    return choices.map((value,i) => pairs[i].words.indexOf(value)).join('');
  }
  function fromCode(code) {
    if (typeof code !== 'string' || !/^[01]{3}$/.test(code)) throw Error('水路编号应为三位 0 或 1。');
    return [...code].map((bit,i)=>pairs[i].words[Number(bit)]);
  }
  function chapter(index,choices) {
    if (!Number.isInteger(index) || index<0 || index>6) throw Error('节次越界。');
    if (index===6) return envois[parseInt(routeCode(choices),2)].map(text=>({word:text.slice(-1),voice:'合声',text}));
    return stanzas[index].map(([word,ice,river])=>{
      const pair=words.indexOf(word)>>1;
      const flowing = index>pair*2 && choices[pair]===word;
      return {word,voice:flowing?'河流':'冰川',text:flowing?river:ice};
    });
  }
  function script(choices) {
    const code=routeCode(choices);
    return ['冰川只借六个词','水路 '+code+' · '+choices.join(' → '),'',
      ...titles.flatMap((title,i)=>['【'+title+'】',...chapter(i,choices).map(line=>'〔'+line.voice+'〕'+line.text),'']),
      '下游手记',...choices.map((w,i)=>w+' / '+pairs[i].effects[pairs[i].words.indexOf(w)])].join('\n');
  }
  function score(choices,role) {
    routeCode(choices);
    if (!['冰川','河流'].includes(role)) throw Error('分角谱有冰川与河流两角。');
    const lines=titles.flatMap((_,i)=>chapter(i,choices).map(line=>({...line,stanza:i})));
    return lines.map((line,i)=>{
      const prev=lines[i-1],speak=line.voice===role || line.voice==='合声';
      let cue='';
      if (speak && !prev) cue='起读';
      else if (speak && prev.voice!==line.voice) cue='接「'+prev.word+'」';
      return {...line,no:i+1,speak,cue,
        mark:speak?(line.voice==='合声'?'同读':'朗读'):'候读',
        body:speak?line.text:'听'+line.voice+'收在「'+line.word+'」'};
    });
  }
  const poem={words,titles,pairs,chapter,routeCode,fromCode,script,score};
  if (typeof module==='object' && module.exports) module.exports=poem;
  else root.Poem=poem;
})(globalThis);
