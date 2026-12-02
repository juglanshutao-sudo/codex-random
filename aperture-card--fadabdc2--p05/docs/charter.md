# Measurement charter

Aperture Card measures local-sky-subtracted flux for a supplied list of stellar centers on a calibrated FITS image. For each source an observer should be able to reconstruct the reported flux, see exactly how much aperture area was lost to image edges and unusable pixels, and decide whether the sky ring was trustworthy. Input radii are in pixels. Flux retains the image intensity unit times pixel area.

The target is a repeatable, network-independent command with honest handling of invalid geometry, weak sky support, broken inputs and finite-value masking. Validate fractional overlap against a distinct numerical method, then verify injected flux, additive sky invariance, masks, clipping, edge behavior and a public observation. Detection, PSF fitting, physical magnitude calibration and WCS conversion are outside the measurement contract.
