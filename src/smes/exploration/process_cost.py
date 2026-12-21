"""Magnet cost from process steps, with no parameter fitted to the 34 machines. Each rate is ASSUMED: (low, central, high)."""

from smes.exploration.files import open_output
import json
import math
import sys
import numpy as np
from smes.integrated.magnet_cost import fit
from smes.exploration import solfast as S

R = dict(wind_h_per_m=(.02, .06, .2), usd_h=(90, 130, 180), tool_usd_per_t=(15e3, 45e3, 120e3), vessel_usd_m2=(6e3, 15e3, 35e3), shield_usd_m2=(1.5e3, 4e3, 9e3), support_usd_per_t=(8e3, 20e3, 50e3), assembly_h_per_t=(150, 400, 1000),
         eng_h0=(6e3, 25e3, 80e3), eng_h_per_MJ=(50, 200, 600), test_usd=(1e5, 4e5, 1.2e6), wire_usd_m3=(1.5e6, 3e6, 6e6), over=(1.1, 1.3, 1.6))

def cost(E_MJ, B=4.0, sc=0, I=5e3):
    """First-of-kind solenoid of shape alpha 1.15, beta 1: material and process cost, 2026 USD million."""
    p = {k: v[sc] for k, v in R.items()}; q = S.shape(1.15, 1.0); r1 = (E_MJ * 1e6 * q[1] ** 2 / (q[0] * B * B)) ** (1 / 3); NI = B * r1 / q[1]
    L = math.pi * r1 * 2.15 * NI / I; V = NI / (.7 * 1.1e9) * math.pi * r1 * 2.15; m = math.pi * r1 ** 2 * (1.15 ** 2 - 1) * 2 * r1 * 5000 / 1e3; Acr = 2 * math.pi * (2.15 * r1) * (2 * r1 + .3) + 4
    mat = V * p["wire_usd_m3"] + m * 1e3 * 15; proc = L * p["wind_h_per_m"] * p["usd_h"] + m * p["tool_usd_per_t"] + Acr * (p["vessel_usd_m2"] + p["shield_usd_m2"]) + m * p["support_usd_per_t"] + m * p["assembly_h_per_t"] * p["usd_h"]
    eng = (p["eng_h0"] + p["eng_h_per_MJ"] * E_MJ) * p["usd_h"] + p["test_usd"]; return (mat + proc + eng) * p["over"] / 1e6, (proc + eng) / mat, dict(material=mat / 1e6, process=proc / 1e6, engineering=eng / 1e6, r1=r1, NI=NI)

def main():
    C26 = fit.C * fit.CPI
    lo, ce, hi = (np.array([cost(e, sc=k)[0] for e in fit.E]) for k in (0, 1, 2))
    inb = (C26 >= lo) & (C26 <= hi)
    res = np.log(C26 / ce)
    print("in band", int(inb.sum()), "of", len(C26), "| built / central: median %.2f, p10 %.2f, p90 %.2f" % tuple(np.exp(np.percentile(res, [50, 10, 90]))))
    out = dict(in_band=int(inb.sum()), n=len(C26), median_ratio=float(np.exp(np.median(res))), rows=[])
    for E in (10, 30, 100, 300, 1000):
        c, rr, b = cost(E, sc=1); nth = [(b["material"] + b["process"] * n ** -.23 + b["engineering"] / n) * 1.3 for n in (10, 100)]
        print(E, "MJ: low/central/high", [round(cost(E, sc=k)[0], 2) for k in (0, 1, 2)], "process+engineering / material %.1f" % rr, {k: round(v, 2) for k, v in b.items()}, "each of 10 / 100 units:", np.round(nth, 2)); out["rows"].append(dict(E=E, central=c, ratio=rr, nth10=nth[0], nth100=nth[1], **b))
    json.dump(out, open_output("process_cost.json", "w"), indent=1)

if __name__ == '__main__':
    main()
