# V3 · 守住诚实条件的最小删改

V2 能重演指定删法并保存原句公式。V3 另可让编辑指定必须保留的台词，从最小删除量起搜寻能够改变结尾真值的诚实演出。输出两版逐轮世界、目标变化、最终反证，以及更小删法分别在哪些条件下失败。增加了原创三现场、五句双岗复诵剧本。

```sh
python3 stage.py cut examples/bell-signoff.json
python3 stage.py cut examples/bell-signoff.json --keep sign
python3 cut_audit.py
python3 -m unittest discover -v
```

source.tar.gz 包含本版本程序、运行所需示例、独立比较脚本、测试和原始输出。2048 个双世界条件及 32 个签字剧本条件的结果见 results/cut-audit.json。限制为 16 句可删、最多 100000 个候选预算。结论限于原剧本、指定实际世界及公开宣告语义。
