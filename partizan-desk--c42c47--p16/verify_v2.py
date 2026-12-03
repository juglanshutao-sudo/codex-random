"""Exercise the public CLI in fresh processes against long shared DAGs."""
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from verify import cli


def main():
    rows = []
    with TemporaryDirectory() as work:
        directory = Path(work)
        for n in (5, 9):
            path = directory/f'n{n}.pzn'
            source = cli('--book','examples/nim.pzn','--export-book',path,'inspect',f'h{n}')
            alias = source['games']['G']['canonical']
            assert re.fullmatch(r'pd_[a-f0-9]{64}',alias)
            assert re.fullmatch(r'\w+',alias)
            check = cli('--book',path,'compare',alias,'result_G')
            assert check['relation']=='=' and all(check['leq'].values())
            check_orig = cli('--book',path,'compare','original_G','result_G')
            assert all(check_orig['leq'].values())
            closure=set()
            pending=[alias]
            while pending:
                ref=pending.pop()
                if ref not in closure:
                    closure.add(ref)
                    pending.extend(re.findall(r'pd_[a-f0-9]{64}',source['dag'][ref]))
            assert closure==set(source['dag'])
            assert len(closure)==n-4
            assert source['usage']['nodes']==n+1
            combined=directory/f'combined{n}.pzn'
            combined.write_text(Path('examples/nim.pzn').read_text()+path.read_text())
            third=cli('--book',combined,'compare',f'h{n}','result_G')
            assert all(third['leq'].values())
            before=path.read_bytes()
            assert cli('--export-book',path,'inspect','0',code=2)['status']=='input_error'
            assert path.read_bytes()==before
            rows.append({'source':f'h{n}','canonical':alias,'reopened':check['leq'],
                         'independent_original':third['leq'],'closure':len(closure),
                         'nodes':source['usage']['nodes'],'states':source['usage']['states']})
        # Valid but unrelated arithmetic must never consume a query's game budget.
        extra=directory/'unused.pzn'
        extra.write_text('unused = 128 + (-128)\n')
        assert cli('--book',extra,'--budget','6','inspect','0')['usage']['nodes']==1
        extra.write_text('n0 = *\n'+''.join(f'n{i} = n{i-1}\n' for i in range(1,3000)))
        assert cli('--book',extra,'--budget','25','inspect','n2999')['games']['G']['canonical']=='*'
        assert cli('--book','examples/cycle.pzn','inspect','0',code=2)['status']=='input_error'
        assert cli('--budget','2','inspect','*',code=3)['status']=='resource_limit'
        assert cli('inspect','@abc',code=2)['status']=='input_error'
    return {'roundtrips':rows,'unrelated_states':'excluded','alias_chain':3000,
            'collision':'original bytes preserved','input_exit':2,'limit_exit':3}


if __name__=='__main__':
    print(json.dumps(main(),indent=2,ensure_ascii=False))
