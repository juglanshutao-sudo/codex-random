# Exploratory matched pulse study

This follow-up tests the independent review's proposed explanation after the registered results were known. Hold each background sensor reliability fixed at .58 or .64 and switch the .98 pulse on or off at steps 7, 14 and 21. Seeds 0–79, N=96, T=24, flip=.12, multinomial selection and both trigger policies match V1. All four schedules reuse the same latent chain, sensor uniforms and particle uniforms per seed.

For each cell compute adaptive-minus-always RMSE, terminal structural founders, terminal effective founders and resample count. Effective founders are the inverse sum of squared per-founder posterior masses immediately before selection. Store both founder counts for the same pre-selection checkpoint, at steps 6, 7, 8 and 24. A structural final count follows selection to keep the registered endpoint comparable.

For each background, report the change in the policy difference caused by turning on pulses. The interaction subtracts the .58-background pulse effect from the .64-background pulse effect. Use the same seed resamples for all metrics and cells, 2,000 percentile bootstrap replicates. The review predicted a greater loss of structural founder gain at .58; the same-background contrasts and interaction can disagree with that prediction. Results remain exploratory.
