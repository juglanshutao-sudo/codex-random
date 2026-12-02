"""Optional oracle. Run under Python with gymnasium==1.4.0 installed."""
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gymnasium as gym
from slope import move

def main():
    env = gym.make("MountainCar-v0").unwrapped
    maximum = 0
    count = 0
    for origin in [(-1.2, -.07),(-1.19, .069),(-.50,0),(.49,.065)]:
        env.reset(seed=3)
        state = env.state = origin
        for i in range(360):
            action = (i//37 + i%7//4) % 3
            state = move(state, action, "standard")
            observed, reward, terminated, _, _ = env.step(action)
            maximum = max(maximum, *(abs(a-float(b)) for a,b in zip(state,observed)))
            assert reward == -1 and terminated == (state[0] >= .5 and state[1] >= 0)
            count += 1
            if terminated:
                break
    assert maximum < 2e-7
    print(f"Gymnasium {gym.__version__} | {count} transitions | max abs(observation error) {maximum:.12g}")
if __name__ == "__main__":
    main()
