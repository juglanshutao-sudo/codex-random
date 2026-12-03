# V2 标定语义回执

独立评审 R1 指出“confirmed”容易把几何一致误读成物理尺度已核准。同一原图在 V1 报 vertical confirmed 9.758。在 V2，每个已测边同时显示像素齿距，校样标明物理标尺未经实测，回执区分输入 dpi、用户注明的来源、嵌入 dpi 和 JFIF 密度单位。当前样本的 JFIF 单位 0 只表达纵横比。回执把对边一致写为 opposing_edges_agree。命令如下。

```sh
python -B gauge.py examples/adams-600.jpg --dpi 600 --scale-note 'Adrian Pingstone scan description, 2003, original 594x643 image' --out result/v2
python -B -m unittest -v test_gauge
```

两边分别为 48.4095、48.4274 px/齿距；在扫描说明的 600 dpi 假设下，读数仍为 9.7593、9.7557。七项测试通过。目录保存当时命令输出、PNG、JSON 和核心代码摘要。此阶段仍以方形像素和未缩放为前提。
