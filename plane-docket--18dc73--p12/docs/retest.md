# P12 显微图层映射簿 · 独立复验

**通过。P12-R1 已关闭。** 2026-12-02 UTC，独立复验者 `/root/verify_data_final` 在 Linux、Python 3.12.14、Pillow 13.0.0 环境下，从正式入口和两个原始压缩包重演。以下 SHA-256 锁定本次判定。[V1 原评审和 504 字节复现步骤](review.md) · [修正迭代](iterations.md)

| 本次被测源码 | SHA-256 |
| --- | --- |
| plane_docket.py | `963d04054bda5c994cb38bc813c477a05f0ca282aee323ba8162c42c9f9446e9` |
| tiff_index.py | `ebb007156b86979cc3c12ea34b7ccb1c104d71c3de7343b88d346fe12565f047` |
| tools/verify_series.py | `ca26685c19289dc5b96cd360ed361cb9445133a8b82072b7b9cf4b7b9518b182` |

再次生成原缺陷的 504 字节 TIFF。500,000 个逻辑坐标上有两条声明，总计 500,001 项，即便查询仅选首层，全局仍退出 2，指出第二条 TiffData 超过 500000 上限，标准输出为零字节。将同一层的一条声明写作 FirstZ=-1、另一条写作有效 IFD 0，482 字节的局部坏例退出 1，标准错误指出第一条声明，98 字节的 CSV 保留一个 mapped 行。两者分别满足全局终止和局部继续的约定。

官方 2D 的完整 CSV、倒序与冲突夹具 CSV 均与存档逐字节一致。Pillow 实际读取两张 512×512 官方页，坐标 (250,250) 的 C0、C1 像素值依次为 31、25。C1 的逻辑查询与文件页反查结果一致，C8 空查询退出 1。倒序夹具的六个页标记都等于 5−T。冲突夹具退出 1，结果含两项 coordinate_conflict 和一项 missing。项目的 17 项测试全部通过。

| 真实 OME 系列 | 完好数据 | 从临时副本移走最后一个成员 |
| --- | --- | --- |
| Tubhiswt 3D | 2 个文件，40 个 IFD；切换入口、末页双向查询以及全部物理页核对通过 | C1 的 20 个层位缺失，其余 20 个仍 mapped |
| Tubhiswt 4D | 86 个文件，860 个 IFD；同样检查通过 | C1、T42 的 10 个 Z 层缺失，其余 850 个仍 mapped |

两个 `--csv` 的实际导出与存档逐字节相同。另行解包并直接启动 CLI 检查中间层，3D 的 (Z0,T7,C1) 对应 C1 文件的 IFD 7；4D 从 C0、T21 文件打开后，(Z5,T21,C1) 对应 C1、T21 文件的 IFD 5。各自反查返回同一记录。Pillow 实际解码的两页像素字节 SHA-256 依次为 `b1a891d09dab45110c343d7b2de7ebabe491c79521906d1d335cb8950e394d30` 和 `736258d782a790a0744fdb97f6b1c5d21dcb8d13881820715432a1a174d2f18c`。[原包下载和 SHA-256](../examples/SOURCES.md) · [3D 映射](../evidence/tubhiswt-3D.csv) · [4D 映射](../evidence/tubhiswt-4D.csv)

```sh
python -B -m unittest discover -s tests -v
python -B plane_docket.py examples/official/tubhiswt_C0.ome.tif --plane 0 0 1
python -B tools/verify_series.py 3D tubhiswt-3D.zip --csv checked-3D.csv
python -B tools/verify_series.py 4D tubhiswt-4D.zip --csv checked-4D.csv
```

三组真实样本均来自同一 Tubhiswt 系列。结论覆盖受支持元数据的逻辑地址与主 IFD，整批像素完整性和跨厂商采集兼容性仍需其他证据。
