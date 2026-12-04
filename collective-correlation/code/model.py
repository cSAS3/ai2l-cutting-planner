"""Educational Bernoulli models; not a fit to biological data."""
import numpy as np


def theory_sd(n, rho):
    """Standard deviation of fraction of active units, not percent points."""
    if np.any(np.asarray(n) < 1) or not 0 <= rho <= 1:
        raise ValueError('N >= 1, 0 <= rho <= 1')
    return .5*np.sqrt(rho+(1-rho)/np.asarray(n))


def draw_counts(rng, n, rho, trials):
    """At each snapshot draw independent common sign then conditional binomial."""
    sign = 2*rng.integers(0, 2, size=trials)-1
    p = .5*(1+np.sqrt(rho)*sign)
    return rng.binomial(n, p), p


def draw_units(rng, n, rho, trials):
    """Explicit 0/1 units (for visualization / independent check)."""
    sign = 2*rng.integers(0, 2, size=trials)-1
    p = .5*(1+np.sqrt(rho)*sign)
    return (rng.random((trials,n)) < p[:,None]).astype(np.uint8), p


def phase_probabilities(t, n, aligned, offset=0., amplitude=.25, period=1.):
    """p_i(t) = .5 + A*cos(2*pi*t/T + phi_i + offset). N>=2 for staggered."""
    if n < 2 or not 0 <= amplitude <= .5 or period <= 0:
        raise ValueError('N >= 2, 0 <= amplitude <= .5, T > 0')
    phi = np.zeros(n) if aligned else 2*np.pi*np.arange(n)/n
    return .5+amplitude*np.cos(2*np.pi*np.asarray(t)[:,None]/period+phi+offset)
