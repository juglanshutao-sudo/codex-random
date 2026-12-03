# 地层倾斜还原簿 · Bedding Untilt

把已经解释好的样本磁方向与各站的层面记录配对，得到地理坐标和地层坐标下的两套方向。逐站对比表给出均值、合向量长度 R、样本数和校正前后的空间夹角。准备地质报告时，可以从站号直接回到组成该均值的每个样本。

## 运行一次

使用 Python 3.8 或更高版本，无第三方依赖。在本目录运行。最后一个参数指定一个新目录，已有结果会受到保护。

```sh
python3 -B untilt.py data/pmagpy/directions.csv data/pmagpy/bedding.csv result
cat result/stations.csv
```

第一条示例的地理偏角/倾角为 9.7°/53.0°，本站层面向 105° 倾斜 22°。还原后约为 37.5°/49.6°，可用上游程序随附的第一条答案核对。结果已随项目保存。[逐样本表](demo/pmagpy/samples.csv) · [逐站表](demo/pmagpy/stations.csv)

## 接入自己的记录

| 文件 | 字段 | 单位和约定 |
|---|---|---|
| 方向表 | `sample,site,geo_dec,geo_inc` | 每个样本一条地理坐标解释方向。偏角从地理北顺时针计，倾角向下为正，范围 −90° 到 90°。 |
| 层面表 | `site,dip_direction,dip` | 每站一条普通直立层面的倾向和向下倾角。方位 0° 到 360°，层面倾角 0° 到 90°。360° 等同 0°。 |

两表均为 UTF-8 CSV，支持 BOM、表头换序和带引号字段。严格检查列名，样本号全表唯一，站号保留前导零并区分大小写，剔除字段首尾空白。重复标识、缺少层面、非法角度、空字段会以错误码 2 退出并给出出错位置。仅有层面、没有方向的站列在标准错误中。每次成功运行一起生成两张表。

来源若是右手走向，先换算 `dip_direction = (strike + 90) % 360`。钻芯方位和钻进角属于样品定向记录；方向表需要已经转换到地理坐标的磁化方向。每站可输入同一解释分量、同一极性处理口径的样本组。多层面、倒转层、磁化形成时代的推断和折叠检验超出本工具的模型。

## 读懂两张输出表

- `samples.csv` 遵循输入顺序，给出 `sample`、`site`、层面和两套方向。原始观测文字保存在输入文件；输出将北向规范为 0°，并规范竖直方向。
- `stations.csv` 按站号排序。每个样本以单位向量等权参与。前缀 `geo_` 和 `strat_` 分别表示地理和完全还原后的地层坐标。两套坐标在同站经历相同刚体旋转，故两种 R 应相同。R 的范围为 0 到 n，R 接近 n 表示方向集中。R/n 很小的均值容易受少量样本变动影响。
- `mean_shift_deg` 是两平均方向的球面夹角（0° 到 180°），可用于定位受倾斜校正影响较大的站。`ok` 表示方向有定义，`vertical` 的偏角留空、倾角为 ±90°，`cancelled` 的偏角、倾角和均值位移均留空。合向量长度 ≤ n×10⁻¹² 按抵消处理；水平投影长度 ≤ 合向量长度×10⁻¹² 按竖直处理。
- 算法在北、东、下右手坐标系计算。以地理偏角 D、倾角 I 构造 (cos I cos D, cos I sin D, sin I)，绕水平轴 `dip_direction − 90°` 做 `−dip` 的 Rodrigues 旋转。每个坐标系内按分量加总，取合向量方向、长度 R 与样本数 n。跨 0° 的两次读数由向量法自然处理。

## 复核现场资料

Jan Mayen 示例有 42 个具名样本、6 个站，研究贡献记录的 DOI 是 10.1002/GGGE.20174。所选站均记录水平层面，可检验地理方向恒等和站内汇总。另一组 80 条 PmagPy 公开示例覆盖两组非零倾角，用于检验实际旋转；其站号与样本号是为可复算而编的标签。

```sh
python3 -B untilt.py data/jan_mayen/directions.csv data/jan_mayen/bedding.csv result-field
python3 -B audit_examples.py
python3 -B trace_stations.py
python3 -B experiments/v0.py
python3 -B -m unittest discover -s tests -v
```

固定版 PmagPy 的 80 条参考解全部达到其 0.1° 刊印精度。在随附 Jan Mayen 站表中，4 站的 D、I、R、n 在末位精度内吻合；jm009 与 jm021 的复算均值相对站表分别偏离 4.55° 和 19.52°。以站表明列的 42 个标本方向复算，六站全部吻合；其中 13 个样本的偏角与其关联标本不同。逐对追踪保留了来源行号和敏感性排序，无法据此判定地质成因。[两站对照](FIELD_NOTES.md) · [实样站表](demo/jan_mayen/stations.csv) · [逐站对照](evidence/v1-audit.log)

审计命令对固定示例的 80 行旋转、六站成员数、已登记的差异类别和两个异常站的空间夹角逐项验收。通过时退出 0，复算回归或参考数字变动时退出 1，并列出行号或站号。

两套拆分输入均可从随附原文重新生成，输出到自选的空目录：

```sh
python3 -B prepare_data.py rebuilt
diff data/jan_mayen/directions.csv rebuilt/jan_mayen/directions.csv
diff data/pmagpy/directions.csv rebuilt/pmagpy/directions.csv
```

[数据溯源与参照比较](REFERENCES.md) · [阶段与复现命令](STAGES.md) · [独立评审记录](REVIEW.md)
