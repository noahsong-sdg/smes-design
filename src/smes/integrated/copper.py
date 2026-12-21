"""OFHC copper heat capacity, J/(kg K), NIST fit nominally valid at 4–300 K.

Callers own extrapolation/clipping and hot-spot integration. Keep scalar and
NumPy evaluation distinct to preserve the existing models' rounding behavior.
"""
import math

import numpy as np

CP_COEFFICIENTS = (-1.91844, -0.15973, 8.61013, -18.996, 21.9661,
                   -12.7328, 3.54322, -0.3797)


def cp_cu(T):
    lt = np.log10(T)
    return 10 ** sum(c * lt**i for i, c in enumerate((*CP_COEFFICIENTS, 0.0)))


def cp_cu_scalar(T):
    return 10 ** sum(c * math.log10(T)**i for i, c in enumerate(CP_COEFFICIENTS))
