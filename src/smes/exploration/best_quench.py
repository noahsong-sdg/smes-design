"""3D quench network: turns x turns x length, current sharing, conduction along the copper and through the turn insulation, detection, dump.

Block of n x n turns, one turn length each; the end of a turn joins the next turn in the layer. The copper carries heat along the turn
(Wiedemann-Franz with RRR 100 and magnetoresistance). Insulation between turns: 0.5 mm, k = 0.05 W/m/K (ASSUMED). Heat capacity: copper only
(conservative). Start: 0.5 m of the centre turn at 10 K. Cases: 'lost' = no helium (adiabatic); 'bath' = half of the perimeter wet:
nucleate boiling to 3 kW/m2 (ASSUMED recovery limit), then film boiling, 250 W/m2/K.
Detection: resistive voltage > 1e-4 x coil voltage (ASSUMED bridge balance), then 0.1 s of validation and 0.05 s of switch time. Dump: resistor R = V/I0.
"""

from smes.exploration.files import open_output
import json
import math
import sys
import numpy as np
from smes.exploration import best
from smes.integrated.model import _cp_cu

rhoT = lambda T, B: 1.6e-10 + 5e-11 * B + np.where(T > 12, 1.171e-17 * T ** 4.49 / (1 + 1.171e-17 * 3.841e10 * T ** 3.35 * np.exp(-(50 / T) ** 6.428)), 0)

def run(d, n=7, dx=.05, helium="lost", thr=None, t_end=400., B=None, det=.15, zone=.5, T0=10., stop=False):
    I0, A, B = d["I"], d["Acu"] + d["Ac"] * 2 / 3, d["B"] if B is None else B; thr = 1e-4 * d["V"] if thr is None else thr; nx = int(d["L"] / dx); a = math.sqrt(d["Acu"]); dx = d["L"] / nx
    tc = 9.2 * (1 - B / 14.5) ** .59; tcs = 4.2 + .3 * (tc - 4.2); T = np.full((n, n, nx), 4.2); c = n // 2; k0 = int(zone / dx / 2); T[c, c, nx // 2 - k0:nx // 2 + k0 + 1] = T0
    Gt = .05 * a / .5e-3 * dx; I, t, t_det, Vr = I0, 0., None, 0.; vel = None; hist = []; Tmax = 0; LH = d["L_H"]; R = d["V"] / I0; ln = []; nxt = .0; tau_d = det; Td = None; flux = d["duty_bath"] if "duty_bath" in d else None
    while t < t_end:
        cp = np.maximum(_cp_cu(np.maximum(T, 4.0)), .08) * 8960 * A * dx; rho = rhoT(T, B); share = np.clip((T - (tc - (tc - tcs) * I / I0)) / np.maximum((tc - tcs) * I / I0, 1e-9), 0, 1) * 1.; q = share * I * I * rho / A * dx; k = 2.45e-8 * np.maximum(T, 4.2) / rho
        kf = .5 * (k + np.roll(k, -1, 2)) * A / dx; line = T.copy(); dTn = np.roll(T, -1, 2) - T; dTn[..., -1] = np.r_["0", (np.roll(T, -1, 1)[..., 0] - T[..., -1])[None]][0]; fl = kf * dTn; fl[:, -1, -1] = 0
        net = fl.copy(); net[..., 1:] -= fl[..., :-1]; net[:, 1:, 0] -= fl[:, :-1, -1]
        for ax in (0, 1):
            D = np.diff(T, axis=ax) * Gt; s1 = [slice(None)] * 3; s2 = list(s1); s1[ax] = slice(0, -1); s2[ax] = slice(1, None); net[tuple(s1)] += D; net[tuple(s2)] -= D
        if helium == "bath": dT = T - 4.2; net -= np.where(dT < .6, np.minimum(3000., 5000. * dT), 250. * dT + 0) * 2 * a * dx
        dt = min(.2, .35 * float((cp / (2 * k * A / dx + 4 * Gt + q / np.maximum(T, 4.2) + (1e4 if 0 else 0) * a * dx)).min())); dt = min(dt, .05 * float((cp / np.maximum(np.abs(net + q), 1e-9) * np.maximum(T, 4.2)).min()) + 1e-5)
        if helium == "bath": dt = min(dt, .3 * float((cp / (5000 * 2 * a * dx)).min()))
        T = np.maximum(T + dt * (q + net) / cp, 4.2); t += dt; Vr = float((q / I).sum()); Tm = float(T.max()); Tmax = max(Tmax, Tm); hist.append((t, I, Vr, Tm))
        if vel is None: ln.append((t, float((T[c, c] > tcs).sum() * dx)))
        if t_det is None and Vr > thr: t_det = t; Td = Tm
        if t_det is not None and t > t_det + tau_d: I += dt * -(R * I + Vr) / LH
        if Tm < tcs and t > .01: break
        if I < .02 * I0 or Tm > 600 or (stop and t_det is not None and t > t_det + tau_d): break
    l = np.array([q for q in ln if 2 * zone < q[1] < .8 * d["L"]]); v = float(np.polyfit(l[:, 0], l[:, 1], 1)[0] / 2) if len(l) > 5 else 0.; Cp = 8960 * float(_cp_cu(np.array([.5 * (tcs + tc)]))[0]); Ts = .5 * (tcs + tc)
    J = I0 / A; va = J / Cp * math.sqrt(2.45e-8 * Ts / (Ts - 4.2)); s = hist[:: max(1, len(hist) // 200)]
    return dict(helium=helium, n=n, dx=dx, thr_V=thr, t_detect=t_det, T_at_detect=Td, T_hot=Tmax, t_end=t, recovered=bool(Tm < tcs), V_res_max=max(q[2] for q in hist), speed_m_s=v, speed_formula=va, I_end=I / I0, J_A_mm2=J / 1e6, tau_dump=LH / R, hist=s)

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "duty_map_same_strict.json"
    out = {}
    for nm in "AB":
        d = best.design(nm, src); out[nm] = []
        for kw in (dict(), dict(dx=.025), dict(n=9), dict(thr=.1 * 1e-4 * d["V"]), dict(thr=10e-4 * d["V"]), dict(B=.5), dict(helium="bath"), dict(helium="bath", zone=2., T0=20.)):
            r = run(d, **kw); out[nm].append(r); print(nm, kw, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k != "hist"}, flush=True)
    json.dump(out, open_output("best_quench.json", "w"))

if __name__ == '__main__':
    main()
