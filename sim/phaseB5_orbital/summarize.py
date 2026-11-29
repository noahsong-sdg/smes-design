"""Builds results.json from results_mu0.json plus weld/base checks excluding the bonded nose-end corner singularity."""
import json, math, numpy as np
from geom3 import *
r = json.load(open("results_mu0.json"))
d = np.load("out_mu0.npz"); x = d["xyz"]
zn = (a + pr / 2 + ct) * math.sin(math.radians(NOSE_HALF_DEG))
SPRING = np.array([R + a + pr / 2 + ct, 0, 0])
def T(s):
    S = np.zeros((len(s), 3, 3))
    for k, (i, j) in enumerate([(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]): S[:, i, j] = S[:, j, i] = s[:, k]
    return S
def vm(S):
    dv = S - np.trace(S, axis1=1, axis2=2)[:, None, None] / 3 * np.eye(3); return np.sqrt(1.5 * np.einsum("nij,nij->n", dv, dv))
def iiw_allow(N, fat):
    dsd = fat * (2e6 / 1e7) ** (1 / 3); return fat * (2e6 / N) ** (1 / 3) if N <= 1e7 else dsd * (1e7 / N) ** (1 / 22)
def iiw_life(ds, fat):
    dsd = fat * (2e6 / 1e7) ** (1 / 3); return 2e6 * (fat / ds) ** 3 if ds >= dsd else 1e7 * (dsd / ds) ** 22
SE, UTS, B = 300e6, 1250e6, -0.09
out = {}
for lab, extra in (("all_nodes", np.ones(len(x), bool)), ("excluding_nose_end_corner_15mm", ~((np.abs(x[:, 2] - zn) < 0.015) & (x[:, 0] < R)))):
    m = d["m_CASE"].astype(bool) & (np.linalg.norm(x - SPRING, axis=1) > 0.015) & extra
    S3, S4 = T(d["s_CASE_3"][m]), T(d["s_CASE_4"][m]); Sa, Sm = (S3 - S4) / 2, (S3 + S4) / 2
    sa = vm(Sa); sm = vm(Sm) * np.sign(np.trace(Sm, axis1=1, axis2=2)); seq = sa / np.clip(1 - np.clip(sm, 0, None) / UTS, 1e-6, None)
    ds = np.abs(np.linalg.eigvalsh(S3 - S4)).max(axis=1)
    o = {"vm_I0_max_MPa": float(d["vm_CASE_3"][m].max() / 1e6), "vm_I0_p99_MPa": float(np.percentile(d["vm_CASE_3"][m], 99) / 1e6),
         "sigma_a_max_MPa": float(sa.max() / 1e6), "sigma_m_at_hottest_MPa": float(sm[np.argmax(seq)] / 1e6), "goodman_eq_amp_max_MPa": float(seq.max() / 1e6),
         "goodman_eq_amp_p99_MPa": float(np.percentile(seq, 99) / 1e6),
         "hottest_xyz": x[m][np.argmax(seq)].round(3).tolist(),
         "principal_range_max_MPa": float(ds.max() / 1e6), "principal_range_p99_MPa": float(np.percentile(ds, 99) / 1e6)}
    for duty, N in (("1e8_cycles_5M_per_yr", 1e8), ("6.8e5_cycles_34k_per_yr", 6.8e5)):
        se_N = SE * (1e8 / N) ** -B if N < 1e8 else SE
        o[duty] = {"base_metal_goodman": {"stress_SF_max": float(se_N / seq.max()), "stress_SF_p99": float(se_N / np.percentile(seq, 99)),
                                          "life_SF_max": float(1e8 * (SE / seq.max()) ** (1 / -B) / N)}}
        for fat in (71, 90):
            for q, dsv in (("max", ds.max()), ("p99", np.percentile(ds, 99))):
                o[duty][f"weld_FAT{fat}_{q}"] = {"range_MPa": float(dsv / 1e6), "allow_MPa": iiw_allow(N, fat), "stress_SF": float(iiw_allow(N, fat) / (dsv / 1e6)),
                                                  "life_SF": float(iiw_life(dsv / 1e6, fat) / N)}
    out[lab] = o
r["case_fatigue_summary"] = out
r["model_notes"] = {
  "contact": "mu=0.25 Coulomb run (mu025) did not converge (zero-pivot / contact chatter in the first increment, subdivided 5 levels); results are the frictionless mu=0 run -> slip is an UPPER bound",
  "load_path": "cool-down and I0 ramped together over t=0..1 (cool-down alone left zero-gap layers unconstrained); then 0.5 I0, I0, 0.5 I0. Cycle evaluated between t=3 (I0) and t=4 (0.5 I0). Lorentz force ~ I^2, so 0.5 I0 = 25 % force: the swing cycles 75 % of the full magnetic load",
  "fatigue_assumptions": "ASSUMED, not from a sourced S-N curve: 316LN fully reversed fatigue strength at 1e8 cycles = 300 MPa amplitude (77 K value used; ~350 MPa assumed at 4 K), UTS = 1250 MPa (77 K), Basquin b = -0.09. Welds: IIW FAT71/FAT90, m=3 to 1e7 then m=22, no mean-stress credit",
  "peak_field": "flat 20 x 400 mm pack, J_eng 158 A/mm2: B_peak 3.25 T (magpylib); see lorentz_info.json for B_perp/B_par"}
r["lorentz"] = json.load(open("lorentz_info.json")); r["mesh"] = json.load(open("b3_stats.json")); r["design"] = json.load(open("design.json"))
json.dump(r, open("results.json", "w"), indent=1)
print(json.dumps(out, indent=1))
