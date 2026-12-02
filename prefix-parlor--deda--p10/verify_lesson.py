"""Check every reachable move against bottom-up word-list dynamic programming."""
from collections import defaultdict
from engine import HOUSE, Guest
from lesson import outlook, example_line

def check(book):
    children = defaultdict(set)
    for word in book.words:
        for i in range(len(word)):
            if word[:i] in book.words:
                break
            children[word[:i]].add(word[:i+1])
    win = {}
    edges = 0
    for p in sorted(children,key=len,reverse=True):
        results=[]
        for q in sorted(children[p]):
            expected = 'closes' if q in book.words else 'forced loss' if win[q] else 'forced win'
            assert outlook(book,p,q[-1])==expected,(p,q,expected)
            line=example_line(book,p,q[-1])
            terminal=line.split(' -> ')[-1].lower()
            assert terminal in book.words and terminal.startswith(q)
            assert not any(terminal[:j] in book.words for j in range(len(q),len(terminal)))
            if expected != 'closes':
                assert ((len(terminal)-len(q))%2==1)==(expected=='forced win')
            results.append(expected)
            edges+=1
        win[p]='forced win' in results
    return len(children),edges

if __name__=='__main__':
    for name,book in [('house',HOUSE),('Ada seed 426',Guest(426).memory)]:
        nodes,edges=check(book)
        print(f'{name}: {nodes} reachable nonterminals, {edges} letter choices; all outcomes and sample-line parity agree.')
