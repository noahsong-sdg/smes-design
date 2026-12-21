"""Storage in a magnet that exists for another purpose: the field swing of the host, the hysteresis loss and the added cost.

Host energy and peak field: ITER TF 41 GJ, 11.8 T, 68 kA; SPARC-size TF ASSUMED 2 GJ, 20 T, 40 kA; detector solenoid (CMS) 2.6 GJ, 4 T, 18 kA;
fault-current limiter ASSUMED 5 MJ, 1 T, 3 kA; space shield ASSUMED 200 MJ, 1 T, 5 kA. Swing dI/I = E_u / (2 E) for a small swing.
"""

from smes.exploration.files import open_output
import json
import math
from smes.exploration import solfast as S

M, C = S.M, S.C

def main():
    d = C.duty(.2)
    E, P = d["E_u"], d["P"]
    sc = 18.26e6
    out = []
    n_cyc = 1e8 / 20 / 3.156e7
    for nm, Eh, B, I, A_sc, dd, jc, T, lim in (("ITER TF", 41e9, 11.8, 68e3, 35., 30e-6, 8e8, 4.5, .01), ("SPARC-size TF", 2e9, 20, 40e3, 3., 2e-4, 2e10, 20, .01), ("CMS-size solenoid", 2.6e9, 4, 18.2e3, 2.5, 40e-6, 2.5e9, 4.5, .01),
                                  ("fault-current limiter", 5e6, 1, 3e3, .02, 10e-6, 5e9, 4.5, 1.), ("space radiation shield", 2e8, 1, 5e3, .3, 10e-6, 5e9, 20, .3)):
        x = E / (2 * Eh) if E < Eh else None
        if x is None or x > .9: out.append(dict(host=nm, swing=None, note="not sufficient energy")); continue
        swing = 1 - math.sqrt(1 - E / Eh); Bm = .5 * swing * B * .5; bp = S.MU0 * jc * dd / math.pi; y = min(Bm / bp, 1); Wac = 8 / (3 * math.pi) * jc * dd * Bm * (y * y if y < 1 else 1) * A_sc * n_cyc
        wp = Wac * M.cryo_wpw(Wac, T); cap = M.REDUNDANCY * M.cryo_usd(Wac) * M.cryo_wpw(Wac, T) / M.cryo_wpw(Wac, 20); V = P / (I * (1 - swing)); s = 1 - swing
        pcs = M.pcs_usd(P, P / s); conv = M.smes_conv_loss_W(P, s, d["app"]["thru_kWh_yr"]); capex = C.MULT * (pcs + cap + M.CONTROLS_USD); tco = capex + 20 * ((wp + conv) * 8.76 * .1 + .02 * capex + .05 * cap)
        floor = C.MULT * (M.pcs_usd(P, P) + M.CONTROLS_USD); out.append(dict(host=nm, swing=swing, limit=lim, ok=swing <= lim, volts=V, ac_W=Wac, tco_musd=tco / 1e6, supercap_musd=sc / 1e6)); print(out[-1])
    json.dump(out, open_output("shared.json", "w"), indent=1, default=float)

if __name__ == '__main__':
    main()
