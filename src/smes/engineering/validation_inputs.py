"""Resource and geometry contracts for the engineering cross-check."""
import json
import math
from .paths import PROJECT_ROOT


def stress_reference():
    return json.loads((PROJECT_ROOT / 'data/catalog/phaseB2_aster/results.json').read_text())['comb_bonded']


def sector_angle(n_coils):
    if not isinstance(n_coils, int) or isinstance(n_coils, bool) or n_coils <= 0:
        raise ValueError('n_coils must be a positive integer')
    return 2 * math.pi / n_coils
