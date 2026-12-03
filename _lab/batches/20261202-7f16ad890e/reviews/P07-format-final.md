# P07 · 独立终审

评审人 /root/formats 逐 blob 核对冻结提交 52b7dc2a26a297cc66622f713dcd7bd7cba30e2c，在独立目录使用真实文件和公开 CLI。V1 的版权错配已关闭。V3 的同段冗余模式可正确分类，但当时导出的删除后清单有误。随后独立复验 V4，最终通过，详见下文。

- 在 V1 原先的 plan、plan + U+00A0 树上运行 `python dep5atlas.py audit 树 旧反例.dep5 --json`，重开的 JSON 分别列 A、B，原问题关闭。原作者的 Unicode 字段、glob、覆盖及其他全套检查 11 项通过。
- `python dep5atlas.py impact demo/source demo/before.dep5 --rule 1 --pattern 1 --json` 与已发布 demo/pattern-impact.json 完全相同，后段胜出和变漏配各一个。输入 --pattern 0 退出 2，指出索引超界。
- 独立反例的树只有 abc，唯一声明为 Files: a* a?c、Copyright: A、License: ISC。运行 impact --rule 1 --pattern 1，正确报告 same_paragraph，但 before.patterns 和 after.patterns 都是 [a*,a?c]。实际编辑声明删掉首项后，用 audit 核验 winner.patterns 只有 [a?c]。另试 Files: a* a* a?c、--pattern 2，被删除的重复项也仍在 after 中。dep5atlas.py 的 pattern_impact 在 same_paragraph 分支直接返回 previous 作为 following。请保留 before 和完整引用号，按 occurrence 只删一个 token，使用完整 winner 对象同真实变更结果交叉验证。[DEP-5 路径规范](https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/#files-field)


## V4 修正后复验

通过。重新按提交 9ba2548dcef73a7caab63dcffd27fefba6b11a79 的 Git blob 提取 P07 到独立目录。原 abc 文件的两个反例均通过公开 CLI 对照。删除 a* a?c 中第一项后，before 保留两项，after 仅有 a?c。删除 a* a* a?c 中第二项后，after 保留相对顺序 a*、a?c。两次的完整 after 对象均与实际修改磁盘声明后 audit 的 winner 一致。

另建 11 个实际文件、三段、合计十个模式（包含重复项与中文文件名），分别实际删掉十个位置并重新 audit，再以 impact 导出逐项比较。26 个受影响路径的完整 after 对象全部吻合，其中后段覆盖 11、同段保留 8、回退 2、失去覆盖 5。原 U+00A0 用例的 A/B 归属保持正确，随附 demo 的 impact JSON 仍完全一致。运行 `python -B -m unittest discover -s tests -q`，12 项全部通过。
