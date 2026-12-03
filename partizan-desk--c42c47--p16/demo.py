"""Print the representative example. Export test files live in a temporary directory."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def run(*args):
    return subprocess.check_output([sys.executable,'-B',str(ROOT/'desk.py'),*map(str,args)],
                                   cwd=ROOT,text=True)


def main():
    print('左右棋值册  /  规则改写裁定\n')
    print('一根蓝杆能替代两根相连的蓝杆吗？\n两盘单独玩都是左恒胜，比较器要找出能改变结局的独立子局。')
    print('$ python3 -B desk.py --book examples/workbook.pzn compare 蓝一 蓝二')
    print(run('--book','examples/workbook.pzn','compare','蓝一','蓝二'))
    print('怎样读一条旁路？\n“令牌”包含一个可回退到 Nim 堆二的选项。看第一步引入的两个后继。')
    print('$ python3 -B desk.py --book examples/workbook.pzn inspect 令牌')
    print(run('--book','examples/workbook.pzn','inspect','令牌'))
    print('怎样把长结果带入下一册？\n九子 Nim 堆的规范式折叠为合法名称，导出的子局册包含其全部依赖。')
    with TemporaryDirectory() as folder:
        path=Path(folder)/'nine.pzn'
        source=json.loads(run('--book','examples/nim.pzn','--export-book',path,'--json','inspect','h9'))
        print('$ python3 -B desk.py --book examples/nim.pzn --export-book "$report_dir/nine.pzn" inspect h9')
        print('规范形', source['games']['G']['canonical'])
        print('可复用定义数', len(source['dag']))
        checked=json.loads(run('--book',path,'--json','compare','original_G','result_G'))
        print('$ python3 -B desk.py --book "$report_dir/nine.pzn" compare original_G result_G')
        print('独立进程重读', checked['relation'], '   双向偏序', json.dumps(checked['leq'],ensure_ascii=False))
    print('\n复现实录   python3 -B demo.py')


if __name__=='__main__':
    main()
