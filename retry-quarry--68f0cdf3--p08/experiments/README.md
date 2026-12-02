# 报告器兼容性与历史窗口实验

## 两轮 GoogleTest 运行

2026-12-02 用 GNU C++ 14.2.0 和上游 GoogleTest 1.15.2 源码编译 [四个本地测试](../examples/googletest/batch_test.cc)。原始报告分别来自默认运行与开启 disabled 用例的运行。两次测试进程均按预期退出 1，XML 各有 4 个用例。归档只含本项目编写的测试程序及其输出，GoogleTest 的 BSD-3-Clause 源码由使用者单独获取。[上游源码](https://github.com/google/googletest/tree/v1.15.2) · [版本许可证](https://github.com/google/googletest/blob/v1.15.2/LICENSE)

| 用例与原始证据 | normal | include-disabled | 分类 |
| --- | --- | --- | --- |
| DISABLED_Release | status=notrun，result=suppressed | status=run，result=completed，一个 failure | 跳过、单次失败 |
| Validation | 两条失败断言 | 两条失败断言 | 持续失败，共 2 次失败尝试 |
| Remote | result=skipped，含 skipped 子元素 | 同前 | 跳过 |
| Balance | status=run，result=completed | 同前 | 两次通过 |

从项目根运行以下命令即可使用已附实测 XML 复验，退出 0。完整记录包含每条断言的来源与消息。[运行结果](../evidence/googletest-v3.txt) · [机器报告](../evidence/googletest-v3.json)

```sh
python3 -B quarry.py examples/googletest/history.json --limit flaky=0 --json /tmp/gtest-quarry.json
```

重新获取同版源码并采集可用下列命令。压缩包 SHA256 实测为 `7b42b4d6ed48810c5362c265a17faebe90dc2373c885e5216439d37927f02926`。第二次采集时重新编译、运行、分析，并用 cmp 确认产生相同机器报告。原始 XML 的运行时间和时间戳可变化。

```sh
curl -fL https://codeload.github.com/google/googletest/tar.gz/refs/tags/v1.15.2 -o /tmp/gtest-1.15.2.tar.gz
tar -xzf /tmp/gtest-1.15.2.tar.gz -C /tmp
python3 examples/googletest/regenerate.py /tmp/googletest-1.15.2/googletest /tmp/quarry-google
python3 -B quarry.py /tmp/quarry-google/history.json --limit flaky=0 --json /tmp/quarry-google.json
cmp /tmp/quarry-google.json evidence/googletest-v3.json
```

## 24 次运行的压力试验

`python3 -B experiments/history_stress.py` 在临时目录生成有确定预期的 XML，单独启动 CLI 写出 JSON，再用独立读取器重开文件。每组 200 个身份，共 1200 个；六组分别为全通过、交替、全失败、在 1/3 运行中缺席、全跳过、同运行重名。每组使用固定规则方便人工计算。测试检查全部 28800 个格子的数量、保留的 32000 条记录及六项分类计数。Linux 上以子进程实际峰值 RSS 测量 CLI，计时包含生成完整终端报告与保存 JSON，生成 XML 和验证导出结果均在计时外。

| 实测版本 | JSON 字节 | 峰值 RSS（KiB） | 运行时间（秒） |
| --- | ---: | ---: | ---: |
| V1，先构建完整 JSON 字符串 | 11877144 | 111744 | 0.961 |
| V3，直接向流序列化 | 11877144 | 44800 | 0.973 |

两次运行均以测试身份数为单位，成败混合、持续失败、缺测、歧义、跳过各 200 项，单次失败为 0。完整矩阵和报告仍占用与运行数量及身份数量有关的内存。上表是同一容器内各版本一次实际运行，不能预测其他机器或数倍历史窗口的延时。[基线](../evidence/stress-v1.json) · [V3](../evidence/stress-v3.json)

## Maven Surefire 显式重试

实际以 Maven 3.9.9、Surefire 3.5.2、JUnit 4.13.2 和 OpenJDK 21.0.13 运行 [三个 Java 测试](../examples/maven/src/test/java/demo/ContractTest.java)。允许两次重试；recovers 在第二次成功，exhausts 三次都失败，stable 首次成功。Maven 的最终摘要给出 3 个测试、1 个失败、1 个 flake，进程退出 1。XML 套件层的汇总是 6 次运行和 4 次失败；本工具从 testcase 的状态序列恢复 3 个独立身份。机器环境的 Java 系统属性与捕获的输出流在归档时删除，保留 testcase、错误和重试节点。该样例覆盖实际报告中的 flakyFailure 和 rerunFailure，flakyError 和 rerunError 的解析遵循同一格式的映射。[XML](../examples/maven/TEST-demo.ContractTest.xml) · [本工具实际输出](../evidence/surefire-v3.txt)

有 JDK 17+、Maven 和首次解析公开依赖所需网络的环境可重跑。以下命令在项目顶层执行。第二行的预期退出码为 1，第三行提取生成的报告，最后一行应显示 1 项成败混合和 1 项持续失败。

```sh
cp -R examples/maven /tmp/quarry-maven-replay
mvn -B -ntp -f /tmp/quarry-maven-replay/pom.xml test
python3 examples/maven/archive_report.py /tmp/quarry-maven-replay/target/surefire-reports/TEST-demo.ContractTest.xml /tmp/quarry-maven-replay/TEST-demo.ContractTest.xml
python3 quarry.py /tmp/quarry-maven-replay/history.json --limit flaky=0
```

Maven 下载与依赖解析使用环境的网络代理。测试源码、POM 和归档脚本均为本项目编写，依赖沿用各上游许可证。
