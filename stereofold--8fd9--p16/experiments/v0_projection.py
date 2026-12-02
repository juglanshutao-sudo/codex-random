"""One-dimensional two-plane experiment, with an explicit ray-order oracle."""
import json

# E=60 mm, D=300 mm. At 1 dot/mm planes 150 and 300 mm behind paper
# correspond to separations of 20 and 30 dots, respectively.
eye, view, scale = 60, 300, 1
z = [300] * 60 + [150] * 40 + [300] * 60
s = [round(eye * depth / (view + depth) * scale) for depth in z]
left = [x - sep // 2 for x, sep in enumerate(s)]
right = [a + sep for a, sep in zip(left, s)]
# Enumerate possible nearer intervening samples on the corresponding eye side.
shadow = [x for x in range(len(z))
          if any(z[i] < z[x] and left[i] >= left[x] for i in range(x))
          or any(z[i] < z[x] and right[i] <= right[x] for i in range(x + 1, len(z)))]
expected_shadow = list(range(55, 60)) + list(range(100, 105))
assert shadow == expected_shadow and set(s) == {20, 30}
print(json.dumps(dict(separations_px=sorted(set(s)), hidden_centers=shadow,
                      expected_hidden=expected_shadow, visible_foreground=len(z[60:100])), indent=2))
