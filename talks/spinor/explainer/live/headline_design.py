"""The headline SMES coil, shared by export_grid.py and tape_sweep.py.

ws_headline central "reopt" (ws_costs.reoptimised_smes(1, global_sensitivity.base('central'), 80), seed 1), with one
change: the optimiser objective also carries ws_voltage.adders (ground insulation above the 1 mm minimum wrap, MV
converter premium above 6 kV, HV feedthroughs), which the baseline model omits. Coil voltage is free in [0.5, 10] kV
(10 kV is the default V_MAX_V dump ceiling). The previous headline (12.56 / +1.56) used the same call without adders.

design() -> dict(sm=ledger entry, o=full global_sensitivity.one evaluation (tco_musd includes adders), p=optimiser
sample, ad=ws_voltage.adders at the optimiser settings). ~5 min; set HEADLINE_CACHE=/abs/file.pkl to reuse a run.
"""
import os
import pickle

from smes.integrated.architectures import archs as A
from smes.integrated.economics import ws_costs as C, global_sensitivity as G, ws_voltage as WV


def adders(o, p):
    """ws_voltage.adders at the optimiser's own settings (the ones the objective saw)."""
    return WV.adders(o, G.parameters(p, base=G.DEFAULT_STUDY))


def _run():
    fin0, one0, cap = A.finish, G.one, {}

    def fin(r, *a, settings=None, **k):
        out = fin0(r, *a, settings=settings, **k)
        if out is not None:
            out = dict(out); out["tco_musd"] = out["tco_musd"] + WV.adders(out, settings)["total"]
        return out

    def one(*a, **k):
        cap["o"], cap["p"] = one0(*a, **k), a[0][1]
        return cap["o"]
    A.finish, G.one = fin, one
    try:
        sm = C.reoptimised_smes(1, G.base("central"), 80)
    finally:
        A.finish, G.one = fin0, one0
    return dict(sm=sm, o=cap["o"], p=cap["p"], ad=adders(cap["o"], cap["p"]))


def design():
    path = os.environ.get("HEADLINE_CACHE")
    if path and os.path.exists(path):
        return pickle.load(open(path, "rb"))
    out = _run()
    if path:
        pickle.dump(out, open(path, "wb"))
    return out
