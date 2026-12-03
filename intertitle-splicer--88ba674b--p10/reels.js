/* A shot's facts describe observations at its held final frame. A reading
   combines a draft card's clause with the player's reading of a damaged word. */
const films = (() => {
  const shot = (title, description, facts) => ({title, description, facts});
  const doc = (title, kind, body, readings=[]) => ({title, kind, body, readings});
  const draft = (line, claim) => ({line, claim});
  const gap = (question, drafts, words, source, proofs) => ({question, drafts, words, source, proofs});
  const reels=[
    {
      id:'harbour', title:'雾港来信', en:'LETTERS IN THE FOG', year:'1924', genre:'海港小剧',
      premise:'最后一班渡船将要离港。守灯人从雾里提来了一只邮袋。',
      shots:[
        shot('离岸之前','低潮码头，渡船贴着木桩。提袋人站在岸上，望向尚未点亮的上下两扇灯窗。',['moored','dark']),
        shot('双窗亮起','塔顶两扇灯窗一同发亮。船已离桩，绳圈留在栈桥末端。',['double','depart']),
        shot('隔水交接','船尾载着一只系绳邮袋，提袋人还站在码头。两者之间隔着一段水面。',['mail','ashore']),
        shot('对岸收件','远岸的收件人把袋子举起，袋颈仍缠着交叉绳结，旁边没有开袋的工具。',['tied','far'])
      ],
      docs:[
        doc('灯房交班簿','场记','抄件记下先解缆后扬帆；“解缆”前有两枚上下排列的灯孔拓印。只有灯房交班页使用这种打孔。'),
        doc('船老板的收条','书信','船舵章下印着两种结账栏，两栏都记货一件、客位空白。撕去的收条只剩以下对照。',[['double','上下两窗亮','到岸收运费','collect'],['single','仅下窗亮','寄出前付清','prepaid']]),
        doc('袋口的卡角','卡角','卡角只余“……到那头再……”和捆扎图。交接栏的签名属于远岸邮站，启封栏留空。')
      ],
      gaps:[
        gap('渡船等到了什么信号？',[draft('等灯窗{w}，你便解缆。','depart'),draft('等灯窗{w}，你便靠回木桩。','return')],[['一上一下都亮','double'],['只亮下边','single']],0,[1,1]),
        gap('船尾收下了什么，谁结运费？',[draft('寄出时已经付清，船尾收下{w}。','prepaid'),draft('运费到岸才结，船尾收下{w}。','collect')],[['我的衣箱','trunk'],['这只邮袋','mail']],1,[2,2]),
        gap('这只袋子该在哪里启封？',[draft('让袋口{w}，到了对岸才交件。','far'),draft('让袋口{w}，卸回出发的码头。','near')],[['先敞着','open'],['照旧系着','tied']],2,[3,3])
      ]
    },
    {
      id:'roof', title:'天台的回信', en:'ACROSS THE ROOFS', year:'1926', genre:'街巷通信',
      premise:'两座天台隔巷相望。裁缝与对楼的学徒，约了一种无声的通信办法。',
      shots:[
        shot('隔巷相望','裁缝站在左楼的绞盘边。一根晾索从左窗横过窄巷，垂下空篮。',['near','empty']),
        shot('约定的布形','对楼竖杆上升起一面方布。布的四角张开，布下的窗扇也已经敞开。',['square','window']),
        shot('过街的字条','信纸竖放在开口的吊篮里。吊篮横过两楼的晾索，剪刀还挂在裁缝身旁。',['basket','paper']),
        shot('归还的东西','回到左窗的篮里躺着一轴线。方布在对楼缓缓落下，绞盘已经停住。',['spool','lower'])
      ],
      docs:[
        doc('布样册的夹页','书信','两人约好以裁剩的窗帘布报平安，图样有四个直角。见到信号才推开窗扇。'),
        doc('横巷道具账','场记','两封字条都用同一只竹篮过街，封面无字。账房把字条按上一镜的布形记在两栏。',[['triangle','三角布','催还剪刀','returnTool'],['square','四角布','借一轴线','borrowThread']]),
        doc('片尾的残角','卡角','右边只剩半个“收”字和绕线木轴的印痕；片尾场记指示把杆上的布放回窗下。')
      ],
      gaps:[
        gap('对面的裁缝如何示意？',[draft('升起{w}，便把窗合上。','shut'),draft('升起{w}，便把窗打开。','window')],[['方布','square'],['三角旗','triangle']],0,[1,1]),
        gap('字条托谁过街，所为何事？',[draft('让{w}捎个口信，借一轴线。','borrowThread'),draft('让{w}捎个口信，催还剪刀。','returnTool')],[['信鸽','bird'],['吊篮','basket']],1,[2,2]),
        gap('回篮带来了什么答复？',[draft('收到{w}，便把信号再升高些。','raise'),draft('收到{w}，便把信号收下吧。','lower')],[['线轴','spool'],['剪刀','scissors']],2,[3,3])
      ]
    },
    {
      id:'moon', title:'纸月亮', en:'THE PAPER MOON', year:'1928', genre:'后台喜剧',
      premise:'幕布将开，剧团唯一的月亮却歪了。年轻的拉幕人得把黄昏演到天明。',
      shots:[
        shot('黄昏候场','绘着星星的布景前，拉幕人守在左边的牵绳旁。月尖的两个圆孔分别穿着一条吊绳。',['two','crescent']),
        shot('月过台口','两根绳都绷紧，弯月平稳悬在舞台正中。左侧的拉幕人守着牵绳。',['two','rise']),
        shot('偏了一边','左绳松开落到台边，月亮向左歪斜。右绳仍绷紧，月亮没有落地。',['left','held']),
        shot('天明收场','弯月被拉到幕顶，后面露出画有放射线的圆日。台口前仍坐着观众。',['sun','above'])
      ],
      docs:[
        doc('吊景示意纸','场记','画工在月尖两侧各画一个吊点，一起受力时才把景片升至台口；单点留给下一场倾斜。'),
        doc('提词人的便条','书信','开场时先看受力的绳数，再喊下个口令。两种戏都要让纸月一端垂下，另一端继续受力。',[['one','开场只紧一绳','停场抢救','stopShow'],['two','开场两绳绷齐','演一阵风','stageWind']]),
        doc('日出场的卡角','卡角','右下角绘一圈射线。与它同袋的换景单写着由幕顶撤旧景，再把新景留给谢幕。')
      ],
      gaps:[
        gap('月亮怎样上台才平稳？',[draft('把{w}绷紧，送月亮上去。','rise'),draft('把{w}绷紧，将月亮落地。','drop')],[['两条吊绳','two'],['右边一条','one']],0,[1,1]),
        gap('谁放松了绳，这是哪道口令？',[draft('{w}松掉，叫他们停场抢救。','stopShow'),draft('{w}放松，给他们演一阵风！','stageWind')],[['右手那条','right'],['左手那条','left']],1,[2,2]),
        gap('哪里还能看见旧布景？',[draft('月儿收到{w}去，好让太阳露脸。','sun'),draft('月儿收到{w}去，好让星群露脸。','stars')],[['台底','below'],['幕顶','above']],2,[3,3])
      ]
    }
  ];
  // The opening condition must still be visible in the preceding shot.
  const before=[['moored','depart','mail'],['empty','window','basket'],['crescent','two','held']];
  // Shelf order is archival, independent of edit order. Legacy indexes refer
  // to documents in the V1 edition, so retain their identity for migration.
  const shelves=[[2,0,1],[1,0,2],[1,2,0]];
  const oldLines=[
    ['我也同去，船尾收下{w}。','我留在岸上，船尾收下{w}。'],
    ['让{w}托着这封信过去。','让{w}托着这把剪刀过去。'],
    ['{w}脱手，月亮便已摔碎。','{w}脱手，对头还吊得住。']
  ];
  reels.forEach((film,f)=>{
    film.docs=shelves[f].map(i=>({...film.docs[i],legacyIndex:i}));
    film.gaps.forEach((gap,i)=>{
      gap.before=before[f][i]; gap.source=film.docs.findIndex(doc=>doc.legacyIndex===gap.source);
    });
    film.gaps[1].crossRead=true;film.gaps[1].legacyLines=oldLines[f];
  });
  return reels;
})();
if (typeof module !== 'undefined') module.exports = films;
