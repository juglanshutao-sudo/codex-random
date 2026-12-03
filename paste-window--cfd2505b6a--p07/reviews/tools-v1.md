# 钢网孔尺 独立评审 v1

## 先看界面

在读取说明和源码前，只看了桌面与手机截图。桌面上厚度按钮位于图右，手机上位于图下。0.08 mm 为深色选中态，可直接换到 0.10 或 0.12 mm。图例把橙色与“待复核”对应起来，右下八个橙色腰圆是目标。白框标出 F045，详情给出 J1、16.38 / -10.55 mm、源行 85 及薄桥。预计用详情的左右箭头遍历，或点图上的橙色孔核对。手机也能顺次读出这条操作路径。两张图的孔与说明均可辨，单靠截图尚不能证实点击是否联动。

## 冻结版本与实操

任务 P07，批次 20261202-cfd2505b6a，提交 8bf666f6a24a52fa01ccf52206dec14fcb08c680，评审者 review_tools，未参与实现。操作冻结 Git blob 的临时副本，Linux x86_64、Node 24.22.3、Python 3.12.14、Playwright 1.62、Chromium 156、KiCad 9.0.2。

```sh
node checks/geometry.test.js
node check.js examples/coupon-F_Paste.gbr > review.json
kicad-cli pcb export gerber -l F.Paste -o regenerated.gbr examples/coupon.kicad_pcb
node check.js regenerated.gbr > regenerated.json
cmp review.json regenerated.json
python -m http.server 8077 --bind 127.0.0.1
```

8 项几何检查通过，涵盖单位、相等门槛、开口接触及不支持图元。独立从随附 CAD 重导后两份报告完全相同，两个 CLI 命令均按有疑点返回 1。默认厚度下 23 个疑点。用实际浏览器在 1440×900、390×844 分别选择 0.08 mm，点图中 F045，详情列 J1、(16.38, −10.55) mm、源行 85、F047 与 0.10 mm 薄桥，表中有且仅有一行选中。下载 CSV 含全层 57 行，其中 8 行有理由。导入 unsupported-macro.gbr 后页面隐藏全部旧结果，准确定位第 3 行；导入 equivalent-inch.gbr 后恢复图层并显示输入单位 in。KiCad 结果证实原板至几何报告的操作链。厂商的面积比、宽厚比和实际粉末转移率有不同的验证手段，本次没有制版或实印数据。

## 需修复的筛选联动

保持上述 0.08 mm 和“只看待复核”，点击绿色 F001。两个尺寸都选出详情 F001 · U1，此时筛选仍勾选，表内选中行数变成 0。按上一项跳到 F050（八个疑点的倒数第二个）。这妨碍从空间位置转到当前明细行核对。建议让选择与筛选一致，例如明确显示选中合格孔并同步当前行；随后从当前项开动的前后箭头应有稳定次序。V1 的正常定位、导出及错误恢复通过，此联动需修复后复验。
