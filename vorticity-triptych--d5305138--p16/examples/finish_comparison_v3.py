"""Durable native driver for the remaining full-length V3 comparison.

Each CLI process closes a 12-second pair of segments. Re-entry validates cached
segments/states, preserving the frozen source/score and complete 72-second goal.
"""
from pathlib import Path
import argparse,csv,datetime,fcntl,hashlib,json,os,subprocess,sys,time

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/'outputs/v3'
EVIDENCE=ROOT/'evidence/v3'


def atomic_json(path,data):
    tmp=path.with_suffix('.pending.json');tmp.write_text(json.dumps(data,indent=2)+'\n');tmp.replace(path)


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def segments():
    return sorted((OUTPUT/'segments').glob('[0-9][0-9][0-9][0-9]-[0-9][0-9][0-9][0-9].json'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inspect-only',action='store_true',help='Report durable segment count without starting work.')
    args=parser.parse_args()
    if args.inspect_only:
        print(json.dumps({'complete_segments':len(segments()),'completed_frames':288*len(segments()),'target_frames':1728,'report_exists':(OUTPUT/'comparison-report.json').exists()},indent=2));return
    os.chdir(ROOT);EVIDENCE.mkdir(parents=True,exist_ok=True)
    lock=(EVIDENCE/'driver.lock').open('w')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise SystemExit('Another V3 driver owns the run; do not launch a duplicate.')
    run_id=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+f'-{os.getpid()}'
    run=EVIDENCE/'driver-runs'/run_id;run.mkdir(parents=True,exist_ok=False)
    status={'run_id':run_id,'pid':os.getpid(),'status':'running','project_directory':str(ROOT),'target_frames':1728,'completed_frames':288*len(segments()),'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'commands':[],'run_directory':str(run.relative_to(ROOT))}
    state=EVIDENCE/'driver-status.json';atomic_json(state,status)
    command=[sys.executable,'-m','tidal','compare-transport','--study','recipes/transport-study-v3.json','--recipe','recipes/tidal-seam.json','--output','outputs/v3','--segment-budget','1']
    try:
        while len(segments())<6:
            old=len(segments());log=run/f'segment-{old+1:02d}.log'
            status.update(current_segment=old+1,current_log=str(log.relative_to(ROOT)),completed_frames=old*288)
            atomic_json(state,status);print(f'{run_id}: starting segment {old+1}/6; {log.relative_to(ROOT)}',flush=True)
            begin=time.monotonic()
            with log.open('w') as stream:
                process=subprocess.run(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
            record={'argv':command,'exit_code':process.returncode,'log':str(log.relative_to(ROOT)),'seconds':time.monotonic()-begin}
            status['commands'].append(record)
            if process.returncode!=0:raise RuntimeError(f'Segment command exited {process.returncode}; see {log}')
            if len(segments())<=old:raise RuntimeError('No new durable segment was completed.')
            status['completed_frames']=288*len(segments());atomic_json(state,status)
        # If interruption occurred after the sixth record but before concat/verification,
        # re-entry finishes those actions through the same public command.
        final=OUTPUT/'comparison-report.json'
        if not final.exists():
            log=run/'finalize.log'
            with log.open('w') as stream:process=subprocess.run(command,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
            status['commands'].append({'argv':command,'exit_code':process.returncode,'log':str(log.relative_to(ROOT))})
            if process.returncode:raise RuntimeError('Final joining command failed.')
        verification=OUTPUT/'verification.json'
        if not verification.exists():
            verify=[sys.executable,'-m','tidal','verify-comparison','--output','outputs/v3'];log=run/'verify.log'
            with log.open('w') as stream:process=subprocess.run(verify,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
            status['commands'].append({'argv':verify,'exit_code':process.returncode,'log':str(log.relative_to(ROOT))})
            if process.returncode:raise RuntimeError('Final media verification failed.')
        report=json.loads(final.read_text());checked=json.loads(verification.read_text())
        from tidal.comparison_render import source_binding
        assert source_binding()==report['source_binding'],'Frozen implementation changed during the production run.'
        assert set(checked['movies'])=={'transport-comparison.mp4','tidemarks-conservative.mp4'}
        with (OUTPUT/'mass-ledger.csv').open() as f:ledger_rows=list(csv.DictReader(f))
        channel_residuals={}
        for method in ('bounded-maccormack','fct-mc-ssp2'):
            selected=[r for r in ledger_rows if r['method']==method]
            channel_residuals[method]={channel:max(abs(float(r['residual_'+channel]))/max(float(r['deposited_'+channel]),1e-30) for r in selected) for channel in ('blue','ochre')}
        assert max(channel_residuals['fct-mc-ssp2'].values())<1e-9
        status['per_channel_max_relative_residual']=channel_residuals
        assert report['frames']==1728 and checked['rows']==3456 and checked['continuous_pair_state_chain']
        for name,check in checked['movies'].items():
            assert check['full_decode_returncode']==0 and not check['full_decode_stderr']
            assert sha(OUTPUT/name)==check['sha256']==report['movies_sha256'][name]
            stream=check['ffprobe']['streams'][0]
            assert int(stream['nb_read_frames'])==1728 and stream['width']==1920 and stream['height']==1080
        assert len(checked['prints'])==3 and checked['mass_summary']['fct-mc-ssp2']['max_total_relative_mass_residual']<1e-9
        status.update(status='completed_media_verified_owner_inspection_pending',completed_frames=1728,completed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),comparison_report_sha256=sha(final),verification_sha256=sha(verification),movies_sha256=report['movies_sha256'],movie_bytes=report['movie_bytes'],mass_summary=checked['mass_summary'])
        atomic_json(EVIDENCE/'driver-completion.json',status);atomic_json(state,status)
        print(json.dumps(status,indent=2),flush=True)
    except BaseException as exc:
        status.update(status='failed',error=f'{type(exc).__name__}: {exc}',completed_frames=288*len(segments()))
        atomic_json(state,status);atomic_json(run/'failure.json',status)
        raise
    finally:lock.close()

if __name__=='__main__':main()
