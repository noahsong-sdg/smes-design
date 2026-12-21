"""Bounding estimate for a wound CFRP hoop overband on the ring_cryo optima (not a re-optimisation).
Assumes half the structural mass is tension-carrying and can be replaced by UD carbon/epoxy at equal load,
scaling mass by (rho/sigma_allow). All CFRP numbers ASSUMED (not sourced to cryogenic S-N data).
"""
from smes.integrated.levers.paths import evidence_dir, output_path
import json
from pathlib import Path

HERE = evidence_dir("L01_weldfree")
def main():
    d = json.loads((HERE / "results.json").read_text())
    RHO_C, SIG_C = 1550.0, 600.0   # ASSUMED: T700/epoxy UD, UTS ~2500 MPa x ~0.6 at 1e7 (R=0.1) / design factor 2.5
    RHO_S = 7900.0
    E = {"navy_pulse": 10.0, "orbital_dc": 40.0}
    for key in ("navy_pulse/ring_cryo", "orbital_dc/ring_cryo_seed2"):
        r = d[key]; app = key.split("/")[0]
        ratio = (RHO_C / SIG_C) / (RHO_S / r["case_sigma_MPa"])
        s_new = r["struct_t"] * (0.5 + 0.5 * ratio)
        m_new = r["mass_t"] - r["struct_t"] + s_new
        floor = r["mass_t"] - r["struct_t"]
        print(f"{app:11s} steel {r['mass_t']:.2f} t -> CFRP-overband bound {m_new:.2f} t = {E[app] / m_new:.2f} kJ/kg; "
              f"zero-structure ceiling {E[app] / floor:.2f} kJ/kg (non-structural {floor:.2f} t)")


if __name__ == "__main__":
    main()
