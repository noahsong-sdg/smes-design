"""B3–B6 retained Code_Aster analysis; profile geometry and numerics stay explicit."""
import json
import math
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from aster_paths import publication, validate_output

EXCLUSION_RADIUS = {"B3 power": 0.05, "B4 navy": 0.015,
                    "B5 orbital": 0.015, "B6 deep-pack": 0.015}


def postprocess(d, geometry, TAG, profile, output_dir, display_label):
    R, a, pr, pa, ct, NB, rho_k = (geometry[k] for k in ("R", "a", "pr", "pa", "ct", "NB", "rho_k"))
    radius = EXCLUSION_RADIUS[profile]
    x = d["xyz"]
    BUND = [f"B{k}" for k in range(NB)]; STRUCT = ["CASE", "NOSE", "BUCK"]
    SPRING = np.array([R + a + pr / 2 + ct, 0, 0]); far = np.linalg.norm(x - SPRING, axis=1) > radius
    def mask(g): return d["m_" + g].astype(bool) & far
    def T(s):
        S = np.zeros((len(s), 3, 3))
        for k, (i, j) in enumerate([(0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)]): S[:, i, j] = S[:, j, i] = s[:, k]
        return S
    def vm(S):
        dev = S - np.trace(S, axis1=1, axis2=2)[:, None, None] / 3 * np.eye(3); return np.sqrt(1.5 * np.einsum("nij,nij->n", dev, dev))
    def frame(xx):
        ps = np.arctan2(xx[:, 2], xx[:, 0] - R)
        er = np.stack([np.cos(ps), 0 * ps, np.sin(ps)], 1); et = np.stack([-np.sin(ps), 0 * ps, np.cos(ps)], 1); ey = np.tile([0, 1., 0], (len(xx), 1))
        return ps, er, et, ey
    q = lambda S, e1, e2: np.einsum("ni,nij,nj->n", e1, S, e2)
    st = lambda v: {"max": float(np.max(v) / 1e6), "p99": float(np.percentile(v, 99) / 1e6)}
    r = {"tag": TAG, "mu": 0.25 if TAG == "mu025" else 0.0}
    # ---------- 1. von Mises at I0 (t=2, first energize; t=4 after one swing) and 0.5 I0 (t=3)
    for g in STRUCT + BUND:
        m = mask(g)
        r[f"vm_{g}"] = {lab: st(d[f"vm_{g}_{t}"][m]) for lab, t in (("I0_first", 1), ("0.5I0", 2), ("I0", 3), ("0.5I0_2nd", 4))}
    r["max_disp_mm"] = {lab: float(np.linalg.norm(d[f"u_{t}"], axis=1).max() * 1e3) for lab, t in (("I0", 3), ("0.5I0", 4))}
    r["swing_disp_mm"] = float(np.linalg.norm(d["u_3"] - d["u_4"], axis=1).max() * 1e3)
    # ---------- 2. cycling: between t=3 (0.5 I0) and t=4 (I0)
    SE_BASE = 300e6      # 316LN fully reversed fatigue strength amplitude at 1e8 cycles, 77 K (assumed; 4 K ~ 350 MPa)
    UTS = 1250e6         # 316LN UTS at 77 K (4 K ~ 1500 MPa); lower (77 K) values used = conservative
    B_BASQ = -0.09       # Basquin exponent for life extrapolation
    cyc = {}
    for g in STRUCT:
        m = mask(g); S3, S4 = T(d[f"s_{g}_3"][m]), T(d[f"s_{g}_4"][m])
        Sa, Sm = (S4 - S3) / 2, (S4 + S3) / 2
        sa = vm(Sa); sm = vm(Sm) * np.sign(np.trace(Sm, axis1=1, axis2=2))
        # principal stress range for the weld (IIW uses the normal stress range)
        dsig = np.abs(np.linalg.eigvalsh(S4 - S3)).max(axis=1)
        seq = sa / np.clip(1 - np.clip(sm, 0, None) / UTS, 1e-6, None)        # Goodman equivalent fully-reversed amplitude
        i = int(np.argmax(seq))
        cyc[g] = {"sigma_a_max_MPa": float(sa.max() / 1e6), "at_max_sigma_a": {"sigma_m_MPa": float(sm[np.argmax(sa)] / 1e6), "xyz": x[m][np.argmax(sa)].round(3).tolist()},
                  "goodman_eq_amp_max_MPa": float(seq[i] / 1e6), "at_goodman_max": {"sigma_a_MPa": float(sa[i] / 1e6), "sigma_m_MPa": float(sm[i] / 1e6), "xyz": x[m][i].round(3).tolist()},
                  "principal_stress_range_max_MPa": float(dsig.max() / 1e6), "principal_range_xyz": x[m][np.argmax(dsig)].round(3).tolist(),
                  "sigma_a_p99_MPa": float(np.percentile(sa, 99) / 1e6)}
        cyc[g]["base_metal_stress_SF_1e8"] = float(SE_BASE / seq[i])
        cyc[g]["base_metal_life_cycles"] = float(min(1e8 * (SE_BASE / seq[i]) ** (1 / -B_BASQ), 1e30))
    r["cycling_0.5I0_to_I0"] = cyc
    def iiw_life(ds, fat):
        dsd = fat * (2e6 / 1e7) ** (1 / 3)
        return 2e6 * (fat / ds) ** 3 if ds >= dsd else 1e7 * (dsd / ds) ** 22
    def iiw_allow(N, fat):
        dsd = fat * (2e6 / 1e7) ** (1 / 3)
        return fat * (2e6 / N) ** (1 / 3) if N <= 1e7 else dsd * (1e7 / N) ** (1 / 22)
    YEARS = 20
    weld = {}
    ds_case = cyc["CASE"]["principal_stress_range_max_MPa"]
    for duty, per_yr in (("5M_per_yr", 5e6), ("34k_per_yr", 34e3)):
        N = per_yr * YEARS; weld[duty] = {"N_required": N}
        for fat in (71, 90):
            Nl = iiw_life(ds_case, fat)
            weld[duty][f"FAT{fat}"] = {"allow_range_MPa": iiw_allow(N, fat), "stress_SF": iiw_allow(N, fat) / ds_case, "life_cycles": Nl, "life_SF": Nl / N}
        eq = cyc["CASE"]["goodman_eq_amp_max_MPa"] * 1e6
        weld[duty]["base_metal_case"] = {"stress_SF": float(SE_BASE * (1e8 / N) ** -B_BASQ / eq) if N < 1e8 else float(SE_BASE / eq),
                                         "life_SF": cyc["CASE"]["base_metal_life_cycles"] / N}
    r["fatigue"] = {"case_weld_principal_range_MPa": ds_case, "note": "IIW: Delta-sigma at 2e6 = FAT, m=3 to 1e7, m=22 beyond (no mean-stress credit; residual stress assumed high)", **weld}
    # ---------- 3. slip per cycle at interfaces (t=3 vs t=4)
    def surf(g, cond):
        m = d["m_" + g].astype(bool) & cond; return np.where(m)[0]
    rh = np.hypot(x[:, 0] - R, x[:, 2])
    pairs = {f"I{k}": (surf(f"B{k+1}", np.abs(rh - rho_k[k + 1]) < 1e-6), surf(f"B{k}", np.abs(rh - rho_k[k + 1]) < 1e-6), "rho") for k in range(NB - 1)}
    pairs["IO"] = (surf(f"B{NB-1}", np.abs(rh - rho_k[NB]) < 1e-6), surf("CASE", np.abs(rh - rho_k[NB]) < 1e-6), "rho")
    pairs["SD"] = (surf(f"B{NB-1}", np.abs(x[:, 1] - pa / 2) < 1e-6), surf("CASE", (np.abs(x[:, 1] - pa / 2) < 1e-6) & (rh > rho_k[1] - 1e-6) & (rh < rho_k[NB] + 1e-6)), "y")
    slip = {}
    for name, (sl, ma, nd) in pairs.items():
        if len(sl) == 0 or len(ma) == 0: continue
        _, j = cKDTree(x[ma]).query(x[sl]); mj = ma[j]
        rel = lambda t: d[f"u_{t}"][sl] - d[f"u_{t}"][mj]
        du = rel(4) - rel(3)
        ps, er, et, ey = frame(x[sl]); n_ = er if nd == "rho" else ey
        dn = (du * n_).sum(1); dt = du - dn[:, None] * n_
        # Sign convention: + = opening (slave moves away from master).
        # I0 (B1 outside B0): +er; IO (B1 inside outer CASE): -er; SD (B1 inside +pa/2 CASE): -ey.
        sgn = (1.0 if name == "I0" else -1.0) if profile == "B3 power" else 1.0
        gap = lambda t: (rel(t) * n_).sum(1) * sgn
        s = np.linalg.norm(dt, axis=1)
        slip[name] = {"slip_range_per_cycle_max_um": float(s.max() * 1e6), "slip_range_p95_um": float(np.percentile(s, 95) * 1e6),
                      "slip_amplitude_max_um": float(s.max() / 2 * 1e6), "at_psi_deg": float(np.degrees(ps[np.argmax(s)])),
                      "normal_opening_max_um": {lab: float(gap(t).max() * 1e6) for lab, t in (("I0", 3), ("0.5I0", 4))}}
    r["slip"] = slip
    # ---------- 4. transverse stress in pack (tape normal = rho)
    tr = {}
    for g in BUND:
        m = mask(g); ps, er, et, ey = frame(x[m])
        tr[g] = {}
        for lab, t in (("I0", 3), ("0.5I0", 4)):
            S = T(d[f"s_{g}_{t}"][m]); srr = q(S, er, er); shh = q(S, et, et); syy = q(S, ey, ey)
            tr[g][lab] = {"sigma_rho_max_MPa": float(srr.max() / 1e6), "sigma_rho_min_MPa": float(srr.min() / 1e6),
                          "sigma_rho_tension_p99_MPa": float(np.percentile(srr, 99) / 1e6),
                          "sigma_hoop_max_MPa": float(shh.max() / 1e6), "sigma_y_max_MPa": float(syy.max() / 1e6)}
    r["pack_transverse"] = tr
    # plots
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
    for g in BUND:
        m = mask(g); ps, er, et, ey = frame(x[m])
        for t, c in ((3, "C0"), (4, "C1")):
            ax[0].scatter(np.degrees(ps), q(T(d[f"s_{g}_{t}"][m]), er, er) / 1e6, s=1, c=c)
    ax[0].axhline(0, color="k", lw=.5); ax[0].set_xlabel("psi (deg, 180 = inner leg)"); ax[0].set_ylabel("sigma_rho (MPa)"); ax[0].set_title("pack tape-normal stress: I0 (blue), 0.5 I0 (orange)")
    for g, c in zip(STRUCT, ("C0", "C1", "C2")):
        m = mask(g); S3, S4 = T(d[f"s_{g}_3"][m]), T(d[f"s_{g}_4"][m])
        ax[1].scatter(x[m][:, 2] * 1e3, vm((S4 - S3) / 2) / 1e6, s=1, c=c, label=g)
    ax[1].legend(markerscale=8); ax[1].set_xlabel("z (mm)"); ax[1].set_ylabel("sigma_a (MPa)"); ax[1].set_title("alternating von Mises, 0.5 I0 <-> I0")
    for name, (sl, ma, nd) in pairs.items():
        if len(sl) == 0 or len(ma) == 0: continue
        _, j = cKDTree(x[ma]).query(x[sl]); mj = ma[j]; du = (d["u_4"][sl] - d["u_4"][mj]) - (d["u_3"][sl] - d["u_3"][mj])
        ps, er, et, ey = frame(x[sl]); n_ = er if nd == "rho" else ey; dt = du - (du * n_).sum(1)[:, None] * n_
        ax[2].scatter(np.degrees(ps), np.linalg.norm(dt, axis=1) * 1e6, s=2, label=name)
    ax[2].legend(markerscale=5); ax[2].set_xlabel("psi (deg)"); ax[2].set_ylabel("slip range per cycle (um)"); ax[2].set_title("interface slip per power swing")
    fig.suptitle(f"{display_label}, {TAG}"); fig.tight_layout()
    try:
        fig.savefig(output_dir / f"plot_{TAG}.png", dpi=110)
    finally:
        plt.close(fig)
    return r


