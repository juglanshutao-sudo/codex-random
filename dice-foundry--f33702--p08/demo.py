from pathlib import Path
import tempfile
from press import main

if __name__=="__main__":
    destination = Path(tempfile.mkdtemp(prefix="dice-foundry-"))/"kit"
    raise SystemExit(main(["solve",str(Path(__file__).parent/"examples/three-cubes.json"),str(destination)]))
