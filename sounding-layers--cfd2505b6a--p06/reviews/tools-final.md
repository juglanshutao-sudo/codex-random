# 探空逆温簿 · V3 独立终验

任务 P06，批次 20261202-cfd2505b6a，冻结提交 703b9ad28d2bc0693cc0dd06807e0b6cebb5fe9e。评审者 review_tools，未参与实现。先看发布的夹层 JSON 与实际层行，再用冻结 Git blob 的临时副本复验。Linux x86_64，Python 3.12.14。

## 源档与实际观测

重新复制 Fairbanks 文本为 raw.txt，运行 `ln raw.txt as-plot.svg` 和 `python sounding.py raw.txt --hour 0 --plot as-plot.svg`。返回 2，指出输入输出指向同一文件，随后 `cmp raw.txt data/fairbanks-20000101.txt` 成功。V1 的硬链接覆盖问题关闭。运行 `python tests/test_sounding.py`，13 项全部成功，覆盖独立归档、测次、旗位、输入和输出保护等。执行以下命令，Fairbanks 00 UTC 整次层表与合并示例图均逐字节重现。

```sh
python sounding.py --merge-thin --hour 0 --plot report.svg --plot-top 3000 > report.txt
cmp report.svg examples/fairbanks-merged-00.svg
cmp report.txt examples/fairbanks-merged-00.txt
```

## 独立薄夹层边界

取 examples/edge-cases.txt 第一个头，将第 33–36 列 NUMLEV 改为 7。沿用该样例第 3 行普通观测的其他字段，替换第 17–21、23–27 列 GPH / TEMP 为以下定宽整数对，两旗均为空格。数对依次为 (100,0)、(140,12)、(160,9)、(210,26)、(215,−9999)、(240,20)、(300,40)。TEMP 单位为十分之一摄氏度。保存为 tiny.txt。

```sh
python sounding.py tiny.txt --merge-thin --interlayer-depth 21 --interlayer-drop 0.3 --format json
python sounding.py tiny.txt --merge-thin --interlayer-depth 20 --interlayer-drop 0.3 --format json
```

第一组产生行 2–5（净升 2.6 °C）和行 7–8（2.0 °C）；厚度 20 m、回落 0.3 °C 的 3–4 行夹层获准。第二组因深度要求严格小于 20 m 把同一段分为 2–3 和 4–5，分别升温 1.2 与 1.7 °C。两组都明确以第 6 行 TEMP.missing_at_source 拒绝跨缺测连接，保留 7–8 的单独段。结果与手算及明示的等号语义一致。V3 在已归档探空与合成边界范围内通过；结果描述取样层及用户给定的夹层条件，未验证跨年的气候趋势。
