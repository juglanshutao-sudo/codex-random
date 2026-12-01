# P05 · 发布工作流与实现评审

/root 对 bcc9bc846dfbd8d5676c0ec60518d8e2e01fffc5 的项目快照执行。评审者未参与解析器与命令行实现。CPython 3.12.14，Linux x86-64。

- 运行 python3 -B -m unittest discover -s tests -q，9 个用例通过。用给定修复前/后 TSV 分别实际运行并重新读取 JSON。前一份的退出码为 1，可追到同一丢失符号的两个消费位置；后一份为 0，已改用 harbor.read，导航目标迁移仍保留。
- 重新运行 CPython 官方两批二进制库存的全集差异。SHA-256 分别以 8745104c 和 2e3c489c 开头。共报告 586 个移除、476 个相同符号的 URI 变更、2536 个新增、15671 个未变。该比较覆盖库存里的角色与目标，并未尝试构建所有下游文档。
- 发现格式解析问题。下列内容是一个合法的带空格标签名、角色及优先级。将它作为 v2 头后的 zlib 压缩正文，对该文件做自比，工具报 malformed row，退出码 2。预期是一个未变目标，退出码 0。

```text
calibration phase 2 notes std:label -1 calibration.html#phase-2 Calibration notes
```

解析器先把 phase 和 2 匹配成类型与优先级，然后在正则之外检查冒号，无法继续扫描真正的 std:label。维护手册中含数字的标签可因此使 CI 直接失败。已把自比重现交给 /root/p05，修正确认将另行绑定。全部检查由真实二进制输入运行。
