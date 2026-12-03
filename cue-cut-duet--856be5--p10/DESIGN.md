# 倒针二重奏 · V0 预案 / V1 设计
2026-12-02，为没有实体唱盘的听众制作八拍的可再演乐谱。高目标是两只手互不依赖：一次只录盘位或音门，另一轨照谱运行。成功意味着移走一个动作会改变可以听见、导出和重建的同一个乐句。题目来自本批创作候选，近邻及选题理由见 brief.json。
## 先定风险试验
预算一轮可执行的非对称标记样本和一次修正。对同一数组用线性读头进行正、反、倍速遍历；对比标记发生帧与解析值（最多一帧）；关门 4 ms 后必须逐帧为零；角度跨 ±π 的实际增量应小于 0.05 弧度。如果不满足，先缩成单轨修读头，暂停铺界面。停盘必须静音，输入不可越过样本边界。
## 四种方案
- **唱片套印刷台**：奶油纸页上左侧单只黑胶、右侧拍线，蓝墨线与珊瑚音门像两层套印；拖盘马上看到手势相位。选此，因两手与两轨都在一眼之内。
- 明暗房：黑色居中巨盘，推子藏于下沿，荧光轨迹沿外圈，空间感强，但小屏难以辨认多拍对位。
- 钢琴卷帘：满屏线性纸卷，读头上下拉，留白交给横轴，时间明确，旋转感弱。
- 对答卡片：四张方形回合按拍分块，中央空白作停顿、橘黑双色；便于讲句法，跨回合返针被割裂。
## 约定
纸白 #f6f3e9、墨 #1d211e，群青 #2946ad 画盘位，朱红 #b63c2f 画音门。中文系统无衬线 / Noto Sans CJK SC；题名 32–52 px，正文 14–16，控件最小约 42 px。采用 8 px 间距级数。焦点用蓝色外框。默认有完整八拍《潮汐问答》，循环保留换气。旋转指示相位，纵线指示拍位，降低动态时保留数字、步进和当前拍。错误谱保留原谱，空录制可撤回；手机先盘后谱，分轨降低同时按压的难度。
## 查阅的工作流与取舍
以下资料在 2026-12-02 实际查阅。仅参考文档，不附带其中的代码或媒体。
- Mixxx 2.4 的 Decks、波形和已播放时间读数将动作和录音位置并置。取单盘加拍位，小屏省略混音器和库。[Mixxx 2.4 用户手册](https://manual.mixxx.org/2.4/en/chapters/user_interface.html#decks)
- Audacity 用可操控的控制点记住某时刻的音量。采用时序独立轨，简化成可演的二值门和抗爆音边沿，编辑端提供单拍局部改写。[Audacity Envelope Tool](https://manual.audacityteam.org/man/envelope_tool.html)
- W3C 2021 Web Audio REC §1.4.3 规定复制 Float32 通道与缓冲源取用数据的时机。先算 PCM，再把同一组样点送进 AudioBuffer 或 PCM16 文件。仅输出单声道，实时监录有排程缓冲。[Web Audio Recommendation](https://www.w3.org/TR/2021/REC-webaudio-20210617/#dom-audiobuffer-copytochannel)
- 设计流程采用本批指定的 [Wish 固定提交](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3) 中的 design-methodology、craft-patterns 与 delivery 等原文。实际使用原生 CSS/Canvas、Web Audio、Node、Playwright 和 Chromium。
