"""Lever 6(b): LNG cold (111.7 K) and LH2 cold at the baseline optimum designs (no re-optimisation).

LNG boils at 111.7 K (methane NBP, NIST WebBook) -- above REBCO Tc ~ 92 K, so it cannot cool the coil.
It can only replace the 300 K boundary of the 60 K shield/lead stage with a 111 K one:
  Cu leads, Wiedemann-Franz optimum Q = I sqrt(L0 (Th^2 - Tc^2)), L0 = 2.45e-8 W Ohm/K^2 -> 111->60 K / 300->60 K = 0.318
  MLI radiation ~ T^4 (ASSUMED)                                              -> (111^4-60^4)/(300^4-60^4) = 0.017
  G10 strut integral (ASSUMED ~ T^2)                                         -> (111^2-60^2)/(300^2-60^2) = 0.10
  python integrated/levers/L06_cooling/lng.py
"""
from smes.integrated.levers.paths import evidence_dir, output_path
import json
import math
import sys
from pathlib import Path

HERE = evidence_dir("L06_cooling")
from smes.integrated.levers.L06_cooling import cooling as C  # noqa: E402

M = C.M
def main():
    global A, I, Q111, Q20, Q60n, app, base, capex, cryo, dm, key, kgw, lead60, lng_kg_day, opex, out, r, r_lead, r_mli, r_strut, rb, rl, space, stat60, wp, x
    base = json.loads((C.INT / "optimize.json").read_text())
    r_lead = math.sqrt((111**2 - 60**2) / (300**2 - 60**2))
    r_mli = (111**4 - 60**4) / (300**4 - 60**4)
    r_strut = (111**2 - 60**2) / (300**2 - 60**2)
    out = {}
    for key in ("ai_smoothing/cowound", "navy_pulse/cowound"):
        app = key.split("/")[0]; x = base[key]["x"]; A = M.APPS[app]
        r = C.evaluate_T(x, app, 20, "cryo")
        I = r["x"]["I_kA"] * 1e3
        lead60 = 2 * M.LEAD_60 * I / 1e3; stat60 = r["Q60_W"] - lead60
        Q60n = lead60 * r_lead + stat60 * (150.6 / 264.9 * r_mli + 114.3 / 264.9 * r_strut)
        Q111 = 2 * I * math.sqrt(2.45e-8 * (300**2 - 111**2)) + stat60      # heat dumped into LNG (free)
        lng_kg_day = Q111 / 510e3 * 86400                                          # CH4 latent heat ~510 kJ/kg (NIST)
        Q20 = r["Q20_W"]
        wp = Q20 * M.cryo_wpw(Q20, 20) + Q60n * M.cryo_wpw(Q60n, 60)
        cryo = M.REDUNDANCY * (M.cryo_usd(Q20) + 0.25 * M.cryo_usd(Q60n))
        capex = r["capex_musd"] * 1e6 + (1 + M.CONTINGENCY) * (1 + M.BOP) * (cryo - r["cryo_musd"] * 1e6)
        opex = wp * 8760 / 1e3 * A["elec_usd_kwh"] + 0.02 * capex + M.CRYO_MAINT * cryo
        space = A.get("space", False); kgw = M.SPACE_CRYO_KG_PER_W20 if space else M.CRYO_KG_PER_W20
        dm = kgw * (Q60n - r["Q60_W"]) / 8 + (M.SPACE_POWER_KG_PER_KW * (wp / 1e3 - r["wallplug_kW"]) if space else 0)
        rl = C.evaluate_T(x, app, 20, "lh2"); rb = C.evaluate_T(x, app, 20, "lh2_backup")
        out[key] = {"baseline": {"tco": r["tco_musd"], "mass_t": r["mass_t"], "Q60": r["Q60_W"], "wallplug_kW": r["wallplug_kW"]},
                    "lng": {"tco": (capex + A["years"] * opex) / 1e6, "mass_t": r["mass_t"] + dm / 1e3, "Q60": Q60n,
                            "wallplug_kW": wp / 1e3, "lng_kg_day": lng_kg_day},
                    "lh2_no_cooler": {"tco": rl["tco_musd"], "mass_t": rl["mass_t"], "h2_kg_day": rl["h2_kg_day"]},
                    "lh2_with_backup": {"tco": rb["tco_musd"], "mass_t": rb["mass_t"]}}
        print(key, json.dumps(out[key], default=lambda v: round(float(v), 3)))
    (output_path(Path(HERE / "lng.json").name)).write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
