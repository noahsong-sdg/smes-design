"""Lever 2: force-balanced (helical) coil vs toroid, membrane-shell virial factor Q, navy_pulse sizing.

Pre-registered kill criterion (written before running, also in RESULTS.md):
  KILL if  (a) Q_FBC >= 0.5 * Q_TF  with both computed by the same shell method at the navy aspect ratio, OR
           (b) the navy_pulse system kJ/kg (usable 10 MJ / total mass), using the same stress limit that binds the
               baseline (weld fatigue, ~88 MPa peak) and charging the extra conductor, is < 2x baseline (2.2 kJ/kg).

Method
  1. magpylib filament model: K identical helical filaments theta = N*phi + 2*pi*j/K on a torus (R = A*a), current I.
     Toroidal current Iphi = K*I, poloidal current Itheta = N*K*I  (pitch N = Itheta/Iphi, Tsutsui MT18 notation).
  2. B just inside and just outside the shell on meridians -> magnetic pressure p = (|B_in|^2 - |B_out|^2)/2mu0.
  3. Membrane solution of an axisymmetric toroidal shell under p (Tsutsui et al., MT18 2003 poster, "Toroidal effect"):
        u(r) = a * int_R^r r' p dr',   T_theta = u / ((r-R) r),   T_phi = a r p/(r-R) - u/(r-R)^2
     Check: int (T_theta + T_phi) dA must equal the stored energy U (virial theorem).
  4. Q = (sigma_allow * V_struct) / U for three structure rules:
        Q_tresca : isotropic steel shell, thickness tailored to max(|Tt|,|Tp|,|Tt-Tp|) locally
        Q_uni    : uniaxial members per direction (tape/rod-like), tailored: |Tt| + |Tp|
        Q_flat   : isotropic shell of uniform thickness (max Tresca * area)
  5. Scale to navy_pulse: E = 13.37 MJ installed, conductor peak field 10.31 T (baseline evaluate()).
"""
from smes.paths import PROJECT_ROOT
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
import sys
from pathlib import Path

import magpylib as magpy
import numpy as np

HERE = evidence_dir("L02_forcebalanced")
from smes.integrated import model                                        # read-only

MU0 = 4e-7 * math.pi


def analytic_sigma(A, N):
    """Large-aspect thin-shell normalised stress integrals (Tsutsui MT18): (s_theta, s_phi)."""
    L = math.log(8 * A)
    den = N**2 / 2 + A**2 * L - 2 * A**2
    sp = (A**2 * L - A**2 - N**2 / 2) / den
    return 1 - sp, sp


def N_fbc(A):   # <sigma_phi> = 0 (no net major-radius force)
    return math.sqrt(2 * A**2 * (math.log(8 * A) - 1))


def N_vlc(A):   # <sigma_phi> = <sigma_theta> = 1/2
    return math.sqrt(2 / 3 * A**2 * math.log(8 * A))


