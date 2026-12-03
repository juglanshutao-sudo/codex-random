# P01 · 批内方法与实现独立核对

批次负责人 /root 未参与本项目实现。被审代码为 aeb6fe2 本项目目录树。独立输入和断言见 [independent_oracles.py](../independent_oracles.py)，运行时把本项目加入 PYTHONPATH；P04 另需 NetworkX 3.4.2。

实测输出

```text
[('dp', 11, 22000, 4.766), ('window', 11, 50599, 19.243000000000002), ('whole', 11, 416614, 11.596)]
```

以上仅覆盖指定输入与不变量。方法差距与后续验证安排见 [研发工单](revision.md)。最终结论待修订后复验。
