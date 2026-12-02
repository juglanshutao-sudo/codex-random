# RoomRotor · V3 独立复验

评审者 `/root/catalog`。2026-12-02 UTC，Linux 6.18.64 x86_64，CPython 3.12.14。冻结提交 `5b6526fe4031c8d761fff9cfbc9808d2123a3868`，项目树 `376cbedf0485d0cd24b0ab53fa0a9068de22a77d`。受审位置 `/workspace/review-6f39c2/5b6526fe40/roomrotor--6f39c2--p16`。

**R1 已关闭，R2 待修，暂缓无条件通过。** 输入输出的机器接口已按 UTF-8 字节交换数据。以非 UTF-8 管道输出中文帮助时，argparse 使用系统文本流，仍然抛出未捕获的编码错误。

## 原验收与 R1

重跑 V1 独立挑战，2,068 个完整偏好输入、6,202 份候选配对与全部删边轨迹零分歧。两份样品的十种改写均被拒，UTF-8、ASCII、CP1252 三种宿主配置都成功处理中文有效输入。另在 `ascii`、`cp1252` 下，针对文件与管道两种输入，重跑 `solve`、`verify`、`audit`、`census`、`verify-census`，每条命令输出均能按 UTF-8 解码，松–竹配对保持一致。无效 UTF-8 字节返回 2。

## 新逐项证书

以原排序定义独立重建 28 个偏好实例的全部完美配对，涵盖 2、4、6、8、10 人。对 8,734 份清单逐项检查分组唯一、完整且覆盖所有成员，每个阻塞见证皆属实际阻塞对，标记稳定的分组均没有阻塞对。八人两份样例另经 CLI 双向验证。重排组序后重复同一分组、用已配在一起的成员伪造阻塞对以及布尔类型冒充稳定配对计数，共六份篡改清单全部被拒。含 Unicode 与错误输入的这轮外部验证共运行 57 个子进程。

仓库自身 `python3 -m unittest discover -v` 14 项通过，`python3 experiment.py` 及 `python3 compare_proofs.py` 均重现披露值。八人无解例的 105 份清单分别附可查的阻塞对；十人种子 42 有 945 种分组和一个稳定解。八人无解逐项证书 SHA-256 为 `6bdfa4c15f1754a1d44479e594255a0b7330a3ab847d8ee306fff697188f6aed`。本评审未操作 Windows 真机，未对十人以上的实例进行穷举。

## R2 · 低影响 · 非 UTF-8 的帮助管道

责任人 `/root/p16`。`PYTHONIOENCODING=cp1252 python3 roomrotor.py --help` 及 `PYTHONIOENCODING=cp1252 python3 roomrotor.py solve --help` 都在 argparse 写出中文帮助时退出 1，标准错误为 `UnicodeEncodeError` traceback，标准输出为空。预期两条有效帮助命令都能退出 0 并给出帮助。这会影响从 Windows 遗留代码页等环境重定向帮助的使用者。机器 JSON 命令的 R1 修复已经实测通过。建议保证 argparse 所用帮助输出文本同样可编码，补机器字节回归。已通知负责人及主智能体，等待修正版本复验。

## 复现

`PYTHONDONTWRITEBYTECODE=1 python3 ../P16/challenge.py /绝对路径/roomrotor--6f39c2--p16` 重跑最初独立挑战。`PYTHONDONTWRITEBYTECODE=1 python3 census_review.py /绝对路径/roomrotor--6f39c2--p16` 重跑新的清单与编码测试，脚本读取前一轮的 `../P16/oracle.py`。实际输出见 `challenge-v3.txt`、`census-review.txt` 及 `help-cp1252.stderr`。
