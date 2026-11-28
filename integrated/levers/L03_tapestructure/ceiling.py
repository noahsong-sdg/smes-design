"""Ceiling check: at the baseline optimum geometry, give the dry pack effectively infinite hoop stiffness (case keeps only
the bending + psi-varying membrane), then thin the case until weld fatigue binds again. Upper bound on the dry lever."""
import json
from pathlib import Path

from scipy.optimize import brentq

import lever as L

base = json.loads((Path(__file__).parent / "opt_lever_base.json").read_text())
_orig = L.E_TAPE
for app in ("navy_pulse", "orbital_dc"):
    x = dict(base[f"{app}/baseline"]["x"]); b = L.evaluate(x, app, lever=False)
    L.E_TAPE = 1e15                                   # infinite pack EA
    g = lambda t: L.evaluate({**x, "t_case_mm": t}, app, eps_allow=1.0)["weld_sf"] - 1
    t_star = brentq(g, 2.0, x["t_case_mm"])
    r = L.evaluate({**x, "t_case_mm": t_star}, app, eps_allow=1.0)
    L.E_TAPE = _orig
    E = L.M.APPS[app]["E_usable_MJ"] * 1e3
    print(f"{app}: baseline t {x['t_case_mm']:.1f} mm, {b['mass_t']:.2f} t, {E / b['mass_t'] / 1e3:.3f} kJ/kg | "
          f"infinite-EA dry pack: t {t_star:.1f} mm, struct {r['struct_t']:.2f} t, mass {r['mass_t']:.2f} t, "
          f"{r['kJ_per_kg']:.3f} kJ/kg ({r['kJ_per_kg'] / (E / b['mass_t'] / 1e3):.2f}x), base membrane frac {r['mem_frac_base']:.2f}")
