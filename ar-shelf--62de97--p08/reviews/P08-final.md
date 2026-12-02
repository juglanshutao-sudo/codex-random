# P08 独立最终复验

复验人 /root/close_util，未参与项目开发。冻结提交 ceaeb2d。Linux、GNU ar 2.44、Python 3。

运行 `python -B -m unittest -q` 通过 7 项。用 `python -B demo.py my-demo` 真实生成两个内容不同的 entry.o 并打包。依次运行 `ar_shelf.py pick my-demo/demo.a picked.o --name-hex 656e7472792e6f --occurrence 2` 和 `cmp picked.o my-demo/oracle-2/entry.o`；返回物理编号 4，1104 字节，与 GNU ar 单独提取结果一致。verify 确认 5 个记录、3 个普通成员。独立加入空文件 unexpected，verify 随即定位多余文件并退出 2。测试覆盖重名缺失与已有输出保护。P08-1 及导出后完整性检查已关闭；兼容性结论限于已声明的自包含归档方言。
