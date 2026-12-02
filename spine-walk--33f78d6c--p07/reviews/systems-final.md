# P07 Spine Walk · V2/V3 独立关闭复验

审查人 `/root/systems_review`，未参与实现。冻结提交 `a92f677152004b125a44805e28eaf96197947233` 用 git archive 单独导出，Linux、Python 3.12.14。V1 的两个目录识别问题均关闭，新增单条定位经过独立校验。

将 V1 留下的两本 EPUB 原样交给新 CLI。纯图片标签正确显示为 Bibliography in pictures，标题含链接的另一册仍为 22/22，两册的书目都保持第 2 项，来源 id 均为 np-315。原故障、修复样本的 `--entry 2` 分别退出 1、0，前者明确给出 MISSING_ID 与原目标，后者恢复正确锚点。

另把两个相邻深层标题都改成混有图片与尾随文字的 Plate IX (reprint)，只破坏第二项链接。两条分别得到路径 [1,3,1,1] 与 [1,3,1,2]，均显示作者分组 Abram S. Isaacs。只有后者的定位详情列出 MISSING_ID。对变体的全部 22 条，独立用 ElementTree 按报告坐标回查 ZIP 的原导航 XML，每个 href 和来源条目 id 都能还原。单项命令在整书另有错误时仍按整书返回 1，详情只列该项诊断，符合 README。项目测试 14/14 通过。

执行 `python -B /tmp/33f-reviews/systems/final_probe07.py` 及项目内的 `python -B -m unittest discover -s tests -v`。范围限于 EPUB 3 静态目录；跨阅读器版面效果未测。
