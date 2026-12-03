# 听者界面的四个方向

2026-12-03 11:06–11:07 UTC，收到冻结 V1 的盲审意见后，我逐项比较了以下四个草案。这里记录的是 V2 的文字设计探索。V1 已经发布过初始播放器截图，表中方案没有参与 V1 的决定。

|方向|排版、材质与听者的操作|选择依据|
|---|---|---|
|港口潮位记录纸|米色纸、中文宋体曲名、墨绿图面，横向时间轴共享三个橙色竖标。可从谱下的听点直接起播，再切轨。|保留盲审中已被认出的控制分组。升阶和滑降能同时映射音分与经过时间，适合保持横轴的四段回放。选定。|
|双盘磁带机|近黑面板、单色窄体刻度、两只并排的卷盘，A/B 拨钮切换簧管。|擅长表达两种声部。转盘角度不能直读 11.28、20.80、31.76 秒，窄屏上还要给双盘较多空间。|
|排练总谱|白纸黑线，三个落点折为三行，左右页边注记拍数，行末重调单列。|适合逐格核对和声。三次换行截断连续时间，键盘跳转与全曲滑杆的关系较远。|
|双耳拍频示波器|深蓝网格、荧光波形、等宽数字，两路曲线叠合，旋钮放大局部。|能解释每次停留时的差频；查看整曲需要二次缩放，容易把音高差图误认成母带波形。|

我读了原生分支的 README、技能入口、Wish 提示、方法、工艺表和日光编辑式示例。采用其中文字号回退、真实截图和截图以外的键盘/加载验证。纸色留给曲名和段落注，深绿区只放会随播放变化的信息及其控制；三个落点只加刻线与秒数，和下方段落共用同一份谱。[原生分支](https://github.com/juglanshutao-sudo/codex-designer/tree/feat/codex-wish-native) · [收敛方法](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/references/design-methodology.md) · [编辑式排版示例](https://github.com/juglanshutao-sudo/codex-designer/blob/feat/codex-wish-native/examples/02-daylight-editorial-serif.md)

对比时读取的文件 blob 为 SKILL.md `2ea30c9965b3f64e33e11683d5c4ca36e8520ccc`，design-methodology.md `3aa623982a75aa65e173261e8a7b5490f572781b`，craft-patterns.md `62055d9367629c06199e02840043d66efdd818bf`。
