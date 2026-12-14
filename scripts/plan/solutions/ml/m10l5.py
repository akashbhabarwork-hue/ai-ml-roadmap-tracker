"""A/B test power analysis, detection rate and the cost of peeking

Approach:
1. Sample size: with a two-sided z-test on proportions, Cohen's h between 5.0% and 5.3% is small, so `NormalIndPower().solve_power(effect_size=h, alpha=0.05, power=0.8)` asks for about 85,000 users per arm. Small lifts on small base rates need a lot of traffic.
2. Detection rate: simulating 1,000 experiments at that size with a real 5.0% vs 5.3% difference, the test is significant in about 80% of them, which is what "80% power" means. The other 20% are false negatives.
3. Peeking: now simulate 1,000 experiments with no real difference (both arms 5.0%), split the same sample into 14 daily looks, and stop the first day p < 0.05. The false-positive rate rises from about 5% (a single look at the end) to roughly 20 to 25%. Each extra look is another chance for noise to cross the line.
Fixes for peeking: decide the sample size up front and look once; or use a sequential method designed for repeated looks (alpha spending such as O'Brien-Fleming, or always-valid p-values), which keeps the false-positive rate at 5% while allowing early stops for large effects.

Expected output:
Cohen's h 0.0136; sample size per arm for 80% power: 85,183
real effect, one look at the end: detected in 79.3% of 1000 experiments
no real effect, one look at the end: false positives 4.4%
no real effect, peeking daily for 14 days: false positives 20.9%
"""
import numpy as np
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize, proportions_ztest

P_CONTROL = 0.050
P_TREATMENT = 0.053
ALPHA = 0.05
POWER = 0.80
N_SIMULATIONS = 1000
PEEK_DAYS = 14
SEED = 0

effect = proportion_effectsize(P_TREATMENT, P_CONTROL)
n_per_arm = int(np.ceil(NormalIndPower().solve_power(effect_size=effect, alpha=ALPHA, power=POWER, alternative="two-sided")))
print(f"Cohen's h {effect:.4f}; sample size per arm for {POWER:.0%} power: {n_per_arm:,}")

rng = np.random.default_rng(SEED)


def significant(conv_a, conv_b, n):
    _, p = proportions_ztest([conv_b, conv_a], [n, n])
    return p < ALPHA


detected = sum(significant(rng.binomial(n_per_arm, P_CONTROL), rng.binomial(n_per_arm, P_TREATMENT), n_per_arm)
               for _ in range(N_SIMULATIONS))
print(f"real effect, one look at the end: detected in {detected / N_SIMULATIONS:.1%} of {N_SIMULATIONS} experiments")

daily = n_per_arm // PEEK_DAYS
single_look = peeking = 0
for _ in range(N_SIMULATIONS):
    a = rng.binomial(daily, P_CONTROL, PEEK_DAYS).cumsum()   # no real difference
    b = rng.binomial(daily, P_CONTROL, PEEK_DAYS).cumsum()
    n = daily * np.arange(1, PEEK_DAYS + 1)
    single_look += significant(a[-1], b[-1], n[-1])
    peeking += any(significant(a[d], b[d], n[d]) for d in range(PEEK_DAYS))
print(f"no real effect, one look at the end: false positives {single_look / N_SIMULATIONS:.1%}")
print(f"no real effect, peeking daily for {PEEK_DAYS} days: false positives {peeking / N_SIMULATIONS:.1%}")
