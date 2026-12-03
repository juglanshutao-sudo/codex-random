# V1 · 可复演基线

目录根部的 stage.py、test_stage.py、audit.py、examples 与 results 是本轮实现与证据。此处的 source.tar.gz 独立封存同一组源码、剧目、说明和端到端记录。解开后在任意 Python 3.9+ 环境直接运行，无安装步骤。

```sh
mkdir -p /tmp/announcement-stage-v1
tar -xzf versions/V1/source.tar.gz -C /tmp/announcement-stage-v1
cd /tmp/announcement-stage-v1
python3 -m unittest -v test_stage
python3 stage.py run examples/night-watch.json
```

相对 V0 的集合探针，V1 采用显式世界位集、角色观察分区、共享轮前模型；对每个失败知识命题打印反例路径，按句数找最短诚实演出。待独立评审。
