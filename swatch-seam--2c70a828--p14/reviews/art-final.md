# 独立终审 · Night Orchard 与像素来源

design 复验于 2026-12-03，批次 20261202-2c70a828。从冻结提交 `e7d1f34085471210ea971dc2971df8f9fb6d4165` 单独提取 P14 的 55 项归档。审查人未参与实现。Linux、Python 3.12.14、NumPy 2.3.5、Pillow 13.0。

## 只看两张图时的观察

先用 view_image 分别打开[保护稿](../demo/night-orchard/protection.png)和[工作样张](../demo/night-orchard/proof.png)，向主智能体保存初见意见，才读说明、运行工具。两张所见 PNG 与冻结版 SHA-256 相同。

保护稿右上并排画出彩色原稿和白形黑底的模板，四周的枝叶、花朵能一一对应。左边整版和右边的橙红边界图给出纹样在成图中的比例。下方两幅放大的剪影中，上沿和左沿各有短刻度，沿它们找过去，可辨出靠近底沿那朵花的右下瓣在两图之间的具体差别。普通样张也能用成对刻度找到同一截枝干与花。一个图页报告接触受保护图案的边数，另一个报告边界色差。次数分母的严格定义要读说明；这项版面限制不会妨碍查找同处。实物印刷效果未经评审。

## 复验的过程与结果

用冻结版的公开 CLI 从原稿重新生成《夜果园》，再加保护稿。以下命令的输出目录均为临时新目录。

```sh
python -B swatch.py make samples/orchard.png base --title 'Night Orchard' --width 384 --height 246 --block 60 --overlap 17 --seed 240 --candidates 104
python -B swatch.py protect base samples/orchard-mask.png guided --strength 2
python -B swatch.py trace guided 383 245 --png corner.png
python -B swatch.py trace guided 243 40
python -B swatch.py replay minimum restored
```

保护前后同为 54 块，清单中的所有铺块和取样坐标完全一致。我从原始 PNG 独立解码素材，再使用各版的来源映射分别检查 94,464 个像素，两次均无误差。独立对照相邻块编号，若跨块邻边任一端的源像素位于白稿则计数，得到 493/6,437 与 341/6,445，复现图注。该计数支持这套稿子的保护结果，个别花瓣的效果仍应直接看图。

右下角 (383,245) 归到块 53、原稿 (84,103)，RGB 为 (32,62,63)；内部 (243,40) 归到块 5、原稿 (117,50)，RGB 为 (117,139,116)。将 source.png、mask.png 和 edition.json 移到独立目录 minimum 后重放，恢复的七张 PNG 与新生成版及冻结提交的七份成品均逐文件字节相同。移走 mask.png 后重放退出 2，未创建半成品目录。试图写入已有 corner.png 时退出 2。

复跑 V1 自制 71×57 经纬小样的 make、trace、vary、replay；三版各 8,927 个来源像素均正确，改版确有改变、搬移重开与原版一致。V1 报错的 1000×1000 原稿、2 像素块、8×8 成图用例现在可生成 21,945 字节的见证 PNG。实际打开后，白圈和坐标分别指向成图 (0,0) 和原稿 (241,310)，微小源块在缩略图中靠点标记定位。附带的中断与同名回归也实跑通过，报告 `occupied_preserved: true`、`interrupted_export_left_files: 0`、`same_path_retry: true`。

独立驱动、输入、重建的导出物和原始输出位于本次环境 `/tmp/umber-p14-art-final/`（protected_check.py、protected.out、redo_v1.py、redo_v1.out）。V1 见证图导出问题已关闭。在所列普通及保护样张、逐像素核对、搬移重放和故障用例范围内通过终审。
