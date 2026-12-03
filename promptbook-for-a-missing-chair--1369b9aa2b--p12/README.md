# 缺席者的提词本

堤脚广播站明早拆线。编辑在缺席主持人的椅子底下翻出一张旧节目单，上面排着一条迟了多年的更正。今晚，是谁把话交给谁，决定了这条更正怎么播出。

**三个人演**　每人只拿自己的角色册。A4 横向、双面、短边翻转、原尺寸打印折印本。两张纸的册子按输出顺序套叠，对齐中线折起来，封面在外。单页本按阅读顺序排列，适合平板或逐页打印。

|角色|A4 对折装订|A5 单页阅读|
|---|---|---|
|周南 · 编辑|[折印本](books/editor-fold.pdf)|[单页本](books/editor.pdf)|
|杜平 · 修机工|[折印本](books/mechanic-fold.pdf)|[单页本](books/mechanic.pdf)|
|纪小满 · 来信人|[折印本](books/listener-fold.pdf)|[单页本](books/listener.pdf)|

三人就位，周南从自己册子的第 2 页开场。每次朗读正文，再从页下两句中任选一句念到底、停住。听者在本册首页查句末的**尾词**，找到页码才接话。漏听就说「请重报末句」，由刚才的演员照原选择重说。听到「堤脚广播站，收播」便闭幕。任一路线都由三人合演五段。正文为中文，演员可按需要延长停顿、坐读或放大单页本。

**一个人试读**　在项目目录运行 `python -m http.server 8000 --bind 127.0.0.1`，浏览器打开 `http://127.0.0.1:8000/`。跟着角色念出台词，点选一句交麦。收播后可下载这场的五段节目单。同一浏览器允许本地存储时，刷新会回到当前进度。[数字排练本](index.html)

**两场实排记录**　一场经修机工的碗、听众的扳手、编辑亲自署名，最后剪去线头。另一场从来信读到温豆浆、原稿的旁注，最后由听众留下新的投信地址。两份节目单由浏览器走完后实际下载。[更正路线](evidence/v1/desktop-program.txt) · [旁注路线](evidence/v1/small-program.txt)

## 验证与再制作

数字版和六份 PDF 已生成，分发只需静态文件。重建使用 Python 3.10+、Chromium、简体中文宋体与黑体，建议安装系统 Noto CJK。Python 工具依赖见 [requirements.txt](requirements.txt)。可用环境变量 `CHROMIUM` 指向自己的浏览器。命令均从项目根目录运行。

```sh
python -m pip install -r requirements.txt
python evidence/v0/cue_probe.py
python scripts/build.py
python scripts/check.py
python scripts/rehearse.py --out /tmp/dijiao-rehearsal
python scripts/proofs.py --out /tmp/dijiao-rehearsal
```

脚本枚举 16 种节目顺序、核 PDF 句末尾词、折印左右页与单页文本、页边界，并检验缺页指向与重名尾词会被拒绝。浏览器测试从实际 PDF 反读两条路线，对照五段台词的题名及所选收束句，检查触屏、键盘、退回、刷新、损坏存储与下载。末音试验只模拟普通话无调末音相同的情形，地方口音、真实桌读和实体印机的纸路留待演员现场检验。[版本与设计记录](iterations.md) · [纸本分支实测](evidence/v1/paper-trials.json) · [实际纸样](evidence/v1/paper-proof.png) · [桌面](evidence/v1/desktop.png) · [窄屏](evidence/v1/small.png)

## 创作资料与许可

Folger 的演员实例给出「只看自己台词、等别人句末」的听觉任务。Avery Alder 的公开双择提示页展示了一句选择怎样改变共同叙事。Tim Hutchings 的作者页展示了单人与多人参与、单页与跨页两个印刷版本。具体核读位置与各自边界见[参照记录](references.md)。

本作人物、广播、全部中文台词及美术排版为本项目原创。表演、复制和改编台词及设计可依 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名「缺席者的提词本」；代码依 [MIT 许可](LICENSE)。生成 PDF 嵌入系统 Noto CJK 字体子集，字体使用 [SIL Open Font License](https://github.com/notofonts/noto-cjk/blob/main/Serif/LICENSE)。
