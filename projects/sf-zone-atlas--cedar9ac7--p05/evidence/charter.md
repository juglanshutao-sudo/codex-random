# SF Zone Atlas · P05
编曲者／音库维护者指定 bank:program，按键和力度复核从预置分区经乐器分区到样本头的全部可触发路径，发现空洞、分层、叠音，导出可移交的 SVG 图版和 JSON 证据。路径计数不宣称声学响度，重叠可出于有意叠层。直接需求，2026-12-01 查阅 Polyphone #234 和 #198；用户讨论逐预置力度层数，以及同时按键与力度定位样本。三个参照的实际阅读：
* FluidSynth fluid_defsfont.c，global 缺省继承、局部覆盖，以及声部的 preset/inst 范围交集。
* TinySoundFont tsf.h，加载时按键、力度相交建立有效区域，音符触发时区间闭合。
* Polyphone graphicsviewrange.cpp，各层的二维范围编辑及相同范围匹配。我们优先导出跨层证据和查询，省去切换界面逐层追查。
V0 使用系统 TimGM6mb.sf2，mmap 遍历 pdta，137 phdr 含 EOP，211 inst 含 EOI，521 shdr 含 EOS。最后真实 bag 与 terminal 的边界最易出错；精确校验指针后用原创可合法随库分发的轻量 SF2 人工给定期望，另实测本机音库。实际 note-on 域 key 0..127、velocity 1..127，区间包含端点。构造不相交、覆盖边界、意图多层、错损结构，逐点枚举核对覆盖和完整来源。无网络、无音频驱动和 GUI 依赖。
