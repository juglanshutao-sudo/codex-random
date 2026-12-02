"""Three-stop reading rehearsal. All lines are original trial text."""
from itertools import product
import json

SCENES = {
    -1: '柜台脚下压着一张描过门齿的蓝晒纸。',
    0: '票据第三行：靠河一间，借到天亮。收讫处空着。',
    1: '售票窗留着一截绒绳。海水干了，绳上站着盐。'
}
APPROACH = {1:'我沿街问，有谁拿过我家那把钥匙。', -1:'她把孩子举到窗口。我摸出自己那把钥匙。'}
OBJECT = {-1:'蓝纸', 1:'绒绳'}
MEMORY = {'蓝纸':'蓝纸上缺的那颗齿，倒像是我后来长的。', '绒绳':'绒绳的长度，正好够把钥匙递过窗口。'}

def read(direction, flip):
    start = -direction
    memory = OBJECT[start] if flip else None
    return [APPROACH[direction], SCENES[start], SCENES[0], MEMORY.get(memory, '空处可以容下一个人的名字。'), SCENES[-start]]

if __name__ == '__main__':
    for direction, flip in product([1,-1], [False, True]):
        path = read(direction, flip)
        assert path[2] == SCENES[0]
        assert path == read(direction, flip)
        print(json.dumps(dict(direction=direction, inspected=flip, lines=path), ensure_ascii=False))
    assert read(1,True)[3] != read(-1,True)[3]
    assert read(1,True)[3] != read(1,False)[3]
    print('4 route/object combinations preserve one physical receipt and deterministic distinct recall.')
