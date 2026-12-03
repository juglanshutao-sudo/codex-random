# U1488 数据来源与复建

全部五张 CSV 为出版方公开下载的原始字节。以下两章在页脚采用 [CC BY 4.0 International](https://creativecommons.org/licenses/by/4.0/)。署名按各章作者列，以 DOI 链接到完整作者名单与原文。例中仅变换数据表的列、键与输出单位，原始表保留；出版者、作者和 IODP 未参与工具制作。

| 来源 | 表与文件 |
|---|---|
| Rosenthal, Y., Holbourn, A.E., Kulhanek, D.K., et al. (2018), *Site U1488*, Proceedings IODP 363. [DOI](https://doi.org/10.14379/iodp.proc.363.109.2018) | [T21 船上累计偏移](https://publications.iodp.org/proceedings/363/EXP_REPT/TABLES/363_109/363_109_T21.csv) · [T22 船上选段](https://publications.iodp.org/proceedings/363/EXP_REPT/TABLES/363_109/363_109_T22.csv) · [T24 孔 A 碳氮实测与取样地址](https://publications.iodp.org/proceedings/363/EXP_REPT/TABLES/363_109/363_109_T24.csv) |
| Drury, A.J., Kulhanek, D.K., Westerhold, T., et al. (2021), *Data report: composite depth scale and splice revision for IODP Site U1488*, Proceedings IODP 363. [DOI](https://doi.org/10.14379/iodp.proc.363.205.2021) | [T1 修订累计偏移](https://publications.iodp.org/proceedings/363/ERR/TABLES/363_205/363_205_T01.csv) · [T2 修订选段](https://publications.iodp.org/proceedings/363/ERR/TABLES/363_205/363_205_T02.csv) |

在项目根目录运行：

```sh
python3 -B examples/u1488/rebuild.py rebuilt-u1488
python3 -B recall.py rebuilt-u1488 rebuilt-report
diff -r examples/u1488/case rebuilt-u1488
diff -r evidence/demo rebuilt-report
```

脚本先以 SHA-256 校验原始字节，T21/T1 分别取各自的 offset_m；T22/T2 取 CSF-A 端点。段号末尾数字是原 CSV 中含标题与空行在内的行号。T24 的全部 107 条测量保存在输出样品的 measurements JSON 中。101 个独立物理区间各取一行，以原始地址拼成本地引用 ID；这不是 LIMS 容器条码。对 2H-B 孔节 2 的教学样品，船上 T22 行 9 给出起点深度 3.52 m、节内 112 cm，修订 T2 行 9 为 3.45 m、105 cm，均得节顶 2.40 m。两个 demo 样品的标识与上下界由此项目构造。数字显示精度沿用各表；发布复合深度经独立舍入，与“CSF-A 加累计偏移”可能相差 1 cm。
