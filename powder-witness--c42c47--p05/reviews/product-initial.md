# 粉晶对峰台 · 独立产品初审

评审人 `/root/practical_review`。冻结提交 `e773693b18846dfe461b322196a773b8cb2eee6a`，项目树 `bee74bf3a1c82c1a99f95e4949d4adcaf35e10ec`。评审先只看对峰图并向负责人记录判断，再读源码，在独立目录实跑。实验环境为 Linux、Python 3.12.14、Gemmi 0.7.3 和 Matplotlib Agg。评审未修改作品。

## 读图与复算

共用 2θ 轴与逐轨归一使约 29.5° 主峰、约 39.5° 两相共享以及约 60.8° 无归属容易定位。方解石、石英和白云石分别匹配 12、2、0 条，分母同为 14。弱峰处很难仅靠虚实判断，精确到峰位或晶面需要转查 CSV。实测表确认 39.48° 兼容方解石与石英，60.80° 无分配。不能据此推定石英含量。

冻结项目下执行以下命令。原始峰表 SHA-256 为 `c437d615b31b77a344323e2bae9b70dece85fef968c573bba1a80832893c6a5b`。

```sh
export PYTHONPATH=/tmp/c42p05/deps
python verify.py
python powder.py examples/calcite.json OUT
python powder.py OUT/session.json REPLAY
```

独立重跑的终端观测：

```text
PASS 250 ordered assignments against an exhaustive independent oracle
PASS real scan, shared 39.48°, unassigned 60.80°, portable byte-identical replay, overwrite/tamper refusal
0.05°  matched=[0, 2, 0]  shared=0  unassigned=12
0.10°  matched=[4, 2, 0]  shared=1  unassigned=9
0.15°  matched=[12, 2, 0]  shared=1  unassigned=1
0.25°  matched=[13, 2, 1]  shared=2  unassigned=0
```

## 待修与复验

**V2，导出中文相名与样品标题。** 在 examples 内复制 calcite.json，只将 title 设成“方解石实验记录”，三个 name 设为“方解石”“石英”“白云石”。用上述命令从新 JSON 导出并从 session.json 复算。终端有 12/14、2/14、0/14，PNG 每次出现 10 个不同字符的 DejaVu Sans missing glyph 警告。亲自打开导出，标题和三个轨名全部成方框；原始与复开图片 SHA-256 均为 `362433edd5409b4597edc464ddbae1bcf0e390051ff168db92e984872de17c7d`。图单独交给实验员后无法辨别相名。验收须用中文和混合字符重新导出、放大检查文字，复开时图例、数字与 CSV 仍一致。

**V3，给出参数变化影响的逐峰清单。** 0.15° 放到 0.25° 时计数变化明显，但独立图没有说明哪些实验峰改变归属。用现有 CSV 的观测编号与相名作锚，给出两套容差或零偏下新增、消失、共享和被占用的配对，可帮助安排复测。验收宜用本实测表，分别只改容差、只改零偏，对每一条变化校验残差和对应晶面，保持旧 session 复开。

参照范围中，XRDlicious 的多模型比较有实测覆盖，Gemmi 的计算有硅表和穷举配对回归。此处没有独立运行 pymatgen 做第二引擎核对，也没有仪器标样或多相含量测量。初审保留上述图文交付问题待复验。
