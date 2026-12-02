# 复现原始报告

accession 目录是为演示创建的虚构馆藏索引。register.txt 为 ASCII，另两份为 Latin-1，均由项目作者编写。这些演示文件经过真实 JHOVE 检测，accession.xml 为该次输出的原文件。文件内容未从任何馆藏、客户或公开测试仓库复制。

在项目根目录使用装有对应版本 ASCII 模块的 JHOVE 运行：

```sh
jhove -m ASCII-hul -h XML -o my-run.xml examples/accession/register.txt examples/accession/index-1.txt examples/accession/index-2.txt
python3 triage.py -o my-result my-run.xml
```

如使用 Maven 构件，取 [jhove-apps-1.34.0.jar](https://repo.maven.apache.org/maven2/org/openpreservation/jhove/jhove-apps/1.34.0/jhove-apps-1.34.0.jar) 和 [ascii-hul-1.4.2.jar](https://repo.maven.apache.org/maven2/org/openpreservation/jhove/modules/ascii-hul/1.4.2/ascii-hul-1.4.2.jar)，将二者置于临时目录。以下是 Linux 上的独立调用方式，JHOVE 依赖仅在重新生成 XML 时使用。

```sh
JARS=/path/to/jar-directory
cp examples/jhove.conf "$JARS/jhove.conf"
unzip -p "$JARS/jhove-apps-1.34.0.jar" edu/harvard/hul/ois/jhove/jhoveConfig.xsd > "$JARS/jhoveConfig.xsd"
java -cp "$JARS/jhove-apps-1.34.0.jar:$JARS/ascii-hul-1.4.2.jar" edu.harvard.hul.ois.jhove.Jhove -c "$JARS/jhove.conf" -m ASCII-hul -h XML -o my-run.xml examples/accession/register.txt examples/accession/index-1.txt examples/accession/index-2.txt
```

两项构件的 SHA-256 依次为 `35dd738db51befe430ce48e3567f7f70a99ed1f14834fa23962b8e790cc9881b` 和 `628049ee2d1b23fb6526d5b72456c6a7801c2d850da2a7dfc790261f28a775a6`。重测时报告的时间戳可能不同，文件 URI、诊断编号和原始输入偏移可逐项核对。
