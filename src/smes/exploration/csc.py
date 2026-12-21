"""Current-source converter with the coil as its DC link, against a chopper and voltage-source inverter. Switching-level model.

Space-vector PWM at 1,080 Hz on a 60 Hz grid with an LC filter; ideal devices; device loss from drops (ASSUMED 3 V for each device) and
switching energy 7.15 J at 1,800 V x 1,500 A (data sheet FZ1500R33HE3: turn-on, turn-off, recovery), SGCT equal (ASSUMED).
"""

from smes.exploration.files import open_output
import json
import math
import numpy as np

E_SW = 7.15 / (1800 * 1500)

P, f, fs = 18.9e6, 60.0, 1080.0

w = 2 * math.pi * f

def csc(s, I, I0, p, m_max=.95, dt=2e-6, T=.25, lc=(.15, .3), fs=fs):
    """Coil current I (constant in this short window), power command p. Returns delivered power, THD of the grid current."""
    Vh = 2 * P / (3 * m_max * s * I0); Ig = 2 * P / (3 * Vh); Lf, Cf = lc[0] * Vh / Ig / w, lc[1] * Ig / Vh / w; Rd = .3 * math.sqrt(Lf / Cf)
    n = int(T / dt); ph = np.array([0, -2 * math.pi / 3, 2 * math.pi / 3]); il, vc = np.zeros(3), Vh * np.cos(ph); rec = np.empty((n, 3)); pdc = np.empty(n); Ts = 1 / fs; comm = 0; last = None
    vecs = [(0, 2), (1, 2), (1, 0), (2, 0), (2, 1), (0, 1)]; sec = None; m = p / (1.5 * Vh * I)
    for k in range(n):
        t = k * dt; kk = t / Ts; u = (kk % 1)
        if sec is None or int(kk) != sec: sec = int(kk); th = (w * (sec + .5) * Ts - 0.0 - math.pi / 6) % (2 * math.pi); j = int(th // (math.pi / 3)); a = th - j * math.pi / 3; sgn = 1 if m >= 0 else -1; d1, d2 = abs(m) * math.sin(math.pi / 3 - a), abs(m) * math.sin(a); jj = (j + (0 if sgn > 0 else 3)) % 6; seq = [(d1, vecs[jj]), (d1 + d2, vecs[(jj + 1) % 6]), (1.0, None)]
        st = next(v for lim, v in seq if u <= lim or lim == 1.0)
        if st != last: comm += 1; last = st
        ii = np.zeros(3)
        if st: ii[st[0]] = I; ii[st[1]] = -I
        e = Vh * np.cos(w * t + ph); vt = vc + Rd * (ii - il); vt = vt - vt.mean(); pdc[k] = (vt * ii).sum()
        il = il + dt * (vt - e) / Lf; vc = vc + dt * (ii - il) / Cf; rec[k] = il
    z = rec[n - int(6 / f / dt):]; F = np.fft.rfft(z[:, 0]) / len(z) * 2; f1 = abs(F[6]); h = np.abs(F[7:600]); t_ = np.arange(n)[n - len(z):] * dt; e = Vh * np.cos(w * t_[:, None] + ph)
    return dict(P_ac=float((e * z).sum(1).mean()), P_dc=float(pdc[n - len(z):].mean()), THD=float(math.sqrt((h ** 2).sum()) / Ig / 1), comm_per_s=comm / T, Vh=Vh, Ig=Ig)

def rating(s):
    vsi, chop = 6 * 2 / math.sqrt(3), 2 / s                              # switch VA per W (Vdc x peak current; V = P / Imin)
    c = 6 * 2 / math.sqrt(3) / .95 / s                                    # line-line peak voltage x I0
    return dict(ref_switch=vsi + chop, ref_diode=vsi + chop, csc_switch=c, csc_series_diode=c)

def loss(s, I_frac, p_rms_frac, sgct):
    """Mean loss per unit of P. Working voltage 1.8 kV for each device in series."""
    n = lambda V: 1 / 1800.0; dV = 3.0
    ref = 2 * dV / 1800 * I_frac / s + 2 * dV / 1800 * 1.1 * p_rms_frac * .9 * 2 / math.sqrt(3)          # chopper always on; inverter with its current
    sw_ref = E_SW * (500 * I_frac / s + 3 * 2 * fs * .55 * p_rms_frac * 2 / math.sqrt(3))
    c = (2 if sgct else 4) * dV / 1800 * I_frac * 2 / math.sqrt(3) / .95 / s
    sw_c = E_SW * 4 * fs * .64 * I_frac * 2 / math.sqrt(3) / .95 / s
    return ref + sw_ref, c + sw_c

def main():
    out = dict(sim=[], rating={}, loss={})
    for s in (.6, .84):
        I0 = 4550.0
        for I in (s * I0, I0):
            for p in (.2 * P, P, -P):
                z = csc(s, I, I0, p); z2 = csc(s, I, I0, p, fs=3240.0) if I == I0 else None; print("   at 3,240 Hz THD", z2 and round(z2["THD"], 3)); out["sim"].append(dict(s=s, I=I, p=p, **z)); print(s, I, "cmd %.1f" % (p / 1e6), "dc %.2f" % (z["P_dc"] / 1e6), "ac %.2f MW" % (z["P_ac"] / 1e6), "THD %.3f" % z["THD"], "commutations/s", z["comm_per_s"])
        rt = rating(s); out["rating"][s] = rt; tot = (rt["csc_switch"] / rt["ref_switch"], (rt["csc_switch"] + rt["csc_series_diode"]) / (rt["ref_switch"] + rt["ref_diode"]))
        l = {g: loss(s, math.sqrt(.5 * (1 + s * s)), .25, g) for g in (False, True)}; out["loss"][s] = l
        print("s", s, "switch rating ratio %.2f, switch + diode %.2f" % tot, "loss % of P (reference, CSC): IGBT+diode", np.round(100 * np.array(l[False]), 2), "SGCT", np.round(100 * np.array(l[True]), 2))
    json.dump(out, open_output("csc.json", "w"), indent=1, default=str)

if __name__ == '__main__':
    main()
