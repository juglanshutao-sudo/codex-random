"""Compile and verify a mirror manuscript; standard library, Python 3.9+."""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUNCTUATION = set("，。、；：？！—…「」『』“”‘’")

class ManuscriptError(ValueError):
    pass

def require(condition, message):
    if not condition:
        raise ManuscriptError(message)

def positive_text(value):
    return isinstance(value, str) and bool(value.strip())

def compile_book(manuscript):
    require(isinstance(manuscript, list) and manuscript, "稿件应为非空篇目列表")
    ids = set()
    book = []
    for number, poem in enumerate(manuscript, 1):
        prefix = f"第 {number} 篇"
        require(isinstance(poem, dict), f"{prefix}应为对象")
        for field in ("id", "title", "form", "art", "margin"):
            require(positive_text(poem.get(field)), f"{prefix}缺少 {field}")
        key = poem["id"]
        require(re.fullmatch(r"[a-z][a-z0-9-]*", key) and key not in ids, f"{prefix} id 重复或格式错误")
        ids.add(key)
        require(poem["form"] in ("行镜","词镜"), f"{key} 未知镜式")
        require(poem["art"] in ("letter","needle"), f"{key} 未知版画")
        for field in ("voices","notes"):
            value = poem.get(field)
            require(isinstance(value,list) and len(value)==2 and all(map(positive_text,value)),f"{key}.{field} 需要正反两段文字")
        rows=poem.get("rows")
        require(isinstance(rows,list) and len(rows)>=3 and len(rows)%2==1, f"{key} 应有奇数行，至少三行")
        width = 1 if poem["form"]=="行镜" else 3
        bank=[]
        for i, row in enumerate(rows):
            require(isinstance(row,list) and len(row)==width and all(map(positive_text,row)), f"{key} 第 {i+1} 行应有 {width} 个非空词块")
            for j,word in enumerate(row):
                require(word==word.strip() and not any(unicodedata.category(ch).startswith("P") or ch in '\r\n' for ch in word), f"{key} 第 {i+1} 行词块含标点、换行或边缘空白")
                bank.append({"id": f"{i+1}.{j+1}", "text": word})
        if width==3:
            center=rows[len(rows)//2]
            require(center[0]==center[-1], f"{key} 词镜中央行应当词序对称")
        hinge=poem.get("hinge")
        require(type(hinge) is int and 0<=hinge<len(rows), f"{key} 批注行越界")
        ends=poem.get("ends")
        require(isinstance(ends,list) and len(ends)==2, f"{key} 缺少正反标点")
        readings=[]
        for side, seq in enumerate((bank, list(reversed(bank)))):
            punctuation = ends[side]
            require(isinstance(punctuation,list) and len(punctuation)==len(rows), f"{key} 第 {side+1} 套标点行数不符")
            reading=[]
            for i,mark in enumerate(punctuation):
                require(isinstance(mark,str) and all(ch in PUNCTUATION for ch in mark), f"{key} 第 {side+1} 套第 {i+1} 行句读含非标点")
                units=seq[width*i:width*(i+1)]
                reading.append({"row":int(units[0]["id"].split(".")[0]),"tokens":units,"end":mark})
            readings.append(reading)
        book.append({**{k:v for k,v in poem.items() if k not in ("rows","ends")}, "readings":readings})
    return book

def render_text(book):
    out=[]
    for poem in book:
        for side,reading in enumerate(poem['readings']):
            out.append(f"《{poem['title']}》 · {poem['voices'][side]}")
            out.extend(''.join(t['text'] for t in line['tokens'])+line['end'] for line in reading)
            out.append('')
    return '\n'.join(out)

def main():
    parser=argparse.ArgumentParser(description="校验镜句稿件，编译两个读本")
    parser.add_argument("source",type=Path,nargs="?",default=ROOT/"data/book.json")
    parser.add_argument("--format",choices=("check","text","js"),default="check")
    parser.add_argument("-o","--output",type=Path)
    args=parser.parse_args()
    try:
        book=compile_book(json.loads(args.source.read_text(encoding="utf-8")))
        if args.format=="js":
            output="window.MIRROR_BOOK = "+json.dumps(book,ensure_ascii=False,separators=(",",":"))+";\n"
        elif args.format=="text":
            output=render_text(book)
        else:
            output=f"通过：{len(book)} 篇，{2*len(book)} 个读本。\n"
        if args.output:
            args.output.write_text(output,encoding="utf-8")
        else:
            sys.stdout.write(output)
    except (OSError,ValueError) as err:
        parser.exit(2, f"稿件错误：{err}\n")

if __name__=="__main__":
    main()
