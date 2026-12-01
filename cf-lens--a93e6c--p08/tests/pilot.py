"""V0: measure the effect of masking in the wrong domain on a shipped fixture."""
from pathlib import Path
from scipy.io import netcdf_file

path = Path(__file__).resolve().parents[1] / "data/example_2.nc"
with netcdf_file(path, mmap=False, maskandscale=False) as dataset:
    variable = dataset.variables["Temperature"]
    raw = int(variable.data[3])
    wrong = raw * float(variable.scale_factor) + int(variable.add_offset)
    print(f"index=3 raw={raw} transform_first={wrong:.5f} equals_stored_fill={wrong == variable._FillValue}")
with netcdf_file(path, mmap=False, maskandscale=True) as dataset:
    values = dataset.variables["Temperature"][:]
    print(f"SciPy_reference_mask_at_3={bool(values.mask[3])} valid_points={values.count()}/{values.size}")
