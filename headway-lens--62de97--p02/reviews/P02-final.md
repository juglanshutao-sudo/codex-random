# P02 最终独立复验

复验人 `/root/science_close`。未参与代码修改。冻结提交 `a32eaf9`，Linux，CPython 3.12.14。在干净导出目录中重跑。

```sh
python -B -m unittest -q
python -B validate.py
python -B headway.py --sweep
python -B headway.py --gaps 1,9 --budget 4 --model pulse --pulse 21
python -B mixture.py --scan 12
python -B mixture.py --updated 1/2 --scan 12
python -B mixture.py --stale 3/8
```

11 项测试通过。144 组原始表与两份混合群体 CSV 各自逐字节复现。网格真值校验最大均值、P95 误差分别为 0.00055556、0.00250000 分钟。用平方班距公式独立核对 363 张班表，均值全同，P95 反函数数值差小于 3×10⁻¹⁵ 分钟。两班脉冲反例的等待从 0 增至 4。均匀到站的等待改变量 −9/10 与旧表到站的 +3/2 给出中性比例 3/8。该点 CLI 输出持平、受损占比 5/16、调整后 P95 为 23/5，与混合群体的解析解相符。

README 已按文献评审要求区分调度预测与旅客收到实时信息的行为假设，并新增直接观测旅客到站的研究。结论限于模拟人群。**结论**　三份评审所提问题已关闭；全称改善假设被反例推翻。没有遗留的发布阻塞。
