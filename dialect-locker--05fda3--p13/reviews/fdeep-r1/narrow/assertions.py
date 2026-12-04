"""Check visible results recorded on each route. No access to application state."""
import argparse
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('directory',type=Path)
parser.add_argument('version',choices=['baseline','revision','final'])
args=parser.parse_args()

def read(name):
    lines=(args.directory/name/'raw.log').read_text().splitlines()
    assert lines[-1]=='> done', (name,lines[-1])
    assert not any(line.startswith('ERROR') for line in lines),name
    records=[]
    for line in lines:
        if line.startswith('> '):records.append((line[2:],[]))
        elif records:records[-1][1].append(line)
    return records

def has(records, action, *terms):
    blocks=['\n'.join(values) for cmd,values in records if cmd==action]
    assert any(all(term in value for term in terms) for value in blocks),(action,terms)

north=read('north')
full=read('full')
has(north,'shot a-wrong','反例 · 系船钉（*pan）：按假设应为 tan，芦汊实录 pan。','盐湾词牌 | 待开封')
has(north,'shot a-return','系船钉 | *pan | tan | pan | pan')
has(north,'shot b-before','祖声母 +','北埠梭芯单 | 拆阅','芦汊梭芯单 | 拆阅')
has(north,'shot b-north','北埠梭芯单 | kan','*kim → kan　/　*gim → kan')
has(full,'shot b-direct','据补证重选祖形','芦汊梭芯单 | gan','两种预测的声母在此分开')
has(full,'shot c-single','所选的祖形成立，还有一种也能解释全部已见记录。')
has(full,'t 开封验词 →','C–041','盐湾词牌 | sun','装订最小证据页')
has(full,'reload','已选 1 张','✓ | 秤盘耳')
has(full,'t 复核并装订 →','证据不足。另有 4 个解释')
receipt=['失物归还凭据','*sun | sun | sun | sun | *zun | sun | sun | sun','最小充分证据 · 2 张','提秤钩 | *zil → zil | ／ 秤盘耳 | *zum → sum','已归档 1 / 3']
has(full,'shot c-archived',*receipt)
has(full,'reload',*receipt)
for action in ['shot c-after-browse','shot c-after-old']:
    if args.version!='baseline':has(full,action,*receipt)
    else:has(full,action,'C–041','盐湾词牌 | 待开封','芦汊何时变读？','已归档 0 / 3')
old_b = next('\n'.join(values) for cmd,values in full if cmd=='tab 0')
assert 'B–026' in old_b and ('已归档 1 / 3' if args.version=='final' else '已归档 0 / 3') in old_b
has(full,'field','VISIBLE INPUT gim')
has(full,'s 380','芦汊梭芯单 | gan','芦汊仅在 i 前变读；*gim')
has(full,'reload','A–017','✓ | 仅在 a 前')
print(args.version,'passed all visible-result checks')
