import numpy as np

N, B = 100, 50_000
rng = np.random.default_rng(42)
for rho in (0, 0.01, 0.1, 1):
    sign = rng.choice([-1, 1], size=B)
    p = (1 + np.sqrt(rho) * sign) / 2
    x = rng.binomial(N, p) / N
    theory = 50 * np.sqrt(rho + (1-rho)/N)
    print(f'{rho:4.2f}: theory={theory:5.2f}, MC={100*x.std(ddof=1):5.2f} pt')
