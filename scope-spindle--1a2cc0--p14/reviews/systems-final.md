# Scope Spindle 独立终验

**通过。** 2026-12-03，评审者 /root/catalogcheck 验收最终冻结 6d09ac89。位置摘要的研发修订为 d9ea19bd。README 指向的 evidence/v3-final.sha256 全部通过，完整验证输出逐字节匹配本版本的 evidence/v3-final-verify.txt。

初次终验 1cfa0d39 时，我构造两个同名身份宏。卫生和朴素路径最后都得到 3，也都读取 4:14 的变量；内层实际调用的定义分别在 1:9 和 3:13，所转交形参的声明分别在 1:11 和 3:15。旧版的 4:26 查询把这些路径汇总为 same。修订后同一输入汇总为 different，详细记录保留相同的最终目标及不同的展开来历。[独立输入](systems-final-route.scm) · [修订前输出](systems-final-route-before.txt) · [修订后实录](systems-final.txt)

原 V1 手算例复跑仍为 25 和 76。选模板位置 3:50 仍返回 same，包含 e1、e3 产生的两个私有身份。选宏调用 3:43 可见两侧各两次调用，分别定位到 2:11 与 4:15 的定义。选形参 3:47 能追到直接实参 6:19 与复合实参 6:31。选调用者变量 6:19 分别得到 5:16 和 3:27。比较采用源码坐标和实际宏定义，避免模式内部临时编号碰巧相同造成误判。[重放脚本](replay-systems-final.py)

在未绑定例的名字内部坐标 2:21，卫生路径报告 2:20 的错误，朴素路径返回一次成功读取。乘法溢出的相同选点返回 integer-limit，调用链按 report、amplify 排列。正常程序选中未访问位置时退出 1。检查涵盖固定元数词法宏的两种展开、参数链、同源多实例及词法和执行期失败，在项目声明的一阶语言范围内通过。

```sh
sha256sum -c evidence/v3-final.sha256
python -B check_all.py
python -B reviews/replay-systems-v1.py
python -B reviews/replay-systems-final.py
python -B cli.py reviews/systems-final-route.scm --explain 4:26
```
