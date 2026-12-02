"""Two cells in a unit-length wall, one on each side of a conductivity jump."""
k_left, k_right = 1, 100
for name, face_k in [('arithmetic', (k_left + k_right) / 2),
                     ('harmonic', 2 / (1 / k_left + 1 / k_right))]:
    resistance = 0.25 / k_left + 0.5 / face_k + 0.25 / k_right
    print(f'{name:10} q = {100 / resistance:.9f} W/m²')
print(f'{"physical":10} q = {100 / (0.5 / k_left + 0.5 / k_right):.9f} W/m²')