def summarize(d, geometry, r, run_dir, profile, display_label):
    R, a, pr, ct, NOSE_HALF_DEG = (geometry[k] for k in ("R", "a", "pr", "ct", "NOSE_HALF_DEG"))
    radius = EXCLUSION_RADIUS[profile]
    x = d["xyz"]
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
    for lab, extra in (("all_nodes", np.ones(len(x), bool)), (f"excluding_nose_end_corner_{round(radius * 1000)}mm", ~((np.abs(x[:, 2] - zn) < radius) & (x[:, 0] < R)))):
        m = d["m_CASE"].astype(bool) & (np.linalg.norm(x - SPRING, axis=1) > radius) & extra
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
      "peak_field": f"{display_label}: selected design.json defines the pack; selected lorentz_info.json records the calculated field"}
    r["lorentz"] = json.loads((run_dir / "lorentz_info.json").read_text()); r["mesh"] = json.loads((run_dir / "b3_stats.json").read_text()); r["design"] = geometry["D"]
    return r


def analyze(run_dir, output_dir, load_geometry, profile, tag="mu0"):
    run_dir = Path(run_dir).resolve(strict=True)
    output_dir = Path(output_dir).resolve()
    validate_output(run_dir, output_dir, analysis=True)
    geometry = load_geometry(run_dir / "design.json")
    display_label = geometry["D"].get("source") or run_dir.name
    with publication(output_dir) as staging:
        with np.load(run_dir / f"out_{tag}.npz") as data:
            result = postprocess(data, geometry, tag, profile, staging, display_label)
            (staging / f"results_{tag}.json").write_text(json.dumps(result, indent=1))
            if tag == "mu0":
                result = summarize(data, geometry, result, run_dir, profile, display_label)
                (staging / "results.json").write_text(json.dumps(result, indent=1))
        (staging / "analysis.json").write_text(json.dumps({"edition": 2, "analysis_profile": profile, "design_source": geometry["D"].get("source"), "run_dir": str(run_dir), "tag": tag}, indent=2))
    return result
