from pathlib import Path
import os,sys,tempfile,subprocess,time,signal
p=Path(sys.argv[1]).resolve(); binary=p/'.build/bucketjoin'
with tempfile.TemporaryDirectory(dir='/tmp/6e-review-systems') as d:
    t=Path(d);fifo=t/'incoming';os.mkfifo(fifo);right=t/'right';right.write_bytes(b'');tmp=t/'work';tmp.mkdir();out=t/'out';out.write_bytes(b'prior')
    proc=subprocess.Popen([str(binary),str(fifo),str(right),'--output',str(out),'--tmp',str(tmp)],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    writer=os.open(fifo,os.O_WRONLY)
    try:
        os.write(writer,b'\x00\x00')
        time.sleep(.2);proc.send_signal(signal.SIGTERM)
        try:
            proc.wait(timeout=.7);hung=False
        except subprocess.TimeoutExpired:
            hung=True
        print('SIGTERM, reader blocked in mid-header:', 'still waiting on writer' if hung else f'exit {proc.returncode}', 'staging files',len(list(tmp.iterdir())))
    finally:
        os.close(writer)
        stdout,stderr=proc.communicate(timeout=3)
        print('writer closed: exit',proc.returncode,stderr.decode().strip(), 'temp leftovers',len(list(tmp.iterdir())), 'previous output',out.read_bytes().decode())
