from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
for path in [ROOT / 'build', ROOT / 'dist', ROOT / 'boundary_vault.egg-info', ROOT / 'boundary_vault/_bin']:
    if path.is_symlink():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)
print('Removed rebuildable local build outputs.')
