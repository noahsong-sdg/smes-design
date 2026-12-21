"""Every storage option on the central duty, with identical accounting: SMES (REBCO), supercaps, flywheels,
a dedicated LFP battery, and an LFP battery the site already owns.

Flywheel (UPS / short-duration class: modules of 333 kW and 1.5 kWh usable, about 16 s at full power):
  price      $/kW of module rating, including the machine-side drive, before contingency x BOP. Sourced range:
             $600/kW (vendor quote, 333 kW / 1.5 kWh, excluding installation) to $2,400/kW (Beacon 20 MW / 5 MWh plant,
             installed, so counting MULT on top double-counts and is conservative) [PNNL/DOE 2019, Mongird et al.].
             Central $1,200/kW is the log-midpoint (judgement).
  grid side  the grid-tie share of the converter only (PCS_GRID_FRAC x $/kW), as for LFP.
  wear       rotor fatigue by Miner's rule on the rainflow cycles: damage per cycle = D^k / N_full, D = cycle depth as a
             fraction of the bank's usable energy. N_full = 125,000 full cycles (Beacon Gen4 design life, 20 yr) is
             sourced; k (S-N exponent in energy, since hoop stress ~ speed^2 ~ energy) is a GUESS: 3 (welded steel),
             6, 10 (composite). Calendar life 20 yr (judgement).
  losses     standby 1 % of rated power, continuous (vacuum pump, bearings, windage; judgement, 0.5-3 %), plus the same
             converter losses per kWh as the supercap.
  sizing     modules >= power need and >= energy need; the optimizer may add modules to make cycles shallower.
LFP shared:  the site already owns a 20 MW / 40 MWh battery for backup or trading; only extra wear and losses are
             charged (ai_smoothing.lfp_shared_marginal), so it is a lower bound that assumes the battery is free to cycle.
  smes study run alternatives --output-dir /absolute/new-run -> alternatives.json, alternatives.log
"""
import json, math, warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
from smes.integrated.parameters import DEFAULTS

FW_KW, FW_KWH = 333.0, 1.5
FW_N_FULL, FW_L_CAL = 125_000.0, 20.0
FW_PRICES = (600.0, 1200.0, 2400.0)
FW_K = (3.0, 6.0, 10.0)
FW_STANDBY = (0.005, 0.01, 0.03)


def flywheel(d, usd_kw=1200.0, k=6.0, standby=0.01, *, settings=DEFAULTS):
    from smes.integrated import model as M
    from smes.integrated.economics import ai_smoothing as AS
    E_u, P = settings.ME * d["E_range_MJ"] * 1e6, settings.MP * d["P_peak_MW"] * 1e6
    rng_, cnt = d["_cyc"][:, 0], d["_cyc"][:, 1]
    n_min = max(math.ceil(P / (FW_KW * 1e3)), math.ceil(E_u / (FW_KWH * 3.6e6)))
    best = None
    for n in np.unique(np.round(n_min * np.geomspace(1, 30, 120)).astype(int)):
        E_bank, P_bank = n * FW_KWH * 3.6e6, n * FW_KW * 1e3
        D = np.maximum(rng_ / E_bank, 1e-9)
        dmg = float(np.sum(cnt * AS.PER_YR * D**k)) / FW_N_FULL
        L = 1 / (dmg + 1 / FW_L_CAL)
        bank = usd_kw * P_bank / 1e3
        pcs = settings.PCS_GRID_FRAC * settings.PCS_USD_PER_KW * P / 1e3
        capex = settings.MULT * (bank + pcs + settings.CONTROLS_USD)
        loss_kWh = 2 * settings.MP * d["thru_GWh_yr"] * 1e6 * (settings.DCDC_LOSS + settings.INV_LOSS)
        opex = standby * P_bank / 1e3 * 8760 * settings.ELEC + loss_kWh * settings.ELEC + 0.02 * capex
        tco = (capex + settings.MULT * bank * M.pv_replacements(L, settings=settings) + settings.MULT * pcs * M.pv_replacements(M.PCS_LIFE, settings=settings)
               + M.annuity(settings=settings) * opex - settings.MULT * bank * M.salvage(L, settings=settings) - settings.MULT * pcs * M.salvage(M.PCS_LIFE, settings=settings))
        if best is None or tco < best["tco"]:
            best = dict(tco=tco, modules=int(n), MW_rated=P_bank / 1e6, kWh=E_bank / 3.6e6, oversize=n / n_min, life_yr=L,
                        standby_kW=standby * P_bank / 1e3, bank_usd=bank, pcs_usd=pcs)
    best["tco_musd"] = best.pop("tco") / 1e6
    return best


def main(*, output_dir, settings=DEFAULTS):
    from smes.integrated.economics import global_sensitivity as G, crossover as X, ai_smoothing as AS
    output_dir = Path(output_dir)
    s = G.parameters(X.CEN, base=settings)
    out, lines = {}, []
    for tag in ("central", "compliant"):
        d = G.base(tag)
        smes = G.one((0, {**X.CEN, "magnet_factor": 1.0}, tag, 80), settings=settings)
        sc = AS.supercap(d, 12000, "k1.5", settings=s)["tco_musd"]
        fw = {f"{p:g}|k{k:g}|sb{sb:g}": flywheel(d, p, k, sb, settings=s) for p in FW_PRICES for k in FW_K for sb in FW_STANDBY}
        lfp = {f"k{k}": AS.lfp(d, k=k, settings=s)["tco_musd"] for k in (1.0, 1.13, 1.25)}
        shared = {f"k{k}": AS.lfp_shared_marginal(d, k=k, settings=s)["tco_musd"] for k in (1.0, 1.13, 1.25)}
        c = fw["1200|k6|sb0.01"]
        out[tag] = dict(smes=smes["smes"], supercap=sc, flywheel=fw, lfp=lfp, lfp_shared=shared)
        lines += [f"{tag}: SMES (REBCO, materials cost) {smes['smes']:.2f}   supercap (12k, k1.5) {sc:.2f}",
                  f"  flywheel central ($1200/kW, k 6, standby 1 %) {c['tco_musd']:.2f}: {c['modules']} modules, {c['MW_rated']:.1f} MW, "
                  f"{c['kWh']:.0f} kWh, oversize x{c['oversize']:.2f}, life {c['life_yr']:.1f} yr, standby {c['standby_kW']:.0f} kW",
                  "  flywheel by price / fatigue exponent k (standby 1 %): " + "  ".join(
                      f"${p:g}: " + "/".join(f"{fw[f'{p:g}|k{k:g}|sb0.01']['tco_musd']:.1f}" for k in FW_K) for p in FW_PRICES),
                  "  flywheel central with standby 0.5 / 1 / 3 %: " + " / ".join(f"{fw[f'1200|k6|sb{sb:g}']['tco_musd']:.2f}" for sb in FW_STANDBY),
                  "  LFP dedicated, k 1 / 1.13 / 1.25: " + " / ".join(f"{v:.2f}" for v in lfp.values()),
                  "  LFP already on site (extra wear + losses only), k 1 / 1.13 / 1.25: " + " / ".join(f"{v:.2f}" for v in shared.values()), ""]
    text = "\n".join(lines)
    print(text)
    (output_dir / "alternatives.log").write_text(text)
    (output_dir / "alternatives.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    raise SystemExit("Use smes study run alternatives --output-dir /absolute/new-run")
