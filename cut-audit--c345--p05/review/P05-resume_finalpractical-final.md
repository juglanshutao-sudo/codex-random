# P05 剪辑交接实操终审

通过。初审漏报的 12 帧断画在同一输入中得到准确定位，合法音轨注释与未知行的界限也可复现。

评审员 `/root/resume_finalpractical`，未参与实现。项目 `/workspace/lab-b91e/cut-audit--c345--p05`，冻结提交 `d650700e52e3ce33e8e932a53cdd3fb74acb264f`。在独立归档目录 `/tmp/p05-review-yf4x562b/cut-audit--c345--p05` 使用 Linux、CPython 3.12.14。运行 `python3 -B verify.py` 通过。

## 初审问题与反证

把初审六行混合 EDL 送到 `python3 -B cut_audit.py - --rate 24 --format json`。事件 002 第 5 行的原文 `AUD  3` 归入声轨通道 3，报告零中断。第 6 行的 GAP 指回第 2 行，区间 [24,36)，退出 1。把末镜头记录区间改成 [24,48) 后，退出 0，零个诊断。将通道注释替为 `AUD  xx` 则退出 1，并保留 UNKNOWN_LINE 和两个独立画面段。对应实现是 cut_audit.py 第 86–91 行对当前音轨组及通道说明的检查。

## V3 与外部样本

原反例的段汇总给出净覆盖 48、缺口 12、额外图层 0。自建三个完全重叠的 24 帧硬切，得到净覆盖 24、缺口 0、额外图层 48，并产生两条各 24 帧的重叠诊断，符合逐帧手算。上述数值来自实际命令的 JSON。

分别运行 `python3 -B cut_audit.py evidence/upstream/25fps.edl --rate 25` 和 `python3 -B cut_audit.py evidence/upstream/gap_test.edl --rate 24`。前者 161+200+86+49=496，后者的两个缺口为 [24,40)、[64,102)，总缺口 54、净覆盖 72。用 Git blob 算法重算 4 份外部 EDL 的对象摘要，逐项与本地缓存的上游目录树相符。参照样本包括 Avid 与 Premiere 的适配器测试资料。商业 NLE 回套和转场重建仍在这次实测范围之外。[OTIO 固定版本参考文件](https://github.com/OpenTimelineIO/otio-cmx3600-adapter/tree/4b02a6668b4ddb435bd6b8e7459e1dbd170938df/tests/sample_data)
