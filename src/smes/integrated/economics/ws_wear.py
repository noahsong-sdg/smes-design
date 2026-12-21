"""Mechanism-based shallow-cycle wear for supercaps (EDLC) and a shared LFP battery (studies/economics/workstreams/wear.md).

Replaces the unsourced N = N_full D^-k Miner law with a damage rate built from the mechanisms:
  1. calendar (electrolyte oxidation at the positive electrode, gas, pore blocking): rate depends on cell voltage and
     core temperature only; same anchor as ai_smoothing.SC (10 yr at V_R, 25 C; p_cal voltage law; x2 per 10 K).
  2. self-heating: core temperature from the RMS current of the actual duty (as ai_smoothing).
  3. cycling excess over float at the same V and T (Kreczanik/Venet 2013 show it exists): split into
       a. a charge-throughput term (ion flux / trapping; damage per cycle proportional to charge depth, k = 1), and
       b. a strain-fatigue term (electrode breathing, binder / collector), damage per cycle ~ depth^m, m 2-4.
     The datasheet's 1e6 full cycles fixes the TOTAL excess per full cycle after subtracting the calendar damage
     the datasheet test itself spends; the split w between (a) and (b) is not measured and is sampled.
LFP shared: damage per full-equivalent cycle at shallow depth = r x (damage per FEC at full depth), r sampled.
Run:  W.main(output_dir=...)  -> ws_wear.json
"""
import json
import math
from pathlib import Path

import numpy as np

from smes.integrated import model as M
from smes.integrated.economics import ai_smoothing as AS
from smes.integrated.economics import crossover as X
from smes.integrated.economics import global_sensitivity as G
from smes.integrated.parameters import DEFAULTS

SC = AS.SC
# Datasheet cycle test (judgement on typical vendor protocol: constant current V_R <-> V_R/2, 25 C ambient).
DS_PERIOD_S = 30.0          # GUESS: one full cycle every ~30 s
DS_DT_K = 15.0              # GUESS: core self-heating during the vendor cycle test
SMES_EVIDENCE = dict(central=18.836775379051172, compliant=22.081139369563914)   # studies/economics/evidence/alternatives.json


def cal_rate(vr, T, L_cal):
    """Calendar damage per year at voltage ratio vr (array ok) and core temperature T (C)."""
    return (np.maximum(vr, 0.8) ** SC["p_cal"]) * 2 ** ((T - 25) / 10) / L_cal


def cycle_excess_N(N_full, L_cal):
    """Full cycles to end of life from the cycling-excess term alone (datasheet minus the test's own calendar spend)."""
    vr = np.linspace(0.5, 1.0, 201)                     # constant-current sweep: uniform time per voltage
    cal_per_cycle = float(np.mean(cal_rate(vr, 25 + DS_DT_K, L_cal))) * DS_PERIOD_S / 3.156e7
    return 1 / max(1 / N_full - cal_per_cycle, 1e-12), cal_per_cycle * N_full


