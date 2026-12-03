import argparse
import hashlib
import json
from pathlib import Path

import torch
import torchaudio
from conette import CoNeTTEConfig, CoNeTTEModel
from conette.transforms import audioset_mapping

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("weights", type=Path)
    parser.add_argument("mapping", type=Path)
    parser.add_argument("paths", type=Path, nargs="+")
    args = parser.parse_args()
    audioset_mapping._DEFAULT_CACHE_PATH = args.mapping
    torch.set_num_threads(2)
    model = CoNeTTEModel.from_pretrained(str(args.weights), config=CoNeTTEConfig.from_pretrained(str(args.weights)), device="cpu", offline=True, local_files_only=True)
    result = []
    for path in args.paths:
        wave, sample_rate = torchaudio.load(str(path))
        with torch.inference_mode():
            output = model([wave], sr=[sample_rate], task="clotho", beam_size=3)
        result.append(dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), duration=wave.size(1)/sample_rate,
                           caption=output["cands"][0], tags=output["tags"][0]))
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__=="__main__":
    main()
