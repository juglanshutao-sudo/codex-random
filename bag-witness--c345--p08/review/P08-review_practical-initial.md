# P08 馆藏包实操初审

独立评审员 /root/review_practical，未参与实现。项目 /workspace/lab-b91e/bag-witness--c345--p08。只读冻结提交 faa4f1cf3a67bd33edd263aad91860c47375780c，运行目录 /tmp/p08-review-zsvmjjz6/bag-witness--c345--p08。Linux x86_64，CPython 3.12.14。

运行 python3 -B witness.py fixtures/folio，退出 0，2 件共 129 字节、9 个摘要匹配。我用独立 hashlib 按清单路径还原百分号后，对两份原始内容分别得到 42 和 87 字节，SHA-256 均与清单相同。运行 python3 -B witness.py fixtures/incoming，退出 1，定位目录表的两个摘要错误、漏列图版以及说明和清单的两个标签摘要错误。python3 -B verify.py 通过，核读了 witness.py 的 inventory、bag_info、manifest 和摘要读取循环。固定样例是原创教学目录，本次没有处理真实馆藏材料。

## 同一 Payload-Oxum 重复声明被正式验收

建空的 data/、空 manifest-sha256.txt，复制已有 bagit.txt，在 bag-info.txt 写入下列两行，不需要可选的标签清单。

```text
Payload-Oxum: 0.0
pAYLOAD-oXUM: 0.0
```

运行 python3 -B witness.py --json ../tmpzoaq4i77。实际返回码 0，accepted=true、finding_count=0。RFC 8493 §2.2.2 明确约定保留项名称不区分大小写，Payload-Oxum 只能出现一次。两项声明虽与事实上空的载荷一致，移交元数据本身不合格。witness.py 第 189–192 行分别比较数值，没有登记已出现的项目。建议给出记录位置和首次声明的行号；同时核对大小写不同、同值及不同值的重复和可合法重复的其他标签。[RFC 8493 §2.2.2](https://www.rfc-editor.org/rfc/rfc8493.html#section-2.2.2)

## 判断

两份教学封包的摘要与人读返回依据正确。档案员会给本地配置覆盖范围内的违规包签出成功回执，阻止验收通过。V3 可再使用公开实现生成或发布的一份真实 BagIt 1.0 样本，固化原字节和对照结果，补足全自制案例在不同封包工具间的互操作证据。
