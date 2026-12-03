"""Open an actual saved scene collection in a disposable OBS/Xvfb profile on Linux."""
import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import tempfile

from verify_reopen import verify


def main(obs, xvfb, repaired, destination, install_prefix):
    with tempfile.TemporaryDirectory(prefix="rehome-obs-verify-") as tmp:
        work = Path(tmp)
        cfg = work / "config/obs-studio"
        scenes = cfg / "basic/scenes"
        scenes.mkdir(parents=True)
        collection = json.loads(repaired.read_text())["name"]
        shutil.copyfile(repaired, scenes / "migrated.json")
        (cfg / "global.ini").write_text("[General]\nFirstRun=true\nLicenseAccepted=true\nEnableAutoUpdates=false\n"
                                         "[BasicWindow]\nRunWizard=false\n[Basic]\nProfile=Untitled\n"
                                         "ProfileDir=Untitled\nSceneCollectionFile=migrated\n"
                                         f"SceneCollection={collection}\n[Video]\nRenderer=OpenGL\n")
        run = work / "run"
        run.mkdir(mode=0o700)
        plugin = cfg / "plugin_config/obs-websocket"
        plugin.mkdir(parents=True)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        password = secrets.token_urlsafe(24)
        (plugin / "config.json").write_text(json.dumps({"server_enabled": True, "server_port": port,
                                                        "auth_required": True, "server_password": password,
                                                        "alerts_enabled": False, "first_load": False}))
        env = {**os.environ, "XDG_CONFIG_HOME": str(work / "config"), "XDG_RUNTIME_DIR": str(run),
               "XDG_CACHE_HOME": str(work / "cache"), "LIBGL_ALWAYS_SOFTWARE": "1", "QT_QPA_PLATFORM": "xcb",
               "QT_ACCESSIBILITY": "0", "QT_LINUX_ACCESSIBILITY_ALWAYS_ON": "0"}
        if install_prefix:
            lib = install_prefix / "lib/x86_64-linux-gnu"
            env["LD_LIBRARY_PATH"] = str(lib)
        screen = subprocess.Popen([str(xvfb), "-displayfd", "1", "-ac", "-nolisten", "tcp", "-screen",
                                   "0", "1280x720x24"], env=env, stdout=subprocess.PIPE, text=True)
        try:
            display = screen.stdout.readline().strip()
            if not display.isdigit():
                raise RuntimeError("Xvfb did not start")
            env["DISPLAY"] = ":" + display
            with (work / "obs.log").open("w+") as log:
                process = subprocess.Popen([str(obs), "--multi", "--disable-shutdown-check",
                                            "--disable-missing-files-check", "--collection", collection],
                                           env=env, stdout=log, stderr=log)
                try:
                    verify(port, password, collection, repaired, destination)
                except Exception:
                    log.flush()
                    log.seek(0)
                    for line in log.readlines()[-100:]:
                        print(line.rstrip())
                    raise
                finally:
                    process.terminate()
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
        finally:
            screen.terminate()
            screen.wait(timeout=10)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repaired", type=Path)
    p.add_argument("destination", type=Path)
    p.add_argument("--obs", default="obs")
    p.add_argument("--xvfb", default="Xvfb")
    p.add_argument("--install-prefix", type=Path, help="可选 Linux Debian 解包安装前缀")
    args = p.parse_args()
    main(args.obs, args.xvfb, args.repaired.resolve(), args.destination, args.install_prefix)
