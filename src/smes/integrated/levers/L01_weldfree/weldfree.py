"""Lever L01: take welds out of the cyclic load path. Wraps integrated/model.py read-only.

The weld check (IIW FAT90) is replaced by architecture-specific fatigue checks, and joint mass is added:

  ring_rt    forged/rolled ring coil case (channel machined from a seamless ring), cover plate bolted on the side that
             carries no in-plane Lorentz load; inner legs wedged in compression on a forged bucking cylinder; outer shear
             panels bolted. Base-metal fatigue from the ANL room-temperature austenitic mean curve with NO cryogenic credit.
  ring_cryo  same hardware, cryogenic credit: RT curve scaled by the 4 K / 293 K UTS ratio of 316LN (1690/715).
  segmented  case in two half-rings joined by preloaded bolted flanges carrying the full hoop membrane force
             (no forging size limit). Base metal as ring_cryo plus bolt fatigue (EN 1993-1-9 detail 50).

  python integrated/levers/L01_weldfree/weldfree.py      -> results.json (+ log)
"""
from smes.integrated.parameters import DEFAULTS
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution

HERE = evidence_dir("L01_weldfree")
from smes.integrated import model as M  # noqa: E402

warnings.filterwarnings("ignore")

# ------------------------------------------------ base metal 316LN S-N
# ANL / NUREG/CR-6909 (Chopra 2007) mean air curve, austenitic SS at RT, fully reversed strain control:
#   ln N = 6.891 - 1.920 ln(eps_a[%] - 0.112)
E_RT = 195e3                       # MPa, 316 at RT
UTS_RT, UTS_4K = 715.0, 1690.0     # MPa, 316LN, Tobler/Nishimura/Yamamoto NIFS-430 (1996) Table 3
CRYO_SCALE = UTS_4K / UTS_RT       # NIFS-430 s.12.1: cryo S-N curves shift up ~ in proportion to strength (YS ratio 3.06; UTS ratio used, lower)
KF = 1.5                           # ASSUMED fatigue notch factor on the p99 von Mises (machined fillet, Peterson Kt ~1.6, q ~0.9)
SF_STRESS, SF_LIFE = 2.0, 20.0     # ITER / NHMFL CICC practice (Toplosky et al.): 2 on stress or 20 on life, whichever governs


def anl_sa(N):
    """Mean fully reversed stress amplitude (MPa) at N cycles, RT."""
    eps = 0.112 + math.exp((6.891 - math.log(N)) / 1.920)
    return eps / 100 * E_RT


def base_allow_amp(N, cryo):
    """Design fully reversed amplitude (MPa): min(mean/2, mean at 20N)."""
    sc = CRYO_SCALE if cryo else 1.0
    return sc * min(anl_sa(N) / SF_STRESS, anl_sa(SF_LIFE * N))


def base_sf(sigma_max, s, N, cryo, kf=KF):
    """Goodman safety factor on the local stress for a cycle sigma_max*s^2 -> sigma_max (R = s^2)."""
    smax = kf * sigma_max; smin = smax * s * s
    sa, sm = (smax - smin) / 2, (smax + smin) / 2
    uts = UTS_4K if cryo else UTS_RT
    Se = base_allow_amp(N, cryo)
    return 1.0 / (sa / Se + sm / uts)          # Goodman: sa/Se + sm/UTS = 1/SF


# ------------------------------------------------ bolts
# EN 1993-1-9 Table 8.1, bolts in tension: detail category 50 (Delta sigma at 2e6), m=3 to 5e6, m=5 to 1e8 cut-off,
# size factor (30/d)^0.25 for d > 30 mm. Partial factor gamma_Mf 1.15 (safe life, low consequence) - ASSUMED choice.
# No cryogenic credit (ASSUMED, conservative). Joint load factor Phi_n 0.25 (VDI 2230 typical 0.1-0.3, ASSUMED).
DSIG_C, GAMMA_MF, PHI_N = 50.0, 1.15, 0.25
BOLT_RP02 = 1034.0                 # MPa, Inconel 718 bolts, AMS 5662 min RT yield (4 K higher, not credited)
BOLT_D = 0.024                     # m, M24, ASSUMED
A_S = 353e-6                       # m^2, M24 tensile stress area (ISO 898-1)
RHO_BOLT = 8190.0                  # Inconel 718


