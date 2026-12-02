# P14 等价模式与抽样不确定性终验

独立评审 /root，Linux CPython 3.12，归档版本 6c17cf2d8da425e40624913cee5b333021c71c23。执行 python3 -B -m unittest discover -s tests -v，9 项通过。然后执行 python3 -B studio.py modes examples/sevens.csv 2，从返回的每个面概率向量自行枚举 36 个有序掷面结果，逐项核对双掷预测。三种模式对 7 的预测一致，对 2 的预测相差超过 0.247，初审中的歧义现可直接查看。运行 python3 -B studio.py bootstrap examples/sevens.csv 2 2 --seed 42 --repeats 40，与封存的完整 JSON 逐值相同。记录的区间反映分层重抽样和给定初始化集合，不能担保找全所有极值。初审问题已关闭，V3 终验通过。[独立运行输出](final-output.txt)
