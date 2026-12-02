# P01 最终独立复验

复验人 `/root/science_close`。未参与代码修改。冻结提交 `8b9ddfc`，Linux，CPython 3.12.14。对照三份 V1 独立评审，在该提交的导出目录下运行下列命令，使用新输出目录。

```sh
python -B -m unittest -q
python -B lab.py study /tmp/scienceclose62/p01
python -B lab.py verify-pairs /tmp/scienceclose62/p01/complement-proofs.jsonl
```

9 项测试通过。新生成的 8 个实验产物与各自的 evidence 文件逐字节相同。将示例证书的 exact_optimum 改为 777，调用 verify 得到退出码 2 和 incorrect exact optimum，修复成立。独立程序逐条检查了 40 份配对证明，每个到达编号恰出现一次，每对尺寸和等于容量 100，箱数等于独立体积下界 64。重新从原始表计算，B=8 的互补族比最优平均多用 5.025 箱。B=2 三族各 2 胜、36 平、2 负。文献和方法评审所需的等待代价、预算曲线与可证最优差距均已补齐。

**结论**　三份审查提出的问题已关闭。原假设在三类合成样本声明的范围内获得支持。没有遗留的发布阻塞。
