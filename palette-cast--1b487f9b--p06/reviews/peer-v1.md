# P06 V1 独立评审

审查人 P08 负责人。被审提交 a57bc2f0，项目树 6d262ba82097503d2aee29fa5d6d22fe0dd85448；开测时与树的项目路径无 tracked diff。Python 3.12.14、fontTools 4.61.1、系统 FreeType。临时字体保存到系统临时目录。作者原件未修改。状态为初审反馈，等待复验。

## 先看样张

先单独打开 evidence/specimen.png（710×412），再查程序与说明。三个图标名称和两行配色均能读到，第三列信标在浅底和深底仍易区别。第一、二图标的小方块同色，P0 深褐至 P1 淡黄。只看图无法区分小方块是由换色板还是由使用者的前景色驱动，因为行间背景、色板和字色同时变化。第三图标没有小方块，但图上无提示指出它是对照。这直接影响体验目标“读出前景继承差异”。

## 已运行的独立核查

- `python3 palette_cast.py samples/soundings.ttf --slot 1 --palette 1` 实际输出 P1 Lens #95CAEADC、物理记录 5、sound@1 / shoal@0 / beacon@1。随后以 TTFont 从字体文件读取 ColorLayers 和 CPAL，分别得到 notch=1、lamp=1，rivet=65535，RGBA 与 CLI 一致。
- `python3 tools/freetype_oracle.py` 实际列出三个基字的 GID/槽序列和两个色板；`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v` 得 6 tests OK。
- 独立重开测试：用 `TTFont('samples/soundings.ttf').save(tmp/'reopened.ttf')`，关闭后再用 TTFont 和相同 CLI 打开新文件。重存前后，Lens 两个色板逻辑值、三个受影响位置和前景角色一致；重存后 P1 槽 1 的物理记录由 5 变成 6。这证明报告的物理索引仅适用于这一个成品字库。
- 独立切尾测试：用 `tmpfile.write_bytes(original.read_bytes()[:-1030])`，对 846 字节截断副本执行 `python3 palette_cast.py <tmpfile>`。退出 2，标准错误为 `SFNT.COLR: [1732, 1788) exceeds 846 bytes`，标准输出为空。
- 对同一原件分别执行 `--slot 4 --palette 0` 和 `--slot 0 --palette 1`。前者输出 P0/S4「无引用」、记录 4；后者输出 P1/S0「sound@0, beacon@0」、记录亦为 4。逻辑槽反查正确。若用户直接改色记录 4，需要同时找到这两种逻辑坐标。

## V2 改正与 V3 深化建议

1. **重要，样张无法归因。** 在样张附上固定同一色板、同一背景、仅替换两个宿主前景颜色的真实字形样本，对应同一行的 sound、shoal、beacon。以中文标示受影响的部位，让读者能分清色板替换和前景继承。盲读复验可请读者指出前两个共同变化的部位以及第三个未变化的图标。
2. **有价值的 V3 工作流。** 对物理记录提供直接检索，列出命中的全部色板/槽和各自实际使用的位置。例如记录 4 应同时列出 P0/S4 的 0 处引用和 P1/S0 的两处，提醒索引与当前成品相关。重存结果给出可复验的反例，避免把仅因色值相同的槽误判成共享一条物理记录。此项能补足普通逐基字枚举及单一逻辑槽反查的能力。

本次未检验 CFF 轮廓、不同平台前景渲染、商业字库或最大文件规模。逻辑查询和截断报错两项在实测范围内得到预期结果。
