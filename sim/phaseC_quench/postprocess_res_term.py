"""Post-process the corrected non-shorting-terminal quench run (a_ins_3p2_res_term) and compare against a_ins_3p2_m200.

Usage (from sim/phaseC_quench/ or repo root):
  .venv/bin/python sim/phaseC_quench/postprocess_res_term.py
Writes:
  sim/phaseC_quench/results_res_term.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nz_length as NZ  # noqa: E402

T_HEAT = 3.0
TAU = 0.278
I0 = 2000.0
VTH = 0.1
TDISC = 0.01
A_CU = 3.2e-6


def _load_z_table():
    from quench_model import rd, Tg, Zg, T_adiab
    return rd, Tg, Zg, T_adiab


def main():
    from campaign_paths import arguments
    args = arguments(analysis=True)
    rd, Tg, Zg, T_adiab = _load_z_table()
    Zof = lambda T: float(np.interp(T, Tg, Zg))

    sol = args.campaign_dir / "runs" / "a_ins_3p2_res_term" / "Geometry_1" / "Mesh_1" / "Solution_a_ins_3p2_res_term"
    t_csv = sol / "maximumTemperature(TimeSeriesPlot)-TimeTableFormat.csv"
    v_csv = sol / "VoltageBetweenTerminals-TimeTableFormat.csv"
    i_csv = sol / "CurrentThroughCoil_quenchDetection-TimeTableFormat.csv"
    if not v_csv.exists():
        raise SystemExit(f"Voltage CSV not yet written: {v_csv} (simulation still running?)")

    T = rd(str(t_csv))
    V = rd(str(v_csv))
    I = rd(str(i_csv))

    v0 = float(np.median(V[(V[:, 0] > 2.4) & (V[:, 0] < T_HEAT), 1]))
    dv = V[:, 1] - v0
    above = np.where((V[:, 0] >= T_HEAT) & (dv > VTH))[0]
    res = dict(
        case="a_ins_3p2_res_term",
        terminal_contact_resistivity_ohm_m=1e-3,
        t_heat_s=T_HEAT,
        t_end_s=float(T[-1, 0]),
        Tpeak_fiqus_noDump_K=float(T[:, 1].max()),
        V_baseline_V=v0,
    )
    if len(above):
        t_cross = float(V[above[0], 0])
        t_det = t_cross + TDISC
        Tdet = float(np.interp(t_det, T[:, 0], T[:, 1]))
        mask = (I[:, 0] >= T_HEAT) & (I[:, 0] <= t_det)
        miits_pre = float(np.trapezoid(I[mask, 1] ** 2, I[mask, 0]))
        miits_dump = I0 ** 2 * TAU / 2.0
        Thot = float(np.interp(Zof(Tdet) + miits_dump / A_CU ** 2, Zg, Tg, right=np.inf))
        res.update(
            quenched=True,
            t_cross_after_heater_ms=1e3 * (t_cross - T_HEAT),
            t_detect_after_heater_ms=1e3 * (t_det - T_HEAT),
            T_at_detection_K=Tdet,
            MIITs_heater_to_detect=miits_pre,
            MIITs_total=miits_pre + miits_dump,
            Thot_hybrid_K=Thot,
            T_adiab_total_MIITs_K=float(T_adiab(miits_pre + miits_dump, A_CU)),
        )
    else:
        res.update(quenched=False, T_final_K=float(T[-1, 1]))

    pos = sol / "Temperature-DefaultFormat.pos"
    if pos.exists():
        info = NZ.summarize(pos, 1.127e-3, tcs=30.8, heater_off_s=T_HEAT + 0.05)
        res["nzpv"] = {k: v for k, v in info.items() if k != "rows"}

    # Side-by-side reference from shorted-terminal a_ins_3p2_m200
    old_path = args.campaign_dir / "results_m200.json"
    if old_path.exists():
        old_a = [r for r in json.loads(old_path.read_text()) if r["case"] == "a_ins_3p2"][0]
        res["comparison_vs_shorted_a_ins_3p2_m200"] = dict(
            old_t_detect_ms=1e3 * old_a["t_detect_after_heater"],
            old_T_at_detection_K=old_a["T_at_detection"],
            old_Thot_hybrid_K=old_a["Thot_hybrid"],
        )

    out_path = args.output_dir / "results_res_term.json"
    out_path.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
