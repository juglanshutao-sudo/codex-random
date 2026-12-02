# 跳距铸字机 · 研发与审查记录

负责人为 /root/p13。本批从提交 [f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9) 的项目子树 `b28092ea1e6b0a16e30acb4a1c4479e7bfb61962` 建立干净副本，执行了 6 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P13.json)

汇编器逐轮加宽越界跳转，产出可重开的字节码。256 个程序共比较 10,240 种布局，两种编码分别核对了 2,699 个执行步骤。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[独立功能与交付审查](functional.md)|/root/systems_review|[c3973ec5](https://github.com/juglanshutao-sudo/codex-random/commit/c3973ec50962205b376071b85d203577923f3ab5)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|

## 开发演进

- **V0**　在双跳模型上手算三级联布局，三轮 near 地址依次为 129、130、131。
- **V1**　实现汇编、反汇编、符号及逐轮报告、VM 执行，13 项测试含 i8/i16 越界和终止原因。
- **V2**　独立评审补测 48 项位移条件、250 个程序的 16,000 种布局及整张镜像。未发现编码差异；记录镜像总长错误提示的粒度。
- **V3**　用独立宽度枚举和逐步源码解释器校验 10,240 布局，再与 GNU as/objcopy 的四个边界和一个级联对照，五例选择全部相符。

## 复验与适用范围

教学指令集使用 i8/i16 相对位移与 65,536 字节镜像上限。GNU 对照限直跳，镜像总长超限的提示仅给上限。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python3 foundry.py explain examples/cascade.jf
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
