# Primary references actually read

Read on 2026-12-02. These are references for method, material control and composition, not incorporated assets. No source videos, images, music or shaders are copied into this project. This is an art edition, not a claim of a new fluid solver or a market-demand study.

## 1. Mark J. Harris — GPU Gems, Chapter 38

URL: https://developer.nvidia.com/gpugems/gpugems/part-vi-beyond-triangles/chapter-38-fast-fluid-dynamics-simulation-gpu

Actual reading: author chapter text, especially §38.2 (self-advection, pressure, viscosity, force splitting and Helmholtz–Hodge projection), §38.3.3 (advection, projection and boundaries), §38.4.1 (passive dye), and §38.5.3–5 (staggered grids, arbitrary boundaries and omitted free surface). The chapter directly explains why maintaining velocity and pressure matters. We implement our own CPU staggered discretization with a sparse factorized pressure operator; we do not translate its Cg shaders. The matched face divergence/pressure gradient is a deliberate choice to make the incompressibility test stringent.

Attribution: Mark J. Harris, NVIDIA GPU Gems, 2004. Chapter copyright remains with its owners. Gap: this work is a CPU offline art renderer, not a GPU implementation, and does not implement 3D flow, free surfaces or validated real-fluid parameter calibration.

## 2. David Li — Fluid Paint

Official work: https://david.li/paint/

Author repository: https://github.com/dli/paint

Source actually read: https://github.com/dli/paint/blob/master/simulator.js (in particular `Simulator`, splat geometry, fixed timestep, paint/velocity textures, pressure projection and separate advection passes); the source index was also read at https://github.com/dli/paint/blob/master/index.html. The official interactive page itself returned no readable web text, and was **not played** in a browser. This distinction is retained rather than claiming an interactive visit.

The useful comparison is between local painting gestures and coherent, persistent material. Tidemarks uses bristled source deposition and density-derived colour, while replacing live brush interaction with an authored temporal score. The implementation is original, not a wrapper around Fluid Paint.

Attribution/license: David Li; repository is MIT-licensed. No code is copied, therefore no bundled third-party source artifact needs redistribution. Gap: no mouse brush, bristle mechanics, live UI, or comparable interactive paint editing.

## 3. Memo Akten — Simple Harmonic Motion

URL: https://memo.tv/projects/2019/shm/ (the older https://www.memo.tv/works/simple-harmonic-motion/ redirects here).

Actual reading: official project introduction, descriptions of the percussion/light works, and the artist's extended “More information” text about interacting simple rhythms, order/chaos, harmonic principles and the different temporal/spatial sensitivities of listening and seeing. Embedded films were **not played**; a requested installation-image fetch failed. This project does not claim to have experienced the installation.

Design inference: repeated source gestures should remain recognizable as they interact and change. Accordingly, the same two colour identities return in the second chapter; all source gestures stop before the final chapter. A composed interval of rest is part of the score rather than a technical pause. No image or music is recreated.

Attribution: Memo Akten; images/music/text remain with their respective rights holders. Gap: this edition is silent and has no perceptual study or live performance component. Its temporal structure must be assessed from its own movie and cross-chapter frames.

## Value and comparison boundary

The brief is an authorial/artistic request. Its value is a complete original time-based work and an auditable means to recreate its material. The three references support the standard of numerical substance, paint continuity and time composition; they do not prove aesthetic success. Independent art review remains necessary.
