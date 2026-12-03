"""Find the boundary between winning and losing continuations of one actual supper."""
from dataclasses import dataclass
from .supper import SearchLimit, replay, solve, won


@dataclass(frozen=True)
class Review:
    outcome: str
    keep: int | None
    witness: tuple | None
    # One entry per completed search: prefix length, nodes, existence of a full win.
    checks: tuple
    nodes: int


def review(recipe, moves, max_nodes=120000):
    if type(max_nodes) is not int or max_nodes < 1:
        raise ValueError('复盘的总节点预算须为正整数')
    final,_ = replay(recipe,moves)
    history = tuple(tuple(move) for move in moves)
    if won(final):
        return Review('won',len(history),history,(),0)

    checks=[]
    spent=0
    for keep in range(len(history),-1,-1):
        state,_ = replay(recipe,history[:keep])
        if state.turn == 9:
            checks.append((keep,0,False))
            continue
        remaining = max_nodes-spent
        if remaining == 0:
            return Review('unknown',None,None,tuple(checks),spent)
        try:
            suffix,stats = solve(recipe,state,remaining)
        except SearchLimit:
            return Review('unknown',None,None,tuple(checks),max_nodes)
        nodes=stats['visited']
        spent+=nodes
        checks.append((keep,nodes,suffix is not None))
        if suffix is not None:
            witness=history[:keep]+tuple(suffix)
            # Check the entire proposed line again using the public replay rules.
            if not won(replay(recipe,witness)[0]):
                raise RuntimeError('替代局谱未通过九回合分餐核对')
            outcome='open' if keep==len(history) else 'fork'
            return Review(outcome,keep,witness,tuple(checks),spent)
    return Review('initial_dead',None,None,tuple(checks),spent)
