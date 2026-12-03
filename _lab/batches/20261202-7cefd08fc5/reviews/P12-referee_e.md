# P12 独立评审

referee_e，普通项目外部使用者。批次 20261202-7cefd08fc5，V1 冻结提交 b9068c05。2026-12-03 在临时副本复验。

## 盲看

先看桌面、手机歌谱和手机编辑器截图。红四线、黑色符头和歌词位置整齐，选中音节与侧栏一目了然。每行最右的斜导音能找到。窄屏有跳转到编辑器的链接。示例换行后有一行只有一个音节，音节仍可辨读。

## 实操与实现

- `node tests/core.mjs` 跑独立 C2/F3 谱号、行宽、MIDI 和拒绝过宽音群的样例。随后运行 `python3 tests/browser.py --out /tmp/7ce-ref-e/art12`，在 Chromium 将第五音节改为 E4-F4 A4-G4，换 C3 谱号及 440 宽，试听、停止、加一音节、导入刚保存的 JSON、刷新。谱恢复为 12 音节、23 音。390 px 键盘移动及编辑成功，坏文件保留旧谱；离线振荡器的 A4 实测 440 Hz，峰值 0.1585。本次测了实际合成波形，未做歌手视唱试听。
- 用 Python ElementTree 重新打开该 SVG，读出两枚导音 G4、E4。新 JSON 的相应行首 vox 与 re- 所唱首音分别为 G4 与 E4。SVG 内无焦点 tabindex 及交互选框。核心的 guide.step 按当前行谱号计算，换号后仍指示下一行音高。

## 未闭问题与复验

1. **中：合法长标题在学生拿到的独立 SVG 上被截掉。** 先选 300 units，给 Score title 填 60 个大写 W（上限 90），离开输入框再 Export SVG。把下载物单独在 Chromium 打开，标题文字 getBBox 的右界为 1430.18，SVG 自身 viewBox 宽 300。默认嵌入的视口读不全谱题。engrave.mjs 在固定宽度单行输出标题。复验应使用相同标题，保证整个标题在 SVG 尺寸内可读，原有谱线与导音布局正确。
2. **中：无效音群草稿在改页面设置时被覆盖。** 首音节 notes 原值 C4-D4，输入 H4，未 Apply，切换页宽到 440。出现合法性提示后 notes 已恢复 C4-D4，宽度仍 300。较长音群中若只有一个拼写错误，整次输入会丢失。app.mjs 的 onchange 在 takeDraft 失败时执行 fields()，覆盖了待改文本。复验需保留 H4 及焦点，允许就地更正，确认已生效的谱面不受错误草稿影响。

建议修复后复验上述两例，并保留单音节太宽时的导出拦截。

## V3 独立复验 · ef2d0af8

referee_e 于 2026-12-03 先看桌面及手机最终截图。谱面保持四线、歌词和行末导音；SVG 和 GABC 两个输出在同一位置并列，手机底部可找到。

**关闭 V1 的两项问题。** 用原评审脚本 `python3 /tmp/7ce-ref-e3/probe.py` 操作，300 宽导出的 60 个 W 在 SVG 的文字右界为 273.96；`python3 tests/review.py --out /tmp/7ce-ref-e3/review` 核实六行包含完整的 60 个字母。输入 H4 再改页宽时，文本仍为 H4、焦点在 notes、页宽保持 300，原谱为 C4 到 D4。就地更正后谱面显示 D4 到 E4。

**自制 GABC 往返。** 从界面导入 examples/two-clefs.gabc，把第三音节改成 bo-，输入 F4-E4 D4，应用后分别下载 JSON 和 GABC。再刷新并导入刚下载的 GABC，重新下载 JSON 逐音比对。实际歌词为 Lu- / men / bo- / vum；音群依次 C4-D4、B3、F4-E4 加单音 D4、C4。首行 C2，第三音节换 F3 且强制换行。GABC 实得 `(c2) Lu(fg)men(ei+z-f3) bo(hg/f)vum(e) (::)`。在下载目录执行 `gregorio -W -F gtex -o ref-chant.gtex ref-chant.gabc` 与相应 dump 命令，均退出 0；生成的 TeX 含显式 GreCustos{11}。另运行 `python3 tests/gregorio.py --out /tmp/7ce-ref-e3/compiler`，Gregorio 6.0.0 的四个用例均成功，三种版宽导出分别产生 3、2、1 次换行，23 音顺序一致。结论为本轮复验通过。范围为 README 声明的自然音单音与二音组交换，未测试真人视唱。
