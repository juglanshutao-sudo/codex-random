from pathlib import Path
from history_witness.models import Register
Path(__file__).with_name("plugin-imported.txt").write_text("imported")
def make_model():
    return Register()
