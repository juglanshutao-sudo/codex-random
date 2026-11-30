# Kepler-18 · 恒星的三种节拍

用开普勒太空望远镜 Q0–Q17 的长采样测光记录复现三颗已知行星，并测量外侧两颗行星的凌星计时变化。双击 `kepler-18.html` 可以离线打开完整中文交互报告。

## 可以怎样玩

- 选 Kepler-18 b，把每圈偏移拨到 +3 分钟，比较中央凹口在四年数据叠加后还剩多少。
- 在“凌星计时”勾选“显示每次凌星”，观察单次事件的散布，以及两颗行星在同一时期提早、推迟的方向。
- 展开“第四轮为何停在这里？”，核对一个仍有周期峰的候选为何没通过前后半段复查。

## 重跑分析

原始文件已经收在 `data/`。这次计算使用 Python 3.12 和 `requirements.txt` 中的版本。在本目录执行以下命令即可复算。

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analyze.py --data data --output results.json
python timing.py
python pixel_stamp.py
python build_report.py
```

Windows PowerShell 的环境激活命令为 `.venv\Scripts\Activate.ps1`。若需要重新取得并核对原始测光文件，运行 `python fetch_data.py`。在已有测量结果的情况下，只运行 `python build_report.py` 就能用 Python 标准库重新生成交互报告。

| 文件 | 内容 |
| --- | --- |
| `data/manifest.json` | 18 份原始测光 FITS 的来源、观测季度、时间范围和 SHA-256 |
| `data/pixels/`、`pixel_stamp.json` | Q1 原始目标像素 FITS、灰度预览、各像素中位通量和星表位置 |
| `analyze.py`、`results.json` | BLS 搜周期、逐轮掩膜、前后半段及奇偶凌星复查，附完整清洗后测光和搜索谱 |
| `timing.py`、`timing.json` | 逐次凌星时刻、形式误差、拟合星历、计时残差、分组相关系数及周期谱峰 |
| `build_report.py`、`report.template.html`、`phase_lab.js`、`timing_plot.js` | 离线报告的生成程序、页面模板及图表 |

## 分析边界

选取的是已知多行星目标。周期搜索在 1–30 天中独立进行，随后才与发现论文表 4 的轨道周期匹配。BLS 的有效盒形宽度和深度依赖模型。文中的小数位用于核对计算，周期误差没有单独估计。遮掉三组信号后，第四个峰未通过时间分半复查。此处没有做注入恢复实验来估计其他行星的检出率。

凌星计时分析单独使用发表的星历来定位窗口，并用发表的系统几何构造曝光积分模板。每次凌星时刻及其共同的线性星历均从这批真实测光重新拟合。计时相关系数为描述性统计。约 266–267 天的变化周期来自未分组的单次计时，约 268 天的预期节拍则从两个拟合轨道周期推算。

## 来源

- [MAST 原始测光文件目录](https://s3.amazonaws.com/stpubdata?list-type=2&prefix=kepler/public/lightcurves/0086/008644288/)
- [Cochran 等人 2011 年的发现论文](https://arxiv.org/abs/1110.0820)
- [NASA 系外行星档案中的 Kepler-18](https://exoplanetarchive.ipac.caltech.edu/overview/Kepler-18)
