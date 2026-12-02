# V1 implementation and checks

- Use a packed RGB histogram and deterministic weighted Lloyd with seeded restarts. Pin locks, reseed empty movable slots by weighted residual, and test zero loss, fixed centers, ties and one-color inputs.
- Persist strict JSON with an ordered sRGB8 codebook and lock flags. Provide inspect, edit, refit and apply commands. Prove CLI serialization, user edits, persisted locks, bad-input errors and RGB/PNG output identity.
- Use one fixed grid and Pillow median cut at the same budget. Score exact sRGB SSE and Lab Delta E76 from emitted images. Generate original related and intentionally dissimilar targets and inspect rendered images side by side. Expose one offline verification command.
- Keep the scalar V0 and read external code/docs to ground the comparison. The runnable V1 remains independently implemented.
