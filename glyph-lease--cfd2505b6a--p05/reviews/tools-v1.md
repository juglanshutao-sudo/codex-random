# 第九个字模 · V1 独立工具评审

任务 P05，批次 20261202-cfd2505b6a。冻结提交 adc09c7acb4d07e425da9a644161700bbbb51884。评审者 review_tools，未参与实现。以下操作使用冻结目录各 Git blob 的临时副本，环境为 Linux x86_64、Python 3.12.14、Pillow 13.0.0。

## 输入到成品

运行 `python -B validate.py`，随机种子 44780 的 128 个场景全部通过。另用公开命令编译、检验、抽看和渲染了轮渡演示。

```sh
python glyph.py compile examples/ferry.json -o f.ops
python glyph.py verify examples/ferry.json f.ops
python glyph.py replay f.ops --frame 7 --gif new.gif
cmp new.gif examples/ferry.gif
python glyph.py compile examples/overflow.json -o f.ops
cmp f.ops examples/ferry.ops.json
```

12 帧的 384 格、3980 ms 逐格一致，发出 10 次 LOAD、63 次 CELL，3 次预先撤回引用。第 7 帧显示 340 ms 与 WAIT @ 56。两份 GIF 的 SHA-256 都为 15a95ce32f7f4e040030e71416b5697d7c719307a80013e674a9b9a3c754fa64。超容案例定位第 2 帧、九个图案和相应位置并保住原有 f.ops。定向检查中蓄意覆写槽 0 导致检查器抓到屏上两处被影响的单元。

## 需修复的成品边界

11 个画面完全相同、每帧停留 65535 ms 均在公布范围内。其指令流编译成功，GIF 导出却因 Pillow 合并相同帧、累计延时超出 GIF 单帧的 16 位百分秒而抛出 OverflowError。

```sh
python - <<'PY'
import json
d={"width":1,"height":1,"glyphs":{},"frames":[{"ms":65535,"cells":[[None]]}]*11}
open("still.json","w").write(json.dumps(d))
PY
python glyph.py compile still.json -o still.ops
python glyph.py replay still.ops --frame 1 --gif still.gif
```

建议按 GIF 可表达的最长延时拆分静止片段，复验逐帧量化后的总时长和一次播放。软件的可见窗、八槽 CGRAM / DDRAM 分离与 Arduino 映射切合需求源的别名故障。实测通过范围到指令解释与预览，未接 HD44780 板卡；20×4 原帖与本项目限定的 1–2 行可见窗有明确差距。V1 需修复后复验 GIF 边界。
