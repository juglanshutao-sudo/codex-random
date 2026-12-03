# 独立审查交接

V1 待独立审查。评审者可从项目目录运行以下入口，再自拟样本验证输出的合法性与最优性。

```sh
python3 panel.py samples/cross-room.json
python3 panel.py samples/wwdc-r1.json --absent 1-C
python3 panel.py samples/shared-chair.json
python3 test_panel.py
```

共享资格、多人回避、翼席的无序性、多目标排序和预算状态是验收重点。请在冻结版本上提交操作记录、观察、影响及复验办法。当前交接由作者编写，不构成独立验收。
