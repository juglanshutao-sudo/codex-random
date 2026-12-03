# P05 整卷同底 · 独立实务评审

评审者为 `/root/bench`，冻结提交 `137e4cb9649344ee1f22071e40b4a9a67d0b7687`。按 git 树核对项目副本 37 个文件的 blob 值后，在副本中操作。环境为 Linux、Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0、tifffile 2026.11.26。下列命令以项目目录为起点，`r=/tmp/e463-bench`、`PYTHONPATH=/tmp/p05-libs`。

## 作为挑片员实际交接

- 执行 `python -B rollbase.py export examples/field.json "$r/field"`。公开照片生成 702×472 的三通道 uint16 正片，接触表 472×487。回读报告的高光越界像素 R/G/B 为 1157/1824/2801。现有一张公开实拍能检验文件交接，不能估计跨卷色准。
- 先后执行 `export examples/control.json "$r/control"` 与 `export "$r/control/recipe.json" "$r/control2"`。两次都给出 01 OK、02 CHECK、03 RESCAN；用 tifffile 回读，两批三张 198×101 正片各自逐像素相等。控制组 03 的 R 通道触及扫描上限，02 的片边 G 通道偏离。
- 在导出的配方上执行 `set "$r/control/recipe.json" 02 --base-b 15 2 33 10` 后重新锁定，得到两个输入位置和 G 通道 0.2366 OD 的差值。将第二取样换回 01 的 `144 2 30 10`、02 的检查区改用同一组坐标并旁路 03，重新锁定并导出到 `$r/recovered`。交接单只列 03 BYPASS，01 和 02 均为 OK。

## 需修复的筛选漏项

独立生成 32×32 的线性 RGB16 帧，三个通道相同。全图初值为 40000，第 8–15 行改为 20000，第 16–31 行改为 40800。在输入未触及传感器端点、片基一致的情况下，裁切区的透射率整体比片基高 2%。

```sh
python -B rollbase.py init "$r/scans" "$r/r.json" --linear
python -B rollbase.py set "$r/r.json" 01 --base-a 0 0 8 8 --base-b 12 0 8 8 --neutral 0 8 8 8 --crop 0 16 32 16
python -B rollbase.py map "$r/r.json" 01 "$r/sample-map.png"
python -B rollbase.py lock "$r/r.json"
python -B rollbase.py export "$r/r.json" "$r/black"
```

基准为 0.61036，各增益为 1。交付的正片 512 个像素全部等于零。位置清单三行均为 output_black、512 个、首坐标 (0,16)。接触表仍标 OK 并写入 Within inspection thresholds；重扫清单仅有表头。只查看挑片摘要的档案员会把整帧黑的成品放行。验收需要在显著面积出现低端映射越界时，提示复核片基或曝光，在接触表与 CSV 同时给出对应通道，并保留对控制组中片边噪声的合理容忍。映射异常应该能与传感器端点区分。

## 参照能力与适用范围

- darktable negadoctor 可用未曝光片边测各通道 Dmin，并以曝光偏置和直方图校正黑点。这里的双片基与源坐标便于追溯，黑点映射漏报直接影响替代该检查的能力。[negadoctor 手册](https://docs.darktable.org/usermanual/5.6/en/module-reference/processing-modules/negadoctor/)
- RawTherapee 的 Film Negative 在 5.9 增加非 RAW 输入。这里的导入约定更窄，只收确认线性的 16 位 RGB TIFF。检验覆盖已解码实拍与可控 TIFF。[RawTherapee 5.9](https://rawtherapee.com/downloads/5.9/)
- FilmLab Desktop 能在文件夹视图比较整卷，复制整组或部分设置后对单张微调。此处实际走通的替代流程是坐标图、共享配方、单帧例外与可复查的位图，选区与联看需要在命令和外部看图器间操作。[FilmLab Desktop Manual](https://www.filmlabapp.com/guide/desktop-manual)

初审结论为需修复黑端漏报。材料回读支持三帧筛选与重新导出的主流程。
