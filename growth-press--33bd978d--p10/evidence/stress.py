"""Count proper intersections on three extreme polygonal centerlines."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from test_press import strict_crossings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=Path,default=ROOT/"growth.py")
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location("compared_growth",args.engine)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    rows = []
    for seed, reach, mold in ((731,6,"capsule"),(5,16,"round"),(4294967295,6,"capsule")):
        s = module.Settings(seed,.008,reach,mold)
        xy = module.evolution(s,[600])[600]
        rows.append(dict(seed=seed,reach=reach,mold=mold,step=600,nodes=len(xy),
                         crossings=strict_crossings(xy)))
    print(json.dumps(rows,indent=2))


if __name__=="__main__":
    main()
