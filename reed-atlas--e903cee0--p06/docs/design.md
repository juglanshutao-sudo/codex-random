# Reed Atlas 立项与来源

**对象与任务。** 高音 D 哨笛学员拿到一段单声部 ABC 旋律后，想知道每一个音要盖哪些孔、吹多长，想听到与手里乐器同调的慢速示范。老师可以把自己的练习改编印成单页交给学生。负责人为本批 P06；工具仅依赖 Python 3.10+ 标准库。

## 实际需求与参照

- 一位重新学哨笛的乐手想补学歌曲前奏。回复者写出带休止的 ABC，建议生成谱或播放 MIDI 核对，并特别提及演奏八度。这是一次具体的交接场景。[原讨论](https://www.reddit.com/r/tinwhistle/comments/1ctfome/trying_to_find_notestabs/)
- Michael Eskin 讲述自己为教学讲义和个人编曲生成打印谱，在降速、截取小节、循环听奏后，边吹哨笛边录入 ABC。这里的练习材料以他描述的小节工作流为设计依据。[教学转录流程](https://michaeleskin.com/transcribe.html)
- ABC 2.1 第 3、4 节规定了拍号、缺省单位时值、大小写音高、斜线时值和不等分节奏。第 11 节说明变音记号在一小节内默认影响同名音的各八度。测试需要覆盖跨小节复位。[ABC 2.1 规范 PDF](https://michaeleskin.com/abctools/abc_standard_v2.1.pdf)
- Grey Larsen 的教材更正页把六孔纵排、左右手分组，明确哨笛实际音高比记谱高一个八度。选取常用的一套按法，区分空孔、闭孔、半孔。[原图第 452 页](https://greylarsen.com/revisions/majorchanges/p.452.pdf)
- Woodwind Fingering Guide 列出了上音区 D 的顶孔开启及上音区 C 的半孔。上下音区可共用许多按法，印谱仍须明确标出超吹；低音区 C 自然音选用 Larsen 的交叉指法。哨笛型号和调音会影响替代指法。[低音区](https://www.wfg.woodwind.org/tinwhistle/tw_bas_1.html) · [高音区](https://www.wfg.woodwind.org/tinwhistle/tw_bas_2.html)
- 实际教学曲库提供民间舞曲的指法和打印下载，并说明部分来源是 ABC 曲库。Reed Atlas 采用自行编写的示例练习，输入输出在本机完成。[LearnTinWhistle 曲库](https://learntinwhistle.com/tabs/)

## 设计决定

比较四种纸面布局。逐音符卡片翻页适合闪卡练习，却很难看见拍距。六条横向孔位轨道容易寻找换指，却要求读者旋转熟悉的笛身空间关系。紧贴五线谱排笛孔能帮助识谱，遇到密集时值时必须折衷水平间距。最后采用练习谱行：每音竖排六孔，时值直接决定横距，下面附时间线，循小节换行，页尾留读谱说明。黑白打印仍可从轮廓、填充、半圆和加号认出各状态。

技术风险是图上时值与声音差一个分割、相同音符高低音区混淆、以及密集节奏让指孔相撞。以有理数处理全音符，更换八度只改变音高，MIDI 到播放器时升一个八度，SVG 坐标和 MIDI 时间读取同一组音符。验收需要独立解码类型 0 MIDI，读出拍号、速度、每个音的开关和最后一次休止；还要在真实 SVG 栅格上检查指孔和字号。应用不复制教材谱例或参考项目代码。
