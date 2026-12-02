from pathlib import Path
import sys, tempfile, os, errno
from unittest.mock import patch
sys.path.insert(0,str(Path.cwd()))
from publishing import publish
with tempfile.TemporaryDirectory() as temp:
    d=Path(temp);report=d/'audit';sig=d/'sig'
    for prior_report in [None,b'previous generation']:
        if prior_report is not None:report.write_bytes(prior_report)
        sig.write_bytes(b'old signature')
        real_replace=os.replace
        def replace(src,dest):
            if Path(dest)==sig and Path(src).name=='new':
                assert report.read_bytes()==b'new report'
                raise OSError(errno.ENOSPC,'simulated second output rename failure')
            real_replace(src,dest)
        try:
            with patch('publishing.os.replace',side_effect=replace):
                publish([(report,b'new report'),(sig,b'new signature')],[])
        except OSError as exc:
            assert exc.errno==errno.ENOSPC
        else:raise AssertionError('failure not reproduced')
        assert sig.read_bytes()==b'old signature'
        assert (report.read_bytes() if report.exists() else None)==prior_report
        assert not list(d.glob('.typecase-*'))
        print('Second rename failed after first install; restored prior report:',repr(prior_report),'signature preserved; staging clean.')
