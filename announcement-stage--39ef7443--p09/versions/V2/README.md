# V2 · 回应独立评审

V1 默认读稿在第二轮停演处只给出标记。V2 对成功的知识节点打印观察键、可达世界与其共同满足的被判断公式，对原子失败打印世界及值。验证的帘戏原句 reply 现在直接说明了递信人看见隔帘，在仅余的灯亮世界中亮为真。

V1 的 JSON 没有保留各句的 says。V2 可由 source 和 omitted 完整复演，相同 ID 的不同公式也能辨别。最短计划附 selected、所属轮次、公式、原稿中其余 ID。两项回归测试分别核对默认终端输出和序列化往返。

source.tar.gz 封存实现、测试、三份剧本及实际结果。解压后运行 python3 -m unittest discover -v。结果见 results/validation.txt。
