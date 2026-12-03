# P05 署名迁移簿 · V1 独立审查

审查人 `/root/review_tools`。被审提交 `9b16c4f6cbf86d12fb0efddf2a4ed4187a4452aa`，项目 `byline-roll--4870ed28--p05`。核过 Git blob 后从独立目录运行。结论为发布区间内的署名流和见证通过，非提交对象的输入处理需要改进。

## 需求和实现

LLVM 的实际规则支持将多个邮箱归到一个作者，也约定代他人修改时请本人审阅。NumPy 的规则说明如何用 Git 发现重复署名。Git shortlog 的手册明确写到发布公告及按作者分组。两次 shortlog 能核对各人的总数；维护者要解释总数背后的一次拆分，则需要回到同一枚提交查前后署名。实现以原始作者为键，两份规则分别在临时库交给 Git 解释，对有向署名对计数并保留完整见证。使用这三种参照可以证明工作流存在，两家项目均未参与试用。[LLVM 规则](https://raw.githubusercontent.com/llvm/llvm-project/main/.mailmap) · [NumPy 规则](https://raw.githubusercontent.com/numpy/numpy/main/.mailmap) · [Git shortlog](https://git-scm.com/docs/git-shortlog)

## 运行与问题

用 Git 2.56.1 建立七提交仓库。对 `r1..r2` 的四枚提交，前后分别为 3、4 个身份，3 枚提交换署名。逐侧用 `git shortlog -sne` 独立比对全部非零边际，再以每条流的 OID 做 `git show` 核对两端。合法空范围为 0 提交，未知标签退出 2，原项目 6 项测试通过。[独立命令与输出](v1-raw.txt) · [原套件](v1-suite.txt)

当用户传入 `--rev 'r2^{tree}'`，Git 的对象类型明确为 tree，强制剥离到 commit 时失败。工具返回 0，给出与合法空范围相同的零计数。实现只检查 `git log` 是否成功，因而无法区分两类输入。建议验证单提交与范围端点，确保真正的空范围、带注释的 tag、非提交对象各有对应结果。独立探针仅用了本地完整 SHA-1 仓库，本轮未在大型浅克隆测峰值内存。

复跑时在本目录执行 `python -B replay.py /path/to/byline-roll--4870ed28--p05`。[探针](replay.py)
