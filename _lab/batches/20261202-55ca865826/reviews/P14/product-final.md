# P14 · 产品岗位独立终验

评审人为 /root/systems_review，与初验同岗，未参与实现。核对提交 14d1e2ad5123fe151d4db7d1f216871795b4cc99 中项目树 38adc2d57b00970c13b4da9525e2780a4b18542e，只解包该树，在独立临时目录用 Linux、CPython 3.12.14 与标准库复验。

**终验结论：支持教学 UL1 字节码的声明范围验收。** 故障注入点未命中而无提示的问题已闭合。

## 独立操作与观测

- 对同一 track.asm 分别运行 read#2、read#3、二者同时及 --steps 2。read#2 在 pc 6、源行 9 命中 IO；第三次返回 not-reached 并显示实际仅尝试两次。混合操作分别列出 hit/not-reached。仅走两步时，本次尚未遇到的第一读报告 budget-unobserved，进程退出 3。正常完成后三个读选择案例均释放编号 1 一次。
- 另写一个使用 borrow Retry 的程序。第一次 prep ch 失败由处理器接管；第二次失败将留存 ch。用 assemble 写入 .ulb，再从另一进程调用 witness。将它生成的参数原样传给 run，pc 2 与 pc 6 均实际命中 Retry；最终报告 exception-leak、live={"ch":1}、releases={"1":0}。单个请求或仅看静态错误无法给出这两处联合证据。
- 对 join.asm 实测两个前驱帧，均能重放，栈都为空但分别占有 bus 和 track。conservative.asm 的第二条路径在 pc 4、源行 6 需要假值，实际为真，报告 infeasible-path。retry-leak.asm 只给一步时明确报告 budget-unobserved。

重跑 python -m unittest discover -s tests -v，共 22 项通过；python tests/experiment.py 得到 72 个程序、432 次运行、unsafe_accepted=0。python tests/loop_experiment.py 得到 62 条调度、42 条含多次失败、258 次 read 尝试，全部平衡。V3 指纹复算通过。JVM 异常前帧和 Move 风格资源转移有可操作的教学对照；反例生成只匹配选定前驱链，没有覆盖所有可能路线，也不证明循环终止。未发现需阻止当前范围验收的问题。

在该版本的项目根目录运行 python /绝对路径/product-final/recheck.py 即可重做本岗位自编案例。[独立复验脚本](product-final/recheck.py) · [本次实测的原始输出](product-final/observed.json)
