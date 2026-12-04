import numpy as np
from scipy.special import ndtr

x = np.arange(-6, 7)
sigma = 0.9
for mu in (0.05, 0.15):
    # Expected photon counts in each pixel, integrated over its width.
    y = 3000 * (ndtr((x + 0.5 - mu) / sigma)
                - ndtr((x - 0.5 - mu) / sigma))
    peak = x[np.argmax(y)]
    centroid = np.sum(x * y) / np.sum(y)
    print(f"true={mu:.2f}, peak={peak:.0f}, centroid={centroid:.3f}")
