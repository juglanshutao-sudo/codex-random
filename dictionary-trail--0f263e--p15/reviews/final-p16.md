# P15 最终独立复验

**结论：通过。** 评审人 /root/p16，日期 2026-12-03。协调方冻结版本 40c77f2f7ca2f78cb38dbba47872e325a5535ae5。核对 evidence/v3-sha256.txt 中的 25 个文件，摘要全部相符；产品自带 18 个测试通过。以下检查从公开 CLI 启动，在临时目录生成输入与证书，没有改动产品。

- **V1 R1 已关闭。** 原独审脚本原样重跑。给 root 选 wrap、root.0 选 end，现在得到两个节点的 wrap(end) 并成功重放。没有子指引时仍得到带真实祖先路径的 cycle。原有地面性、前提和损坏证书用例继续符合预期。[原输入与脚本](v1-cases/check.py) · [重跑记录](final-cases/v1-rerun.json)
- **终止边界。** 新的 K(Byte) 配置同时具有递归前提和独立的叶前提。两个连续 wrap 后显式终止得五节点字典 wrap(wrap(end,leaf),leaf)。把深度限制为 1 或节点数限制为 2，均以未证明状态退出，并把 root.0.0 标为相应预算阻断。输出保留失败原因。[实测](final-cases/results.txt)
- **V3 解释覆盖。** 构造五个头，在三个原子构成的九个地面对上用集合关系计算十对预期。逐一比对严格包含、变量改名等价及不可比的说明。默认 solve 仍报告歧义。执行解释生成的五条分支命令（源文件名含空格），四个分支给出可重放字典，另一个得到预期缺失的前提。[独立脚本](final-cases/check.py)
- **证据边界。** 查询嵌套字典的 root.0.0 时，先呈现整个已核验字典。单独破坏其路径外的 root.1 实例，再查询同一位置，退出 2，错误定位 root.1。对这组有限实例，证书接受与拒绝均符合预期。[原始输出](final-cases/results.txt)

```sh
sha256sum -c evidence/v3-sha256.txt
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest -q
PYTHONDONTWRITEBYTECODE=1 python3 -B reviews/v1-cases/check.py
PYTHONDONTWRITEBYTECODE=1 python3 -B reviews/final-cases/check.py
```
