# 同一乐器包的三系统交付

Ubuntu 从固定 sfizz 提交收集四个 WAV 和一份映射后打包。macOS 与 Windows 接收同一个 ZIP，在实际临时卷上解包、删除第三个采样、定位到 SFZ 第 18 行、恢复并重新核验全库存。[运行 47115896871](https://github.com/juglanshutao-sudo/codex-random/actions/runs/47115896871)

三端 ZIP 的 SHA-256 相同。macOS 文件系统将规范等价的 Unicode 文件名视为同名，三个需要区分拼写的测试标为跳过。Windows 测得 NFC/NFD 可区分，大小写视为同名，跳过一个需要区分大小写的测试。Linux 能运行这些不同名文件并存的反例。音色试听不在本项搬运验证范围内。

## Ubuntu 24.04 / 发送

```text
Archive SHA-256 9e19a0c5f0a619384a8b0d543ebc83528f069b2a94c1ebb6a58712249f798a7c
```

## macOS 15 / 接收

```text
test_colliding_case_on_case_sensitive_volume (__main__.PortpackTests.test_colliding_case_on_case_sensitive_volume) ... skipped 'requires a case-sensitive volume'
test_equivalent_file_and_directory_names_locate_both_references (__main__.PortpackTests.test_equivalent_file_and_directory_names_locate_both_references) (directory=False) ... skipped 'volume aliases canonically equivalent filenames'
test_equivalent_file_and_directory_names_locate_both_references (__main__.PortpackTests.test_equivalent_file_and_directory_names_locate_both_references) (directory=True) ... skipped 'volume aliases canonically equivalent directory names'
Ran 13 tests in 1.839s
OK (skipped=3)
Platform=Darwin temp-volume NFC/NFD aliases=True case aliases=True
Received archive SHA-256 9e19a0c5f0a619384a8b0d543ebc83528f069b2a94c1ebb6a58712249f798a7c
Located Samples/pizz/a0_vl4_rr3.wav at Programs/pizz.sfz:18
Verified original mapping and all four WAVs from sfizz f5c6e29f23b8057867c08e88f5f6ac6738baa30b
```

## Windows 2025 / 接收

```text
test_colliding_case_on_case_sensitive_volume (__main__.PortpackTests.test_colliding_case_on_case_sensitive_volume) ... skipped 'requires a case-sensitive volume'
Ran 13 tests in 3.252s
OK (skipped=1)
Platform=Windows temp-volume NFC/NFD aliases=False case aliases=True
Received archive SHA-256 9e19a0c5f0a619384a8b0d543ebc83528f069b2a94c1ebb6a58712249f798a7c
Located Samples/pizz/a0_vl4_rr3.wav at Programs/pizz.sfz:18
Verified original mapping and all four WAVs from sfizz f5c6e29f23b8057867c08e88f5f6ac6738baa30b
```