def supercap_mech(d, usd_kwh, p, *, settings=DEFAULTS, score=None):
    """Same sizing / accounting loop as ai_smoothing.supercap; only the damage law differs. p: dict of wear params.
    score(candidate) -> $ picks the bank under other prices (e.g. a ws_costs ledger); default is this model's TCO."""
    E_u, P = settings.ME * d["E_range_MJ"] * 1e6, settings.MP * d["P_peak_MW"] * 1e6
    e = d["_e"][::50]; e = e - e.min(); Ps = d["_Ps"][::50]
    rng_, cnt = d["_cyc"][:, 0], d["_cyc"][:, 1]
    Nc, _ = cycle_excess_N(p["N_full"], p["L_cal"])
    best = None
    for v in AS.V_SC:
        Vt = v * SC["V_R"]; E_mod = 0.75 * 0.5 * SC["C"] * Vt**2
        for Xo in AS.X_SC:
            Nm = Xo * E_u / E_mod
            Ewin = Nm * E_mod
            E_bot = Nm * 0.5 * SC["C"] * (Vt / 2) ** 2
            En = E_bot + (Ewin - e.max()) / 2 + e
            V = np.sqrt(2 * En / Nm / SC["C"])
            Emid = E_bot + Ewin / 2
            Vlo, Vhi = (math.sqrt(2 * (Emid + sg * E_u / 2) / Nm / SC["C"]) for sg in (-1, 1))
            if P / Nm / Vlo > SC["I_pulse_frac"] * SC["I_pk"]:
                continue
            I = settings.MP * Ps / Nm / V
            q_mod = settings.sc_R * float(np.mean(I**2))
            Tc = 25 + q_mod * SC["Rth"] / SC["cool_gain"]
            if Tc > 65:
                continue
            Vm = float(np.mean(V))
            cal = float(np.mean(cal_rate(V / SC["V_R"], Tc, p["L_cal"])))
            # cycling excess: charge depth of each rainflow cycle relative to the window charge C*Vt/2
            Dq = rng_ / (SC["C"] * Nm * Vm * Vt / 2)
            per = p["w"] * Dq + (1 - p["w"]) * Dq ** p["m"]
            vfac = (Vm / (0.75 * SC["V_R"])) ** SC["p_cal"] * 2 ** ((Tc - 25 - DS_DT_K) / 10)   # excess scales like side reactions
            cyc = float(np.sum(cnt * per)) * AS.PER_YR / Nc * vfac
            rate = cal * (1 + p["a_rms"] * math.sqrt(float(np.mean(I**2))) / (0.5 * SC["I_pk"])) + cyc
            L = 1 / rate
            bank = Nm * 0.5 * SC["C"] * SC["V_R"] ** 2 / 3.6e6 * usd_kwh * (1.15 + AS.SC_BMS_FRAC + AS.SC_FIRE_FRAC)
            th = q_mod * Nm
            pcs = M.pcs_usd(P, P * Vhi / Vlo, settings=settings)
            loss_kWh = 2 * settings.MP * d["thru_GWh_yr"] * 1e6 * (settings.DCDC_LOSS + (settings.INV_LOSS if settings.PCS_BASIS != "dcbus" else 0.0))
            capex = settings.MULT * (bank + th + pcs + settings.CONTROLS_USD)
            opex = q_mod * Nm / 1e3 * 8760 * settings.ELEC + loss_kWh * settings.ELEC + 0.02 * capex
            tco = (capex + settings.MULT * bank * M.pv_replacements(L, settings=settings) + settings.MULT * pcs * M.pv_replacements(M.PCS_LIFE, settings=settings)
                   + M.annuity(settings=settings) * opex - settings.MULT * bank * M.salvage(L, settings=settings) - settings.MULT * pcs * M.salvage(M.PCS_LIFE, settings=settings))
            cand = dict(tco=tco, X=float(Xo), v=float(v), life_yr=L, T_C=Tc, cyc_share=cyc / rate, bank_usd=bank, thermal_usd=th, pcs_usd=pcs,
                        loss_kWh=loss_kWh,
                        Dq_p50=float(np.median(Dq)), Dq_max=float(Dq.max()), I_rms_A=float(math.sqrt(np.mean(I**2))))
            cand["tco_musd"] = tco / 1e6
            cand["score"] = tco if score is None else score(cand)
            if best is None or cand["score"] < best["score"]:
                best = cand
    best.pop("tco")
    return best


def lfp_shared_mech(d, r, E_site_MWh=40.0, usd_kwh=200.0, efc=6000.0, rte=0.95, *, settings=DEFAULTS):
    """Shared site battery: shallow-cycle wear = r x (full-depth wear per full-equivalent cycle) x FEC of the duty (discounted PV)."""
    fec_yr = settings.MP * d["thru_GWh_yr"] * 1e3 / (E_site_MWh * 0.9)
    ann = M.annuity(settings=settings)
    wear = r * fec_yr / efc * ann * E_site_MWh * 1e3 * usd_kwh * settings.MULT
    loss = d["thru_GWh_yr"] * 1e6 * settings.MP * (1 - rte) * settings.ELEC * ann
    return dict(tco_musd=(wear + loss) / 1e6, fec_yr=fec_yr, wear_musd=wear / 1e6, loss_musd=loss / 1e6)


def k_equivalent(p, D=(0.005, 0.05)):
    """Effective Miner exponent of the sampled law between two depths: slope of log(damage/cycle) vs log D."""
    f = [p["w"] * x + (1 - p["w"]) * x ** p["m"] for x in D]
    return math.log(f[1] / f[0]) / math.log(D[1] / D[0])


