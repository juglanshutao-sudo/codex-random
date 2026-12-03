"""Confirm each disconnected shortage has its own reproducible witness."""
import io
from contextlib import redirect_stdout
from blocks import analyze
from run import summary

def check():
    model = dict(equations=['cold1','cold2','hot1','hot2','∅'],
                 unknowns=['cold','hot','left, right'],
                 incidence=[['cold1','cold'],['cold2','cold'],['hot1','hot'],['hot2','hot']])
    result = analyze(model)
    witnesses = result['singular_components']
    over = [(w['equations'],w['unknowns'],w['deficiency']) for w in witnesses['over']]
    assert sorted(over) == sorted([(['cold1','cold2'],['cold'],1),
                                   (['hot1','hot2'],['hot'],1), (['∅'],[],1)])
    assert [(w['unknowns'],w['equations'],w['deficiency']) for w in witnesses['under']] == [(['left, right'],[],1)]
    reverse = {k:list(reversed(v)) for k,v in model.items()}
    assert analyze(reverse)['singular_components'] == witnesses
    output = io.StringIO()
    with redirect_stdout(output):
        summary(model,result)
    assert '["∅"]' in output.getvalue() and '["left, right"]' in output.getvalue()
    assert '[]' in output.getvalue()
    print('Three distinct equation deficiencies and one unknown deficiency, reorder invariance, and unambiguous names passed.')

if __name__ == '__main__':
    check()