def bolt_allow_range(N, d=BOLT_D):
    ks = min(1.0, (0.030 / d) ** 0.25)
    dD = 0.737 * DSIG_C                                  # 5e6 constant-amplitude limit
    if N <= 5e6:
        r = DSIG_C * (2e6 / N) ** (1 / 3)
    else:
        r = dD * (5e6 / min(N, 1e8)) ** (1 / 5)
    return ks * r / GAMMA_MF


# ------------------------------------------------ joint mass
def joint_mass(r, x, arch, N, s):
    """Extra kg for flanges/lips/bolts, and the bolt fatigue SF (inf when bolts are not in the cyclic path)."""
    a, n = r["a_m"], int(round(x["n"])); t = x["t_case_mm"] / 1e3
    pr, pa = r["pack_mm"][0] / 1e3, r["pack_mm"][1] / 1e3
    sigma = r["case_sigma_MPa"]
    case_xs = (pr + 2 * t) * (pa + 2 * t) - pr * pa
    d = BOLT_D
    if arch.startswith("ring"):
        # cover plate on one broad face: two seams of length 2 pi a per coil, lip 2.5 d wide x t thick each side,
        # through bolts at 5 d pitch (bolt + nut + washer ~ shank length 2t + 2d). Bolt d scales with t (>= M8).
        db = max(0.008, min(d, 0.6 * t))
        seam = 2 * 2 * math.pi * a * n
        lip = seam * 2.5 * db * t * M.RHO_SS
        bolts = seam / (5 * db) * math.pi / 4 * db**2 * (2 * t + 2 * db) * RHO_BOLT
        # cover bolts: ASSUMED 10 % of the case cyclic force leaks into the cover seam (out-of-plane / shear lag)
        F = 0.10 * sigma * 1e6 * case_xs
        n_b = 2 * math.pi * a / (5 * db) * 2                 # per coil, both seams
        As = 0.78 * math.pi / 4 * db**2
        dsb = PHI_N * F * (1 - s * s) / (n_b * As) / 1e6 * 2  # x2: crude local peaking along the seam (ASSUMED)
        bolt_sf = bolt_allow_range(N, db) / max(dsb, 1e-9)
        # intercoil (other half of the x2 structure): bolted shear panels / keys, ASSUMED +10 % of that half
        inter = 0.10 * (r["struct_t"] * 1e3 / 2)
        return lip + bolts + inter, bolt_sf
    # segmented: 2 joints per coil, each carrying the full membrane force sigma_m * case_xs (sigma_m = p99, conservative)
    F = sigma * 1e6 * case_xs
    dF = F * (1 - s * s)
    As_fat = PHI_N * dF / (bolt_allow_range(N, d) * 1e6)
    As_stat = (F * (1 - PHI_N) + 0.2 * F) / (0.7 * BOLT_RP02 * 1e6)     # no separation, 20 % residual clamp
    n_b = max(As_fat, As_stat) / A_S
    perim = 2 * (pr + pa + 4 * t)
    # flange: each bolt needs a (3.5 d)^2 footprint, flange plate thickness 1.2 d on each side of the joint
    flange = n_b * (3.5 * d) ** 2 * 2 * 1.2 * d * M.RHO_SS
    bolts = n_b * math.pi / 4 * d**2 * (2 * 1.2 * d + 2 * d) * RHO_BOLT
    per_coil = 2 * (flange + bolts)                   # (n_b * 3.5 d / perim = bolt rows needed; not constrained)
    inter = 0.10 * (r["struct_t"] * 1e3 / 2)
    return per_coil * n + inter, (bolt_allow_range(N, d) / (PHI_N * dF / (n_b * A_S) / 1e6)) if n_b else math.inf


def evaluate(x, app, arch, *, settings=DEFAULTS, kf=KF, joint=None):
    r = M.evaluate(x, app, settings=settings)
    A = M.APPS[app]; s = A["s_min"]; N = A["cycles_per_yr"] * A["years"]
    con = dict(r["constraints"])
    if arch == "baseline":
        return r
    con.pop("weld_fatigue")
    cryo = arch != "ring_rt"
    con["base_fatigue"] = base_sf(r["case_sigma_MPa"], s, N, cryo, kf=kf) - 1
    dm, bsf = (joint_mass if joint is None else joint)(r, {**M.DEFAULT, **x}, arch, N, s)
    con["bolt_fatigue"] = min(bsf, 10.0) - 1
    out = dict(r); out["constraints"] = con
    out["joint_t"] = dm / 1e3
    out["struct_t"] = r["struct_t"] + dm / 1e3
    out["mass_t"] = r["mass_t"] + dm / 1e3
    out["base_sf"] = con["base_fatigue"] + 1; out["bolt_sf"] = bsf
    out["feasible"] = all(v >= 0 for v in con.values())
    return out


