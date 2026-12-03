# P16 藏脊诗排字台 · V1 独立审查

独立评审 systems · 2026-12-03 · 冻结提交 `219f406f8bbdd623340b1312850050a77d4d216c`。以下实验使用冻结文件的临时副本，Python 3.12.14。

## 整词来源的复现问题

`engine.py` 第 7 行的分词正则把 Unicode 组合重音当作词间隔；第 28–30 行再筛 ASCII 时会保留其旁边的片段。对同样显示的拼写，合法词判断随 Unicode 表示改变，审定稿还会声称片段是完整词。中等影响，适用于从编辑器或其他平台复制的分解重音原文。

独立创建三个 UTF-8 文件，每个只有一个词，分别运行 `python -B spine.py compose source.txt F result.json`（第三项用 V）并对成功项运行 `verify result.json --source source.txt`。预组形式 café 对 F 无解，退出 1。原文为 `café`（e 后的 U+0301 是实际字符）却成功排出 caFe，校样确认为 `cafe [0,4) @2`。`naïve` 更从词中部截出 Ve，并核验 `ve [4,6) @4`。两个文件中都没有作为独立词出现的该片段。建议在原文码点坐标中把组合标记连同所属词扫描，整词再进行 ASCII 筛选。重跑词尾、词中和内部连字符情形，并验证后续合格词仍指向原始偏移。

## 创作、换词、重开与导出

- `python -B evidence/v0.py` 的 896 个枚举对照通过；`python -B evidence/workflow.py` 的换稿、导出、拒绝覆盖、校验外部原稿与无解案例均通过。
- 手工运行 `compose examples/night-ledger.txt LANTERN own.json --edition 3368 --title Soundings`，得到 4,494 种可能中的第 3,368 稿。第三行 choices 给出 69、73、78、92、109 五个偏移，原选 73 为 riNgs。执行 `revise own.json 3 92 revised.json`、`export revised.json reading.txt --notes` 和 `verify revised.json --source examples/night-ledger.txt`。新稿的第三行是 tiN，仍竖读 LANTERN。校样指出 Tin 为 [90,93)、@92、原文第 2 行第 36 列，六个间隙都给出相应禁字审定。
- 正文的钟楼、潮湿的壳、收据、铅笔分别从夜班原稿选取；换为 tiN 后两侧原词仍能相接。此次检查了等宽文本与纸面校样的内容，未做课堂读者评价。

Penn 生成器明确区分两种禁字规则；Filreis 的作业确实要求以名字穿读旧诗，示例从十节选出末三节。Bellows 项目还允许翼词和三种输出样式，本版本主要覆盖中心词选稿。[Penn](https://mesostics.sas.upenn.edu/) · [Filreis](https://writing.upenn.edu/~afilreis/88v/mesostomatic.html) · [Bellows](https://www.platonicmusicengine.com/mesostic.html)
