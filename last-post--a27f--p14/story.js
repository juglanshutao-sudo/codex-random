/* Original story, illustrations and fictional service day. Minutes start at 23:00. */
const Story = (() => {
  const places = {
    post: {name:"总邮局",en:"Sorting House",title:"一袋未寄出的夜色",desc:"柜台上留着三封信。老黄把钥匙交给你，拇指还盖在磨亮的邮戳上。窗外的海正在涨潮，今晚过后，沿湾夜邮就要停办了。",detail:"“收件人都还醒着。”他说，把墙钟拨快的那一分钟又拨了回来。"},
    quay: {name:"旧栈桥",en:"Old Quay",title:"等船的人数了两遍",desc:"木板随潮水轻轻翘起。渡口的阿槐提着灯，数台阶上的人，又数水里的倒影。她的母亲在这里开了三十年渡船，从没有一张票写过她的名字。",detail:"船尾已经解开一根绳。阿槐在等一张能带上船的纸。"},
    press: {name:"铅字房",en:"Type Foundry",title:"一枚反过来的名字",desc:"轮转机还没开。校对员芸姨把一碗凉透的面挪开，给信封让出一块干净的桌面。学徒捏着一枚铅字，怎么看都觉得是反的。",detail:"窗边挂着明早的第一张报样。墨迹里缺着一笔，像门还给什么人留着。"},
    light: {name:"南岬灯塔",en:"South Light",title:"灯扫过空椅子",desc:"守灯人禾生把海图折成坐垫，坐在第三十九级台阶上。每逢灯扫过来，窗格的影子就从他膝上走一次。",detail:"他姐姐从前在对岸数灯，约定他们之中谁先离开，留下的人就把那一圈光让给海。"}
  };
  const letters = [
    {id:"quay",code:"01",name:"船票背面",recipient:"摆渡人阿槐",due:47,
     fast:"把船票递到船边",slow:"替她念出母亲的名字",fastText:"阿槐用两根手指接住船票，把背面的名字朝外挂在领口。汽笛响时，她终于也算上了自己。",
     slowText:"你念出“林素莲”。阿槐纠正你最后一个字的乡音，又让你念了一遍。岸上的人跟着念，直到船头转过去。",
     missed:"渡船带着一块空名牌离岸。阿槐会记得母亲，海关的册页里却仍是空白。"},
    {id:"press",code:"02",name:"铅字勘误",recipient:"校对员芸姨",due:55,
     fast:"把勘误单夹进版框",slow:"帮学徒重排那一行字",fastText:"芸姨照着来信取出错字。早报第一次印对了那位织补工的姓，报童对此一无所知。",
     slowText:"你把铅字倒过来放进学徒手心。他亲手合版，试印一份送给芸姨。两人第一次在同一行留下了指印。",
     missed:"报纸已经卷上车。芸姨把那一行圈了起来，等下一期时，提笔的人就要换成别人了。"},
    {id:"light",code:"03",name:"无字明信片",recipient:"守灯人禾生",due:69,
     fast:"把卡片放在灯窗",slow:"陪他等过一圈灯光",fastText:"禾生摸到明信片边缘的四个针孔，把它靠在灯窗上。对岸有一条小船，看见了穿过针孔的星星。",
     slowText:"你与禾生坐在第三十九级台阶上。风吹过卡片的四个针孔，像有人在楼下吹了一声口哨。这一次，他没有回头去找。",
     missed:"灯照常绕过海湾。禾生收起第二张坐垫，沿着潮湿的台阶独自走回值班室。"}
  ];
  const routes = [
    {id:"postquay",from:"post",to:"quay",label:"湾线短驳",depart:[37,47,58],ride:4},
    {id:"postpress",from:"post",to:"press",label:"排字工夜车",depart:[39,51,62],ride:7},
    {id:"postlight",from:"post",to:"light",label:"守灯班车",depart:[46,58],ride:10},
    {id:"quaypress",from:"quay",to:"press",label:"沿岸电车",depart:[43,48,60],ride:6},
    {id:"quaylight",from:"quay",to:"light",label:"夜渡客船",depart:[49,57],ride:9},
    {id:"presslight",from:"press",to:"light",label:"南岬支线",depart:[53,59,65],ride:9},
    {id:"pressquay",from:"press",to:"quay",label:"回湾电车",depart:[48,58],ride:6},
    {id:"lightpress",from:"light",to:"press",label:"回城班车",depart:[54,63],ride:9}
  ];
  const rideText = {
    postquay:"短驳车没开顶灯。售票员每撕下一张票，黑暗里就响起一次小小的裂帛声。",
    postpress:"排字工坐在车厢后排，用指甲从袖口抠出一粒铅屑。有个孩子以为那是一颗掉下来的星。",
    postlight:"司机把灯帽放在副座上，帽檐下面压着一片来自南岬的薄贝壳。",
    quaypress:"电车过弯时，吊环一齐朝海面倾斜。车厢里几个刚收摊的人，也像一排没有睡醒的钟摆。",
    quaylight:"机舱里水声比引擎更响。你站在背风的一侧，看灯塔的光从信封背面缓缓移开。",
    presslight:"车轮碾过岔道，脚下传来细细的一颤。远处的塔灯每扫一次，窗上的你就重新出现一次。",
    pressquay:"回湾车的座垫比去程凉。有人在玻璃上画过一条小船，车窗渐渐起雾，它又浮了出来。",
    lightpress:"回城车从岬角向下绕。司机没有开收音机，整车的人听着刹车片拖长了最后一个弯。"
  };
  const walks = {post:{quay:10,press:13},quay:{press:9,light:15},press:{quay:9,light:13},light:{press:13,quay:15}};
  const endings = [
    ["原路退回","天亮时，邮袋还是鼓的。老黄没有问原因，只把三枚退件戳排齐。盖到最后一个，他用袖口替你擦了擦木柄。"],
    ["渡船的名册","许多年后，来找旧渡口的人仍然问：这是素莲的船吗？从窗户里探出来的孩子们，知道该向哪边指。"],
    ["早报的一个字","清晨，一名织补工在油条摊前展开报纸。她把自己的名字念给摊主听，让他也念一遍，然后多买了一份。"],
    ["沿岸有姓名","渡口把那张早报垫在售票窗下。一天里有两个人的名字回到了纸上，墨迹干的时候谁也没有发出声音。"],
    ["海上的针孔","雾气散去，空白的明信片上慢慢浮出窗格的影子。禾生把它寄回对岸。那将是另一位邮差的早班。"],
    ["两岸互有回音","第一班早渡从灯下开过。船领上那张旧票与灯窗里那张卡片隔海相望，像两个人认出了对方。"],
    ["有人读到天明","卖报船靠上南岬，禾生在灯下读完头版。他用那张明信片压住报角，给下一班守灯人留了一页干纸。"],
    ["最后一枚邮戳","邮袋扁得可以对折。你绕回柜台，把它放在秤上。指针还是颤了一下，像三封信各自回过一次头。"]
  ];
  const aftermath = {
    quay:{signed:["灯已挂回船头","阿槐把那张船票别在衣领上。她腾出写字的手，替刚学会走路的小孩拽住了栏杆。","木板上只剩一截干绳，轻轻敲着桩。"],late:["空出来的系缆桩","渡船走了，码头的木板还在回弹。你在靠岸的那一侧找到半枚鞋印，海水正一点点填进去。","信封上的名字隔着纸抵住你的手。"]},
    press:{signed:["印机开始转动","芸姨掀起版框，用拇指试了试新墨的黏度。学徒取下校样，在纸角轻轻写上今天的日期。","每转一圈，轮轴都把那一行字送得更远。"],late:["已经上车的早报","窗户敞着，桌上有一根捆报纸的麻绳。最后一捆报已经上了早班货车，地板还留着方方正正的灰印。","芸姨的眼镜放在报样上。勘误已经赶不上这次开印。"]},
    light:{signed:["光从纸上穿过去","禾生把灯帽转回原位。你们隔着窗向海看了一会儿，没有人再去摸钟上的发条。","针孔漏下四点微光，贴着磨白的木地板缓缓移动。"],late:["另一班守灯人","你听见楼上传来的靴音，才发觉踏步的节奏已经换了。第二副坐垫叠在门边，海图上的折痕还很新。","新的守灯人不会代收这张卡片。"]}
  };
  function scene(s){
    const loc=places[s.place],i=letters.findIndex(l=>l.id===s.place);
    if(i<0)return loc;
    const status=s.mail[i];
    const shortWindow=status==="open" && s.time+2>letters[i].due;
    const v=shortWindow?["赶不及的签名","信已经拿在手里。可交件要核对姓名、在底单上落笔，两分钟的手续赶不上"+letters[i].recipient+"的约定了。","你看了看表，又把信收回袋里。"]
      :status==="open"?null:aftermath[s.place][status==="fast"||status==="slow"?"signed":"late"];
    const words=v?{...loc,title:v[0],desc:v[1],detail:v[2]}:{...loc};
    if(s.place==="press" && s.mail[0]==="slow")words.detail+=" 门口的送报人练习念那个摆渡人的名字，最后一个字已经带上了乡音。";
    if(s.place==="light" && s.mail[1]==="slow")words.detail+=" 学徒托夜车捎来一张手印未干的报样，正好够垫在漏风的窗缝下。";
    return words;
  }
  return {places,letters,routes,walks,endings,scene,rideText};
})();
if (typeof module !== "undefined") module.exports=Story;
