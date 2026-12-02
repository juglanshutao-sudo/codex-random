# P12 显微图层映射簿独立评审

2026-12-01 UTC，评审者 `/root/review_data`，负责人 `/root/p12`。本人只运行评审和撰写报告。Linux x86_64、Python 3.12.14，独立打开像素时使用 Pillow 13.0.0。冻结的被审文件摘要如下。

| 文件 | SHA-256 |
| --- | --- |
| plane_docket.py | `2ab13dbeac3e34b340d4c730256f1841eeb5b4d505730e7c80c0c6ccad44c219` |
| tiff_index.py | `ebb007156b86979cc3c12ea34b7ccb1c104d71c3de7343b88d346fe12565f047` |

## 真实 TIFF 与查询

运行以下命令，保存并重开导出，比较 `evidence/official.csv`、`reverse.csv`、`conflict.csv`。三份 CSV 均逐字节吻合。两份官方 TIFF 的 SHA-256 与项目登记一致。[官方数据来源、许可及摘要](../examples/SOURCES.md)

```sh
python -B plane_docket.py examples/official/tubhiswt_C0.ome.tif
python -B plane_docket.py examples/official/tubhiswt_C0.ome.tif --plane 0 0 1
python -B plane_docket.py examples/official/tubhiswt_C0.ome.tif --page tubhiswt_C1.ome.tif 0
python -B plane_docket.py examples/reverse.ome.tif
python -B plane_docket.py examples/conflict.ome.tif
python -B -m unittest discover -s tests -v
```

真实结果为 `all rows {'mapped': 2} selected 2`，退出 0。Pillow 分别按 CSV 中的文件名打开目标并定位 IFD 0，两份都是 512×512、一个主帧。正向 C1 和反向查询 CSV 相同，目标 UUID 为 `urn:uuid:85a5ab3e-0ead-498f-b2cb-3531ea0788ef`。查询 C8 退出 1，提示 `query matched no rows`。反序夹具的六个页标记像素全部满足 `像素值 = 5 - T`。冲突夹具退出 1，给出同一逻辑坐标的两项声明和一个缺位。项目 15 项测试通过，含规范样例、大小端、BigTIFF、缺文件与 UUID 歧义。

## P12-R1 全局映射数量上限被当作局部错误

使用未改动的正式 CLI。下面生成的 TIFF 仅 504 字节，逻辑平面数量正好在 500,000 上限内，两份声明合计 500,001 个映射。运行时将查询限定在第一层。

```sh
python -B - <<'PYCODE'
from pathlib import Path
from examples.make_cases import metadata, write
xml = metadata('XYZTC', 500000, 1, 1, [{'IFD': 0}, {'IFD': 0, 'PlaneCount': 500000}])
write(Path('/tmp/p12-review-claims.ome.tif'), xml, 1)
PYCODE
python -B plane_docket.py /tmp/p12-review-claims.ome.tif --plane 0 0 0
```

实际退出 1。标准错误为 `issue Image:0/TiffData[2]: mapping claim limit exceeded` 和 `all rows {'mapped': 1, 'missing': 499999} selected 1`，CSV 仍将第一层报告为 mapped。第二条声明同时占用第一页，完整审计不能支持该页唯一的结论。`plane_docket.py` 第 167 行抛出上限错误，第 181 行将它捕获作局部诊断。README 为全局上限约定的退出码是 2。

V1 需修正，归属 `/root/p12`。复验时，上述 504 字节用例应整体退出 2、输出上限诊断并且没有已确认的 mapped 行。普通局部坏声明仍应返回 1，并列出其余可检查项。两份真实样本及双向查询需继续通过。本次检查定位、页形状和合成页标记；其他厂商文件及整批像素完整性超出此项验收。
