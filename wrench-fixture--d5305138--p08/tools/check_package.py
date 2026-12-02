"""Build/install a local package and verify the installed copy, not the source tree."""
from datetime import datetime, timezone
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
target = ROOT/"out/package-check"
target.parent.mkdir(exist_ok=True)
command = [sys.executable,"-m","pip","install","--no-deps","--no-build-isolation","--no-cache-dir","--upgrade","--target",str(target),"."]
result = subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=60)
record = {"executed_utc":datetime.now(timezone.utc).isoformat(),"phase":"post-replacement package verification",
          "build":{"command":command,"exit_code":result.returncode,"stdout":result.stdout,"stderr":result.stderr}}
if result.returncode == 0:
    script = "import sys;from pathlib import Path;sys.path.insert(0,'package-check');import wrench_fixture;from wrench_fixture.cli import main;assert Path(wrench_fixture.__file__).resolve().is_relative_to(Path('package-check').resolve());print('installed_module='+wrench_fixture.__file__);raise SystemExit(main(['validate','../examples/bench_fixture.json']))"
    smoke = subprocess.run([sys.executable,"-c",script],cwd=target.parent,capture_output=True,text=True,timeout=30)
    record["installed_smoke"] = {"code":script,"cwd":"out","exit_code":smoke.returncode,"stdout":smoke.stdout,"stderr":smoke.stderr}
    code = smoke.returncode
else:
    code = result.returncode
(ROOT/"evidence/package-check.json").write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
print(json.dumps(record,indent=2))
raise SystemExit(code)