def shell(A, N, K=160, pts_turn=72, a=1.0, I=1.0, n_theta=240, d=0.035, n_mer=4):
    """Filament model on unit-minor-radius torus. N=None -> pure TF (poloidal rings, no toroidal current)."""
    R = A * a
    srcs = []
    if N is None:      # pure toroidal-field shell: K*M poloidal rings
        M = 6 * K
        th = np.linspace(0, 2 * np.pi, 97)
        for m in range(M):
            ph = 2 * np.pi * (m + 0.5) / M
            v = np.c_[(R + a * np.cos(th)) * np.cos(ph), (R + a * np.cos(th)) * np.sin(ph), a * np.sin(th)]
            srcs.append(magpy.current.Polyline(current=I, vertices=v))
        Ith, Iph = M * I, 0.0
    else:
        npts = int(pts_turn * max(N, 1)) + 1
        ph = np.linspace(0, 2 * np.pi, npts)
        for j in range(K):
            th = N * ph + 2 * np.pi * j / K
            v = np.c_[(R + a * np.cos(th)) * np.cos(ph), (R + a * np.cos(th)) * np.sin(ph), a * np.sin(th)]
            srcs.append(magpy.current.Polyline(current=I, vertices=v))
        Ith, Iph = N * K * I, K * I
    groups = [magpy.Collection(*srcs[i:i + 12]) for i in range(0, len(srcs), 12)]
    getB = lambda obs: sum(g.getB(obs) for g in groups)
    # cell-centred meridian grid starting just past the top crown, running through the inner equator
    th = np.pi / 2 + (np.arange(n_theta) + 0.5) / n_theta * 2 * np.pi
    r = R + a * np.cos(th)
    Kth = Ith / (2 * np.pi * r); Kph = Iph / (2 * np.pi * a)
    F = np.zeros((n_theta, 3)); Bpk = 0.0; Bn_rel = 0.0
    for k in range(n_mer):   # average a few meridians to wash out filament ripple
        ph0 = 2 * np.pi * (k + 0.37) / (n_mer * K * max(N or 1, 1))
        rh = np.array([np.cos(ph0), np.sin(ph0), 0.0]); fh = np.array([-np.sin(ph0), np.cos(ph0), 0.0])
        zh = np.array([0.0, 0.0, 1.0])
        nrm = np.outer(np.cos(th), rh) + np.outer(np.sin(th), zh)
        tan = np.outer(-np.sin(th), rh) + np.outer(np.cos(th), zh)
        ctr = np.outer(r, rh) + np.outer(a * np.sin(th), zh)
        Bi = getB(ctr - d * a * nrm); Bo = getB(ctr + d * a * nrm)
        Bpk = max(Bpk, np.linalg.norm(Bi, axis=1).max(), np.linalg.norm(Bo, axis=1).max())
        Bn_rel = max(Bn_rel, np.abs(np.sum(Bo * nrm, 1)).max() / np.linalg.norm(Bo, axis=1).max())
        Kv = Kth[:, None] * tan + Kph * fh[None, :]
        f = np.cross(Kv, 0.5 * (Bi + Bo))                          # N/m^2 on the current sheet
        F += np.c_[f @ rh, f @ zh, f @ fh] / n_mer                  # (f_rho, f_z, f_phi)
    fr, fz, fp = F.T
    ds = a * 2 * np.pi / n_theta
    dA = 2 * np.pi * r * ds
    U_vir = np.sum((r * fr + a * np.sin(th) * fz) * dA)
    # meridional resultant: r N_s cos(th) = -int_crown r f_z ds, restarted at each crown
    S = np.zeros(n_theta); half = th < 1.5 * np.pi
    for m in (half, ~half):
        g = -r[m] * fz[m] * ds
        S[m] = np.cumsum(g) - 0.5 * g
    closure = abs(S[half][-1]) / np.abs(S).max()
    c = np.cos(th); ok = np.abs(c) > 0.06
    Ns = np.where(ok, S / (r * np.where(ok, c, 1)), np.nan)
    Ns = np.interp(th, th[ok], Ns[ok])                              # bridge removable crown singularity
    Np = np.gradient(r * Ns * -np.sin(th), ds) + r * fr
    # in-plane shear from toroidal-direction load: d(r^2 N_sp)/ds = -r^2 f_phi (+ free constant, chosen to minimise mass)
    G = -np.cumsum(r**2 * fp * ds)
    def teq(C):
        Nsp = (G + C) / r**2
        mid, rad = 0.5 * (Ns + Np), np.sqrt((0.5 * (Ns - Np))**2 + Nsp**2)
        s1, s2 = mid + rad, mid - rad
        return np.maximum.reduce([np.abs(s1), np.abs(s2), s1 - s2]), np.abs(s1) + np.abs(s2), Nsp
    Cs = np.linspace(-np.abs(G).max() - 1e-30, np.abs(G).max() + 1e-30, 201)
    C = Cs[np.argmin([np.sum(teq(C)[0] * dA) for C in Cs])]
    Teq, Tuni, Nsp = teq(C)
    U_mem = np.sum((Ns + Np) * dA)
    U_an = 0.5 * MU0 * a * ((A - math.sqrt(A * A - 1)) * Ith**2 + A * (math.log(8 * A) - 2) * Iph**2)
    area = 4 * np.pi**2 * R * a
    Am = np.sum(np.hypot(Kth, Kph) * dA)                            # conductor ampere-metres
    U = U_vir
    return dict(A=A, N=N, U_an=U_an, U_vir=U_vir, U_mem=U_mem, closure=closure, Bn_rel=Bn_rel,
                s_theta=np.sum(Ns * dA) / U, s_phi=np.sum(Np * dA) / U,
                Q_tresca=np.sum(Teq * dA) / U, Q_uni=np.sum(Tuni * dA) / U, Q_flat=Teq.max() * area / U,
                Bpk=float(Bpk), Am=Am, area=area, Iph=Iph, a=a,
                Tt=Ns.tolist(), Tp=Np.tolist(), Tsp=Nsp.tolist(), theta=th.tolist())