VARS = [("I_kA", 2, 40), ("B_nom_T", 1.0, 8.0), ("k", 2.0, 4.0), ("n", 12, 24), ("aspect", 1.0, 30.0),
        ("A_cu_mm2", 0, 60), ("A_fill_mm2", 0, 150), ("t_case_mm", 5, 60), ("n_sect", 1, 36), ("V_kV", 0.5, 5.0), ("n_fil", 1, 60)]
BOUNDS = [(lo, hi) for _, lo, hi in VARS]


def objective(r):                                    # same as optimize.py for mass apps
    return r["mass_t"] + 2.0 * r["volume_m3"]


def f(v, app, arch, kf=KF, settings=DEFAULTS, joint=None):
    x = {nm: val for (nm, _, _), val in zip(VARS, v)}; x["detect"] = "cowound"
    try:
        r = evaluate(x, app, arch, kf=kf, settings=settings, joint=joint)
    except (ValueError, ZeroDivisionError, OverflowError):
        return 1e9
    o = objective(r)
    if not math.isfinite(o):
        return 1e9
    viol = sum(max(0.0, -c) for c in r["constraints"].values())
    return o * (1 + 20 * viol) + 10 * viol


def run(app, arch, seed=1, *, kf=KF, settings=DEFAULTS, joint=None):
    res = differential_evolution(f, BOUNDS, args=(app, arch, kf, settings, joint), seed=seed, maxiter=150, popsize=20, tol=1e-7, polish=False)
    x = {nm: float(val) for (nm, _, _), val in zip(VARS, res.x)}; x["detect"] = "cowound"
    r = evaluate(x, app, arch, kf=kf, settings=settings, joint=joint)
    E = M.APPS[app]["E_usable_MJ"]
    keep = ["E_MJ", "a_m", "B_peak_T", "case_sigma_MPa", "struct_t", "joint_t", "mass_t", "volume_m3", "base_sf", "bolt_sf",
            "weld_sf", "capex_musd", "tco_musd"]
    rec = {"x": x, "objective": objective(r), "feasible": r["feasible"], "kJ_per_kg": E * 1e3 / (r["mass_t"] * 1e3),
           "struct_frac": r["struct_t"] / r["mass_t"], "constraints": {k: float(v) for k, v in r["constraints"].items()},
           **{k: float(r[k]) for k in keep if k in r}}
    binding = min(rec["constraints"], key=rec["constraints"].get)
    rec["binding"] = binding
    print(f"{app:11s} {arch:10s} mass {r['mass_t']:6.2f} t  {rec['kJ_per_kg']:.2f} kJ/kg  struct {r['struct_t']:5.2f} t "
          f"sigma {r['case_sigma_MPa']:5.0f} MPa  Bpk {r['B_peak_T']:.1f} T feas {r['feasible']} binding {binding}", flush=True)
    return rec


if __name__ == "__main__":
    for N in (5e6, 5e7):
        print(f"N={N:.0e}: ANL RT mean amp {anl_sa(N):.0f} MPa, design amp RT {base_allow_amp(N, False):.0f} / cryo "
              f"{base_allow_amp(N, True):.0f} MPa; IIW FAT90 range {M.iiw_allow(N):.1f} MPa; bolt range {bolt_allow_range(N):.1f} MPa")
    out = {}
    archs = sys.argv[2:] if len(sys.argv) > 2 else ["baseline", "ring_rt", "ring_cryo", "segmented"]
    apps = [sys.argv[1]] if len(sys.argv) > 1 and sys.argv[1] != "all" else ["navy_pulse", "orbital_dc"]
    for app in apps:
        for arch in archs:
            out[f"{app}/{arch}"] = run(app, arch)
    P = HERE / "results.json"
    prev = json.loads(P.read_text()) if P.exists() else {}
    output_path(Path(P).name).write_text(json.dumps({**prev, **out}, indent=1))