def sample(n, seed=7):
    g = np.random.default_rng(seed)
    return [dict(N_full=float(10 ** g.uniform(math.log10(5e5), math.log10(2e6))),   # sourced range (ASSUMPTIONS.md)
                 L_cal=float(g.uniform(7, 15)),                                       # sourced range (ASSUMPTIONS.md)
                 w=float(g.uniform(0, 1)),                                            # JUDGEMENT: unmeasured split
                 m=float(g.uniform(2, 4)),                                            # JUDGEMENT: polymer/carbon fatigue exponent
                 a_rms=float(g.uniform(0, 0.5)))                                      # GUESS: cycling-vs-float excess per unit I_rms/(I_pk/2)
            for _ in range(n)]


def main(*, output_dir, settings=DEFAULTS, n=120):
    output_dir = Path(output_dir); output_dir.mkdir(parents=True, exist_ok=True)
    s = G.parameters(X.CEN, base=settings)
    out = {"calibration": {}, "cases": {}}
    Nc, ds_cal = cycle_excess_N(1e6, 10.0)
    out["calibration"] = dict(N_excess_full=Nc, datasheet_calendar_share=ds_cal, ds_period_s=DS_PERIOD_S, ds_dT_K=DS_DT_K)
    print(f"datasheet test spends {ds_cal:.1%} of life on calendar; cycling-excess full cycles {Nc:.3g}")
    P = sample(n)
    bounds = dict(throughput=dict(N_full=1e6, L_cal=10.0, w=1.0, m=2.0, a_rms=0.0),
                  fatigue=dict(N_full=1e6, L_cal=10.0, w=0.0, m=2.0, a_rms=0.0),
                  central=dict(N_full=1e6, L_cal=10.0, w=0.5, m=3.0, a_rms=0.25),
                  worst=dict(N_full=5e5, L_cal=7.0, w=1.0, m=2.0, a_rms=0.5))
    for tag in ("central", "compliant"):
        d = G.base(tag)
        smes = SMES_EVIDENCE[tag]
        named = {k: supercap_mech(d, 12000, p, settings=s) for k, p in bounds.items()}
        old = {h: AS.supercap(d, 12000, h, settings=s)["tco_musd"] for h in AS.SC_HYP}
        mc = [supercap_mech(d, 12000, p, settings=s) for p in P]
        tco = np.array([r["tco_musd"] for r in mc]); gap = smes - tco
        keq = np.array([k_equivalent(p) for p in P])
        lfp = {f"r{r:g}": lfp_shared_mech(d, r, settings=s) for r in (0.02, 0.1, 0.3, 1.0)}
        q = lambda a: [float(x) for x in np.percentile(a, [5, 50, 95])]
        out["cases"][tag] = dict(smes_musd=smes, old_law=old, named=named, mc_tco_p5_50_95=q(tco), mc_gap_p5_50_95=q(gap),
                                 p_smes_wins=float(np.mean(gap < 0)), k_eq_p5_50_95=q(keq),
                                 cyc_share_p5_50_95=q([r["cyc_share"] for r in mc]), lfp_shared=lfp,
                                 samples=[{**p, "tco": r["tco_musd"], "life": r["life_yr"]} for p, r in zip(P, mc)])
        print(f"\n{tag}: SMES {smes:.2f}  old law " + " ".join(f"{k} {v:.2f}" for k, v in old.items()))
        for k, r in named.items():
            print(f"  {k:10} TCO {r['tco_musd']:.2f}  life {r['life_yr']:.1f} yr  cyc share {r['cyc_share']:.1%}  "
                  f"X {r['X']:.1f} v {r['v']:.2f} T {r['T_C']:.0f}C  Dq p50 {r['Dq_p50']:.2%} max {r['Dq_max']:.1%}  Irms {r['I_rms_A']:.0f} A")
        print(f"  MC n={n}: TCO p5/50/95 {q(tco)}  gap SMES-SC {q(gap)}  P(SMES cheaper) {np.mean(gap < 0):.1%}  k_eq {q(keq)}")
        print("  LFP shared: " + "  ".join(f"{k} ${v['tco_musd']:.2f}M (FEC/yr {v['fec_yr']:.0f})" for k, v in lfp.items()))
    (output_dir / "ws_wear.json").write_text(json.dumps(out, indent=1, default=float))
