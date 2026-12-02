"""V0: Can an absolute stiffness eigenvalue cutoff mistake a stable V for a mechanism?"""
import json
import numpy as np

for height in (0.5, 0.0):
    compatibility = np.array([[1, height], [-1, height]]) / np.hypot(1, height)
    for axial_stiffness in (1e-12, 1.0, 1e12):
        eigenvalues = np.linalg.eigvalsh(axial_stiffness * compatibility.T @ compatibility)
        absolute_rank = int(np.count_nonzero(eigenvalues > 1e-9))
        relative_rank = int(np.linalg.matrix_rank(compatibility))
        expected = 2 if height else 1
        print(json.dumps(dict(height=height, axial_stiffness=axial_stiffness,
                              absolute_rank=absolute_rank, geometry_rank=relative_rank, expected=expected)))
        assert relative_rank == expected
