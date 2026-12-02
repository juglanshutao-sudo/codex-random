"""Compare the delivered direct and memory tracks in fixed acoustic windows."""
import json
import numpy as np
from score import compose
from render import make

def measure(direct, memory, rate):
    result = {}
    for event in compose():
        if event.action == 'key' and 69 < event.time < 71:
            start = round(event.time*rate)
            window = slice(start,start+round(.12*rate))
            d = np.mean(direct[window].astype(np.float64)**2)
            m = np.mean(memory[window].astype(np.float64)**2)
            result[event.character] = round(float(10*np.log10(d/m)),3)
    return result

if __name__ == '__main__':
    _, _, (_, direct, memory) = make(48000)
    print(json.dumps({"version":"V3", "window_ms":120,
                      "direct_minus_memory_db":measure(direct,memory,48000)}, indent=2))
