# P06 纸条断点 · 独立实用终验

**通过。** 评审人 `/root/secondbench`，最终冻结提交 `ad929225ccf95530e5fcae984234409918e73001`，初审提交 `9cb47fe31a1161d9a0dfaeafe2361f9c0954f12e`。逐一按最终 Git 树核对本项目 44 个文件，在独立副本以 Python 3.12.14 执行。首审两项批次阻断均已关闭。

## 独立批次及恢复

从原 bench 生成 UTF-8 输入。MD-01 第七点后追加复位 (0,0) 和再上载 (3.8,40)，MD-02 的五个载荷改为零，CD-01 保持原样。三条记录的单位和现场说明保持各自原值。实际 CLI 顺序如下，临时路径简记。

```sh
python3 -B strip.py import input --batch 独立终验 --out pending.json
python3 -B strip.py export pending.json before
python3 -B strip.py inspect before/session.json MD-01 --samples
python3 -B strip.py review before/session.json MD-01 accept --end-search 7 --fracture 7 --note 独立首段 --out s1.json
python3 -B strip.py review s1.json MD-02 reject --reason 零载 --note 传感器失效 --out s2.json
python3 -B strip.py review s2.json CD-01 accept --start 2 --note 预载 --out s3.json
python3 -B strip.py export s3.json final
python3 -B strip.py inspect final/session.json MD-01 --samples
python3 -B strip.py export final/session.json again
```

- 首次导入为 3 条，暂不可计算 2 条。直接接纳未选窗的 MD-01、直接接纳全零 MD-02 均返回 2。改用首段窗口及重测判定后，可在相同目标文件名继续。
- 最终 MD-01 首峰为第 4 点 30 N，人工断裂点为第 7 点，窗口外原始第 9 点仍为 40 N。CSV 的功 0.045 J、强度 2.0 kN/m、TEA 16.6666667 J/m²、断裂应变 2.0555556%，与独立解析三角形相符。MD-02 的相关测量值为空，重测清单保存该编号和传感器失效说明。MD 的剔除前与纳入有效 n 均为 1；CD-01 预载起算后功 0.06135 J。
- 解析最终 session 得 9、5、6 点与三次修订。两次导出五个文件逐字节一致。首审生成的旧版 session 也可直接导出。另加未登记编号后返回 2，定位到 curves.csv 第 22 行，未产生档案。项目自身 `python3 -B verify.py` 也通过。

## 盲审意见复核及证据限度

独立打开最终桌面异常图、窄屏发表图、零载重测图及批次总览。桌面以 #4 / #7 / #9 的明细区分首峰、人工断裂与窗口外读数。窄屏发表图注明应力输入与峰力缺测，同时列出有单位的关键样点。全零图正文可读出诊断、现场观察及重测原因，首屏总览显示 3 份、可计算 2、纳入 2、重测 1。初审中两个通道容易混淆和缺少异常截图的问题已解决。

适用范围仍为离线复核。公开图线每方向一条，模拟故障批次用于验证裁决路径；本轮未测仪器准确度、实验室工时或真实故障率。[三项工作参照与初审实测](P06-practical.md)
