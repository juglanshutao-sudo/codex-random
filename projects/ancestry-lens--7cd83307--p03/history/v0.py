"""Equal weights allow a closed-form check on one step of genealogy loss."""
import json
import random
from statistics import mean

particles = 64
replicates = 512
counts = []
adaptive_counts = []
weights = [1 / particles] * particles
ess = 1 / sum(w * w for w in weights)
for seed in range(replicates):
    rng = random.Random(seed)
    indices = [int(rng.random() * particles) for _ in range(particles)]
    counts.append(len(set(indices)))
    adaptive_indices = indices if ess < particles / 2 else range(particles)
    adaptive_counts.append(len(set(adaptive_indices)))

expectation = particles * (1 - (1 - 1 / particles) ** particles)
result = {
    "particles": particles,
    "paired_seeds": replicates,
    "always_mean_founders": mean(counts),
    "equal_weight_expectation": expectation,
    "adaptive_founders_each_seed": min(adaptive_counts),
    "trigger": "ESS < 0.5N",
    "always_counts": counts,
    "within_tolerance": abs(mean(counts) - expectation) < 0.75,
}
print(json.dumps(result, indent=2))
assert result["within_tolerance"] and all(n == particles for n in adaptive_counts)
