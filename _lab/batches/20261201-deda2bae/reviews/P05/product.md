# P05 产品独立评审

独立评审丙，实际 task ID `/root/science_repro`，未参与实现。2026-12-01 UTC，Linux x86_64、CPython 3.12.14、Pillow 13.0.0，独立解码使用本机 ZBar。审查 V1，commit `348c6f0b25a2d0d6c687c3db8f4adbf444f4db67`，项目 tree `9a4faee4a08b6e5c7766013552dd6f5ebfef71ab`。从冻结的 quiet-stripes--deda--p05 目录运行。

## 使用、诊断和重开

```sh
python -B -m unittest discover -s tests -v
python -B tools/oracle.py samples/*.png
d=/tmp/independent-deda/p05
for x in proof commons scuff disagree checksum; do
    python stripecheck.py "samples/$x.png" --rows 42,87,99 --json "$d/$x.json"
    python -m json.tool "$d/$x.json" > /dev/null
done
```

八项测试全过。正常样稿每行解出 4006381333931，退出 0。Commons 三行均解出 ZBar 的 6005809655035，报左侧 10X、差 2 px；scuff 第 87 行奇偶错误、与正常行仅模组 12 不同，导出 JSON 与 evidence/scuff.json 解析后相同；disagree 的两个有效号码导致 conflict；错误校验末位 0 导致 unreadable。上述四种复查/错误样稿的退出码均为 1，五份报告都可从新 Python 进程重开。

独立版面挑战取 Commons 的 190 px 码身，移到 240 px 宽的新白纸 [30,220)，只在 y=42 的 x=8、233 各加一个孤立墨点。CLI 选择 41,42,43 三行，结果 REVIEW。相邻两行左右空白为 30、20 px，第 42 行左右为 21、13 px，分别离目标 22、14 px 各差 1 px，JSON 两侧 limit 均为 ink。尝试在此文件上指定越界的第 130 行返回 2，stderr 明示 0..129，前一版 JSON 逐字保留。

## 清洁低分辨率样稿的实质问题

从独立样图的精确模组中点提取真值，使用 Fraction 精确计算平直、无噪声、无渐变的像素中心采样，为四档 X 各生成 20 种亚像素平移。每张 32 行图均有充足留白、同一合法号码。每次从 CLI 导出并重新解析 JSON。生成器与真值提取均独立于待验解码器。重放命令如下，`review` 指本报告所在目录。

```sh
python -B "$review/pitch_challenge.py" /tmp/independent-deda/p05/challenge
python -B tools/oracle.py /tmp/independent-deda/p05/challenge/pitch-1.6-phase-*.png
```

| X（px） | 正确/20 | V1 未解数 | 一例诊断 |
|---:|---:|---:|---|
|1.50|10|10|no_grid|
|1.51|14|6|平移 8/20 px 时误报 checksum|
|1.60|16|4|平移 11/20…14/20 px 均报 no_grid|
|1.75|20|0|全部正确|

对 X=1.60 的四张 V1 漏读图，系统 ZBar 均正常解出 6005809655035。单个成功样稿不足以建立低分辨率能力。ZBar 在同一组其余相位也有漏读，真值仍以构造时确定的号码为准。

**问题位置及影响**　stripecheck.py 的 candidate_windows、scan 在窄模组相位下对栅格量化敏感。README 所列 X≥1.5 的正向、水平、高对比输入可能误报条码损坏，包含无真实校验错误却诊断 checksum 的情况。

**建议及复验条件**　由 P05 负责人改善亚像素候选与中心对齐并通过上述干净相位网格，或用可复核的像素分辨率判据明确返回“分辨率不足/无法可靠评估”。应保留对真实坏校验、缺静区、双码和受损行的诊断。旧版本的条件性保留持续到新版冻结及独立复验。

## 参照与判断

GS1 静区规则能转成行级像素缺额；Inkscape 和 ReportLab 的出样与栅格输出提供真实使用入口；ZBar 为两个号码和低分辨率反例提供独立核对。样稿核查与真实打印反射率、包装透视和实体扫描率分属不同条件。常规分辨率样稿、行定位、版面缺额、导出与错误恢复通过。**V1 对所列低分辨率范围仅部分支持，待修正后复验。**
