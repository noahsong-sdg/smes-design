"""Loss of designs A and B in space and time, heat flow between the cooling channels, and loss in closed metal shells.

Linear current ramps I0 -> s I0 -> I0, period 2 t, 'duty' part of the time (the cycles are assumed continuous for the temperature).
Local field on a fine grid. Terms, W per m3 of winding:
 hysteresis  2/(3 pi) Jc(B,T) d |dB/dt| of NbTi (1/3 of the wire), d = 10 um, with partial penetration
 strand      (dB/dt)^2 / mu0 2 tau, tau = 5 ms (round wire), all of the wire
 cable       the Rutherford formula of cable.py, Rc = 1 mohm, field perpendicular to the wide face
 stabilizer  solid copper, sides a x b: (dB/dt)^2 / (12 rho) (b^2 for Bz, a^2 for Br) (low-frequency limit; skin depth is printed)
 subdivided  the same copper as coated round strands of diameter ds, transposed, no contact: (dB/dt)^2 ds^2 / (16 rho) [perfect insulation]
             plus the inter-strand coupling of a multi-stage cable: 2 (dB/dt)^2 / mu0 * ntau (ASSUMED 0 / 10 / 100 ms)
Shells: vessel (304L, 10 mm, 4 K), shield (aluminium 3 mm, 60 K), vacuum vessel (304L, 12 mm, 300 K): coupled coaxial loops, no break.
"""

from smes.exploration.files import open_output
import json
import math
import sys
import numpy as np
from scipy.linalg import solve_banded
from smes.exploration import best

MU0, X = best.MU0, best.X

RHO = lambda B: 1.6e-8 / 100 + 5e-11 * B

def fields(d, nf=2304):
    c = X.coil(d["r1"], d["r2"], -d["h"], d["h"], d["NI"], nf); pr, pz, Br, Bz = X.winding_field([c], c); sh = (c["nr"] + 1, c["nz"] + 1); q = [v.reshape(sh) for v in (pr, pz, Br, Bz)]
    mid = lambda a: .25 * (a[1:, 1:] + a[1:, :-1] + a[:-1, 1:] + a[:-1, :-1]); pr, pz, Br, Bz = map(mid, q); return pr, pz, Br, Bz, d["area"] / pr.size

def terms(d, T=4.2, ds=.8e-3, ntau=(0, .01, .1), Br_wide=True):
    pr, pz, Br, Bz, cell = fields(d); dV = 2 * math.pi * pr * cell; B = np.hypot(Br, Bz); g = (1 - d["s"]) / d["t"]; Bd = g * B; fw, fc = d["Nt"] * d["Ac"] / d["area"], d["Nt"] * d["Acu"] / d["area"]
    tc = 9.2 * np.maximum(1 - B / 14.5, .05) ** .59; jc = 5700e6 * np.maximum(1 - B / 10.5, .05) * np.maximum((tc - T) / (tc - 4.2), .02); Bm = .5 * (1 - d["s"]) * B; df = 10e-6; bp = MU0 * jc * df / math.pi; x = np.minimum(Bm / bp, 1)
    out = {}; out["hysteresis"] = fw / 3 * 2 / (3 * math.pi) * jc * df * Bd * np.where(x < 1, x ** 2, 1); out["strand"] = fw * Bd ** 2 / MU0 * 2 * 5e-3
    N = math.ceil(d["Ac"] / (math.pi * .8e-3 ** 2 / 4)); w = N * .42e-3; out["cable"] = fw * Bd ** 2 / 1e-3 / 120 * (w / 2 / .75e-3) * N * (N - 1) * .1
    a = math.sqrt(d["Acu"]); out["stabilizer_solid"] = fc * Bd ** 2 * a * a / (12 * RHO(B)); out["stabilizer_strands"] = fc * Bd ** 2 * ds ** 2 / (16 * RHO(B))
    for nt in ntau: out["cu_coupling_%g_ms" % (nt * 1e3)] = fc * 2 * Bd ** 2 / MU0 * nt
    skin = math.sqrt(RHO(d["B"]) / (math.pi * d["f"] * MU0))
    return pr, pz, B, dV, out, dict(dBdt_max=float(Bd.max()), copper_side_mm=a * 1e3, skin_mm=skin * 1e3, strands=N)

