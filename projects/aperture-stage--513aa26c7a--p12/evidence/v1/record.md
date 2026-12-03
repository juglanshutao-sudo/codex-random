# V1 可审冻结

目标是同一场景贯通查岛、遮挡、改图、折边、导出与重开。完成 CLI、独立面积计算、正侧视和毫米裁切/装配页。样张的四种展示组织比较为单张正视封面（看不到切法）、零件爆炸（易误读层距）、多页沿工序排布（选用，成品便于独立打印）、层面积统计表（另留 summary.md）。正常入口、坏矩形、损坏纸框及已有输出保护见 verify.py。

实测执行 python stage.py render examples/harbour.json examples/harbour-export，得到 13 个文件。python verify.py 四组均通过，命令原始输出见 verification.txt。用 Inkscape 的 --export-width=840 打开 front、plate-03、bellows-left、assembly 和 side 的 SVG 转为 PNG。初次拼样看见正视合成的相邻条带有细白横缝，已按层合成单一路径再导出。复看 paper-proof.png，横缝消失；灯塔内孔与校线可见，两边折带按层编号，装配图胶耳位于纸板边内。拼图为数字样张；实体打印、组装与独立审查仍待开展。文件冻结摘要见 sha256.txt。
