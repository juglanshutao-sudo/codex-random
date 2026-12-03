"""One-stanza feasibility trial, independent of the final rendering engine."""
banks = [['灯影','铆钉','栏杆','水纹','窗框','桥墩','门缝','路牌'],
         ['指节','手背','掌纹','衣袖','眼睑','呼吸','肩窝'],
         ['旧址','乳名','门牌','笔迹','邮戳','回音','折痕','旧历','口信']]
for bank, step in zip(banks, (0, 2, -2)):
    w = [bank[(i+step)%len(bank)] for i in (0, 3, 0)]
    print('车门一合，雨就有了方向。')
    print('我在起雾的玻璃上描出'+w[0]+'，')
    print('又用袖口擦去'+w[1]+'。')
    print('只留下灯影，等后面的人看。')
    assert bank[((0+step)%len(bank)-step)%len(bank)] == bank[0]
    print('末行独立锁定，首行同字位移动。\n')
