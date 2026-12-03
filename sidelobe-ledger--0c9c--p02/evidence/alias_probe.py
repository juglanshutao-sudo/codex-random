import numpy as np

n = 64
u = np.arange(2, 18, 2)
v = np.array([1, -3, 4, 7, -2, 3, 8, 6])
responses = [np.exp(-2j * np.pi * (u*x + v*27) / n) for x in [12, 44]]
print("even-u probe, max visibility difference", np.max(np.abs(responses[1] - responses[0])))
print("image positions separated by", n//2, "pixels")
