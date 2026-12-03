# V2 外部输入绑定回归

独审发现显式文件含 JSON null 时，verify 与 explain 共用了省略参数的语义。修复前执行 `python3 -B -m unittest discover -s tests -p 'test_binding.py' -v` 得到 11 个预期落空，其中包括 CLI 两条命令与直接 API 接受 null，以及失败提示未指出绑定原因。修复用专用内部标记表示省略参数；传入的每个 JSON 值均独立校验。显式 null、数组、空对象、缺少内容和另一合法输入都失败；省略绑定和合法原输入均成功。

修复后同一套标准库测试连同原 8 项全部通过。before.txt 与 after.txt 是当时的实跑输出；source.tar.gz 是开始 V3 前的完整四个模块及两份测试，SHA256SUMS 记录当时的逐文件和归档哈希。解包至空目录即可取出源文件；重跑测试时另复制本项目的 examples 和 V1 的证书文件到相同相对位置。
