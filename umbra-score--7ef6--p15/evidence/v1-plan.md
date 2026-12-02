# V1 · compiler and artwork

1. Define a strict JSON v1 score model in `score.py`. The renderer accepts a fixed receiver, a point-source lamp track, one or more occluders with scored transforms and depths, and optional static paper details. Write contract tests first for tracked depth gaps, XML-safe input, loop rotation, frame timestamps and CLI outputs.
2. Implement `project.py` to validate geometry over the authored time grid and derive screen-space translation, scale, and unwrapped rotation. Union the authored times and requested still times with a regular frame grid.
3. Implement `svg.py` and `umbra.py`. Compose the screen in painter order with standalone SMIL transform animation. The static contact sheet uses the same projected poses and static plate. Compile and validate everything before output creation.
4. Author one original paper-cut tidal scene around two migrating birds and a moving hand lamp. Render it and verify motion and seam in a network-denied browser. Store compact still evidence and make the standard-library test and regeneration workflow executable by one command.

The reference design leaves the artwork and implementation choices to the owner. The selected artwork is an amber marsh scene. Graphite diagrams would emphasize the model while deprioritizing the piece. A high-key paper theatre would read well but visually flatten overlaps. A black eclipse study would favor stillness over the two trajectories. The marsh balances legible silhouettes, a tonal field and contrasting depth responses.
