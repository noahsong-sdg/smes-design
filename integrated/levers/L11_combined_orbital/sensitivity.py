"""Re-optimise the headline variant (ring_rt) under the uncertainties the Monte Carlo does not sample:
production-tape Ic (L04: the Kim fit is ~2x production, so IC_DERATE x0.5), the notch factor at the ring fillet (Kf 2.0
vs 1.5), a larger stress-fit margin (1.30 vs 1.15), and all three together. Each runs in its own process because the
knobs are module constants.  python .../sensitivity.py -> sensitivity.json
"""
import json, os, sys
from multiprocessing import Pool
from pathlib import Path
HERE = Path(__file__).parent
CASES = {"production_Ic": dict(ic=0.5), "Kf_2.0": dict(kf=2.0), "margin_1.30": dict(margin=1.30),
         "all_three": dict(ic=0.5, kf=2.0, margin=1.30)}


def job(name):
    c = CASES[name]
    os.environ["SMES_STRESS_MARGIN"] = str(c.get("margin", 1.15))
    sys.path.insert(0, str(HERE))
    import combined as K
    K.M.IC_DERATE *= c.get("ic", 1.0)
    kf = c.get("kf", K.WF.KF)
    orig = K.WF.base_sf
    K.WF.base_sf = lambda s_, s, N, cryo, kf_=kf: orig(s_, s, N, cryo, kf=kf_)
    best = None
    for det in ("cowound", "plain"):
        _, r = K.run(("ring_rt", det))
        if r["feasible"] and (best is None or r["mass_t"] < best["mass_t"]):
            best = r
    sc = K.supercap_best()["m_life_t"]
    return name, dict(best, supercap_t=sc, ratio=sc / best["mass_t"] if best else None)


if __name__ == "__main__":
    with Pool(4) as p:
        res = dict(p.map(job, list(CASES)))
    for k, v in res.items():
        print(f"{k:14s} ring_rt {v['mass_t']:5.1f} t  supercap {v['supercap_t']:5.1f} t  ratio {v['ratio']:.2f}  binding {v['binding']}")
    (HERE / "sensitivity.json").write_text(json.dumps(res, indent=1))
