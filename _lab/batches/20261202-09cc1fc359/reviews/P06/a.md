# P06 · 独立操作与重开评审

独立评审甲 /root/review_a，未参与项目实现。评审对象为 create_batch 20261202-09cc1fc359 的 V1 提交 `f491df993a66eefaccb07e18b9bcd5dd1abbe24e`。从该提交逐个导出 Git 对象，在 Linux x86_64、Python 3.12.14 下运行。

在新目录用两个原创分卷生成 clockj.zip，再以独立的 unzip 完整性测试和 Python 的清单大小/CRC32/SHA-1 三项逐字节重算进行检查。三枚输出分别通过 name、merge、content_alias 决议；pattern.u8 同名错片留痕，父卷专属芯片未进入新 ZIP。17 项公开测试全部通过。MAME 的按名称和摘要查找规则支持这种用法；同一套 ROM 的内容识别与整台机器的外部依赖是两个检查项。[MAME 资源查找](https://docs.mamedev.org/usingmame/assetsearch.html) · [MAME ROM sets](https://docs.mamedev.org/usingmame/aboutromsets.html)

**A06，多种缺件并存时逐片诊断消失。** 在两卷样本 clockj 的机种定义追加一个 CHD，并且只提供子卷。CLI 正确退出 1，输出目录仅包含 audit.json，但 members 为 []，blockers 只报告 CHD；实际上本地子卷能证明 boot.u2 正确，另两片缺失，pattern.u8 的本地同名文件也存在错版。收藏者看不到还需找回哪一卷，往往需反复处理。移除 CHD 标签、仍只给相同子卷，即可看到每片状态。建议把结构错误与资产不齐分别处理，在可信、可解析的目标定义上即使已知无法发布完整 ZIP，也保留可核对的逐片证据。复核时要求 CHD 仍阻断发布，并对孤立子卷输出一片命中、两片缺失。见 a-evidence.txt 和 a-chd.xml。

V1 的 Super Tank 记录给出 MAME 0.276 对原包、拆包、重建的退出码 0/2/0，源文件未随项目分发。评审实际独立运行原创父子分卷及重开；没有将作者的原生 ROM 放行记录计为本次重跑。实用差距需由后续版本处理。
