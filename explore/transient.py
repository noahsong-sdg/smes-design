"""One transient: power command -> chopper -> magnet current -> AC loss -> 1D heat flow in the winding -> cryocooler.

Design: the fine-grid NbTi CFRP solenoid of compete.json, on the 1,200 s AI trace. The pack conductivity is ASSUMED: 0.02, 0.05 and
0.2 W/m/K at 4.2 K across the turns (epoxy, filled epoxy, filled epoxy with copper drain sheets).
"""
import json, math
import numpy as np
import solfast as S
A, C, M, X = S.A, S.C, S.M, S.X
d = C.duty(.2)
from pathlib import Path
from scipy.optimize import differential_evolution
F = Path("transient_design.json")
if F.exists(): xx = json.loads(F.read_text())
else:      # optimised again with the corrected loss (compete.json is from before the correction)
    def obj(v, nf=64): return C.penalised(A.units_rollup(A.evaluate_solenoid(dict(zip([q[0] for q in A.SOL_VARS], v)), d, "NbTi_4K", "cfrp", nf=nf)))
    w = min((differential_evolution(obj, [q[1:] for q in A.SOL_VARS], seed=sd, maxiter=70, popsize=10, polish=False, tol=1e-6) for sd in (1, 2)), key=lambda q: q.fun)
    xx = dict(zip([q[0] for q in A.SOL_VARS], map(float, w.x))); F.write_text(json.dumps(xx))
r = A.units_rollup(A.evaluate_solenoid(xx, d, "NbTi_4K", "cfrp", nf=576)); r1, r2 = r["dims_m"][0][:2]; h = r["dims_m"][0][3]
print({k: r[k] for k in ("tco_musd", "feasible", "ac_loss_W", "E_MJ", "B_peak_T", "s_min", "dims_m")}, r["constraints"])
E0, s, I0, V = r["E_MJ"] * 1e6, xx["s_min"], xx["I_kA"] * 1e3, xx["V_kV"] * 1e3; L = 2 * E0 / I0 ** 2
dt = .01; e = d["d"]["_e"]; st = int(dt * C.AS.FS); P = d["d"]["_Ps"][::st]; n = P.size
# circuit: duty-cycle control of the chopper; loss from the device drop (the store supplies it, a slow trim returns the mean energy)
E = np.empty(n); I = np.empty(n); Pd = np.empty(n); Ec = E0 * s * s + (d["E_u"] - (e.max() - e.min())) / 2 + (e[0] - e.min()); E_ref = Ec; trim = 0.0
for k in range(n):
    i = math.sqrt(2 * Ec / L); want = P[k] + 6 * i - trim; v = max(-V, min(V, want / i)); Pd[k] = v * i - 6 * i + trim; Ec -= v * i * dt
    trim = .002 * (E_ref + (e[min(k * st, e.size - 1)] - e[0]) - Ec) * 0 + 6 * i; E[k] = Ec; I[k] = i
err = np.abs(Pd - P).max() / d["P"]
# field scale by radius: |B| on the midplane, linear in current
nr = 60; rr = np.linspace(r1, r2, nr); c = X.coil(r1, r2, -h, h, r["NI_MA"] * 1e6, 2304); Br, Bz = X.field([c], rr + 1e-4, np.full(nr, 1e-4)); B0 = np.maximum(np.hypot(Br, Bz), .3)
dBdt = np.abs(np.gradient(I, dt))[:, None] / I0 * B0[None, :]
fc = r["cond_m3"] / (math.pi * (r2 ** 2 - r1 ** 2) * 2 * h)                           # conductor part of the pack
jc = lambda B: 5700e6 * np.maximum(1 - B / 10.5, .05)
qh = fc * 2 / (3 * math.pi) * jc(B0)[None, :] * 10e-6 * dBdt / 3
q = fc * (2 / (3 * math.pi) * jc(B0)[None, :] * 10e-6 * dBdt / 3 + dBdt ** 2 / M.MU0 * 2 * 5e-3)         # W/m3: hysteresis + coupling (tau 5 ms)
cp = lambda T: 8000 * (.011 * T + .0075 * T ** 3 / 8) * 1.0                          # J/m3/K, ASSUMED metal + epoxy pack (about 0.1 J/kg/K at 4 K)
Tcs = lambda B, f: 4.2 + (1 - f) * (9.2 * (1 - B / 14.5) ** .59 - 4.2)
vol = lambda q: float((q.mean(0) * np.gradient(rr) * 2 * math.pi * rr * 2 * h).sum())
out = dict(design=xx, tco=r['tco_musd'], hysteresis_W=vol(qh), power_error=float(err), AC_mean_W=float((q.mean(0) * np.gradient(rr) * 2 * math.pi * rr * 2 * h).sum()), model_AC_W=r["ac_loss_W"], Q_cold_W=r["Q_cold_W"], L_H=L, V_needed_max=float(np.abs(P / I).max()), V=V, cases=[])
from scipy.linalg import solve_banded
for k in (.02, .05, .2):
    for sides in (1, 2):
        T = np.full(nr, 4.2); dr = rr[1] - rr[0]; D = 10; Tm = 0; H = []
        for rep in range(6):                                           # repeat the trace until the profile is periodic
            for j in range(0, n, D):
                qm = q[j:j + D].mean(0); a = k / dr ** 2 * (D * dt) / cp(T); ab = np.zeros((3, nr)); ab[1] = 1 + 2 * a; ab[0, 1:] = -a[:-1]; ab[2, :-1] = -a[1:]
                b = T + qm * D * dt / cp(T); ab[1, -1] = 1; ab[2, -2] = 0; b[-1] = 4.2
                if sides == 2: ab[1, 0] = 1; ab[0, 1] = 0; b[0] = 4.2
                else: ab[0, 1] = -2 * a[0]
                T = solve_banded((1, 1), ab, b)
                if rep == 5: Tm = max(Tm, T.max()); H.append(T.max())
        margin = float((Tcs(B0, A.LOAD_FRAC * np.ones(nr)) - T).min())
        out["cases"].append(dict(k=k, cooled_sides=sides, T_max=float(Tm), rise=float(Tm - 4.2), min_margin_K=margin)); print(out["cases"][-1])
# number of 4.2 K cooling layers in the pack for a rise of 0.25 K (slab, mean heat of the worst 60 s)
qw = np.convolve(q.mean(1), np.ones(6000) / 6000, mode="valid").max()
out["layers_for_0.25K"] = {k: math.ceil((r2 - r1) / math.sqrt(8 * k * .25 / qw)) + 1 for k in (.02, .05, .2)}; out["q_worst_60s_W_m3"] = float(qw)
print({k: v for k, v in out.items() if k != "cases"}); json.dump(out, open("transient.json", "w"), indent=1)