def scale(res, E, Bpk):
    """Scale unit-a model to stored energy E and peak conductor field Bpk (B ~ I/a, U ~ I^2 a)."""
    cU = res["U_vir"]; cB = res["Bpk"]                 # at a = 1 m, I = 1 A filament
    a = (E * cB**2 / (cU * Bpk**2)) ** (1 / 3)
    I = Bpk * a / cB
    return dict(a=a, R=res["A"] * a, area=res["area"] * a**2, Am=res["Am"] * I * a,
                dipole=res["Iph"] * I * math.pi * (res["A"] * a) ** 2)


def baseline():
    d = json.load(open(PROJECT_ROOT / "studies/magnet/evidence/optimize.json"))
    r = model.evaluate(d["navy_pulse/cowound"]["x"], "navy_pulse")
    x = r["x"]; t = x["t_case_mm"] / 1e3
    r_c = r["a_m"] + r["pack_mm"][0] / 1e3 / 2 + t + 0.15
    A_cryo = 4 * math.pi**2 * r["R_m"] * r_c
    m = dict(struct=r["struct_t"] * 1e3, cryostat=model.CRYOSTAT_KG_PER_M2 * A_cryo,
             cryo=model.CRYO_KG_PER_W20 * (r["Q20_W"] + r["Q60_W"] / 8), pcs=4e3 / model.PCS_KW_PER_KG)
    m["wind"] = r["mass_t"] * 1e3 - sum(m.values())
    sig_fat = model.iiw_allow(2e5 * 25) / (1 - 0.5**2)         # peak stress that the weld detail allows
    # baseline toroid ampere-metres (ideal TF): N I * 2 pi a
    return r, m, A_cryo, sig_fat


if __name__ == "__main__":
    r0, m0, Acryo0, sig_fat = baseline()
    E = r0["E_MJ"] * 1e6; Bpk = r0["B_peak_T"]; A0 = r0["R_m"] / r0["a_m"]
    print(f"baseline: E={E/1e6:.2f} MJ  Bpk={Bpk:.2f} T  A={A0:.2f}  mass={r0['mass_t']:.2f} t  "
          f"struct={m0['struct']:.0f} kg  parts={ {k: round(v) for k, v in m0.items()} }  sigma_fat={sig_fat:.0f} MPa")
    out = {"baseline": dict(E_MJ=E / 1e6, Bpk=Bpk, A=A0, mass_kg=r0["mass_t"] * 1e3, parts_kg=m0,
                            sigma_weld_MPa=sig_fat, A_cryo=Acryo0)}
    cases = []
    for A in [2.0, 3.0, 4.0, 6.0, 10.0]:
        for name, N in [("TF", None), ("VLC", round(N_vlc(A))), ("FBC", round(N_fbc(A)))]:
            res = shell(A, N)
            sc = scale(res, E, Bpk)
            st, sp = analytic_sigma(A, N) if N else (2.0, -1.0)
            row = {k: v for k, v in res.items() if k not in ("Tt", "Tp", "Tsp", "theta")}
            row.update(name=name, s_theta_analytic=st, s_phi_analytic=sp, **{f"navy_{k}": v for k, v in sc.items()})
            cases.append(row)
            print(f"A={A:4.1f} {name:3s} N={N}  Uvir/Uan={res['U_vir']/res['U_an']:.3f} Umem/Uvir={res['U_mem']/res['U_vir']:.3f} clos={res['closure']:.3f}  "
                  f"s_th={res['s_theta']:+.2f} (an {st:+.2f})  s_ph={res['s_phi']:+.2f} (an {sp:+.2f})  "
                  f"Q_tresca={res['Q_tresca']:.2f} Q_uni={res['Q_uni']:.2f} Q_flat={res['Q_flat']:.2f}  "
                  f"navy a={sc['a']:.3f} R={sc['R']:.2f}  Am={sc['Am']/1e6:.1f} MA.m  dipole={sc['dipole']:.2e}")
            if A == 4.0:
                out.setdefault("profiles", {})[name] = dict(theta=res["theta"], Tt=res["Tt"], Tp=res["Tp"], Tsp=res["Tsp"])
    out["cases"] = cases
    json.dump(out, open(output_path(Path(HERE / "fbc_results.json").name), "w"), indent=1)
