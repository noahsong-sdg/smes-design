"""Re-optimise ring_rt with what the B7 ring FE (sim/phaseB7_ring) measured, instead of the L01 assumptions.

The FE answered three L01 assumptions (data/catalog/phaseB7_ring/calib.json, results_mu0.json):
  * Kf 1.5 on the p99 of fit x 1.15. The body outside the bolt zones has worst local Goodman SF 1.34 against the fit's
    1.73 at Kf 1, so Kf_body_eff = 1.29 on the BARE fit. The fillet is not the hot spot (SF 1.74).
  * The cover seam. Gross-section stress along the bolt lines, with a joint detail factor KJ = 160/112 = 1.43
    (EN 1993-1-9 rolled plate vs preloaded slip-resistant joint; ASSUMED to transfer to forged 316LN), gives
    Kf_seam_eff = 1.77. The seam governs, not the body.
  * Seam load. The axial leak into the bolts is 10.3 % (L01 assumed 10 %, kept). But the seam also carries longitudinal
    shear: q_max = 0.160 sigma_fit t per metre of seam (FE). The L01 seam (5 d pitch, mu 0.2) holds only half of that by
    friction, so it would slip every cycle (frictionless slip 40 um range -> fretting). Here the seam is made
    slip-critical: mu (1 - preload loss) Fp >= 1.25 V per bolt, pitch >= 3 d, extra bolt rows (and lip width) when needed.
Kf_eff and q are held constant while the optimiser moves the geometry (calibrated at one point; ASSUMED).

  python .../fe_update.py -> fe_update.json
"""
from smes.paths import PROJECT_ROOT
from dataclasses import replace
from smes.integrated.parameters import DEFAULTS
from smes.integrated.levers.paths import evidence_dir, output_path
import json, math, os, sys
from multiprocessing import Pool
from pathlib import Path
HERE = evidence_dir("L11_combined_orbital")
CAL = json.loads((PROJECT_ROOT / "data/catalog/phaseB7_ring/calib.json").read_text())
SF_RULE, SF_SEAM, KF_BODY = CAL["sf_rule_bare_fit_Kf1"], CAL["seam_gross"]["SF_min_Kf1"], CAL["body"]["Kf_body_eff(min)"]
Q_C = CAL["seam_shear"]["q_max_over_sigfit_t"]


def kf_for(kj):
    return max(KF_BODY, kj * SF_RULE / SF_SEAM)


CASES = {
    "L01_basis(recomputed)": dict(),
    "FE_cal, margin 1.00": dict(kf=kf_for(1.43), margin=1.00, slip=0.30),
    "FE_cal, margin 1.15": dict(kf=kf_for(1.43), margin=1.15, slip=0.30),
    "FE_cal, margin 1.15, mu 0.20": dict(kf=kf_for(1.43), margin=1.15, slip=0.20),
    "no joint knockdown (KJ 1.0), margin 1.00": dict(kf=kf_for(1.0), margin=1.00, slip=0.30),
    "fitted bolts in bearing (KJ 1.78), margin 1.15": dict(kf=kf_for(1.78), margin=1.15),
    "adverse: KJ 1.78, margin 1.30, production Ic": dict(kf=kf_for(1.78), margin=1.30, ic=0.5),
}


def slip_joint(WF, M, mu, loss=0.15, gam=1.25):
    def joint_mass(r, x, arch, N, s):
        if not arch.startswith("ring"):
            raise ValueError(arch)
        a, n = r["a_m"], int(round(x["n"])); t = x["t_case_mm"] / 1e3
        pr, pa = r["pack_mm"][0] / 1e3, r["pack_mm"][1] / 1e3
        sigma = r["case_sigma_MPa"]
        case_xs = (pr + 2 * t) * (pa + 2 * t) - pr * pa
        db = max(0.008, min(WF.BOLT_D, 0.6 * t))
        As = 0.78 * math.pi / 4 * db**2
        Fp = 0.7 * WF.BOLT_RP02 * 1e6 * As
        q = Q_C * sigma * 1e6 * t                                   # N/m, peak seam shear at I0
        nb_m = max(1 / (5 * db), gam * q / (mu * (1 - loss) * Fp))  # bolts per metre of seam
        rows = math.ceil(nb_m * 3 * db - 1e-9)                       # pitch >= 3 d per row
        seam = 2 * 2 * math.pi * a * n
        lip = seam * 2.5 * db * rows * t * M.RHO_SS
        bolts = seam * nb_m * math.pi / 4 * db**2 * (2 * t + 2 * db) * WF.RHO_BOLT
        F = 0.10 * sigma * 1e6 * case_xs                             # axial leak (FE 10.3 %)
        n_b = nb_m * 2 * math.pi * a * 2
        dsb = WF.PHI_N * F * (1 - s * s) / (n_b * As) / 1e6 * 2
        inter = 0.10 * (r["struct_t"] * 1e3 / 2)
        return lip + bolts + inter, WF.bolt_allow_range(N, db) / max(dsb, 1e-9)
    return joint_mass


def job(name):
    c = CASES[name]
    from smes.integrated.levers.L11_combined_orbital import combined as K
    settings = replace(DEFAULTS, STRESS_MARGIN=c.get("margin", 1.15), IC_DERATE=DEFAULTS.IC_DERATE*c.get("ic", 1.0))
    kf = c.get("kf", K.WF.KF)
    joint = None
    if "slip" in c:
        joint = slip_joint(K.WF, K.M, c["slip"])
    best = None
    for det in ("cowound", "plain"):
        _, r = K.run(("ring_rt", det), settings=settings, kf=kf, joint=joint)
        if r["feasible"] and (best is None or r["mass_t"] < best["mass_t"]):
            best = r
    sc = K.supercap_best()["m_life_t"]
    return name, dict(best or {}, case=c, supercap_t=sc, ratio=sc / best["mass_t"] if best else None)


if __name__ == "__main__":
    print(f"Kf_body_eff {KF_BODY:.3f}; Kf_seam_eff KJ1.43 {kf_for(1.43):.3f}, KJ1.78 {kf_for(1.78):.3f}, KJ1.0 {kf_for(1.0):.3f}; q_c {Q_C:.3f}")
    with Pool(4, maxtasksperchild=1) as p:   # independent explicit parameter cases
        res = dict(p.map(job, list(CASES)))
    for k, v in res.items():
        if v.get("mass_t"):
            print(f"{k:48s} ring_rt {v['mass_t']:5.1f} t  t_case {v['x']['t_case_mm']:5.1f} mm  sigma {v['case_sigma_MPa']:5.0f}  joint {v.get('joint_t', float('nan')):4.2f} t"
                  f"  supercap {v['supercap_t']:5.1f} t  ratio {v['ratio']:.2f}  binding {v['binding']}")
        else:
            print(f"{k:48s} infeasible")
    (output_path(Path(HERE / "fe_update.json").name)).write_text(json.dumps(res, indent=1))
