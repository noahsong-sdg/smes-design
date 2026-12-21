"""The headline SMES coil, shared by export_grid.py and tape_sweep.py.

ws_costs.reoptimised_smes(1, global_sensitivity.base('central'), 80), seed 1, with ws_voltage.adders (ledger markups,
20-yr PCS life, refurb, 2% O&M) inside the optimiser objective and 3.3 kV IGBT ratings (1815 V DC, 2.6 V drop)
propagated into StudyParameters. Coil voltage is free in [0.5, 10] kV.

Current rebased design (single seed=1 run, pending multi-start refresh): 5.29 kV, 5.57 kA, 57.6 MJ, 11.6 T,
67.9 km REBCO, 9.8 t FAT-90 steel, 4 dump sections, 139.4 K hot spot (11.6 T Cu magnetoresistance), 41.5 W cold load
(3 x 25 W N+1 cryocoolers) -> $13.56M vs $11.01M supercap (+$2.55M gap).

design() -> dict(sm=ledger entry, o=full global_sensitivity.one evaluation (tco_musd includes adders), p=optimiser
sample, ad=ws_voltage.adders at ledger markups). ~1 min; set HEADLINE_CACHE=/abs/file.pkl to reuse a run.
"""
import os
import pickle

from smes.integrated.architectures import archs as A
from smes.integrated.economics import ws_costs as C, global_sensitivity as G, ws_voltage as WV


def adders(o, p, q=None):
    """ws_voltage.adders using the ledger's magnet/converter markups, PCS life, refurb, and 2% O&M."""
    q = C.revised(1) if q is None else q
    return WV.adders(o, G.parameters(p, base=G.DEFAULT_STUDY),
                     mag_mult=q["mult"]["magnet"], conv_mult=q["mult"]["converter"],
                     pcs_life=q["life"], refurb=q["refurb"], include_om=True)


def _run():
    fin0, one0, cap = A.finish, G.one, {}
    q1 = C.revised(1)

    def fin(r, *a, settings=None, **k):
        out = fin0(r, *a, settings=settings, **k)
        if out is not None:
            out = dict(out)
            out["tco_musd"] = out["tco_musd"] + WV.adders(
                out, settings, mag_mult=q1["mult"]["magnet"], conv_mult=q1["mult"]["converter"],
                pcs_life=q1["life"], refurb=q1["refurb"], include_om=True)["total"]
        return out

    def one(*a, **k):
        cap["o"], cap["p"] = one0(*a, **k), a[0][1]
        return cap["o"]
    A.finish, G.one = fin, one
    try:
        sm = C.reoptimised_smes(1, G.base("central"), 80)
    finally:
        A.finish, G.one = fin0, one0
    return dict(sm=sm, o=cap["o"], p=cap["p"], ad=adders(cap["o"], cap["p"], q1))


def design():
    path = os.environ.get("HEADLINE_CACHE")
    if path and os.path.exists(path):
        return pickle.load(open(path, "rb"))
    out = _run()
    if path:
        pickle.dump(out, open(path, "wb"))
    return out