def shells(d):
    """Sinusoidal equivalent: each shell is split into coaxial loops; V = -M dI/dt; loss = I^2 R, rms over the ramps (square-wave dI/dt)."""
    c = X.coil(d["r1"], d["r2"], -d["h"], d["h"], 1.0, 400); out = {}
    for nm, g, th, rho in (("vessel_4K", .06, .010, 5.0e-7), ("shield_60K", .12, .003, 3e-9), ("vacuum_300K", .20, .012, 7.2e-7)):
        ri, ro, H = max(d["r1"] - g, .1), d["r2"] + g, d["h"] + g; n = 24; z = (np.arange(n) + .5) / n * 2 * H - H; rr = ri + (np.arange(8) + .5) / 8 * (ro - ri)
        R = np.r_[np.full(n, ri), np.full(n, ro), rr, rr]; Z = np.r_[z, z, np.full(8, H), np.full(8, -H)]; l = np.r_[np.full(2 * n, 2 * H / n), np.full(16, (ro - ri) / 8)]
        Mc = np.array([np.sum(c["w"] * X._mutual(c["r"], r, c["z"] - zz)) for r, zz in zip(R, Z)]) * d["Nt"]; A, B_ = np.meshgrid(R, R, indexing="ij"); Ms = X._mutual(A, B_, Z[:, None] - Z[None, :]); np.fill_diagonal(Ms, MU0 * R * (np.log(8 * R / (.2235 * (l + th))) - 2)); Rs = np.diag(rho * 2 * math.pi * R / (th * l))
        dI = d["I"] * (1 - d["s"]) / d["t"]; P = 0                                # Fourier series of the square wave dI/dt
        for k in range(1, 40, 2):
            w = 2 * math.pi * k * d["f"]; V = 4 / (math.pi * k) * dI * Mc; i = np.linalg.solve(Rs + 1j * w * Ms, V); P += .5 * float((abs(i) ** 2 * np.diag(Rs)).sum())
        out[nm] = P * d["duty"]
    return out

def temperature(d, q, k=.05, nc=None):
    """1D slab between channels (worst axial row), period mean; channel surface at 4.2 K. Returns the largest rise and channel count."""
    t = (d["r2"] - d["r1"]) / ((nc or d["lay"]) + 1); return float(q.max()) * t * t / (8 * k)

def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "duty_map_same_strict.json"
    R = {}
    for n in "AB":
        d = best.design(n, src); pr, pz, B, dV, o, info = terms(d); W = {k: float((v * dV).sum()) * d["duty"] for k, v in o.items()}; sh = shells(d)
        W2 = {k: float((v * dV).sum()) * d["duty"] for k, v in terms(d)[4].items()}
        r = dict(info=info, duty=d["duty"], model_W=d["Wac"], terms_W=W, shells_W=sh, layers=d["lay"]); base = sum(W[k] for k in ("hysteresis", "strand", "cable")); r["superconductor_total_W"] = base; r["as_drawn_total_W"] = base + W["stabilizer_solid"]
        for nt in ("0", "10", "100"): r["strands_total_W_ntau_%s" % nt] = base + W["stabilizer_strands"] + W["cu_coupling_%s_ms" % nt]
        tc = 9.2 * (1 - B / 14.5) ** .59; tcs = 4.2 + .3 * (tc - 4.2)
        for nm, keys in (("sc_only", ("hysteresis", "strand", "cable")), ("solid", ("hysteresis", "strand", "cable", "stabilizer_solid")), ("strands_0", ("hysteresis", "strand", "cable", "stabilizer_strands")), ("strands_10ms", ("hysteresis", "strand", "cable", "stabilizer_strands", "cu_coupling_10_ms"))):
            q = sum(o[k] for k in keys); dT = temperature(d, q); r["T_" + nm] = dict(q_max=float(q.max()), q_mean=float((q * dV).sum() / dV.sum()), rise_K=dT, margin_K=float((tcs - 4.2 - q * ((d["r2"] - d["r1"]) / (d["lay"] + 1)) ** 2 / .4).min()))
        R[n] = r; print(n, json.dumps(r, indent=1))
    json.dump(R, open_output("best_loss.json", "w"), indent=1)

if __name__ == '__main__':
    main()
